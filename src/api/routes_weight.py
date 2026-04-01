"""Weight blueprint — cat weight tracking, consumption, and hopper status."""

from flask import Blueprint, render_template, request, jsonify, current_app

weight_bp = Blueprint("weight", __name__, url_prefix="/weight")


@weight_bp.route("/")
def overview():
    """Weight dashboard: cat weights, consumption stats, hopper level."""
    config = current_app.config["feeder_config"]
    weight_logger = current_app.config["weight_logger"]

    cats = config.get("cats") or []
    cat_weights = []

    for cat in cats:
        name = cat["name"]
        latest = weight_logger.get_latest_weight(name)
        trend = weight_logger.get_weight_trend(name, days=30)
        daily_consumed = weight_logger.get_daily_consumption(name)

        cat_weights.append({
            "name": name,
            "latest_kg": latest,
            "trend": trend,
            "daily_consumed": daily_consumed,
        })

    hopper = weight_logger.get_latest_hopper_level()

    return render_template("weight.html",
                           cat_weights=cat_weights,
                           hopper=hopper)


@weight_bp.route("/cat/<name>")
def cat_weight_detail(name):
    """Detailed weight history for a single cat."""
    config = current_app.config["feeder_config"]
    weight_logger = current_app.config["weight_logger"]

    cat = config.get_cat(name)
    if not cat:
        return "Cat not found", 404

    weight_history = weight_logger.get_cat_weight_history(name)[-50:][::-1]
    consumption_history = weight_logger.get_consumption_history(name)[-50:][::-1]
    trend = weight_logger.get_weight_trend(name, days=30)

    latest = weight_logger.get_latest_weight(name)

    # Calculate weight change
    weight_change = None
    if len(trend) >= 2:
        weight_change = round(trend[-1]["avg_kg"] - trend[0]["avg_kg"], 2)

    return render_template("weight_detail.html",
                           cat=cat,
                           latest_kg=latest,
                           weight_change=weight_change,
                           trend=trend,
                           weight_history=weight_history,
                           consumption_history=consumption_history)


@weight_bp.route("/hopper")
def hopper_history():
    """Hopper level history."""
    weight_logger = current_app.config["weight_logger"]
    history = weight_logger.get_hopper_history()[-100:][::-1]
    latest = weight_logger.get_latest_hopper_level()
    return render_template("hopper.html", history=history, latest=latest)


@weight_bp.route("/api/status")
def api_status():
    """JSON endpoint for weight status (for AJAX polling)."""
    config = current_app.config["feeder_config"]
    weight_logger = current_app.config["weight_logger"]

    cats = config.get("cats") or []
    cat_data = {}
    for cat in cats:
        name = cat["name"]
        cat_data[name] = {
            "latest_kg": weight_logger.get_latest_weight(name),
            "daily_consumed_g": weight_logger.get_daily_consumption(name),
        }

    hopper = weight_logger.get_latest_hopper_level()

    return jsonify({
        "cats": cat_data,
        "hopper": hopper,
    })
