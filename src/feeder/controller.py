"""Feeding controller - manages portion dispensing and daily limits."""

import time
from datetime import datetime, date
from collections import defaultdict


class FeedingController:
    def __init__(self, config):
        self.config = config
        feeder_cfg = config.get("feeder")
        self.default_portion = feeder_cfg["default_portion_grams"]
        self.max_daily = feeder_cfg["max_daily_grams"]
        self.dispense_speed = feeder_cfg["dispense_speed"]

        # Track daily intake: {cat_id: {date: total_grams}}
        self.daily_intake: dict[str, dict[date, float]] = defaultdict(lambda: defaultdict(float))

        self._last_feed_time: dict[str, float] = {}
        self._cooldown = config.get("recognition")["detection_cooldown"]

    def can_feed(self, cat_id: str) -> bool:
        """Check if the cat can be fed (within daily limit and cooldown)."""
        # Cooldown check
        now = time.time()
        if cat_id in self._last_feed_time:
            if now - self._last_feed_time[cat_id] < self._cooldown:
                return False

        # Daily limit check
        today = date.today()
        cat_profile = self.config.get_cat(cat_id)
        max_daily = cat_profile.get("max_daily_grams", self.max_daily)
        current_intake = self.daily_intake[cat_id][today]

        return current_intake < max_daily

    def dispense(self, grams: float):
        """Dispense the specified amount of food."""
        from src.hardware.servo import ServoController
        servo = ServoController(self.config)

        duration = grams / self.dispense_speed
        servo.open_gate(duration)
        servo.cleanup()

    def record_feeding(self, cat_id: str, grams: float):
        """Record a feeding event."""
        today = date.today()
        self.daily_intake[cat_id][today] += grams
        self._last_feed_time[cat_id] = time.time()

    def get_daily_total(self, cat_id: str) -> float:
        """Get total grams fed to a cat today."""
        return self.daily_intake[cat_id][date.today()]
