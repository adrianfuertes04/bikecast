from functools import lru_cache

import joblib
from fastapi import FastAPI, HTTPException
from threadpoolctl import threadpool_limits

from train import predict

app = FastAPI(title="BikeCast")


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
