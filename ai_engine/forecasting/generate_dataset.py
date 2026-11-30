"""
Builds area-wise daily time series dataset for complaint volume forecasting.
"""
from pathlib import Path
import pandas as pd


def prepare_daily_series(input_csv: str = None) -> pd.DataFrame:
    base_dir = Path(__file__).resolve().parent.parent.parent
    csv_path = input_csv or (base_dir / "datasets" / "synthetic_data" / "historical_complaints.csv")

    if not Path(csv_path).exists():
        raise FileNotFoundError(f"Source complaints CSV not found at {csv_path}. Run scripts/generate_synthetic_data.py first.")

    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"])

    # Aggregate daily complaints per area
    daily = df.groupby(["area_name", "date"]).agg(
        complaint_count=("complaint_id", "count"),
        avg_resolution_time=("resolution_time", "mean"),
        high_severity_ratio=("severity", lambda s: (s.isin(["high", "critical"])).mean())
    ).reset_index()

    daily = daily.sort_values(["area_name", "date"]).reset_index(drop=True)
    return daily


if __name__ == "__main__":
    df = prepare_daily_series()
    print(f"Generated daily aggregation series with {len(df)} rows across {df['area_name'].nunique()} municipal areas.")
