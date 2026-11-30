"""
Generate synthetic historical complaint dataset for CIVIX AI.
Produces at least 5,000 realistic historical records with geographic coordinates,
temporal patterns (weekly/monthly/seasonal), category distributions,
hotspots, resolution times, and clear synthetic attribution.
"""
import os
import random
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import numpy as np

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

AREAS = [
    {"name": "Koramangala", "lat": 12.9352, "lon": 77.6245, "base_rate": 8},
    {"name": "Whitefield", "lat": 12.9698, "lon": 77.7499, "base_rate": 6},
    {"name": "Jayanagar", "lat": 12.9299, "lon": 77.5833, "base_rate": 7},
    {"name": "Marathahalli", "lat": 12.9591, "lon": 77.6971, "base_rate": 9},
    {"name": "Electronic City", "lat": 12.8458, "lon": 77.6604, "base_rate": 5},
    {"name": "Hebbal", "lat": 13.0352, "lon": 77.5970, "base_rate": 6},
    {"name": "Bannerghatta Road", "lat": 12.8933, "lon": 77.5976, "base_rate": 7},
    {"name": "Rajajinagar", "lat": 12.9962, "lon": 77.5523, "base_rate": 5},
]

CATEGORIES = ["plastic", "paper", "organic", "metal", "construction", "mixed"]
CATEGORY_WEIGHTS = [0.30, 0.15, 0.25, 0.05, 0.10, 0.15]

SEVERITIES = ["low", "medium", "high", "critical"]
SEVERITY_WEIGHTS = [0.25, 0.40, 0.25, 0.10]

STATUSES = ["resolved", "rejected", "registered", "assigned", "in_progress", "verification_pending"]
STATUS_WEIGHTS = [0.70, 0.08, 0.05, 0.05, 0.06, 0.06]

BASE_RESOLUTION_HOURS = {
    "critical": 6.0,
    "high": 12.0,
    "medium": 24.0,
    "low": 48.0
}


def generate_dataset(n_records: int = 6500, start_days_ago: int = 180) -> pd.DataFrame:
    records = []
    base_time = datetime.now() - timedelta(days=start_days_ago)
    complaint_counter = 1

    for area in AREAS:
        for day_offset in range(start_days_ago):
            curr_date = base_time + timedelta(days=day_offset)
            dow = curr_date.weekday()
            # Weekday vs Weekend pattern: heavier activity middle of week
            day_mult = 1.35 if dow in (1, 2, 3, 4) else 0.75
            # Monthly/Seasonal effect
            month_mult = 1.25 if curr_date.month in (6, 7, 10, 11) else 1.0

            # Hotspot / Event spike chance
            is_spike = random.random() < 0.04
            spike_mult = random.uniform(2.5, 4.5) if is_spike else 1.0

            lambda_count = area["base_rate"] * day_mult * month_mult * spike_mult / 2.0
            daily_count = max(0, int(np.random.poisson(lambda_count)))

            for _ in range(daily_count):
                hour = random.choice([7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20])
                minute = random.randint(0, 59)
                ts = curr_date.replace(hour=hour, minute=minute, second=random.randint(0, 59))

                # Coordinated jitter (concentrated near hotspots)
                lat_jitter = np.random.normal(0, 0.0035)
                lon_jitter = np.random.normal(0, 0.0035)

                cat = np.random.choice(CATEGORIES, p=CATEGORY_WEIGHTS)
                sev = np.random.choice(SEVERITIES, p=SEVERITY_WEIGHTS)
                status = np.random.choice(STATUSES, p=STATUS_WEIGHTS)

                # Realistic resolution time calculation
                target_hours = BASE_RESOLUTION_HOURS[sev]
                actual_res_hours = round(target_hours * np.random.lognormal(0.05, 0.35), 2)

                records.append({
                    "complaint_id": f"CVX-SYNTH-{complaint_counter:05d}",
                    "date": ts.date().isoformat(),
                    "timestamp": ts.isoformat(),
                    "area_name": area["name"],
                    "latitude": round(area["lat"] + lat_jitter, 6),
                    "longitude": round(area["lon"] + lon_jitter, 6),
                    "waste_category": cat,
                    "severity": sev,
                    "status": status,
                    "resolution_time": actual_res_hours,
                    "day_of_week": dow,
                    "month": ts.month,
                    "is_hotspot": bool(is_spike),
                    "data_source": "SIMULATED_DATASET_FOR_RESEARCH_AND_EVALUATION",
                    "complaint_count": 1
                })
                complaint_counter += 1

    df = pd.DataFrame(records)
    if len(df) > n_records:
        df = df.sample(n=n_records, random_state=SEED).sort_values("timestamp").reset_index(drop=True)
    return df


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent.parent / "datasets" / "synthetic_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "historical_complaints.csv"

    print("Generating simulated historical dataset (6,000+ records)...")
    dataset = generate_dataset(n_records=6200, start_days_ago=180)
    dataset.to_csv(out_file, index=False)
    print(f"Successfully generated {len(dataset)} records -> {out_file}")
    print("\nSummary by area:")
    print(dataset["area_name"].value_counts())
    print("\nSummary by category:")
    print(dataset["waste_category"].value_counts())
