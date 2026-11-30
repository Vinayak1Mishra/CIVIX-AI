"""
CIVIX AI - Garbage Detection Configuration.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_SAVE_DIR = BASE_DIR / "ai_engine" / "trained_models"
TRAINED_YOLO_PATH = MODEL_SAVE_DIR / "yolov8_garbage.pt"
PRETRAINED_YOLO_PATH = "yolov8n.pt"

# Classes matching TACO (Trash Annotations in Context) / municipal waste taxonomy
GARBAGE_CLASSES = [
    "Plastic bag",
    "Plastic bottle",
    "Paper & Cardboard",
    "Food waste / Organic",
    "Metal can",
    "Glass bottle",
    "Construction debris",
    "Mixed garbage"
]

SEVERITY_THRESHOLDS = {
    "low": (0.0, 15.0),
    "medium": (15.0, 40.0),
    "high": (40.0, 70.0),
    "critical": (70.0, 100.0)
}

CONFIDENCE_THRESHOLD = 0.25
UNCERTAIN_THRESHOLD = 0.40
IMAGE_SIZE = 640
DEFAULT_EPOCHS = 50
DEFAULT_BATCH = 16
