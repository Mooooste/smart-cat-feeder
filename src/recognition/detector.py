"""Cat detection using YOLOv8 - detects if a cat is present in frame."""

import cv2
import numpy as np
from ultralytics import YOLO


class CatDetector:
    YOLO_CAT_CLASS_ID = 15  # COCO class ID for "cat"

    def __init__(self, config):
        self.config = config
        cam_cfg = config.get("camera")
        self.cap = cv2.VideoCapture(cam_cfg["device_id"])
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, cam_cfg["resolution"][0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cam_cfg["resolution"][1])
        self.yolo = YOLO("yolov8n.pt")

    def capture_frame(self) -> np.ndarray:
        ret, frame = self.cap.read()
        if not ret:
            raise RuntimeError("Failed to capture frame from camera")
        return frame

    def detect_cat(self, frame: np.ndarray) -> tuple[bool, list | None]:
        """Detect if a cat is in the frame. Returns (detected, bbox)."""
        results = self.yolo(frame, verbose=False)[0]

        for box in results.boxes:
            if int(box.cls[0]) == self.YOLO_CAT_CLASS_ID:
                conf = float(box.conf[0])
                if conf > 0.5:
                    bbox = box.xyxy[0].cpu().numpy().tolist()
                    return True, bbox

        return False, None

    def release(self):
        self.cap.release()
