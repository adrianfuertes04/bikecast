import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api import app
from replay import intervals, metrics


def test_calibration_by_volume():
    preds = np.repeat([10, 100, 300, 800], 50)
    residuals = np.repeat([1, 10, 20, 30], 50)
    np.testing.assert_equal(
        intervals(preds, residuals, [0, 75, 200, 400], 0.9), [1, 10, 20, 30]
    )


def test_small_group_uses_pooled_quantile():
    assert intervals(np.zeros(50), np.arange(50), [300], 0.9)[0] == 45


def test_insufficient_data():
    with pytest.raises(ValueError):
        intervals(np.zeros(2), np.arange(2), [10], 0.95)


def test_metrics_exclude_missing_and_clip_at_zero():
    df = pd.DataFrame(
        {
            "actual": [1.0, np.nan],
            "forecast": [2.0, 10.0],
            "median": [3.0, 10.0],
            "seasonal": [4.0, 10.0],
            **{k: [4.0, 8.0] for k in ("fixed", "r80", "r90", "r95")},
        }
    )
    r = metrics(df)
    assert r["hours"] == 1 and r["mae"]["forecast"] == 1
    assert r["intervals"]["r90"] == {"coverage": 1.0, "width": 6.0}


def test_replay_missing(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert TestClient(app).get("/replay").status_code == 503
