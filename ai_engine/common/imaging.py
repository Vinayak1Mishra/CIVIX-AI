"""
The few image operations the detectors need, written with NumPy and Pillow.

They follow the OpenCV functions they replace, but without a 145 MB package,
so the whole app fits in one serverless function.
"""
import io
from typing import List

import numpy as np
from PIL import Image, ImageOps


def decode_bgr(image_bytes: bytes) -> np.ndarray:
    """Decode to BGR, honouring the phone's rotation flag. Raises ValueError for non-images."""
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
    except Exception as e:
        raise ValueError("file is not a readable image") from e
    return np.asarray(img)[:, :, ::-1]


def to_gray(bgr: np.ndarray) -> np.ndarray:
    b, g, r = (bgr[:, :, i].astype(np.int32) for i in range(3))
    return ((r * 4899 + g * 9617 + b * 1868 + 8192) >> 14).astype(np.uint8)


def laplacian_variance(gray: np.ndarray) -> float:
    """How much fine detail a picture has."""
    p = np.pad(gray.astype(np.float64), 1, mode="reflect")
    return float((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] - 4 * p[1:-1, 1:-1]).var())


def _positions(new: int, old: int):
    x = np.clip((np.arange(new) + 0.5) * old / new - 0.5, 0, old - 1)
    low = np.minimum(x.astype(np.int64), max(old - 2, 0))
    return low, np.minimum(low + 1, old - 1), (x - low).astype(np.float32)


def resize_bilinear(img: np.ndarray, width: int, height: int) -> np.ndarray:
    h, w = img.shape[:2]
    y0, y1, fy = _positions(height, h)
    x0, x1, fx = _positions(width, w)
    fx, fy = fx[None, :, None], fy[:, None, None]

    def row(y):
        line = img[y]
        return line[:, x0] * (1 - fx) + line[:, x1] * fx

    return np.rint(row(y0) * (1 - fy) + row(y1) * fy).astype(np.uint8)


def non_max_suppression(boxes: np.ndarray, scores: np.ndarray, classes: np.ndarray, iou: float) -> List[int]:
    """Indexes of the boxes to keep, best first. Classes never suppress each other."""
    areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    order = np.argsort(-scores, kind="stable")
    keep = []
    while len(order):
        best, rest = order[0], order[1:]
        keep.append(int(best))
        size = np.minimum(boxes[best, 2:], boxes[rest, 2:]) - np.maximum(boxes[best, :2], boxes[rest, :2])
        inter = np.clip(size, 0, None).prod(axis=1)
        overlap = inter / np.maximum(areas[best] + areas[rest] - inter, 1e-9)
        order = rest[(overlap <= iou) | (classes[rest] != classes[best])]
    return keep
