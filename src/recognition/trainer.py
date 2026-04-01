"""Train the Siamese embedding network with triplet loss.

The model learns to map cat images into a 128-d space where images of the same
cat are close together and images of different cats are far apart.
"""

import random
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from pathlib import Path
from PIL import Image

from src.recognition.classifier import EmbeddingNet


class TripletDataset(Dataset):
    """Generates (anchor, positive, negative) triplets from cat image folders.

    Each triplet:
    - anchor: image of cat A
    - positive: different image of cat A
    - negative: image of cat B
    """

    def __init__(self, data_dir: str, transform=None):
        self.transform = transform
        self.cat_images = {}  # {cat_name: [image_paths]}

        data_path = Path(data_dir)
        extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

        for cat_dir in sorted(data_path.iterdir()):
            if not cat_dir.is_dir():
                continue
            images = [f for f in sorted(cat_dir.iterdir())
                      if f.suffix.lower() in extensions]
            if len(images) >= 2:  # Need at least 2 for anchor + positive
                self.cat_images[cat_dir.name] = images

        self.cat_names = list(self.cat_images.keys())
        if len(self.cat_names) < 2:
            raise ValueError(f"Need at least 2 cats with 2+ images each, "
                             f"found {len(self.cat_names)}")

        # Build flat index for iteration
        self.samples = []
        for cat_name, images in self.cat_images.items():
            for img_path in images:
                self.samples.append((cat_name, img_path))

    def __len__(self):
        return len(self.samples)

    def _load_image(self, path: Path) -> torch.Tensor:
        img = Image.open(path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        return img

    def __getitem__(self, idx):
        cat_name, anchor_path = self.samples[idx]

        # Positive: random different image of the same cat
        pos_candidates = [p for p in self.cat_images[cat_name] if p != anchor_path]
        positive_path = random.choice(pos_candidates)

        # Negative: random image of a different cat
        neg_cat = random.choice([c for c in self.cat_names if c != cat_name])
        negative_path = random.choice(self.cat_images[neg_cat])

        anchor = self._load_image(anchor_path)
        positive = self._load_image(positive_path)
        negative = self._load_image(negative_path)

        return anchor, positive, negative


def train_classifier(data_dir: str = "data/cat_profiles",
                     output_path: str = "models/cat_classifier.pt",
                     epochs: int = 20,
                     batch_size: int = 16,
                     lr: float = 1e-4,
                     embedding_dim: int = 128,
                     margin: float = 0.5):
    """Train the Siamese EfficientNet-B0 embedding model with triplet loss."""

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    train_transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.RandomCrop(224),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    dataset = TripletDataset(data_dir, transform=train_transform)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True, drop_last=True)

    print(f"Training on {len(dataset)} images across "
          f"{len(dataset.cat_names)} cats: {dataset.cat_names}")

    model = EmbeddingNet(embedding_dim=embedding_dim)
    model.to(device)

    # Freeze backbone initially, train only projector
    for param in model.features.parameters():
        param.requires_grad = False

    triplet_loss = nn.TripletMarginLoss(margin=margin)
    optimizer = optim.Adam(model.projector.parameters(), lr=lr)

    # Phase 1: Train projector only
    print("\nPhase 1: Training projection head...")
    for epoch in range(epochs // 2):
        model.train()
        running_loss = 0.0

        for anchor, positive, negative in loader:
            anchor = anchor.to(device)
            positive = positive.to(device)
            negative = negative.to(device)

            optimizer.zero_grad()
            emb_a = model(anchor)
            emb_p = model(positive)
            emb_n = model(negative)

            loss = triplet_loss(emb_a, emb_p, emb_n)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()

        avg_loss = running_loss / len(loader)
        print(f"  Epoch {epoch+1}/{epochs//2} - Loss: {avg_loss:.4f}")

    # Phase 2: Fine-tune entire model
    print("\nPhase 2: Fine-tuning full model...")
    for param in model.features.parameters():
        param.requires_grad = True

    optimizer = optim.Adam(model.parameters(), lr=lr * 0.1)

    for epoch in range(epochs // 2, epochs):
        model.train()
        running_loss = 0.0

        for anchor, positive, negative in loader:
            anchor = anchor.to(device)
            positive = positive.to(device)
            negative = negative.to(device)

            optimizer.zero_grad()
            emb_a = model(anchor)
            emb_p = model(positive)
            emb_n = model(negative)

            loss = triplet_loss(emb_a, emb_p, emb_n)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()

        avg_loss = running_loss / len(loader)
        print(f"  Epoch {epoch+1}/{epochs} - Loss: {avg_loss:.4f}")

    # Save model
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "model_state_dict": model.state_dict(),
        "embedding_dim": embedding_dim,
    }, output)
    print(f"\nModel saved to {output}")
    print("Next step: enroll your cats with `python main.py enroll --name <cat_name>`")


if __name__ == "__main__":
    train_classifier()
