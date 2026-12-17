"""
Recurring Garbage Hotspot Detection using DBSCAN Geographical Clustering.
Groups repeated complaint coordinates to identify chronic illegal dumping zones.
"""
from datetime import datetime, timedelta, timezone
from typing import Dict, List
import numpy as np


def detect_hotspots(
    complaints: List[Dict],
    eps_meters: float = 200.0,
    min_samples: int = 3,
    time_window_days: int = 45
) -> List[Dict]:
    """
    Cluster complaints geographically using DBSCAN with haversine metric.
    Complaints format:
    [{ 'id': '...', 'latitude': float, 'longitude': float, 'created_at': datetime/str,
       'severity': str, 'waste_category': str, 'area_name': str }]
    """
    if len(complaints) < min_samples:
        return []

    try:
        from sklearn.cluster import DBSCAN
    except ImportError:
        return []

    # Filter to time window
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=time_window_days)
    valid_records = []
    for c in complaints:
        ts = c.get("created_at")
        if isinstance(ts, str):
            try:
                ts = datetime.fromisoformat(ts)
            except Exception:
                ts = datetime.now()
        if ts and ts >= cutoff:
            valid_records.append({**c, "_dt": ts})

    if len(valid_records) < min_samples:
        valid_records = [{**c, "_dt": datetime.now()} for c in complaints]

    coords = np.array([[r["latitude"], r["longitude"]] for r in valid_records])
    coords_rad = np.radians(coords)
    # Earth radius in meters
    eps_rad = eps_meters / 6371000.0

    db = DBSCAN(eps=eps_rad, min_samples=min_samples, metric="haversine", algorithm="ball_tree")
    labels = db.fit_predict(coords_rad)

    hotspots = []
    unique_labels = set(labels) - {-1}  # Exclude noise (-1)

    sev_weights = {"critical": 4.0, "high": 3.0, "medium": 2.0, "low": 1.0}

    for cluster_id in unique_labels:
        mask = labels == cluster_id
        cluster_records = [valid_records[i] for i in range(len(valid_records)) if mask[i]]
        cluster_coords = coords[mask]

        center_lat = float(np.mean(cluster_coords[:, 0]))
        center_lon = float(np.mean(cluster_coords[:, 1]))

        # Calculate time span and recurrence frequency (complaints per week)
        dates = [r["_dt"] for r in cluster_records]
        span_days = max(1, (max(dates) - min(dates)).days)
        freq_per_week = round((len(cluster_records) / span_days) * 7.0, 2)

        # Severity score
        sevs = [sev_weights.get(r.get("severity", "medium").lower(), 2.0) for r in cluster_records]
        avg_sev = round(float(np.mean(sevs)), 2)

        # Multi-factor risk score (0 to 10 scale)
        risk = min(10.0, (len(cluster_records) * 0.35) + (freq_per_week * 0.40) + (avg_sev * 0.8))

        # Category distribution
        cat_counts = {}
        for r in cluster_records:
            cat = r.get("waste_category", "mixed")
            cat_counts[cat] = cat_counts.get(cat, 0) + 1

        common_area = cluster_records[0].get("area_name", "Municipal Ward")

        hotspots.append({
            "hotspot_code": f"HS-{cluster_id+1:03d}",
            "area_name": common_area,
            "center_latitude": round(center_lat, 6),
            "center_longitude": round(center_lon, 6),
            "radius_meters": round(eps_meters, 1),
            "complaint_count": len(cluster_records),
            "recurrence_frequency": freq_per_week,
            "avg_severity": avg_sev,
            "risk_score": round(risk, 2),
            "waste_categories": cat_counts,
            "last_reported_at": max(dates).isoformat(),
            "complaint_ids": [r.get("id") or r.get("complaint_id") for r in cluster_records]
        })

    return sorted(hotspots, key=lambda x: x["risk_score"], reverse=True)
