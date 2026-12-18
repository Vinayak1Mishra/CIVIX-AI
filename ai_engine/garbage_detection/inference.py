"""
CIVIX AI - Dual-Pipeline Computer Vision Inference Engine.
Combines:
  1. Fine-tuned domestic waste detection model (yolov8_garbage: biological, cardboard, metal, paper, plastic, other)
  2. Pretrained COCO general object detection model (yolov8n: 80 classes with waste/non-waste taxonomy filtering)

Both run through ONNX Runtime (exported from the .pt weights by scripts/export_onnx.py).
If the .onnx files are missing, the .pt weights are used through Ultralytics instead.

TRI-STATE VALIDATION ARCHITECTURE:
  - 'valid': Discrete waste objects detected with high confidence by either model.
  - 'invalid': Clearly unrelated images (blank/solid colors, clean empty roads, isolated person/vehicle portraits).
  - 'manual_review': Images containing potential waste, roadside clutter, black trash bags, cardboard piles,
    or complex scenes that the AI cannot definitively classify. The complaint is ACCEPTED and routed to
    human municipal administrators for inspection, preventing false rejection of genuine garbage reports.

ACADEMIC DISCLOSURE:
  - Genuine deep learning inference running on CPU.
  - Zero fabricated bounding boxes or confidence scores.
"""
import io
import logging
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import cv2
import numpy as np

from ai_engine.common.utils import calculate_bbox_coverage, box_iou
from ai_engine.garbage_detection.config import (
    TRAINED_YOLO_PATH,
    MODEL_SAVE_DIR,
    SEVERITY_THRESHOLDS,
    CONFIDENCE_THRESHOLD,
    UNCERTAIN_THRESHOLD
)

logger = logging.getLogger(__name__)

_waste_model = None
_coco_model = None
_model_status = "unloaded"
_load_lock = threading.Lock()
_model_name = "Dual-Pipeline (Waste-Trained + COCO Auxiliary)"

# ───────────────────────────────────────────────────────────────
# COCO TAXONOMY MAPPINGS
# ───────────────────────────────────────────────────────────────
COCO_WASTE_CLASSES = {
    "bottle":       "Plastic/glass bottle",
    "cup":          "Disposable cup",
    "wine glass":   "Glass container",
    "bowl":         "Food container / bowl",
    "fork":         "Plastic/metal cutlery",
    "knife":        "Plastic/metal cutlery",
    "spoon":        "Plastic/metal cutlery",
    "banana":       "Organic food waste",
    "apple":        "Organic food waste",
    "sandwich":     "Food waste",
    "orange":       "Organic food waste",
    "broccoli":     "Organic food waste",
    "carrot":       "Organic food waste",
    "hot dog":      "Food waste",
    "pizza":        "Food waste / packaging",
    "donut":        "Food waste",
    "cake":         "Food waste",
    "backpack":     "Discarded bag / textile",
    "handbag":      "Discarded bag",
    "suitcase":     "Discarded bulk item",
    "book":         "Paper & cardboard waste",
    "umbrella":     "Discarded item",
    "vase":         "Ceramic / glass waste",
    "chair":        "Illegally dumped furniture",
    "couch":        "Illegally dumped furniture",
    "potted plant": "Garden / organic waste",
    "toilet":       "Sanitary / ceramic waste",
    "cell phone":   "Electronic waste",
    "laptop":       "Electronic waste",
    "keyboard":     "Electronic waste",
    "mouse":        "Electronic waste",
    "remote":       "Electronic waste",
    "microwave":    "Appliance waste",
    "oven":         "Appliance waste",
    "toaster":      "Appliance waste",
    "refrigerator": "Appliance waste",
}

COCO_NON_WASTE_CLASSES = {
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train",
    "truck", "boat", "traffic light", "fire hydrant", "stop sign",
    "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep",
    "cow", "elephant", "bear", "zebra", "giraffe", "tie", "skis",
    "snowboard", "sports ball", "kite", "baseball bat", "baseball glove",
    "skateboard", "surfboard", "tennis racket", "frisbee",
    "bed", "dining table", "tv", "monitor", "clock",
}

# 6 domestic waste categories from the fine-tuned garbage model
FINE_TUNED_WASTE_CLASSES = {"biological", "cardboard", "metal", "paper", "plastic", "other"}


def _open_model(stem: str):
    """Prefer the light ONNX export; fall back to the original .pt weights."""
    from ai_engine.garbage_detection.onnx_yolo import OnnxYolo, TorchYolo

    onnx_path, pt_path = MODEL_SAVE_DIR / f"{stem}.onnx", MODEL_SAVE_DIR / f"{stem}.pt"
    if onnx_path.exists():
        return OnnxYolo(onnx_path)
    if pt_path.exists():
        return TorchYolo(pt_path)
    return None


def load_models() -> Tuple[Optional[object], Optional[object], str]:
    """Load both the fine-tuned domestic waste model and the COCO auxiliary model (once)."""
    global _waste_model, _coco_model, _model_status, _model_name

    if _model_status != "unloaded":
        return _waste_model, _coco_model, _model_status

    with _load_lock:
        if _model_status != "unloaded":
            return _waste_model, _coco_model, _model_status
        try:
            _waste_model = _open_model("yolov8_garbage")
            _coco_model = _open_model("yolov8n")
            if _waste_model is not None:
                _model_name = "Dual-Pipeline (Fine-Tuned Waste YOLOv8 + COCO Auxiliary)"
            elif _coco_model is not None:
                _model_name = "YOLOv8n (COCO Pretrained — General Object Detection)"
            _model_status = "ready" if (_waste_model or _coco_model) else "model files not found"
            logger.info("Vision models: waste=%s coco=%s", bool(_waste_model), bool(_coco_model))
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            _model_status = f"error: {e}"
        return _waste_model, _coco_model, _model_status


def decode_image(image_bytes: bytes) -> np.ndarray:
    """Decode to BGR, honouring the phone's rotation flag. Raises ValueError for non-images."""
    img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR) if image_bytes else None
    if img is None:
        from PIL import Image, ImageOps
        try:
            pil = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB")
        except Exception as e:
            raise ValueError("file is not a readable image") from e
        img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
    return img


def _merge_waste_boxes(trained: List[dict], coco: List[dict]) -> List[dict]:
    """
    Both models often box the same object (e.g. 'paper' and 'book', or 'bottle' and 'vase').
    Keep one box per object - the fine-tuned waste model first - so nothing is counted twice.
    """
    kept = list(trained)
    for c in sorted(coco, key=lambda d: -d["confidence"]):
        cb = [c["x1"], c["y1"], c["x2"], c["y2"]]
        if not any(box_iou(cb, [k["x1"], k["y1"], k["x2"], k["y2"]]) > 0.5 for k in kept):
            kept.append(c)
    return kept


def image_embedding(image_bytes: bytes) -> Optional[np.ndarray]:
    """Unit-length visual fingerprint of a photo (None if it cannot be computed)."""
    _, coco_model, _ = load_models()
    if coco_model is None:
        return None
    try:
        emb = coco_model.predict(decode_image(image_bytes))[1]
    except Exception as e:
        logger.warning(f"Embedding failed: {e}")
        return None
    if emb is None:
        return None
    norm = float(np.linalg.norm(emb))
    return emb / norm if norm > 0 else None


def load_model():
    """Backward compatibility alias for callers expecting a single model tuple."""
    waste_m, coco_m, status = load_models()
    active_m = waste_m if waste_m is not None else coco_m
    return active_m, status, _model_name


def estimate_severity(coverage: float) -> str:
    """Map waste bounding-box coverage percentage to municipal severity scale."""
    for sev, (low, high) in SEVERITY_THRESHOLDS.items():
        if low <= coverage < high:
            return sev
    return "critical"


def _box_containment_ratio(inner_box: List[float], outer_box: List[float]) -> float:
    """Calculate what fraction of inner_box is contained inside outer_box."""
    ix1, iy1, ix2, iy2 = inner_box
    ox1, oy1, ox2, oy2 = outer_box

    inter_x1 = max(ix1, ox1)
    inter_y1 = max(iy1, oy1)
    inter_x2 = min(ix2, ox2)
    inter_y2 = min(iy2, oy2)

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    inner_area = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)

    return (inter_area / inner_area) if inner_area > 0 else 0.0


def _is_contained_in_non_waste(box: List[float], non_waste_boxes: List[List[float]], threshold: float = 0.60) -> bool:
    """Check if a candidate waste box is inside a person or vehicle (e.g. suit buttons or car panels)."""
    for nwb in non_waste_boxes:
        if _box_containment_ratio(box, nwb) >= threshold:
            return True
    return False


def _analyze_image_entropy_and_edges(img_bgr: np.ndarray) -> Tuple[float, float]:
    """Calculate grayscale standard deviation and Laplacian edge variance for scene complexity check."""
    try:
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        std_dev = float(np.std(gray))
        edge_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        return std_dev, edge_var
    except Exception:
        return 0.0, 0.0


def detect_garbage(image_bytes: bytes, filename: str = "complaint.jpg") -> Dict:
    """
    Execute genuine computer vision inference on image bytes with tri-state validation:
      - 'valid': Genuine waste detected with discrete bounding boxes.
      - 'invalid': Clearly unrelated (blank, clean empty road, isolated portrait of person/vehicle).
      - 'manual_review': Potential waste or roadside clutter visually identified, but AI cannot
                         reliably classify specific objects. Complaint is preserved and routed to admin.
    """
    waste_model, coco_model, status = load_models()

    if waste_model is None and coco_model is None:
        return _error_result(status, _model_name,
                             f"Computer vision models unavailable ({status}). Forwarded for manual review.",
                             "manual_review")

    # Decode image bytes
    try:
        img_bgr = decode_image(image_bytes)
        h, w = img_bgr.shape[:2]
    except Exception as e:
        return _error_result(status, _model_name, f"Could not decode image bytes: {e}", "invalid")

    # Step 1: Analyze image texture and entropy
    std_dev, edge_var = _analyze_image_entropy_and_edges(img_bgr)

    # Blank / solid color check (zero information)
    if std_dev < 12.0:
        return {
            "garbage_detected": False,
            "waste_classes": [],
            "all_detected_classes": [],
            "confidence_score": 0.0,
            "bounding_boxes": [],
            "non_waste_detections": [],
            "coverage_percentage": 0.0,
            "total_coverage_percentage": 0.0,
            "detection_count": 0,
            "total_detection_count": 0,
            "image_dimensions": {"width": w, "height": h},
            "severity_estimate": "none",
            "validation_status": "invalid",
            "ai_message": "Image appears blank or has insufficient visual detail. Please submit a clear photograph of municipal waste.",
            "model_name": _model_name,
            "model_mode": "real",
            "model_status": status,
            "execution_device": "cpu"
        }

    # Step 2: Run COCO auxiliary model for scene context and COCO waste
    coco_waste_boxes = []
    coco_non_waste_boxes = []
    coco_all_classes = set()

    if coco_model is not None:
        try:
            for det in coco_model.predict(img_bgr, conf=CONFIDENCE_THRESHOLD)[0]:
                conf, cname = det["confidence"], det["class_name"]
                x1, y1, x2, y2 = det["box"]
                coords = [x1, y1, x2, y2]
                coco_all_classes.add(cname)

                if cname in COCO_WASTE_CLASSES:
                    coco_waste_boxes.append({
                        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                        "confidence": conf,
                        "class_name": cname,
                        "waste_label": COCO_WASTE_CLASSES[cname],
                        "source": "coco_auxiliary"
                    })
                else:
                    coco_non_waste_boxes.append({
                        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                        "confidence": conf,
                        "class_name": cname,
                        "coords": coords
                    })
        except Exception as e:
            logger.warning(f"COCO auxiliary inference error: {e}")

    # Step 3: Run fine-tuned domestic waste model if available
    trained_waste_boxes = []
    if waste_model is not None:
        try:
            # Use all COCO non-waste detections (people, vehicles, signs, furniture) for containment filtering
            non_waste_coords = [b["coords"] for b in coco_non_waste_boxes]

            for det in waste_model.predict(img_bgr, conf=CONFIDENCE_THRESHOLD)[0]:
                conf, cname = det["confidence"], det["class_name"]
                x1, y1, x2, y2 = det["box"]
                coords = [x1, y1, x2, y2]

                # Filter out false positives contained inside non-waste objects (e.g. suit buttons, car panels, signs)
                if _is_contained_in_non_waste(coords, non_waste_coords, threshold=0.50):
                    continue

                if cname in FINE_TUNED_WASTE_CLASSES:
                    trained_waste_boxes.append({
                        "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                        "confidence": conf,
                        "class_name": cname,
                        "waste_label": f"Municipal {cname} waste",
                        "source": "fine_tuned_waste"
                    })
        except Exception as e:
            logger.warning(f"Waste model inference error: {e}")

    # Combine waste detections
    final_waste_boxes = _merge_waste_boxes(trained_waste_boxes, coco_waste_boxes)
    waste_classes = sorted(list(set(b["class_name"] for b in final_waste_boxes)))
    waste_confidences = [b["confidence"] for b in final_waste_boxes]
    avg_waste_conf = round(float(np.mean(waste_confidences)), 3) if waste_confidences else 0.0

    waste_flat_boxes = [[b["x1"], b["y1"], b["x2"], b["y2"]] for b in final_waste_boxes]
    waste_coverage = calculate_bbox_coverage(waste_flat_boxes, w, h)

    non_waste_flat_boxes = [b["coords"] for b in coco_non_waste_boxes]
    non_waste_coverage = calculate_bbox_coverage(non_waste_flat_boxes, w, h)
    non_waste_classes = sorted(list(set(b["class_name"] for b in coco_non_waste_boxes)))
    all_classes = sorted(list(set(waste_classes + non_waste_classes)))

    has_waste = len(final_waste_boxes) > 0
    total_count = len(final_waste_boxes) + len(coco_non_waste_boxes)

    # ───────────────────────────────────────────────────────────
    # TRI-STATE VALIDATION DETERMINATION
    # ───────────────────────────────────────────────────────────
    if has_waste and avg_waste_conf >= UNCERTAIN_THRESHOLD:
        # State 1: VALID — Explicit waste detected with high confidence
        val_status = "valid"
        severity = estimate_severity(waste_coverage)
        waste_labels = sorted(list(set(b.get("waste_label", b["class_name"]) for b in final_waste_boxes)))
        msg = (f"Detected {len(final_waste_boxes)} waste-relevant item(s): {', '.join(waste_labels)} "
               f"with {avg_waste_conf:.1%} confidence. Estimated waste coverage: {waste_coverage:.1f}%. "
               f"Severity: {severity.upper()}. Validated for municipal squad dispatch.")
        if non_waste_classes:
            msg += f" (Background scene objects: {', '.join(non_waste_classes)})."

    elif has_waste and avg_waste_conf < UNCERTAIN_THRESHOLD:
        # Waste detected but low confidence -> manual review
        val_status = "manual_review"
        severity = "medium"
        msg = (f"Detected {len(final_waste_boxes)} potential waste object(s) ({', '.join(waste_classes)}) "
               f"with low confidence ({avg_waste_conf:.1%}). Forwarded for administrative review — "
               f"your complaint is registered and queued for verification.")

    else:
        # No explicit waste bounding boxes detected by either model
        severity = "none"

        # Calculate specific coverage metrics for people and vehicles
        person_boxes = [b["coords"] for b in coco_non_waste_boxes if b["class_name"] == "person"]
        person_cov = calculate_bbox_coverage(person_boxes, w, h)

        vehicle_boxes = [b["coords"] for b in coco_non_waste_boxes if b["class_name"] in {"car", "bus", "truck", "motorcycle", "train"}]
        vehicle_cov = calculate_bbox_coverage(vehicle_boxes, w, h)

        PERSON_RELATED = {
            "person", "tie", "hat", "backpack", "handbag", "suitcase",
            "cell phone", "umbrella", "glasses", "shoe", "clothing"
        }
        VEHICLE_RELATED = {
            "car", "bus", "truck", "motorcycle", "bicycle", "traffic light",
            "stop sign", "fire hydrant", "parking meter", "train"
        }

        # Check for strictly INVALID non-waste categories:
        # A. Clean road scene: no objects of any kind, low edge complexity
        if total_count == 0 and edge_var < 60.0:
            val_status = "invalid"
            msg = "No waste or relevant municipal clutter detected in image. Scene appears clean. If you believe this is an error, please ensure waste is clearly visible in the frame."

        # B. Person portrait: person dominates the frame (>30% coverage) with person-related accessories only
        elif person_cov > 30.0 and all(c in PERSON_RELATED for c in non_waste_classes):
            val_status = "invalid"
            msg = "Photograph appears to be a portrait of a person. No municipal waste identified."

        # C. Vehicle-only photograph: vehicle occupies majority of frame (>40% coverage) with traffic/street context only
        elif vehicle_cov > 40.0 and all(c in (VEHICLE_RELATED | {"person"}) for c in non_waste_classes):
            val_status = "invalid"
            msg = "Photograph appears to depict primarily vehicles or public transit. No municipal waste identified."

        # D. POTENTIAL WASTE / ROADSIDE CLUTTER -> MANUAL REVIEW!
        # Large piles of black garbage bags, cardboard boxes, roadside waste with background cars, etc.
        # DO NOT REJECT as invalid! Forward for manual municipal review!
        else:
            val_status = "manual_review"
            severity = "medium"
            non_waste_ctx = f" (detected {', '.join(non_waste_classes)})" if non_waste_classes else ""
            msg = (f"Visual analysis identified potential municipal waste or roadside clutter{non_waste_ctx}, "
                   f"but specific items could not be auto-classified by AI. Forwarded for administrative review — "
                   f"your complaint has been registered and will be inspected by municipal officers.")

    return {
        "garbage_detected": has_waste,
        "waste_classes": waste_classes,
        "all_detected_classes": all_classes,
        "confidence_score": avg_waste_conf,
        "bounding_boxes": final_waste_boxes,
        "non_waste_detections": coco_non_waste_boxes,
        "coverage_percentage": waste_coverage,
        "total_coverage_percentage": calculate_bbox_coverage(waste_flat_boxes + non_waste_flat_boxes, w, h),
        "severity_estimate": severity,
        "validation_status": val_status,
        "ai_message": msg,
        "model_name": _model_name,
        "model_mode": "real",
        "model_status": status,
        "detection_count": len(final_waste_boxes),
        "total_detection_count": total_count,
        "image_dimensions": {"width": w, "height": h},
        "execution_device": "cpu"
    }


def _error_result(status: str, name: str, message: str, val_status: str,
                  image_dims: Optional[Dict] = None) -> Dict:
    """Standardized error/fallback dictionary."""
    return {
        "garbage_detected": False,
        "waste_classes": [],
        "all_detected_classes": [],
        "confidence_score": 0.0,
        "bounding_boxes": [],
        "non_waste_detections": [],
        "coverage_percentage": 0.0,
        "total_coverage_percentage": 0.0,
        "detection_count": 0,
        "total_detection_count": 0,
        "image_dimensions": image_dims or {"width": 0, "height": 0},
        "severity_estimate": "medium" if val_status == "manual_review" else "none",
        "validation_status": val_status,
        "ai_message": message,
        "model_name": name,
        "model_mode": "error",
        "model_status": status,
        "execution_device": "cpu"
    }
