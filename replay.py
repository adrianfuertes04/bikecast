"""Rolling-origin simulation with calibration stratified by forecast volume."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from train import features, fit, history, predict


def intervals(cal_predictions, residuals, predictions, level):
    # Fixed strata avoid learning bin boundaries from the evaluation month.
    edges = [75, 200, 400]
    groups = np.digitize(cal_predictions, edges)
    radii = []
    for group in range(len(edges) + 1):
        pool = residuals[groups == group]
        if len(pool) < 40:
            pool = residuals
        k = int(np.ceil(level * (len(pool) + 1)))
        if k > len(pool):
            raise ValueError("Insufficient calibration history")
        radii.append(float(np.partition(pool, k - 1)[k - 1]))
    return np.take(radii, np.digitize(predictions, edges))


def fold(x, y, start):
    cut = pd.Timestamp(start)
    model, fixed = fit(x, y, cut)
    cal = (x.index >= cut - pd.Timedelta("28 days")) & (x.index < cut) & y.notna()
    fitted = predict(model, x.loc[cal])
    errors = np.abs(y[cal].to_numpy() - fitted)
    month = x.loc[(x.index >= cut) & (x.index < cut + pd.offsets.MonthBegin())]
    forecast = predict(model, month)
    out = pd.DataFrame(
        {
            "actual": y.loc[month.index],
            "forecast": forecast,
            "seasonal": month.lag_168.fillna(month.weekly_mean),
            "median": month.typical,
            "fixed": fixed,
        }
    )
    for level in (80, 90, 95):
        out[f"r{level}"] = intervals(fitted, errors, forecast, level / 100)
    return out


def metrics(df):
    observed = df.dropna(subset=["actual"])
    error = (observed.forecast - observed.actual).abs()
    return {
        "hours": len(observed),
        "mae": {
            col: float((observed[col] - observed.actual).abs().mean())
            for col in ("forecast", "median", "seasonal")
        },
        "intervals": {
            col: {
                "coverage": float((error <= observed[col]).mean()),
                "width": float(
                    (
                        observed[col] + np.minimum(observed.forecast, observed[col])
                    ).mean()
                ),
            }
            for col in ("fixed", "r80", "r90", "r95")
        },
    }


@threadpool_limits.wrap(limits=4)
def build():
    y = history()
    x = features(y)
    frames = [
        fold(x, y, start)
        for start in pd.date_range("2012-01-01", "2012-12-01", freq="MS")
    ]
    df = pd.concat(frames)
    summary = {
        "year": metrics(df),
        "months": {str(f.index[0].date())[:7]: metrics(f) for f in frames},
    }
    Path("annual.json").write_text(json.dumps(summary, indent=2) + "\n")
    Path("data/replay.json").write_text(
        df.rename_axis("time")
        .reset_index()
        .to_json(orient="records", date_format="iso", double_precision=3)
    )


if __name__ == "__main__":
    build()
