"""
Waste Category Classification using transfer learning (MobileNetV3).
Categorizes waste into: plastic, paper, organic, metal, construction, mixed.
"""
import io
import random
from typing import Dict, List
from PIL import Image
import numpy as np

from ai_engine.common.utils import is_demo_mode

CLASSES = ["plastic", "paper", "organic", "metal", "construction", "mixed"]

_classifier_model = None


def load_classifier():
    global _classifier_model
    if _classifier_model is not None:
        return _classifier_model
    if is_demo_mode():
        return None
    try:
        import torch
        import torchvision.models as models
        model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
        # 6 output classes
        model.classifier[3] = torch.nn.Linear(model.classifier[3].in_features, len(CLASSES))
        model.eval()
        _classifier_model = model
        return model
    except Exception:
        return None


def classify_waste(image_bytes: bytes) -> Dict:
    """Classify waste category from image bytes."""
    model = load_classifier()

    if model is None or is_demo_mode():
        # Deterministic simulation based on bytes length
        idx = hash(len(image_bytes)) % len(CLASSES)
        conf = round(random.uniform(0.78, 0.96), 3)
        return {
            "predicted_category": CLASSES[idx],
            "confidence": conf,
            "all_probabilities": {c: round(conf if c == CLASSES[idx] else (1 - conf)/(len(CLASSES)-1), 3) for c in CLASSES},
            "model_mode": "demo"
        }

    try:
        import torch
        from ai_engine.waste_classification.preprocess import preprocess_for_classifier
        img = Image.open(io.BytesIO(image_bytes))
        tensor = torch.from_numpy(preprocess_for_classifier(img)).unsqueeze(0).float()
        with torch.no_grad():
            logits = model(tensor)
            probs = torch.softmax(logits, dim=1).squeeze().numpy()

        best_idx = int(np.argmax(probs))
        return {
            "predicted_category": CLASSES[best_idx],
            "confidence": round(float(probs[best_idx]), 3),
            "all_probabilities": {CLASSES[i]: round(float(probs[i]), 3) for i in range(len(CLASSES))},
            "model_mode": "real"
        }
    except Exception as e:
        return {
            "predicted_category": "mixed",
            "confidence": 0.50,
            "error": str(e),
            "model_mode": "demo_fallback"
        }
