"""
Image preprocessing for YOLO Garbage Detection.
"""
from PIL import Image, ImageOps
import numpy as np


def preprocess_image_for_yolo(img: Image.Image, target_size: int = 640) -> np.ndarray:
    """Resize image with aspect ratio preservation (letterbox) and convert to RGB array."""
    img = ImageOps.exif_transpose(img)
    img = img.convert("RGB")
    
    # Calculate resize scaling
    w, h = img.size
    scale = min(target_size / w, target_size / h)
    nw, nh = int(w * scale), int(h * scale)
    
    resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
    new_img = Image.new("RGB", (target_size, target_size), (114, 114, 114))
    new_img.paste(resized, ((target_size - nw) // 2, (target_size - nh) // 2))
    
    return np.array(new_img)
