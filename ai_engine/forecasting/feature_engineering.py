"""
Feature engineering for municipal waste demand and complaint forecasting.
Constructs lagged counts, rolling windows, and temporal embeddings strictly without forward leakage.
"""
import pandas as pd
import numpy as np


def build_forecasting_features(daily_df: pd.DataFrame) -> pd.DataFrame:
    df = daily_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["area_name", "date"]).reset_index(drop=True)

    # Calendar features
    df["day_of_week"] = df["date"].dt.dayofweek
    df["month"] = df["date"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Cyclical calendar transforms
    df["sin_dow"] = np.sin(2 * np.pi * df["day_of_week"] / 7.0)
    df["cos_dow"] = np.cos(2 * np.pi * df["day_of_week"] / 7.0)
    df["sin_month"] = np.sin(2 * np.pi * df["month"] / 12.0)
    df["cos_month"] = np.cos(2 * np.pi * df["month"] / 12.0)

    # Lag features per area (t-1, t-2, t-7, t-14)
    grouped = df.groupby("area_name")["complaint_count"]
    df["lag_1"] = grouped.shift(1)
    df["lag_2"] = grouped.shift(2)
    df["lag_7"] = grouped.shift(7)
    df["lag_14"] = grouped.shift(14)

    # Rolling window statistics (shifted by 1 to prevent target leakage)
    df["rolling_mean_7"] = grouped.transform(lambda x: x.shift(1).rolling(7, min_periods=1).mean())
    df["rolling_std_7"] = grouped.transform(lambda x: x.shift(1).rolling(7, min_periods=1).std()).fillna(0.0)
    df["rolling_mean_14"] = grouped.transform(lambda x: x.shift(1).rolling(14, min_periods=1).mean())

    # Drop early initialization rows where lags are incomplete
    df = df.dropna(subset=["lag_7"]).reset_index(drop=True)
    return df
