"""
Intelligent duplicate complaint detection using image embeddings,
cosine similarity, geographical proximity, and temporal delta.
"""
import io
import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import numpy as np
from PIL import Image

_feature_extractor = None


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


def extract_image_embedding(image_bytes: bytes) -> np.ndarray:
    """
    Extract normalized image embedding.
    Uses MobileNetV3 feature extractor if torch is available,
    otherwise uses standardized spatial color-texture descriptors.
    """
    global _feature_extractor
    try:
        import torch
        import torchvision.models as models
        import torchvision.transforms as transforms
        if _feature_extractor is None:
            model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
            model.classifier = torch.nn.Identity()  # Return 576-dim feature vector
            model.eval()
            _feature_extractor = model

        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
        tensor = transform(img).unsqueeze(0)
        with torch.no_grad():
            feat = _feature_extractor(tensor).squeeze().numpy()
        norm = np.linalg.norm(feat)
        return feat / norm if norm > 0 else feat
    except Exception:
        # Fallback if torch unavailable
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((64, 64))
            arr = np.array(img, dtype=np.float32)
            hist = np.histogramdd(arr.reshape(-1, 3), bins=(8, 8, 8), range=((0, 256), (0, 256), (0, 256)))[0]
            flat = hist.flatten()
            norm = np.linalg.norm(flat)
            return flat / norm if norm > 0 else flat
        except Exception:
            # Deterministic vector derived from SHA256 of image bytes
            import hashlib
            h = hashlib.sha256(image_bytes).digest()
            vec = np.frombuffer(h, dtype=np.uint8).astype(np.float32)
            norm = np.linalg.norm(vec)
            return vec / norm if norm > 0 else vec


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
    new_embedding: np.ndarray,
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
        if cand_emb is not None and isinstance(cand_emb, np.ndarray):
            sim = cosine_similarity(new_embedding, cand_emb)
        else:
            sim = 0.5  # Neutral assumption if embedding unavailable

        prob = evaluate_duplicate_probability(sim, dist, dt_hours)
        if prob >= 0.40:
            matches.append({
                "matched_complaint_id": cand["id"],
                "similarity_score": round(sim, 3),
                "distance_meters": round(dist, 1),
                "time_diff_hours": round(dt_hours, 2),
                "duplicate_probability": prob
            })

    return sorted(matches, key=lambda x: x["duplicate_probability"], reverse=True)
