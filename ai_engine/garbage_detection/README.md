# YOLOv8 Garbage Detection Module

## Overview
Detects, localizes, and classifies municipal solid waste in citizen-submitted photographs using the YOLOv8 lightweight computer vision architecture. Computes bounding box coverage percentage and maps visual density to severity levels.

## Dataset
- **Recommended Public Dataset**: TACO (Trash Annotations in Context)
- **Annotations**: COCO / YOLO format
- **Classes**:
  1. Plastic bag
  2. Plastic bottle
  3. Paper & Cardboard
  4. Food waste / Organic
  5. Metal can
  6. Glass bottle
  7. Construction debris
  8. Mixed garbage

## Files
- `config.py`: Thresholds, classes, and file paths.
- `dataset.yaml`: YOLOv8 dataset configuration pointing to train/val/test splits.
- `preprocess.py`: Letterbox resizing and aspect ratio preservation.
- `inference.py`: Core inference engine with real and demonstration modes.
- `predict.py`: CLI prediction tool.
- `validate.py`: Test split validation and mAP evaluation.
- `train.py`: Full fine-tuning script.

## Running Inference
```bash
python predict.py path/to/waste_image.jpg
```

## Training Instructions
1. Download TACO dataset into `datasets/waste_images/`.
2. Ensure annotations are mapped in `dataset.yaml`.
3. Run:
```bash
python train.py --epochs 50 --batch 16 --device cuda
```
If GPU is not available, run with `--device cpu`.
