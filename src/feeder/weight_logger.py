"""Weight logger — records cat weight, food consumption, and hopper levels."""

import csv
from datetime import datetime, date
from pathlib import Path
from collections import defaultdict


class WeightLogger:
    def __init__(self, log_dir: str = "data"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.cat_weight_log = self.log_dir / "cat_weight_log.csv"
        self.consumption_log = self.log_dir / "consumption_log.csv"
        self.hopper_log = self.log_dir / "hopper_log.csv"

        self._init_csv(self.cat_weight_log,
                       ["timestamp", "cat_id", "weight_kg"])
        self._init_csv(self.consumption_log,
                       ["timestamp", "cat_id", "dispensed_g", "consumed_g", "remaining_g"])
        self._init_csv(self.hopper_log,
                       ["timestamp", "food_remaining_g", "level_pct"])

    def _init_csv(self, path: Path, headers: list[str]):
        if not path.exists():
            with open(path, "w", newline="") as f:
                csv.writer(f).writerow(headers)

    # --- Cat weight ---

    def log_cat_weight(self, cat_id: str, weight_kg: float):
        with open(self.cat_weight_log, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.now().isoformat(), cat_id, round(weight_kg, 2)
            ])

    def get_cat_weight_history(self, cat_id: str = None) -> list[dict]:
        return self._read_csv(self.cat_weight_log, "cat_id", cat_id)

    def get_latest_weight(self, cat_id: str) -> float | None:
        history = self.get_cat_weight_history(cat_id)
        if not history:
            return None
        return float(history[-1]["weight_kg"])

    def get_weight_trend(self, cat_id: str, days: int = 30) -> list[dict]:
        """Get daily average weights for trend analysis."""
        history = self.get_cat_weight_history(cat_id)
        daily = defaultdict(list)
        for record in history:
            day = record["timestamp"][:10]
            daily[day].append(float(record["weight_kg"]))

        trend = []
        for day in sorted(daily.keys())[-days:]:
            weights = daily[day]
            trend.append({
                "date": day,
                "avg_kg": round(sum(weights) / len(weights), 2),
                "readings": len(weights),
            })
        return trend

    # --- Food consumption ---

    def log_consumption(self, cat_id: str, dispensed_g: float,
                        consumed_g: float, remaining_g: float):
        with open(self.consumption_log, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.now().isoformat(), cat_id,
                round(dispensed_g, 1), round(consumed_g, 1), round(remaining_g, 1)
            ])

    def get_consumption_history(self, cat_id: str = None) -> list[dict]:
        return self._read_csv(self.consumption_log, "cat_id", cat_id)

    def get_daily_consumption(self, cat_id: str) -> float:
        """Get total grams consumed by a cat today (verified by bowl scale)."""
        history = self.get_consumption_history(cat_id)
        today = date.today().isoformat()
        return sum(float(r["consumed_g"]) for r in history
                   if r["timestamp"][:10] == today)

    # --- Hopper level ---

    def log_hopper_level(self, food_remaining_g: float, level_pct: float):
        with open(self.hopper_log, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.now().isoformat(),
                round(food_remaining_g, 1), round(level_pct, 1)
            ])

    def get_hopper_history(self) -> list[dict]:
        return self._read_csv(self.hopper_log)

    def get_latest_hopper_level(self) -> dict | None:
        history = self.get_hopper_history()
        return history[-1] if history else None

    # --- Helpers ---

    def _read_csv(self, path: Path, filter_key: str = None,
                  filter_value: str = None) -> list[dict]:
        if not path.exists():
            return []
        with open(path, "r") as f:
            rows = list(csv.DictReader(f))
        if filter_key and filter_value:
            rows = [r for r in rows if r.get(filter_key) == filter_value]
        return rows
