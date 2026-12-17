"""
Intelligent worker assignment scoring and recommendation engine.
Evaluates proximity, current active workload, historical verification success rate,
and complaint urgency.
"""
import math
from typing import Dict, List, Optional

SEVERITY_WEIGHTS = {"critical": 4, "high": 3, "medium": 2, "low": 1}
MAX_CONCURRENT_TASKS = 5


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    return R * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def score_worker_fit(
    worker: Dict,
    complaint_lat: float,
    complaint_lon: float,
    complaint_severity: str = "medium"
) -> Dict:
    """
    Computes candidate fit score (0-100 scale).
    Factors:
    - Distance: up to 40 pts
    - Capacity/Workload: up to 30 pts
    - Historical verification success rate: up to 20 pts
    - Priority / Severity urgency match: up to 10 pts
    """
    w_lat, w_lon = worker.get("latitude"), worker.get("longitude")
    if w_lat is None or w_lon is None:
        # Location unknown (no tasks yet): neutral half marks instead of a made-up distance
        dist_km, dist_score = None, 20.0
    else:
        dist_km = haversine_km(complaint_lat, complaint_lon, w_lat, w_lon)
        dist_score = max(0.0, 40.0 - (dist_km * 2.5))

    # Workload capacity component
    active_tasks = worker.get("active_tasks", 0)
    capacity_score = max(0.0, (1.0 - (active_tasks / MAX_CONCURRENT_TASKS)) * 30.0)

    # Performance history component
    success_rate = worker.get("verification_success_rate")
    perf_score = 10.0 if success_rate is None else float(success_rate) * 20.0  # neutral for new workers

    # Severity urgency match
    urgency_bonus = min(10.0, SEVERITY_WEIGHTS.get(complaint_severity.lower(), 2) * 2.5)

    total_score = round(dist_score + capacity_score + perf_score + urgency_bonus, 2)
    is_available = active_tasks < MAX_CONCURRENT_TASKS

    return {
        "worker_id": worker.get("id"),
        "full_name": worker.get("full_name") or worker.get("name", "Worker"),
        "score": total_score,
        "distance_km": None if dist_km is None else round(dist_km, 2),
        "active_tasks": active_tasks,
        "is_available": is_available,
        "success_rate": None if success_rate is None else round(float(success_rate), 2),
        "breakdown": {
            "proximity_score": round(dist_score, 1),
            "capacity_score": round(capacity_score, 1),
            "performance_score": round(perf_score, 1),
            "urgency_bonus": round(urgency_bonus, 1)
        }
    }


def rank_workers_for_complaint(
    workers: List[Dict],
    complaint_lat: float,
    complaint_lon: float,
    complaint_severity: str = "medium"
) -> List[Dict]:
    scored = [score_worker_fit(w, complaint_lat, complaint_lon, complaint_severity) for w in workers]
    # Prioritize available workers, then sort by highest score
    return sorted(scored, key=lambda x: (x["is_available"], x["score"]), reverse=True)
