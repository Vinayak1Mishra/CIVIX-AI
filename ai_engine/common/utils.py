"""
CIVIX AI - Common Utility Functions for Computer Vision and ML Operations.
"""
import io
import os
import hashlib
import logging
from typing import Dict, List, Tuple, Optional
from PIL import Image
import numpy as np

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


def is_demo_mode() -> bool:
    mode = os.getenv("AI_MODE", "demo").lower()
    return mode == "demo"


def validate_image_file(filename: str, file_size: int, max_size_mb: int = 10) -> Dict:
    """Validate image extension and byte size."""
    ext = os.path.splitext(filename)[1].lower()
    errors = []
    if ext not in ALLOWED_EXTENSIONS:
        errors.append(f"Invalid file extension '{ext}'. Allowed: {list(ALLOWED_EXTENSIONS)}")
    if file_size > max_size_mb * 1024 * 1024:
        errors.append(f"File size exceeds {max_size_mb}MB limit ({file_size / (1024*1024):.2f}MB).")
    return {"valid": len(errors) == 0, "errors": errors}


def load_image_from_bytes(image_bytes: bytes) -> Image.Image:
    """Safely decode and verify image bytes."""
    try:
        stream = io.BytesIO(image_bytes)
        img = Image.open(stream)
        img.verify()
        # Re-open after verify as per PIL documentation
        img = Image.open(io.BytesIO(image_bytes))
        return img.convert("RGB")
    except Exception as e:
        raise ValueError(f"Corrupted or invalid image data: {e}")


def calculate_image_hash(image_bytes: bytes) -> str:
    return hashlib.sha256(image_bytes).hexdigest()


def box_iou(a: List[float], b: List[float]) -> float:
    """Overlap of two [x1, y1, x2, y2] boxes: 0 = apart, 1 = identical."""
    iw = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    ih = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = iw * ih
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def calculate_bbox_coverage(boxes: List[List[float]], img_width: int, img_height: int) -> float:
    """
    Percentage of the image covered by bounding boxes [x1, y1, x2, y2].
    Overlapping boxes are counted once (union area), so the result is never inflated.
    """
    if not boxes or img_width <= 0 or img_height <= 0:
        return 0.0
    scale = min(1.0, 400.0 / max(img_width, img_height))
    gw, gh = max(1, round(img_width * scale)), max(1, round(img_height * scale))
    mask = np.zeros((gh, gw), dtype=bool)
    for x1, y1, x2, y2 in boxes:
        c1, c2 = np.clip(np.round(np.array([x1, x2]) * gw / img_width), 0, gw).astype(int)
        r1, r2 = np.clip(np.round(np.array([y1, y2]) * gh / img_height), 0, gh).astype(int)
        mask[r1:r2, c1:c2] = True
    return round(float(mask.mean() * 100.0), 2)
