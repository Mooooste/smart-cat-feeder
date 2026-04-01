"""Feeding blueprint — history and manual dispense."""

from flask import Blueprint, render_template, request, jsonify, current_app

feeding_bp = Blueprint("feeding", __name__, url_prefix="/feeding")


@feeding_bp.route("/history")
def history():
    logger = current_app.config["feeding_logger"]
    cat_filter = request.args.get("cat")

    if cat_filter:
        records = logger.get_history(cat_filter)
    else:
        records = logger.get_history()

    records = records[::-1]  # Most recent first

    # Get unique cat names for filter dropdown
    config = current_app.config["feeder_config"]
    cats = config.get("cats") or []
    cat_names = [c["name"] for c in cats]

    return render_template("history.html",
                           records=records,
                           cat_names=cat_names,
                           active_filter=cat_filter)


@feeding_bp.route("/dispense", methods=["POST"])
def dispense():
    """Manual dispense via AJAX."""
    config = current_app.config["feeder_config"]
    controller = current_app.config["feeding_controller"]
    logger = current_app.config["feeding_logger"]

    data = request.get_json()
    cat_name = data.get("cat_name")
    cat = config.get_cat(cat_name)

    if not cat:
        return jsonify({"ok": False, "message": f"Cat '{cat_name}' not found."})

    if not controller.can_feed(cat_name):
        return jsonify({"ok": False, "message": f"{cat_name} has reached daily limit."})

    portion = cat["portion_grams"]

    try:
        controller.dispense(portion)
        controller.record_feeding(cat_name, portion)
        logger.log_feeding(cat_name, cat_name, portion)
        daily = controller.get_daily_total(cat_name)
        return jsonify({
            "ok": True,
            "message": f"Dispensed {portion}g for {cat_name}. Daily total: {daily}g."
        })
    except Exception as e:
        return jsonify({"ok": False, "message": f"Hardware error: {e}"})
