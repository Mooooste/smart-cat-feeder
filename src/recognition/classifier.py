"""Cat identity classifier using Siamese network with EfficientNet-B0 backbone.

Instead of classifying into fixed categories, this embeds cat face crops into a
128-d vector space. New cats are enrolled by storing their reference embeddings —
no retraining needed. At inference, the crop embedding is compared to all stored
embeddings via cosine similarity.
"""

import torch
import torch.nn as nn
import numpy as np
import cv2
import json
from torchvision import transforms, models
from pathlib import Path


class EmbeddingNet(nn.Module):
    """EfficientNet-B0 backbone → 128-d embedding."""

    def __init__(self, embedding_dim: int = 128):
        super().__init__()
        backbone = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
        # Remove the original classifier head
        self.features = backbone.features
        self.pool = backbone.avgpool
        # EfficientNet-B0 outputs 1280 features
        self.projector = nn.Sequential(
            nn.Linear(1280, 512),
            nn.ReLU(),
            nn.Linear(512, embedding_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.pool(x)
        x = torch.flatten(x, 1)
        x = self.projector(x)
        # L2 normalize so cosine similarity = dot product
        x = nn.functional.normalize(x, p=2, dim=1)
        return x


class CatClassifier:
    def __init__(self, config):
        self.config = config
        rec_cfg = config.get("recognition")
        self.confidence_threshold = rec_cfg["confidence_threshold"]
        self.model_path = rec_cfg["model_path"]
        self.embeddings_path = rec_cfg.get("embeddings_path", "models/cat_embeddings.json")
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])

        self.model = None
        self.cat_embeddings = {}  # {cat_name: tensor of shape (N, 128)}
        self._load_model()
        self._load_embeddings()

    def _load_model(self):
        """Load the trained Siamese embedding model."""
        model_path = Path(self.model_path)
        if not model_path.exists():
            print(f"No trained model found at {model_path}. Run training first.")
            return

        checkpoint = torch.load(model_path, map_location=self.device)
        self.model = EmbeddingNet(embedding_dim=checkpoint.get("embedding_dim", 128))
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.to(self.device)
        self.model.eval()

    def _load_embeddings(self):
        """Load stored cat reference embeddings."""
        emb_path = Path(self.embeddings_path)
        if not emb_path.exists():
            return

        with open(emb_path, "r") as f:
            data = json.load(f)

        for cat_name, vectors in data.items():
            self.cat_embeddings[cat_name] = torch.tensor(vectors, device=self.device)

    def _save_embeddings(self):
        """Save cat reference embeddings to disk."""
        emb_path = Path(self.embeddings_path)
        emb_path.parent.mkdir(parents=True, exist_ok=True)

        data = {name: vecs.cpu().tolist() for name, vecs in self.cat_embeddings.items()}
        with open(emb_path, "w") as f:
            json.dump(data, f)

    def compute_embedding(self, frame: np.ndarray, bbox: list) -> torch.Tensor | None:
        """Compute the embedding vector for a cropped cat region."""
        if self.model is None:
            return None

        x1, y1, x2, y2 = map(int, bbox)
        crop = frame[y1:y2, x1:x2]
        crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)

        tensor = self.transform(crop_rgb).unsqueeze(0).to(self.device)

        with torch.no_grad():
            embedding = self.model(tensor)

        return embedding.squeeze(0)

    def enroll(self, cat_name: str, image_dir: str):
        """Enroll a cat by computing embeddings from all their photos.

        This replaces retraining — just run enroll after uploading photos.
        """
        if self.model is None:
            print("Error: Train the embedding model first with `python main.py train`")
            return 0

        img_dir = Path(image_dir)
        extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
        image_files = [f for f in sorted(img_dir.iterdir())
                       if f.suffix.lower() in extensions]

        if not image_files:
            print(f"No images found in {img_dir}")
            return 0

        embeddings = []
        for img_path in image_files:
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            h, w = img.shape[:2]
            # Use full image as bbox (photos should be of the cat)
            bbox = [0, 0, w, h]
            emb = self.compute_embedding(img, bbox)
            if emb is not None:
                embeddings.append(emb)

        if not embeddings:
            print(f"Could not compute embeddings for {cat_name}")
            return 0

        self.cat_embeddings[cat_name] = torch.stack(embeddings)
        self._save_embeddings()
        print(f"Enrolled '{cat_name}' with {len(embeddings)} reference embeddings.")
        return len(embeddings)

    def identify(self, frame: np.ndarray, bbox: list) -> tuple[str | None, float]:
        """Identify which cat is in the bounding box region.

        Compares the crop embedding against all enrolled cats' reference
        embeddings using cosine similarity. Returns (cat_name, similarity).
        """
        if self.model is None or not self.cat_embeddings:
            return None, 0.0

        query_emb = self.compute_embedding(frame, bbox)
        if query_emb is None:
            return None, 0.0

        best_name = None
        best_score = -1.0

        for cat_name, ref_embeddings in self.cat_embeddings.items():
            # Cosine similarity against all reference embeddings, take mean
            similarities = torch.mv(ref_embeddings, query_emb)
            score = similarities.mean().item()

            if score > best_score:
                best_score = score
                best_name = cat_name

        if best_score < self.confidence_threshold:
            return None, best_score

        return best_name, best_score
