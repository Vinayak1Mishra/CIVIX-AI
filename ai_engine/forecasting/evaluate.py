"""
Evaluates trained forecasting model metrics and exports evaluation comparison.
"""
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from ai_engine.forecasting.generate_dataset import prepare_daily_series
from ai_engine.forecasting.feature_engineering import build_forecasting_features
from ai_engine.forecasting.preprocess import chronological_split
from ai_engine.forecasting.train import FEATURE_COLS


def evaluate():
    model_path = Path(__file__).resolve().parent / "saved_model" / "forecast_model.joblib"
    enc_path = Path(__file__).resolve().parent / "saved_model" / "area_encoder.joblib"

    if not model_path.exists():
        print("Model not trained yet. Run train.py first.")
        return

    model = joblib.load(model_path)
    encoder = joblib.load(enc_path)

    daily = prepare_daily_series()
    featured = build_forecasting_features(daily)
    featured["area_enc"] = encoder.transform(featured[["area_name"]])

    _, _, test_df = chronological_split(featured)
    X_test, y_test = test_df[FEATURE_COLS], test_df["complaint_count"]

    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    r2 = r2_score(y_test, preds)

    print("--- CIVIX AI Forecast Evaluation Report ---")
    print(f"Test Records: {len(y_test)}")
    print(f"MAE:  {mae:.4f}")
    print(f"RMSE: {rmse:.4f}")
    print(f"R²:   {r2:.4f}")
    return {"mae": mae, "rmse": rmse, "r2": r2}


if __name__ == "__main__":
    evaluate()
