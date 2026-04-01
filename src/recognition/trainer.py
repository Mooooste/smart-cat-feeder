"""Train the cat classifier on collected images."""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
from pathlib import Path


def train_classifier(data_dir: str = "data/cat_profiles",
                     output_path: str = "models/cat_classifier.pt",
                     epochs: int = 20,
                     batch_size: int = 16,
                     lr: float = 1e-4):
    """Train a ResNet18-based cat classifier using transfer learning.

    Expects data_dir to have one subfolder per cat:
        data/cat_profiles/mimi/001.jpg, 002.jpg, ...
        data/cat_profiles/tiger/001.jpg, 002.jpg, ...
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    train_transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    dataset = datasets.ImageFolder(data_dir, transform=train_transform)
    cat_names = dataset.classes
    num_cats = len(cat_names)

    if num_cats < 2:
        raise ValueError(f"Need at least 2 cats to train, found {num_cats}")

    print(f"Training on {len(dataset)} images across {num_cats} cats: {cat_names}")

    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # Transfer learning from pretrained ResNet18
    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    for param in model.parameters():
        param.requires_grad = False
    model.fc = nn.Linear(model.fc.in_features, num_cats)
    model.to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.fc.parameters(), lr=lr)

    for epoch in range(epochs):
        model.train()
        running_loss = 0.0
        correct = 0
        total = 0

        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()
            _, predicted = torch.max(outputs, 1)
            total += labels.size(0)
            correct += (predicted == labels).sum().item()

        acc = correct / total
        print(f"Epoch {epoch+1}/{epochs} - Loss: {running_loss/len(loader):.4f}, Acc: {acc:.4f}")

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model_state_dict": model.state_dict(),
        "cat_names": cat_names,
    }, output)
    print(f"Model saved to {output}")


if __name__ == "__main__":
    train_classifier()
