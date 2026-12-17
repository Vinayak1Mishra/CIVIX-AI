"""
Generates 7-day municipal complaint volume forecasts per ward.

Every lag and rolling feature is computed from the daily history in
datasets/synthetic_data/historical_complaints.csv, and each predicted day is fed back in as
history for the next one. That history is simulated, and the model only knows volumes like those
in it: to forecast a real city, replace the CSV with real records and run scripts/train_models.py
followed by scripts/export_onnx.py. The interval comes from the errors the model made on
unseen test days (see forecast_meta.json), so it is an 80% prediction interval.
"""
import csv
import json
import logging
from collections import defaultdict
from datetime import date, datetime, timedelta
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

SAVED = Path(__file__).resolve().parent / "saved_model"
HISTORY_CSV = Path(__file__).resolve().parents[2] / "datasets" / "synthetic_data" / "historical_complaints.csv"
HISTORY_DAYS = 28


@lru_cache(maxsize=1)
def load_model() -> Tuple[Optional[object], Optional[dict]]:
    try:
        import onnxruntime as ort
        meta = json.loads((SAVED / "forecast_meta.json").read_text())
        sess = ort.InferenceSession(str(SAVED / "forecast_model.onnx"), providers=["CPUExecutionProvider"])
        return sess, meta
    except Exception as e:
        logger.error("Forecast model unavailable: %s", e)
        return None, None


@lru_cache(maxsize=1)
def _dataset_tail() -> Dict[str, List[int]]:
    """Last 28 days of the bundled (simulated) history for each ward, oldest first."""
    daily: Dict[str, Dict[date, int]] = defaultdict(lambda: defaultdict(int))
    last = None
    with open(HISTORY_CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            d = date.fromisoformat(row["date"])
            daily[row["area_name"]][d] += 1
            last = d if last is None or d > last else last
    return {"_last_weekday": [last.weekday()], **{
        area: [days.get(last - timedelta(days=i), 0) for i in range(HISTORY_DAYS - 1, -1, -1)]
        for area, days in daily.items()
    }}


def _starting_series(area: str, today: date) -> List[float]:
    """Daily counts for the 28 days up to yesterday, with weekdays lined up."""
    tail = _dataset_tail()
    series = tail.get(area, [0] * HISTORY_DAYS)
    shift = ((today - timedelta(days=1)).weekday() - tail["_last_weekday"][0]) % 7
    return [float(v) for v in (series + series[-7:][:shift])[-HISTORY_DAYS:]]


def _features(area_idx: int, day: date, s: List[float]) -> List[float]:
    dow, month = day.weekday(), day.month
    last7, last14 = s[-7:], s[-14:]
    return [
        area_idx, dow, month, 1 if dow >= 5 else 0,
        sin(2 * pi * dow / 7), cos(2 * pi * dow / 7),
        sin(2 * pi * month / 12), cos(2 * pi * month / 12),
        s[-1], s[-2], s[-7], s[-14],
        float(np.mean(last7)), float(np.std(last7, ddof=1)), float(np.mean(last14)),
    ]


def predict_next_days(areas: Optional[List[str]] = None, days: int = 7,
                      today: Optional[date] = None) -> List[Dict]:
    model, meta = load_model()
    if model is None:
        raise RuntimeError("Forecast model files are missing")
    today = today or datetime.now().date()
    results = []
    for area in areas or meta["areas"]:
        if area not in meta["areas"]:
            continue
        series = _starting_series(area, today)
        idx = meta["areas"].index(area)
        for offset in range(days):
            day = today + timedelta(days=offset + 1)
            if offset == 0:
                # today is not finished yet, so the model estimates it first
                x = np.array([_features(idx, today, series)], dtype=np.float32)
                series.append(max(0.0, float(model.run(None, {"X": x})[0].ravel()[0])))
            x = np.array([_features(idx, day, series)], dtype=np.float32)
            value = max(0.0, float(model.run(None, {"X": x})[0].ravel()[0]))
            series.append(value)
            results.append({
                "area_name": area,
                "forecast_date": day.isoformat(),
                "predicted_complaints": round(value, 1),
                "confidence_interval_low": round(max(0.0, value + meta["residual_p10"]), 1),
                "confidence_interval_high": round(value + meta["residual_p90"], 1),
                "model_version": "XGBoost-v1.0",
                "is_weekend": day.weekday() >= 5,
            })
    return results


def predict_next_7_days(areas: List[str] = None) -> List[Dict]:
    return predict_next_days(areas, 7)


if __name__ == "__main__":
    for p in predict_next_7_days(["Koramangala", "Whitefield"]):
        print(f"{p['area_name']:15} {p['forecast_date']} -> {p['predicted_complaints']} "
              f"({p['confidence_interval_low']} to {p['confidence_interval_high']})")
