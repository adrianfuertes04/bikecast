import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

import api
from train import features


def series():
    return pd.Series(
        np.arange(840.0), index=pd.date_range("2020-01-01", periods=840, freq="h")
    )


def test_no_same_day_leakage():
    y = series()
    before = features(y)
    y.iloc[-24:] = 99999
    pd.testing.assert_frame_equal(features(y), before)


def test_missing_hour_is_not_zero():
    y = series()
    x = features(y.drop(y.index[10]))
    assert np.isnan(x.lag_24.iloc[34])
    assert x.lag_24.iloc[35] == 11


def test_interval(monkeypatch):
    class Constant:
        def predict(self, x):
            return np.zeros(len(x))

    monkeypatch.setattr(
        api, "artifact", lambda: (Constant(), 900, features(series()).tail(24))
    )
    data = TestClient(api.app).get("/forecast").json()
    assert len(data) == 24
    assert all(0 <= r["low"] <= r["rentals"] <= r["high"] for r in data)


def test_health():
    response = TestClient(api.app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "bikecast"}


def test_performance_missing_summary_is_503(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    response = TestClient(api.app).get("/performance")
    assert response.status_code == 503
    assert "replay.py" in response.json()["detail"]
