from functools import lru_cache
from pathlib import Path

import joblib
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from threadpoolctl import threadpool_limits

from train import predict

app = FastAPI(title="BikeCast")


@app.get("/health")
def health():
    return {"status": "ok", "service": "bikecast"}


@lru_cache
def artifact():
    try:
        return joblib.load("forecast.joblib")
    except FileNotFoundError as e:
        raise HTTPException(503, "Run train.py first") from e


@app.get("/forecast")
def forecast():
    model, radius, x = artifact()
    with threadpool_limits(limits=2):
        values = predict(model, x)
    return [
        {
            "time": t.isoformat(),
            "rentals": round(float(v)),
            "low": max(0, round(float(v) - radius)),
            "high": round(float(v) + radius),
        }
        for t, v in zip(x.index, values, strict=True)
    ]


@app.get("/replay")
def replay():
    if not Path("data/replay.json").exists():
        raise HTTPException(
            503, "Run uv run python replay.py to generate the historical data"
        )
    return FileResponse("data/replay.json", media_type="application/json")


@app.get("/performance")
def performance():
    if not Path("annual.json").exists():
        raise HTTPException(
            503, "Run uv run python replay.py to generate the annual summary"
        )
    return FileResponse("annual.json", media_type="application/json")


app.mount("/", StaticFiles(directory="web", html=True), name="studio")
