"""
Preprocessing and augmentation for waste classification transfer learning model.
"""
from PIL import Image
import numpy as np


def preprocess_for_classifier(img: Image.Image, target_size: int = 224) -> np.ndarray:
    """Preprocess image to standard MobileNetV3 / EfficientNet normalized tensor representation."""
    img = img.convert("RGB").resize((target_size, target_size), Image.Resampling.BILINEAR)
    arr = np.array(img, dtype=np.float32) / 255.0
    # ImageNet normalization: mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    norm = (arr - mean) / std
    # Channel first [C, H, W]
    return np.transpose(norm, (2, 0, 1))
