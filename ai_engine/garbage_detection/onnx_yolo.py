"""
Runs the project's own YOLOv8 weights through ONNX Runtime.

Same network and same weights as the .pt files, but without needing PyTorch, so the app
starts quickly and fits on small servers.
"""
import ast
import json
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import numpy as np


class OnnxYolo:
    def __init__(self, path):
        import onnxruntime as ort

        opts = ort.SessionOptions()
        # Both keep memory low on small servers
        opts.enable_cpu_mem_arena = False
        opts.enable_mem_pattern = False
        self.session = ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
        info = self.session.get_modelmeta().custom_metadata_map
        raw = info["names"]
        try:
            names = json.loads(raw)
        except ValueError:
            names = ast.literal_eval(raw)
        self.names: Dict[int, str] = {int(k): v for k, v in names.items()}
        self.path = Path(path)
        self.image_size = int(info.get("imgsz", 640))  # size the model was trained at

    def _letterbox(self, img: np.ndarray) -> Tuple[np.ndarray, float, int, int]:
        h, w = img.shape[:2]
        size = self.image_size
        ratio = min(size / h, size / w)
        nw, nh = max(1, round(w * ratio)), max(1, round(h * ratio))
        if (nw, nh) != (w, h):
            img = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
        # Pad only up to the next multiple of 32: less work than a full square
        pad_w, pad_h = (-nw) % 32, (-nh) % 32
        left, top = pad_w // 2, pad_h // 2
        img = cv2.copyMakeBorder(img, top, pad_h - top, left, pad_w - left,
                                 cv2.BORDER_CONSTANT, value=(114, 114, 114))
        return img, ratio, left, top

    def predict(self, img_bgr: np.ndarray, conf: float = 0.25, iou: float = 0.7) -> Tuple[List[dict], np.ndarray]:
        """Returns (detections, embedding). Boxes are in original image pixels."""
        h, w = img_bgr.shape[:2]
        boxed, ratio, left, top = self._letterbox(img_bgr)
        x = cv2.cvtColor(boxed, cv2.COLOR_BGR2RGB).transpose(2, 0, 1)[None].astype(np.float32) / 255.0
        preds, emb = self.session.run(None, {"images": x})
        p = preds[0].T
        scores = p[:, 4:]
        cls = scores.argmax(1)
        best = scores[np.arange(len(scores)), cls]
        keep = best > conf
        p, cls, best = p[keep], cls[keep], best[keep]
        out: List[dict] = []
        if len(p):
            xy = np.stack([p[:, 0] - p[:, 2] / 2, p[:, 1] - p[:, 3] / 2,
                           p[:, 0] + p[:, 2] / 2, p[:, 1] + p[:, 3] / 2], 1)
            xy = (xy - np.array([left, top, left, top])) / ratio
            # Per-class suppression: shift every class far apart so classes never suppress each other
            shift = cls[:, None] * 10000.0
            rects = np.concatenate([xy[:, :2] + shift, xy[:, 2:] - xy[:, :2]], 1)
            idx = cv2.dnn.NMSBoxes(rects.tolist(), best.tolist(), conf, iou)
            for i in np.array(idx).ravel()[:300]:
                x1, y1, x2, y2 = xy[i]
                out.append({
                    "class_name": self.names[int(cls[i])].lower(),
                    "confidence": round(float(best[i]), 3),
                    "box": [round(float(np.clip(x1, 0, w)), 2), round(float(np.clip(y1, 0, h)), 2),
                            round(float(np.clip(x2, 0, w)), 2), round(float(np.clip(y2, 0, h)), 2)],
                })
        return out, emb[0]


class TorchYolo:
    """Fallback for developers who only have the .pt files and Ultralytics installed."""

    def __init__(self, path):
        from ultralytics import YOLO

        self.model = YOLO(str(path))
        self.names = self.model.names
        self.path = Path(path)

    def predict(self, img_bgr: np.ndarray, conf: float = 0.25, iou: float = 0.7):
        res = self.model(img_bgr, conf=conf, iou=iou, verbose=False)[0]
        out = [{
            "class_name": self.names[int(b.cls[0])].lower(),
            "confidence": round(float(b.conf[0]), 3),
            "box": [round(float(c), 2) for c in b.xyxy[0]],
        } for b in res.boxes]
        return out, None
