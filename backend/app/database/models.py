from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database.db import Base

def utcnow(): return datetime.now(timezone.utc)

class VehicleRecord(Base):
    __tablename__ = "vehicle_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[str] = mapped_column(String(36), index=True)
    track_id: Mapped[int] = mapped_column(Integer)
    vehicle_type: Mapped[str] = mapped_column(String(40))
    vehicle_confidence: Mapped[float] = mapped_column(Float)
    plate_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    plate_text: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(48), default="plate_detector_unavailable")
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    plate_image: Mapped[str | None] = mapped_column(Text, nullable=True)
