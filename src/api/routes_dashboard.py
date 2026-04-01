"""Dashboard blueprint — main overview page."""

from flask import Blueprint, render_template, current_app
from datetime import date
from src.recognition.image_collector import ImageCollector

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    config = current_app.config["feeder_config"]
    logger = current_app.config["feeding_logger"]
    controller = current_app.config["feeding_controller"]
    weight_logger = current_app.config["weight_logger"]

    cats = config.get("cats") or []
    cat_cards = []

    for cat in cats:
        name = cat["name"]
        collector = ImageCollector(name)
        daily_total = controller.get_daily_total(name)
        max_daily = cat.get("max_daily_grams", 120)

        # Get last feeding time
        history = logger.get_history(name)
        last_fed = history[-1]["timestamp"] if history else None

        # Weight data
        latest_weight = weight_logger.get_latest_weight(name)
        daily_consumed = weight_logger.get_daily_consumption(name)

        cat_cards.append({
            "name": name,
            "portion_grams": cat["portion_grams"],
            "max_daily_grams": max_daily,
            "daily_total": daily_total,
            "daily_pct": min(100, (daily_total / max_daily * 100)) if max_daily > 0 else 0,
            "image_count": collector.get_image_count(),
            "last_fed": last_fed,
            "status": collector.status(),
            "weight_kg": latest_weight,
            "daily_consumed": daily_consumed,
        })

    # Recent feedings (last 10)
    all_history = logger.get_history()
    recent = all_history[-10:][::-1]

    # Hopper level
    hopper = weight_logger.get_latest_hopper_level()

    return render_template("dashboard.html", cats=cat_cards, recent=recent, hopper=hopper)
