# Waste Classification Module

## Overview
Classifies garbage into municipal waste streams (plastic, paper, organic, metal, construction, mixed) using deep transfer learning with lightweight MobileNetV3.

## Dataset
- **Supported Datasets**: TrashNet, TACO
- **Input Size**: 224x224 RGB
- **Classes**:
  1. Plastic
  2. Paper
  3. Organic
  4. Metal
  5. Construction
  6. Mixed

## Training
```bash
python train.py --data-dir path/to/dataset --epochs 20 --batch-size 32
```
Outputs model weights to `ai_engine/trained_models/waste_classifier.pt`.
