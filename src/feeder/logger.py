"""Feeding event logger - records all feeding events to CSV."""

import csv
from datetime import datetime
from pathlib import Path


class FeedingLogger:
    def __init__(self, log_path: str = "data/feeding_log.csv"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        if not self.log_path.exists():
            with open(self.log_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "cat_id", "cat_name", "portion_grams"])

    def log_feeding(self, cat_id: str, cat_name: str, portion_grams: float):
        """Append a feeding event to the log."""
        with open(self.log_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                datetime.now().isoformat(),
                cat_id,
                cat_name,
                portion_grams,
            ])

    def get_history(self, cat_id: str = None) -> list[dict]:
        """Read feeding history, optionally filtered by cat."""
        if not self.log_path.exists():
            return []

        with open(self.log_path, "r") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        if cat_id:
            rows = [r for r in rows if r["cat_id"] == cat_id]

        return rows
