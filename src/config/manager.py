"""Configuration manager - loads and manages config.yaml and cat profiles."""

import yaml
from pathlib import Path


class ConfigManager:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        with open(self.config_path, "r") as f:
            self._config = yaml.safe_load(f)

        if self._config.get("cats") is None:
            self._config["cats"] = []

    def get(self, section: str) -> dict:
        return self._config[section]

    def get_cat(self, cat_id: str) -> dict | None:
        """Get a cat profile by name."""
        for cat in self._config["cats"]:
            if cat["name"].lower() == cat_id.lower():
                return cat
        return None

    def add_cat(self, name: str, portion_grams: int = 25, max_daily_grams: int = None):
        """Register a new cat."""
        if max_daily_grams is None:
            max_daily_grams = self._config["feeder"]["max_daily_grams"]

        if self.get_cat(name):
            print(f"Cat '{name}' already registered. Updating.")
            self._config["cats"] = [c for c in self._config["cats"] if c["name"].lower() != name.lower()]

        self._config["cats"].append({
            "name": name,
            "portion_grams": portion_grams,
            "max_daily_grams": max_daily_grams,
        })
        self._save()

        # Create image directory for training
        img_dir = Path("data/cat_profiles") / name.lower()
        img_dir.mkdir(parents=True, exist_ok=True)

    def _save(self):
        with open(self.config_path, "w") as f:
            yaml.dump(self._config, f, default_flow_style=False)
