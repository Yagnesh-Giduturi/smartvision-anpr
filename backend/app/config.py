from functools import lru_cache
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_env: str = "development"
    database_path: str = "/tmp/smartvision.sqlite3" if os.getenv("VERCEL") else str(ROOT / "data" / "smartvision.sqlite3")
    vehicle_model_path: str = str(ROOT / "models" / "yolo11n.pt")
    plate_model_path: str = str(ROOT / "models" / "plate_detector.pt")
    vehicle_confidence: float = 0.35
    plate_confidence: float = 0.35
    ocr_confidence: float = 0.45
    process_every_n_frames: int = 2
    ocr_every_n_frames: int = 8
    tracker_max_age: int = 30
    inference_device: str = "auto"
    store_images: bool = False
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()
