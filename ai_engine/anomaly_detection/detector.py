"""
Complaint Spike and Anomaly Detection Engine.
Compares each ward's recent daily complaints with its own 14-day average (z-score).
"""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
import numpy as np


def detect_area_anomalies(
    complaints: List[Dict],
    baseline_window_days: int = 14,
    evaluation_window_days: int = 2,
    threshold_std_dev: float = 2.2
) -> List[Dict]:
    """
    Detect statistical spikes in complaint velocity per area.
    Complaints format: [{ 'area_name': str, 'created_at': datetime/str, ... }]
    """
    if not complaints:
        return []

    # Map complaints to area and day
    area_daily = defaultdict(lambda: defaultdict(int))
    for c in complaints:
        area = c.get("area_name") or c.get("address", "General Area")
        ts = c.get("created_at")
        if isinstance(ts, str):
            try:
                dt = datetime.fromisoformat(ts).date()
            except Exception:
                dt = datetime.now().date()
        elif isinstance(ts, datetime):
            dt = ts.date()
        else:
            dt = datetime.now().date()
        area_daily[area][dt] += 1

    alerts = []
    now_date = datetime.now(timezone.utc).date()  # complaint times are stored in UTC

    for area, dates_map in area_daily.items():
        if len(dates_map) < 3 or sum(dates_map.values()) < 5:
            continue  # too little data to call anything unusual

        # Split into historical baseline vs recent evaluation window
        history_counts = []
        recent_counts = []

        for offset in range(baseline_window_days + evaluation_window_days - 1, -1, -1):
            check_date = now_date - timedelta(days=offset)
            cnt = dates_map.get(check_date, 0)
            if offset >= evaluation_window_days:
                history_counts.append(cnt)
            else:
                recent_counts.append(cnt)

        if not history_counts:
            continue

        mean = float(np.mean(history_counts))
        std = float(np.std(history_counts))
        std = max(std, 0.5)  # a very quiet ward must not alert on one extra complaint

        recent_avg = float(np.mean(recent_counts)) if recent_counts else 0.0
        recent_total = sum(recent_counts)

        # Statistical z-score
        z_score = (recent_avg - mean) / std
        threshold = mean + threshold_std_dev * std

        if z_score >= threshold_std_dev and recent_avg > mean * 1.5:
            # Multi-level severity
            anomaly_score = min(10.0, round(float(z_score), 2))
            alerts.append({
                "area_name": area,
                "historical_avg": round(mean, 2),
                "current_count": recent_total,
                "current_daily_rate": round(recent_avg, 2),
                "threshold": round(threshold, 2),
                "anomaly_score": anomaly_score,
                "alert_type": "SPIKE",
                "alert_message": (
                    f"Surge alert for {area}: {recent_total} complaints in the last {evaluation_window_days} days "
                    f"(rate: {recent_avg:.1f}/day) significantly exceeds historical baseline of {mean:.1f}/day "
                    f"(z-score: {anomaly_score:.1f})."
                ),
                "recommended_action": (
                    "Deploy emergency municipal cleaning squad. Review citizen reports for common dumping pattern, "
                    "and dispatch sanitation inspector."
                ),
                "created_at": datetime.now().isoformat()
            })

    return sorted(alerts, key=lambda a: a["anomaly_score"], reverse=True)
