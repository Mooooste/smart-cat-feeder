"""Image collector - allows users to upload or capture cat photos for training."""

import cv2
import shutil
from pathlib import Path


class ImageCollector:
    SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    MIN_IMAGES = 10
    RECOMMENDED_IMAGES = 50

    def __init__(self, cat_name: str, data_dir: str = "data/cat_profiles"):
        self.cat_name = cat_name
        self.save_dir = Path(data_dir) / cat_name.lower()
        self.save_dir.mkdir(parents=True, exist_ok=True)

    def get_image_count(self) -> int:
        """Return the number of images currently saved for this cat."""
        return sum(1 for f in self.save_dir.iterdir()
                   if f.suffix.lower() in self.SUPPORTED_FORMATS)

    def upload_images(self, image_paths: list[str]) -> dict:
        """Copy user-provided image files into the cat's training folder.

        Returns a summary dict with counts of saved/skipped/failed.
        """
        saved, skipped, failed = 0, 0, 0
        existing = self.get_image_count()

        for path_str in image_paths:
            path = Path(path_str)

            if not path.exists():
                print(f"  [skip] File not found: {path}")
                failed += 1
                continue

            if path.suffix.lower() not in self.SUPPORTED_FORMATS:
                print(f"  [skip] Unsupported format: {path.suffix} ({path.name})")
                skipped += 1
                continue

            # Validate it's a readable image
            img = cv2.imread(str(path))
            if img is None:
                print(f"  [skip] Cannot read image: {path.name}")
                failed += 1
                continue

            dest_name = f"{existing + saved + 1:04d}{path.suffix.lower()}"
            dest = self.save_dir / dest_name
            shutil.copy2(path, dest)
            saved += 1
            print(f"  [saved] {path.name} -> {dest_name}")

        total = existing + saved
        print(f"\nSaved {saved} new images. Total for '{self.cat_name}': {total}")
        if total < self.MIN_IMAGES:
            print(f"  Warning: Need at least {self.MIN_IMAGES} images. "
                  f"Please add {self.MIN_IMAGES - total} more.")
        elif total < self.RECOMMENDED_IMAGES:
            print(f"  Tip: {self.RECOMMENDED_IMAGES}+ images recommended for best accuracy.")

        return {"saved": saved, "skipped": skipped, "failed": failed, "total": total}

    def upload_from_folder(self, folder_path: str) -> dict:
        """Upload all valid images from a folder."""
        folder = Path(folder_path)
        if not folder.is_dir():
            print(f"Error: '{folder_path}' is not a valid folder.")
            return {"saved": 0, "skipped": 0, "failed": 1, "total": self.get_image_count()}

        image_paths = [
            str(f) for f in sorted(folder.iterdir())
            if f.suffix.lower() in self.SUPPORTED_FORMATS
        ]

        if not image_paths:
            print(f"No images found in '{folder_path}'.")
            return {"saved": 0, "skipped": 0, "failed": 0, "total": self.get_image_count()}

        print(f"Found {len(image_paths)} images in '{folder_path}'.")
        return self.upload_images(image_paths)

    def capture_from_camera(self, device_id: int = 0, num_photos: int = 20) -> dict:
        """Interactive camera capture session.

        Opens a live preview window. User presses SPACE to capture, Q to quit.
        """
        cap = cv2.VideoCapture(device_id)
        if not cap.isOpened():
            print("Error: Cannot open camera.")
            return {"saved": 0, "total": self.get_image_count()}

        existing = self.get_image_count()
        saved = 0

        print(f"\nCamera capture for '{self.cat_name}'")
        print(f"  SPACE = take photo | Q = quit")
        print(f"  Target: {num_photos} photos (have {existing} already)\n")

        while saved < num_photos:
            ret, frame = cap.read()
            if not ret:
                break

            display = frame.copy()
            cv2.putText(display, f"Photos: {existing + saved} | SPACE=capture Q=quit",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow(f"Capture - {self.cat_name}", display)

            key = cv2.waitKey(1) & 0xFF
            if key == ord(" "):
                dest = self.save_dir / f"{existing + saved + 1:04d}.jpg"
                cv2.imwrite(str(dest), frame)
                saved += 1
                print(f"  Captured photo {existing + saved}")
            elif key == ord("q"):
                break

        cap.release()
        cv2.destroyAllWindows()

        total = existing + saved
        print(f"\nCaptured {saved} photos. Total for '{self.cat_name}': {total}")
        if total < self.MIN_IMAGES:
            print(f"  Warning: Need at least {self.MIN_IMAGES} images.")

        return {"saved": saved, "total": total}

    def status(self) -> str:
        """Return a status summary for this cat's training images."""
        count = self.get_image_count()
        if count == 0:
            return f"'{self.cat_name}': No images yet"
        elif count < self.MIN_IMAGES:
            return f"'{self.cat_name}': {count} images (need {self.MIN_IMAGES - count} more)"
        elif count < self.RECOMMENDED_IMAGES:
            return f"'{self.cat_name}': {count} images (ok, {self.RECOMMENDED_IMAGES}+ recommended)"
        else:
            return f"'{self.cat_name}': {count} images (ready)"
