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


def calculate_bbox_coverage(boxes: List[List[float]], img_width: int, img_height: int) -> float:
    """
    Calculate the estimated percentage of the image covered by bounding boxes [x1, y1, x2, y2].
    Handles bounding box overlap clamping.
    """
    if not boxes or img_width <= 0 or img_height <= 0:
        return 0.0

    total_box_area = 0.0
    for box in boxes:
        x1, y1, x2, y2 = box
        w = max(0.0, float(x2 - x1))
        h = max(0.0, float(y2 - y1))
        total_box_area += w * h

    total_img_area = float(img_width * img_height)
    coverage = (total_box_area / total_img_area) * 100.0
    return round(min(100.0, max(0.0, coverage)), 2)
