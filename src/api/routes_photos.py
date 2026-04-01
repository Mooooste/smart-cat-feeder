"""Photos blueprint — image upload and enrollment."""

import tempfile
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, send_from_directory
from src.recognition.image_collector import ImageCollector

photos_bp = Blueprint("photos", __name__, url_prefix="/cats/<name>/photos")


@photos_bp.route("/", methods=["GET"])
def index(name):
    config = current_app.config["feeder_config"]
    cat = config.get_cat(name)
    if not cat:
        flash(f"Cat '{name}' not found.", "error")
        return redirect(url_for("dashboard.index"))

    collector = ImageCollector(name)
    image_dir = collector.save_dir
    images = sorted(image_dir.glob("*"))
    images = [f.name for f in images if f.suffix.lower() in collector.SUPPORTED_FORMATS]

    return render_template("upload.html",
                           cat=cat,
                           images=images,
                           image_count=collector.get_image_count(),
                           image_status=collector.status(),
                           image_dir=str(image_dir))


@photos_bp.route("/upload", methods=["POST"])
def upload(name):
    files = request.files.getlist("photos")
    if not files or files[0].filename == "":
        flash("No files selected.", "error")
        return redirect(url_for("photos.index", name=name))

    # Save uploaded files to temp dir, then use ImageCollector
    with tempfile.TemporaryDirectory() as tmp:
        tmp_paths = []
        for f in files:
            tmp_path = Path(tmp) / f.filename
            f.save(str(tmp_path))
            tmp_paths.append(str(tmp_path))

        collector = ImageCollector(name)
        result = collector.upload_images(tmp_paths)

    flash(f"Uploaded {result['saved']} photos. Total: {result['total']}.", "success")
    return redirect(url_for("photos.index", name=name))


@photos_bp.route("/image/<filename>")
def serve_image(name, filename):
    """Serve cat photos from the data directory."""
    collector = ImageCollector(name)
    return send_from_directory(str(collector.save_dir.resolve()), filename)


@photos_bp.route("/enroll", methods=["POST"])
def enroll(name):
    try:
        from src.recognition.classifier import CatClassifier
        config = current_app.config["feeder_config"]
        classifier = CatClassifier(config)

        collector = ImageCollector(name)
        count = classifier.enroll(name, str(collector.save_dir))

        if count > 0:
            flash(f"Enrolled '{name}' with {count} embeddings. Ready for recognition!", "success")
        else:
            flash(f"Could not enroll '{name}'. Check images or train the model first.", "error")
    except Exception as e:
        flash(f"Enrollment failed: {e}", "error")

    return redirect(url_for("photos.index", name=name))
