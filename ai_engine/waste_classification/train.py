"""
Transfer-learning training script for Waste Category Classification.
Uses PyTorch and MobileNetV3.
"""
import argparse
from pathlib import Path


def train(data_dir: str, epochs: int = 20, batch_size: int = 32, lr: float = 1e-3):
    try:
        import torch
        import torch.nn as nn
        import torch.optim as optim
        from torchvision import datasets, models, transforms
    except ImportError:
        print("PyTorch / torchvision required for training. Install via pip install torch torchvision")
        return

    data_path = Path(data_dir)
    if not data_path.exists():
        print(f"Data directory {data_dir} not found. Please provide TrashNet / TACO image folders.")
        return

    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    dataset = datasets.ImageFolder(data_dir, transform=transform)
    loader = torch.utils.data.DataLoader(dataset, batch_size=batch_size, shuffle=True)

    model = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    # Freeze feature extractor
    for param in model.features.parameters():
        param.requires_grad = False

    num_classes = len(dataset.classes)
    model.classifier[3] = nn.Linear(model.classifier[3].in_features, num_classes)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.classifier.parameters(), lr=lr)

    print(f"Training MobileNetV3 on {len(dataset)} samples across {num_classes} classes for {epochs} epochs...")
    model.train()
    for epoch in range(epochs):
        running_loss = 0.0
        for images, labels in loader:
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * images.size(0)

        epoch_loss = running_loss / len(dataset)
        print(f"Epoch {epoch+1}/{epochs} - Loss: {epoch_loss:.4f}")

    save_path = Path(__file__).resolve().parent.parent / "trained_models" / "waste_classifier.pt"
    save_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), str(save_path))
    print(f"Model saved to {save_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=str, default="datasets/waste_images")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()
    train(args.data_dir, args.epochs, args.batch_size, args.lr)
