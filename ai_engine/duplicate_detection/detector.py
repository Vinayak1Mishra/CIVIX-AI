"""
Intelligent duplicate complaint detection using image embeddings,
cosine similarity, geographical proximity, and temporal delta.
"""
import math
from datetime import datetime
from typing import Dict, List, Optional 
import numpy as np

# Cosine similarity of the YOLOv8 backbone features. Different scenes measured up to about 0.76,
# the same photo after cropping, darkening, flipping or rotating measured 0.97 or more.
DIFFERENT_SCENE, SAME_SCENE = 0.80, 0.97


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate geodesic distance in meters."""
    R = 6371000.0  # Earth radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c


def cosine_similarity(v1: np.ndarray, v2: np.ndarray) -> float:
    """Calculate cosine similarity between two 1D vectors."""
    dot = np.dot(v1, v2)
    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot / (norm1 * norm2))


def extract_image_embedding(image_bytes: bytes) -> Optional[np.ndarray]:
    """Visual fingerprint from the YOLOv8 backbone already loaded for garbage detection."""
    from ai_engine.garbage_detection.inference import image_embedding
    return image_embedding(image_bytes)


def image_match_score(v1: np.ndarray, v2: np.ndarray) -> float:
    """0 = clearly different photos, 1 = same scene."""
    cos = cosine_similarity(v1, v2)
    return float(min(1.0, max(0.0, (cos - DIFFERENT_SCENE) / (SAME_SCENE - DIFFERENT_SCENE))))


def evaluate_duplicate_probability(
    img_similarity: float,
    distance_meters: float,
    time_diff_hours: float
) -> float:
    """
    Combine visual similarity, spatial proximity, and temporal proximity.
    Distance max threshold: 500 meters.
    Time window threshold: 72 hours.
    """
    # Visual component (0 - 1)
    visual_score = max(0.0, min(1.0, img_similarity))
    # Spatial component (1 at 0m, 0 at 500m)
    spatial_score = max(0.0, 1.0 - (distance_meters / 500.0))
    # Temporal component (1 at 0h, 0 at 72h)
    temporal_score = max(0.0, 1.0 - (time_diff_hours / 72.0))

    # Weighted probability calculation
    prob = 0.50 * visual_score + 0.30 * spatial_score + 0.20 * temporal_score
    return round(min(1.0, max(0.0, prob)), 3)


def find_duplicates(
    new_embedding: Optional[np.ndarray],
    new_lat: float,
    new_lon: float,
    new_timestamp: datetime,
    candidate_complaints: List[Dict]
) -> List[Dict]:
    """
    Find matching complaints among unresolved nearby reports.
    candidate_complaints format:
    [{ 'id': '...', 'embedding': np.ndarray, 'latitude': float, 'longitude': float, 'created_at': datetime }]
    """
    matches = []
    for cand in candidate_complaints:
        dist = haversine_meters(new_lat, new_lon, cand["latitude"], cand["longitude"])
        if dist > 500.0:
            continue

        cand_time = cand["created_at"]
        if isinstance(cand_time, str):
            cand_time = datetime.fromisoformat(cand_time)
        dt_hours = abs((new_timestamp - cand_time).total_seconds()) / 3600.0
        if dt_hours > 72.0:
            continue

        cand_emb = cand.get("embedding")
        if new_embedding is not None and isinstance(cand_emb, np.ndarray):
            sim = image_match_score(new_embedding, cand_emb)
            prob = evaluate_duplicate_probability(sim, dist, dt_hours)
        else:
            # No photo to compare: judge on place and time only, and say so with sim = None
            sim = None
            prob = round((0.30 * max(0.0, 1.0 - dist / 500.0)
                          + 0.20 * max(0.0, 1.0 - dt_hours / 72.0)) / 0.50 * 0.75, 3)
        if prob >= 0.40:
            matches.append({
                "matched_complaint_id": cand["id"],
                "similarity_score": None if sim is None else round(sim, 3),
                "distance_meters": round(dist, 1),
                "time_diff_hours": round(dt_hours, 2),
                "duplicate_probability": prob
            })

    return sorted(matches, key=lambda x: x["duplicate_probability"], reverse=True)
