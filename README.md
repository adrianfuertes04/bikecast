# BikeCast

**What happens when the evening peak exceeds available capacity?** Replay hourly demand for Washington, DC, inspect uncertainty and stress-test a trip limit across all 366 days of 2012.

![Demand explorer with hourly forecast, observations and capacity scenario](docs/preview.png)

## Run the demo

From the repository root with Python 3.12 and [uv](https://docs.astral.sh/uv/)

```bash
uv run --locked python demo.py
```

Open [the workspace](http://127.0.0.1:18102/) or [the API reference](http://127.0.0.1:18102/docs). The first run downloads checksum-verified data and trains locally. Load only joblib files you produced yourself. The UI is served by FastAPI with bundled fonts. No Node installation or cloud key is needed. `GET /health` returns a lightweight status check for uptime monitors.

## Year-long replay

Use the hour slider to inspect a point, compare the weekly median and change the interval level. Select a cell in the seasonality grid to replay the first day of that month. Export the selected day as CSV.

| Across 8,734 observed hours | MAE in trips per hour |
| --- | ---: |
| Repeat last week | 61.13 |
| Four-week median | 49.94 |
| Median plus boosted residual | **48.69** |

The full year gives a smaller improvement over the median than the final four months. A seasonal baseline is hard to beat. Missing targets stay absent from metrics.

| Interval | Empirical coverage | Mean width |
| --- | ---: | ---: |
| Fixed 90% | 89.72% | 216.71 |
| Volume-based 80% | 79.64% | 153.41 |
| Volume-based 90% | 89.81% | 223.50 |
| Volume-based 95% | 95.10% | 299.75 |

Calibration groups are defined by predicted hourly demand below 75, 75–199, 200–399 and 400 or above. Fewer than 40 observations trigger a pooled fallback. The volume-based 90% band is slightly wider overall. The planner sums the hourly positive part of forecast minus capacity. It makes no assumptions about station inventory or trip duration and cannot estimate actual lost customers.

**Reproduce** with `uv run python train.py` followed by `uv run python replay.py`. The latter rebuilds [monthly diagnostics](annual.json) and the local replay file. `GET /replay` serves hourly records, `GET /performance` serves the summary and `GET /forecast` serves the next day after the end of the dataset. The demo is historical.

## Detailed backtest · final four months

Mean absolute error in rentals per hour. Lower is better. Each row uses an expanding training window and a separate 28-day calibration period before the month begins.

| 2012 | Last week | Four-week median | Median + boosted residual | Interval coverage |
| --- | ---: | ---: | ---: | ---: |
| September | 61.75 | **48.28** | 48.71 | 85.7% |
| October | 67.09 | **52.96** | 53.41 | 90.3% |
| November | 83.58 | 65.50 | **52.34** | 89.4% |
| December | 65.69 | 63.94 | **56.15** | 89.1% |
| All 2,888 observed hours | 69.50 | 57.73 | **52.68** | 88.6% |

The improvement comes mainly from November and December. These months were inspected during development, so the [backtest](metrics.json) is exploratory. The 90% intervals under-cover in September. Treat them as approximate planning ranges.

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

## Quality checks

```bash
uv run --locked pytest -q
uv run --locked ruff check .
uv run --locked ruff format --check .
```

With the demo running, test the interface in Chromium and regenerate the screenshot

```bash
uv run --with playwright python -m playwright install chromium --only-shell
uv run --with playwright python smoke.py
```

The smoke test checks desktop and narrow layouts. Use this application on loopback. It has no user authentication or multi-tenant isolation.
