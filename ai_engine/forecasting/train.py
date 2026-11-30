"""
Train XGBoost and Random Forest forecasting models with evaluation metrics (MAE, RMSE).
"""
import sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.preprocessing import OrdinalEncoder

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from ai_engine.forecasting.generate_dataset import prepare_daily_series
from ai_engine.forecasting.feature_engineering import build_forecasting_features
from ai_engine.forecasting.preprocess import chronological_split

FEATURE_COLS = [
    "area_enc", "day_of_week", "month", "is_weekend",
    "sin_dow", "cos_dow", "sin_month", "cos_month",
    "lag_1", "lag_2", "lag_7", "lag_14",
    "rolling_mean_7", "rolling_std_7", "rolling_mean_14"
]


def train_forecast_pipeline():
    print("Preparing historical aggregated series...")
    daily = prepare_daily_series()
    featured = build_forecasting_features(daily)

    # Encode categorical area names
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    featured["area_enc"] = encoder.fit_transform(featured[["area_name"]])

    train_df, val_df, test_df = chronological_split(featured)

    X_train, y_train = train_df[FEATURE_COLS], train_df["complaint_count"]
    X_val, y_val = val_df[FEATURE_COLS], val_df["complaint_count"]
    X_test, y_test = test_df[FEATURE_COLS], test_df["complaint_count"]

    print(f"Training split: {len(X_train)} rows | Val: {len(X_val)} rows | Test: {len(X_test)} rows")

    try:
        import xgboost as xgb
        print("Training XGBoost Regressor...")
        model = xgb.XGBRegressor(
            n_estimators=150,
            max_depth=5,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42
        )
        model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
    except ImportError:
        from sklearn.ensemble import RandomForestRegressor
        print("XGBoost not installed; training RandomForestRegressor fallback...")
        model = RandomForestRegressor(n_estimators=100, max_depth=8, random_state=42)
        model.fit(X_train, y_train)

    # Evaluation on unseen test split
    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    rmse = np.sqrt(mean_squared_error(y_test, preds))

    print(f"\nModel Evaluation (Test Set):")
    print(f"  Mean Absolute Error (MAE): {mae:.3f} complaints/day")
    print(f"  Root Mean Squared Error (RMSE): {rmse:.3f}")

    # Baseline comparison (predicting previous week lag_7)
    baseline_mae = mean_absolute_error(y_test, test_df["lag_7"])
    print(f"  Baseline Persistence MAE:  {baseline_mae:.3f} complaints/day")
    improvement = ((baseline_mae - mae) / baseline_mae) * 100.0
    print(f"  Improvement over baseline: {improvement:.1f}%")

    # Save artifacts
    save_dir = Path(__file__).resolve().parent / "saved_model"
    save_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, save_dir / "forecast_model.joblib")
    joblib.dump(encoder, save_dir / "area_encoder.joblib")

    # Also save to global trained_models directory
    global_dir = Path(__file__).resolve().parent.parent / "trained_models"
    global_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, global_dir / "forecast_model.joblib")
    joblib.dump(encoder, global_dir / "forecast_encoder.joblib")

    print(f"Artifacts successfully saved to {save_dir}")
    return {"mae": mae, "rmse": rmse, "baseline_mae": baseline_mae}


if __name__ == "__main__":
    train_forecast_pipeline()
