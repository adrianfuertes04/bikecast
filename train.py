import json
import zipfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from threadpoolctl import threadpool_limits

from dataset import fetch

URL = "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip"
SHA = "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"


def history():
    with zipfile.ZipFile(fetch("bike.zip", URL, SHA)) as archive:
        raw = pd.read_csv(archive.open("hour.csv"))
    raw.index = pd.to_datetime(raw.dteday) + pd.to_timedelta(raw.hr, unit="h")
    if not raw.index.is_unique:
        raise ValueError("Duplicate observation")
    return raw.cnt.sort_index().asfreq("h")


def features(y):
    # Reindex before shifting. Missing hours are unknown, not zero demand.
    y = y.asfreq("h")
    x = pd.DataFrame(index=y.index)
    x["hour"] = x.index.hour
    x["weekday"] = x.index.dayofweek
    x["month"] = x.index.month
    for lag in (24, 48, 168, 336, 504, 672):
        x[f"lag_{lag}"] = y.shift(lag)
    x["weekly_mean"] = y.shift(24).rolling(168, min_periods=72).mean()
    x["typical"] = (
        x[["lag_168", "lag_336", "lag_504", "lag_672"]]
        .median(axis=1)
        .fillna(x["weekly_mean"])
        .fillna(0)
    )
    return x


def predict(model, x):
    return np.maximum(0, x.typical.to_numpy() + model.predict(x))


def fit(x, y, start):
    cut = pd.Timestamp(start)
    calibration = cut - pd.Timedelta("28 days")
    train = (x.index < calibration) & y.notna()
    cal = (x.index >= calibration) & (x.index < cut) & y.notna()
    model = HistGradientBoostingRegressor(
        loss="absolute_error",
        max_iter=80,
        max_leaf_nodes=15,
        random_state=42,
        early_stopping=False,
    )
    model.fit(x.loc[train], (y - x.typical)[train])
    errors = np.abs(y[cal].to_numpy() - predict(model, x.loc[cal]))
    k = min(len(errors), int(np.ceil((len(errors) + 1) * 0.9)))
    return model, float(np.sort(errors)[k - 1])


def backtest(y):
    x = features(y)
    rows = []
    for cut in pd.date_range("2012-09-01", "2012-12-01", freq="MS"):
        model, radius = fit(x, y, cut)
        mask = (x.index >= cut) & (x.index < cut + pd.offsets.MonthBegin()) & y.notna()
        actual = y[mask]
        pred = predict(model, x.loc[mask])
        baseline = x.loc[mask, "lag_168"].fillna(x.loc[mask, "weekly_mean"])
        rows.append(
            {
                "month": str(cut.date())[:7],
                "hours": len(actual),
                "seasonal_mae": mean_absolute_error(actual, baseline),
                "median_mae": mean_absolute_error(actual, x.loc[mask, "typical"]),
                "mae": mean_absolute_error(actual, pred),
                "coverage": float((abs(actual - pred) <= radius).mean()),
                "radius": radius,
            }
        )
    return rows


@threadpool_limits.wrap(limits=4)
def main():
    y = history()
    report = backtest(y)
    Path("metrics.json").write_text(json.dumps(report, indent=2) + "\n")
    future = pd.date_range(y.index[-1] + pd.Timedelta(hours=1), periods=24, freq="h")
    model, radius = fit(features(y), y, future[0])
    x = features(y.reindex(y.index.union(future))).tail(24)
    joblib.dump((model, radius, x), "forecast.joblib")


if __name__ == "__main__":
    main()
