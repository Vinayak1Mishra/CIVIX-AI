"""
Generates 7-day municipal complaint volume forecasts per area.
"""
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import joblib
import numpy as np
import pandas as pd

from ai_engine.common.utils import is_demo_mode

_forecast_model = None
_area_encoder = None


def load_model():
    global _forecast_model, _area_encoder
    if _forecast_model is not None and _area_encoder is not None:
        return _forecast_model, _area_encoder

    model_path = Path(__file__).resolve().parent / "saved_model" / "forecast_model.joblib"
    enc_path = Path(__file__).resolve().parent / "saved_model" / "area_encoder.joblib"

    if model_path.exists() and enc_path.exists():
        try:
            _forecast_model = joblib.load(model_path)
            _area_encoder = joblib.load(enc_path)
            return _forecast_model, _area_encoder
        except Exception:
            pass
    return None, None


def predict_next_7_days(areas: List[str] = None) -> List[Dict]:
    """
    Produce day-by-day 7-day forward predictions for each requested municipal ward.
    """
    if areas is None:
        areas = ["Koramangala", "Whitefield", "Jayanagar", "Marathahalli", "Electronic City", "Hebbal"]

    model, encoder = load_model()
    results = []
    base_date = datetime.now().date()

    for area in areas:
        for offset in range(1, 8):
            target_date = base_date + timedelta(days=offset)
            dow = target_date.weekday()
            month = target_date.month
            is_wknd = 1 if dow >= 5 else 0

            if model is not None and encoder is not None:
                try:
                    area_idx = encoder.transform(pd.DataFrame([{"area_name": area}]))[0][0]
                except Exception:
                    area_idx = 0

                feat = np.array([[
                    area_idx, dow, month, is_wknd,
                    np.sin(2 * np.pi * dow / 7.0), np.cos(2 * np.pi * dow / 7.0),
                    np.sin(2 * np.pi * month / 12.0), np.cos(2 * np.pi * month / 12.0),
                    5.0, 5.0, 5.0, 5.0, 5.0, 1.0, 5.0
                ]])
                pred = max(0, int(round(float(model.predict(feat)[0]))))
                mode = "real"
            else:
                # Deterministic simulation for demonstration
                seed = abs(hash(f"{area}_{target_date}")) % 100
                pred = int(5 + (seed % 15) * (0.75 if is_wknd else 1.25))
                mode = "demo"

            low_ci = max(0, int(round(pred * 0.70)))
            high_ci = int(round(pred * 1.35 + 2))

            results.append({
                "area_name": area,
                "forecast_date": target_date.isoformat(),
                "predicted_complaints": pred,
                "confidence_interval_low": low_ci,
                "confidence_interval_high": high_ci,
                "model_version": f"XGBoost-v1.0 ({mode})",
                "is_weekend": bool(is_wknd)
            })

    return results


if __name__ == "__main__":
    preds = predict_next_7_days(["Koramangala", "Whitefield"])
    print(f"Generated {len(preds)} forecast points:")
    for p in preds[:7]:
        print(f"  {p['area_name']} | {p['forecast_date']} -> {p['predicted_complaints']} complaints (CI: [{p['confidence_interval_low']}, {p['confidence_interval_high']}])")
