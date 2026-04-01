"""Cat identity classifier - identifies which specific cat is in the frame."""

import torch
import torch.nn as nn
import numpy as np
import cv2
from torchvision import transforms, models
from pathlib import Path


class CatClassifier:
    def __init__(self, config):
        self.config = config
        rec_cfg = config.get("recognition")
        self.confidence_threshold = rec_cfg["confidence_threshold"]
        self.model_path = rec_cfg["model_path"]
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])

        self.model = None
        self.cat_names = []
        self._load_model()

    def _load_model(self):
        """Load the trained cat classifier model."""
        model_path = Path(self.model_path)
        if not model_path.exists():
            print(f"No trained model found at {model_path}. Run training first.")
            return

        checkpoint = torch.load(model_path, map_location=self.device)
        self.cat_names = checkpoint["cat_names"]
        num_cats = len(self.cat_names)

        self.model = models.resnet18(weights=None)
        self.model.fc = nn.Linear(self.model.fc.in_features, num_cats)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.to(self.device)
        self.model.eval()

    def identify(self, frame: np.ndarray, bbox: list) -> tuple[str | None, float]:
        """Identify which cat is in the bounding box region.

        Returns (cat_id, confidence). cat_id is None if unknown.
        """
        if self.model is None:
            return None, 0.0

        x1, y1, x2, y2 = map(int, bbox)
        crop = frame[y1:y2, x1:x2]
        crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)

        tensor = self.transform(crop_rgb).unsqueeze(0).to(self.device)

        with torch.no_grad():
            output = self.model(tensor)
            probs = torch.softmax(output, dim=1)
            confidence, predicted = torch.max(probs, 1)

        confidence = confidence.item()
        if confidence < self.confidence_threshold:
            return None, confidence

        cat_name = self.cat_names[predicted.item()]
        return cat_name, confidence
