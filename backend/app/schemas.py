from pydantic import BaseModel, Field
from typing import Optional

class DetectionConfig(BaseModel):
    vehicle_confidence: float = Field(ge=0.05, le=0.95)
    plate_confidence: float = Field(ge=0.05, le=0.95)
    ocr_confidence: float = Field(ge=0.05, le=0.99)
    process_every_n_frames: int = Field(ge=1, le=30)
    ocr_every_n_frames: int = Field(ge=1, le=120)

class FrameRequest(BaseModel):
    image: str

class DetectionRecord(BaseModel):
    track_id: int
    vehicle_type: str
    vehicle_confidence: float
    plate_confidence: Optional[float] = None
    plate_text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    status: str = "plate_detector_unavailable"
    first_seen: str
    updated_at: str
    plate_image: Optional[str] = None
