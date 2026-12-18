# BikeCast

A day-ahead forecast for hourly bike rentals across Washington, DC. The service replays the end of a historical dataset. It estimates total trips across the network, so it cannot allocate bikes to individual stations.

## Backtest

Mean absolute error in rentals per hour. Lower is better. Each row uses an expanding training window and a separate 28-day calibration period before the month begins.

| 2012 | Last week | Four-week median | Median + boosted residual | Interval coverage |
| --- | ---: | ---: | ---: | ---: |
| September | 61.75 | **48.28** | 48.71 | 85.7% |
| October | 67.09 | **52.96** | 53.41 | 90.3% |
| November | 83.58 | 65.50 | **52.34** | 89.4% |
| December | 65.69 | 63.94 | **56.15** | 89.1% |
| All 2,888 observed hours | 69.50 | 57.73 | **52.68** | 88.6% |

The improvement comes mainly from November and December. These months were inspected during development, so the [backtest](metrics.json) is exploratory. The 90% intervals under-cover in September. Treat them as approximate planning ranges.

## Run locally

Use Python 3.12 and [uv](https://docs.astral.sh/uv/) from the repository root.

```bash
uv sync --locked
uv run pytest -q
uv run python train.py
uv run uvicorn api:app --port 8002
```

Open [the interactive API](http://127.0.0.1:8002/docs) to try the request below. Training downloads the data once, checks SHA-256 on every run and builds a local joblib artifact. Load only artifacts you trained yourself. Restart the API after retraining.

**GET `/forecast`** returns the next 24 hourly estimates after the history ends. The first object is

```json
{"time":"2013-01-01T00:00:00","rentals":29,"low":0,"high":183}
```

## How it works

- Rebuild an hourly index before computing lags. Unobserved hours remain missing. The weekly baseline falls back to the trailing mean when necessary.
- Predict each day using only calendar fields and observations at least 24 hours old. Yesterday's observed demand becomes available for tomorrow's forecast. The model stays fixed within each month.
- Fit histogram gradient boosting with absolute loss to the difference from the median of the previous four matching weekdays and hours. Exclude realized weather, casual and registered totals to avoid leakage.
- Estimate a common radius from the finite-sample 90th percentile of absolute calibration errors. Clip negative demand to zero. Dependence over time and changing demand can break coverage.

**Data** · Hadi Fanaee-T, [Bike Sharing Dataset](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The training script derives hourly features from `hour.csv`.
