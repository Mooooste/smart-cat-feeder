"""Cats blueprint — registration and per-cat settings."""

from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from src.recognition.image_collector import ImageCollector

cats_bp = Blueprint("cats", __name__, url_prefix="/cats")


@cats_bp.route("/register", methods=["GET"])
def register_form():
    return render_template("cat_register.html")


@cats_bp.route("/register", methods=["POST"])
def register():
    config = current_app.config["feeder_config"]
    name = request.form.get("name", "").strip()
    portion = request.form.get("portion", 25, type=int)
    max_daily = request.form.get("max_daily", 120, type=int)

    if not name:
        flash("Cat name is required.", "error")
        return redirect(url_for("cats.register_form"))

    config.add_cat(name, portion, max_daily)
    flash(f"Registered '{name}' with {portion}g portions.", "success")
    return redirect(url_for("cats.detail", name=name))


@cats_bp.route("/<name>")
def detail(name):
    config = current_app.config["feeder_config"]
    logger = current_app.config["feeding_logger"]
    controller = current_app.config["feeding_controller"]

    cat = config.get_cat(name)
    if not cat:
        flash(f"Cat '{name}' not found.", "error")
        return redirect(url_for("dashboard.index"))

    collector = ImageCollector(name)
    history = logger.get_history(name)
    daily_total = controller.get_daily_total(name)

    return render_template("cat_detail.html",
                           cat=cat,
                           image_count=collector.get_image_count(),
                           image_status=collector.status(),
                           history=history[-20:][::-1],
                           daily_total=daily_total)


@cats_bp.route("/<name>/settings", methods=["POST"])
def update_settings(name):
    config = current_app.config["feeder_config"]
    portion = request.form.get("portion", 25, type=int)
    max_daily = request.form.get("max_daily", 120, type=int)

    config.add_cat(name, portion, max_daily)
    flash(f"Updated settings for '{name}'.", "success")
    return redirect(url_for("cats.detail", name=name))
