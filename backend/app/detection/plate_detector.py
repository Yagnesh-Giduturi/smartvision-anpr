from pathlib import Path
import os

class PlateDetector:
    """Independent plate detector. Never treats vehicle detections as plate detections."""
    def __init__(self, model_path: str, confidence: float = .35, device: str | None = None):
        self.model_path, self.confidence, self.device = model_path, confidence, None if device in (None, "auto") else device
        self.model = None; self.error = None

    def load(self):
        if not Path(self.model_path).is_file():
            self.error = f"Dedicated plate model missing: {self.model_path}"
            return False
        try:
            cache=Path(os.getenv("SMARTVISION_CACHE_DIR", "/tmp/smartvision-cache" if os.getenv("VERCEL") else str(Path(__file__).resolve().parents[3]/"models"/".ultralytics")))
            cache.mkdir(parents=True,exist_ok=True)
            os.environ.setdefault("YOLO_CONFIG_DIR",str(cache))
            from ultralytics import YOLO
            self.model = YOLO(self.model_path); return True
        except Exception as exc:
            self.error = str(exc); return False

    @property
    def ready(self): return self.model is not None

    @property
    def configured(self): return Path(self.model_path).is_file()

    def detect(self, frame):
        if self.model is None and not self.load(): return []
        result = self.model.predict(frame, conf=self.confidence, device=self.device, verbose=False)[0]
        return [{"bbox": [int(v) for v in box.xyxy[0].tolist()], "confidence": float(box.conf.item())} for box in result.boxes]
