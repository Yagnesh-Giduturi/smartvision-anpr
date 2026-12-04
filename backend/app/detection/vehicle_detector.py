from pathlib import Path
import os
import cv2

VEHICLE_NAMES = {"car", "motorcycle", "bus", "truck", "van", "auto-rickshaw", "autorickshaw"}

class VehicleDetector:
    def __init__(self, model_path: str, confidence: float = .35, device: str | None = None):
        self.model_path, self.confidence, self.device = model_path, confidence, None if device in (None, "auto") else device
        self.model = None; self.load_attempted = False
        self.error: str | None = None

    def load(self):
        if self.load_attempted: return self.model is not None
        self.load_attempted = True
        try:
            cache=Path(os.getenv("SMARTVISION_CACHE_DIR", "/tmp/smartvision-cache" if os.getenv("VERCEL") else str(Path(__file__).resolve().parents[3]/"models"/".ultralytics")))
            cache.mkdir(parents=True,exist_ok=True)
            os.environ.setdefault("YOLO_CONFIG_DIR",str(cache))
            from ultralytics import YOLO
            self.model = YOLO(self.model_path)
            return True
        except Exception as exc:
            self.error = str(exc)
            return False

    @property
    def ready(self): return self.model is not None

    def detect(self, frame):
        if self.model is None and not self.load():
            return []
        result = self.model.predict(frame, conf=self.confidence, device=self.device, verbose=False)[0]
        names = result.names
        detections = []
        for box in result.boxes:
            cls_id = int(box.cls.item()); name = str(names[cls_id]).lower()
            if name not in VEHICLE_NAMES: continue
            x1, y1, x2, y2 = (int(v) for v in box.xyxy[0].tolist())
            detections.append({"bbox": [x1, y1, x2, y2], "confidence": float(box.conf.item()), "class_id": cls_id, "label": name})
        return detections
