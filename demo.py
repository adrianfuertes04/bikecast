"""Prepare missing demo artifacts, then serve on loopback."""

from pathlib import Path

import uvicorn

from replay import build
from train import main

if __name__ == "__main__":
    if not Path("forecast.joblib").is_file():
        main()
    if not Path("data/replay.json").is_file():
        build()
    uvicorn.run("api:app", host="127.0.0.1", port=18102)
