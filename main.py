"""Smart Cat Feeder - Entry Point"""

import argparse
from pathlib import Path

from src.recognition.detector import CatDetector
from src.recognition.classifier import CatClassifier
from src.recognition.image_collector import ImageCollector
from src.recognition.trainer import train_classifier
from src.feeder.controller import FeedingController
from src.feeder.logger import FeedingLogger
from src.config.manager import ConfigManager


def run(config_path: str):
    """Main loop: detect cat -> identify -> weigh -> dispense -> verify."""
    config = ConfigManager(config_path)
    detector = CatDetector(config)
    classifier = CatClassifier(config)
    feeder = FeedingController(config)
    logger = FeedingLogger()

    from src.feeder.weight_logger import WeightLogger
    from src.hardware.weight_sensor import BowlScale, PlatformScale, HopperScale

    weight_logger = WeightLogger()
    bowl_scale = BowlScale(config)
    platform_scale = PlatformScale(config)
    hopper_scale = HopperScale(config)

    print("Smart Cat Feeder started. Waiting for cats...")

    while True:
        # Check hopper level periodically
        hopper_remaining = hopper_scale.get_food_remaining()
        hopper_pct = hopper_scale.get_level_pct()
        weight_logger.log_hopper_level(hopper_remaining, hopper_pct)
        if hopper_scale.is_low():
            print(f"WARNING: Food supply low ({hopper_pct:.0f}%). Please refill.")
        if hopper_scale.is_empty():
            print("ERROR: Hopper empty. Cannot dispense.")
            continue

        frame = detector.capture_frame()

        cat_detected, bbox = detector.detect_cat(frame)
        if not cat_detected:
            continue

        cat_id, confidence = classifier.identify(frame, bbox)
        if cat_id is None:
            print(f"Unknown cat detected (confidence: {confidence:.2f}). Skipping.")
            continue

        cat_profile = config.get_cat(cat_id)
        portion = cat_profile["portion_grams"]

        # Weigh the cat on the platform
        cat_weight = platform_scale.get_stable_weight_kg()
        if cat_weight is not None:
            weight_logger.log_cat_weight(cat_id, cat_weight)
            print(f"{cat_profile['name']} weighs {cat_weight:.2f} kg")

        if not feeder.can_feed(cat_id):
            print(f"{cat_profile['name']} has reached daily limit. Skipping.")
            continue

        # Dispense food
        print(f"Feeding {cat_profile['name']}: {portion}g")
        feeder.dispense(portion)
        logger.log_feeding(cat_id, cat_profile["name"], portion)

        # Verify consumption via bowl scale (check after a delay)
        import time
        time.sleep(10)
        remaining = bowl_scale.get_food_weight()
        consumed = bowl_scale.get_consumed(portion)
        weight_logger.log_consumption(cat_id, portion, consumed, remaining)
        print(f"  Bowl check: dispensed {portion}g, consumed {consumed:.1f}g, remaining {remaining:.1f}g")


def register(config_path: str, name: str, portion: int):
    """Register a new cat and guide user through image upload."""
    config = ConfigManager(config_path)
    config.add_cat(name, portion)
    print(f"\nRegistered cat '{name}' with portion {portion}g.")
    print(f"Next step: upload photos of '{name}' using one of these commands:\n")
    print(f"  python main.py upload --name \"{name}\" --images photo1.jpg photo2.jpg ...")
    print(f"  python main.py upload --name \"{name}\" --folder /path/to/cat/photos")
    print(f"  python main.py capture --name \"{name}\"")
    print(f"\nNeed at least {ImageCollector.MIN_IMAGES} images, "
          f"{ImageCollector.RECOMMENDED_IMAGES}+ recommended.")


def enroll(config_path: str, name: str):
    """Enroll a cat by computing embeddings from their uploaded photos.

    This is run after training and after uploading photos. No retraining needed
    when adding new cats — just upload photos and enroll.
    """
    config = ConfigManager(config_path)
    classifier = CatClassifier(config)

    img_dir = Path("data/cat_profiles") / name.lower()
    if not img_dir.exists():
        print(f"No images found for '{name}'. Upload photos first.")
        return

    count = classifier.enroll(name, str(img_dir))
    if count > 0:
        print(f"'{name}' is ready! The feeder will now recognize this cat.")


def upload_images(name: str, image_paths: list[str] = None, folder: str = None):
    """Upload cat photos from files or a folder."""
    collector = ImageCollector(name)

    if folder:
        collector.upload_from_folder(folder)
    elif image_paths:
        collector.upload_images(image_paths)
    else:
        print("Error: Provide --images or --folder.")
        return

    print(f"\n{collector.status()}")
    _prompt_train_if_ready()


def capture_images(config_path: str, name: str, num_photos: int):
    """Capture cat photos from camera."""
    config = ConfigManager(config_path)
    cam_cfg = config.get("camera")

    collector = ImageCollector(name)
    collector.capture_from_camera(device_id=cam_cfg["device_id"], num_photos=num_photos)

    print(f"\n{collector.status()}")
    _prompt_train_if_ready()


def show_status():
    """Show image collection status for all registered cats."""
    profiles_dir = Path("data/cat_profiles")
    if not profiles_dir.exists() or not any(profiles_dir.iterdir()):
        print("No cats registered yet. Use: python main.py register --name <name>")
        return

    print("Cat image status:\n")
    for cat_dir in sorted(profiles_dir.iterdir()):
        if cat_dir.is_dir():
            collector = ImageCollector(cat_dir.name)
            print(f"  {collector.status()}")

    print(f"\nTo train the model: python main.py train")
    print(f"To enroll a cat:    python main.py enroll --name <cat_name>")


def train(epochs: int, batch_size: int, lr: float):
    """Train the cat classifier on collected images."""
    train_classifier(epochs=epochs, batch_size=batch_size, lr=lr)


def _prompt_train_if_ready():
    """Hint to train if enough images exist for at least 2 cats."""
    profiles_dir = Path("data/cat_profiles")
    ready_cats = 0
    for cat_dir in profiles_dir.iterdir():
        if cat_dir.is_dir():
            count = sum(1 for f in cat_dir.iterdir()
                        if f.suffix.lower() in ImageCollector.SUPPORTED_FORMATS)
            if count >= ImageCollector.MIN_IMAGES:
                ready_cats += 1

    if ready_cats >= 2:
        print("\nYou have enough images for training! Run:")
        print("  python main.py train")
        print("Then enroll each cat:")
        print("  python main.py enroll --name <cat_name>")


def main():
    parser = argparse.ArgumentParser(description="Smart Cat Feeder")
    parser.add_argument("--config", default="config.yaml", help="Config file path")
    subparsers = parser.add_subparsers(dest="command")

    # Run
    subparsers.add_parser("run", help="Start the feeder")

    # Register
    reg = subparsers.add_parser("register", help="Register a new cat")
    reg.add_argument("--name", required=True, help="Cat name")
    reg.add_argument("--portion", type=int, default=25, help="Portion in grams")

    # Upload images
    up = subparsers.add_parser("upload", help="Upload cat photos for training")
    up.add_argument("--name", required=True, help="Cat name")
    up.add_argument("--images", nargs="+", help="Image file paths")
    up.add_argument("--folder", help="Folder containing images")

    # Camera capture
    cap = subparsers.add_parser("capture", help="Capture cat photos from camera")
    cap.add_argument("--name", required=True, help="Cat name")
    cap.add_argument("--num", type=int, default=20, help="Number of photos to take")

    # Enroll
    enr = subparsers.add_parser("enroll", help="Enroll a cat (compute embeddings from photos)")
    enr.add_argument("--name", required=True, help="Cat name")

    # Status
    subparsers.add_parser("status", help="Show image collection status for all cats")

    # Train
    tr = subparsers.add_parser("train", help="Train the cat classifier model")
    tr.add_argument("--epochs", type=int, default=20, help="Training epochs")
    tr.add_argument("--batch-size", type=int, default=16, help="Batch size")
    tr.add_argument("--lr", type=float, default=1e-4, help="Learning rate")

    args = parser.parse_args()

    if args.command == "run":
        run(args.config)
    elif args.command == "register":
        register(args.config, args.name, args.portion)
    elif args.command == "enroll":
        enroll(args.config, args.name)
    elif args.command == "upload":
        upload_images(args.name, args.images, args.folder)
    elif args.command == "capture":
        capture_images(args.config, args.name, args.num)
    elif args.command == "status":
        show_status()
    elif args.command == "train":
        train(args.epochs, args.batch_size, args.lr)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
