import uuid
import math
from datetime import datetime
from typing import List
from sqlalchemy.orm import Session
from app.models.models import Hotspot, Complaint, ComplaintStatus


def haversine_distance(lat1, lon1, lat2, lon2) -> float:
    """Return distance in meters between two lat/lon points."""
    R = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def run_hotspot_detection(db: Session, eps_meters: float = 300, min_samples: int = 3):
    """DBSCAN-based hotspot detection on recent complaint coordinates."""
    try:
        import numpy as np
        from sklearn.cluster import DBSCAN
    except ImportError:
        return []

    # Get active complaints
    complaints = db.query(Complaint).filter(
        Complaint.status.notin_([ComplaintStatus.rejected, ComplaintStatus.resolved]),
        Complaint.latitude.isnot(None),
        Complaint.longitude.isnot(None)
    ).all()

    if len(complaints) < min_samples:
        return []

    coords = np.array([[c.latitude, c.longitude] for c in complaints])
    # Convert eps to radians for haversine metric
    eps_rad = eps_meters / 6371000.0

    db_scan = DBSCAN(eps=eps_rad, min_samples=min_samples, algorithm="ball_tree", metric="haversine")
    labels = db_scan.fit_predict(np.radians(coords))

    hotspots = []
    unique_labels = set(labels) - {-1}

    for label in unique_labels:
        mask = labels == label
        cluster_complaints = [complaints[i] for i in range(len(complaints)) if mask[i]]

        center_lat = sum(c.latitude for c in cluster_complaints) / len(cluster_complaints)
        center_lon = sum(c.longitude for c in cluster_complaints) / len(cluster_complaints)

        # Calculate radius as max distance from center
        radius = max(
            haversine_distance(center_lat, center_lon, c.latitude, c.longitude)
            for c in cluster_complaints
        )

        severity_scores = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        avg_sev = sum(
            severity_scores.get(c.severity.value if hasattr(c.severity, "value") else str(c.severity), 2)
            for c in cluster_complaints
        ) / len(cluster_complaints)

        waste_cats = {}
        for c in cluster_complaints:
            cat = c.waste_category.value if hasattr(c.waste_category, "value") else str(c.waste_category)
            waste_cats[cat] = waste_cats.get(cat, 0) + 1

        risk_score = min(10.0, (len(cluster_complaints) * 0.4 + avg_sev * 1.5))

        # Check if hotspot already exists near this center
        existing = db.query(Hotspot).filter(Hotspot.is_active == True).all()
        already_exists = False
        for h in existing:
            if haversine_distance(center_lat, center_lon, h.center_latitude, h.center_longitude) < eps_meters:
                # Update existing
                h.complaint_count = len(cluster_complaints)
                h.avg_severity = round(avg_sev, 2)
                h.risk_score = round(risk_score, 2)
                h.waste_categories = waste_cats
                h.last_reported_at = datetime.utcnow()
                already_exists = True
                hotspots.append(h)
                break

        if not already_exists:
            code = f"HS-{datetime.utcnow().strftime('%Y%m')}-{label + 1:03d}"
            hotspot = Hotspot(
                id=str(uuid.uuid4()),
                hotspot_code=code,
                area_name=f"Hotspot Zone {label + 1}",
                center_latitude=round(center_lat, 6),
                center_longitude=round(center_lon, 6),
                radius_meters=round(radius, 1),
                complaint_count=len(cluster_complaints),
                recurrence_frequency=round(len(cluster_complaints) / max(1, 7), 2),
                avg_severity=round(avg_sev, 2),
                risk_score=round(risk_score, 2),
                waste_categories=waste_cats,
                last_reported_at=datetime.utcnow(),
                detected_at=datetime.utcnow(),
                is_active=True
            )
            db.add(hotspot)
            hotspots.append(hotspot)

    db.flush()
    return hotspots
