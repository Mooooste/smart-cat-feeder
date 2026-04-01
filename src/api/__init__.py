"""Flask app factory for the Smart Cat Feeder web dashboard."""

from flask import Flask
from pathlib import Path

from src.config.manager import ConfigManager
from src.feeder.logger import FeedingLogger
from src.feeder.controller import FeedingController
from src.feeder.weight_logger import WeightLogger


def create_app(config_path: str = "config.yaml"):
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).parent / "templates"),
        static_folder=str(Path(__file__).parent / "static"),
    )
    app.secret_key = "smart-cat-feeder-dev-key"

    # Shared instances
    config = ConfigManager(config_path)
    app.config["feeder_config"] = config
    app.config["feeding_logger"] = FeedingLogger()
    app.config["feeding_controller"] = FeedingController(config)
    app.config["weight_logger"] = WeightLogger()

    # Register blueprints
    from src.api.routes_dashboard import dashboard_bp
    from src.api.routes_cats import cats_bp
    from src.api.routes_photos import photos_bp
    from src.api.routes_feeding import feeding_bp
    from src.api.routes_weight import weight_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(cats_bp)
    app.register_blueprint(photos_bp)
    app.register_blueprint(feeding_bp)
    app.register_blueprint(weight_bp)

    return app
