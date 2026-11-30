"""
Command line interface for YOLO garbage prediction on single images or directories.
"""
import sys
import argparse
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from ai_engine.garbage_detection.inference import detect_garbage


def main():
    parser = argparse.ArgumentParser(description="Predict garbage in image using CIVIX AI YOLO")
    parser.add_argument("image_path", type=str, help="Path to input image file")
    args = parser.parse_args()

    img_path = Path(args.image_path)
    if not img_path.exists():
        print(f"Error: file not found: {img_path}")
        sys.exit(1)

    with open(img_path, "rb") as f:
        img_bytes = f.read()

    result = detect_garbage(img_bytes, filename=img_path.name)
    print("\n--- CIVIX AI Garbage Detection Result ---")
    for k, v in result.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
