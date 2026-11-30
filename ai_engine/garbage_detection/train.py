"""
Fine-tuning and training pipeline for YOLOv8 on Municipal Garbage Datasets (e.g. TACO / TrashNet).
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from ai_engine.garbage_detection.config import (
    MODEL_SAVE_DIR,
    PRETRAINED_YOLO_PATH,
    IMAGE_SIZE,
    DEFAULT_EPOCHS,
    DEFAULT_BATCH
)


def train_yolo(
    data_yaml: str = None,
    epochs: int = DEFAULT_EPOCHS,
    batch_size: int = DEFAULT_BATCH,
    device: str = "cpu"
):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("Ultralytics package required for model training. Install via: pip install ultralytics")
        return None

    yaml_path = data_yaml or str(Path(__file__).parent / "dataset.yaml")
    MODEL_SAVE_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Loading base architecture: {PRETRAINED_YOLO_PATH}")
    model = YOLO(PRETRAINED_YOLO_PATH)

    print(f"Beginning training with {epochs} epochs, batch {batch_size}, imgsz {IMAGE_SIZE} on device {device}...")
    results = model.train(
        data=yaml_path,
        epochs=epochs,
        batch=batch_size,
        imgsz=IMAGE_SIZE,
        device=device,
        project=str(MODEL_SAVE_DIR),
        name="garbage_detection",
        exist_ok=True,
        save=True,
        plots=True
    )
    print("Training finished successfully. Weights saved to:", MODEL_SAVE_DIR / "garbage_detection" / "weights" / "best.pt")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train YOLOv8 on waste dataset")
    parser.add_argument("--data", type=str, default=None, help="Path to dataset.yaml")
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--batch", type=int, default=DEFAULT_BATCH)
    parser.add_argument("--device", type=str, default="cpu")
    args = parser.parse_args()

    train_yolo(args.data, args.epochs, args.batch, args.device)
