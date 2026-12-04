"""Streamlit dashboard for the SmartVision ANPR recognition pipeline.

Run from the project root with: python -m streamlit run streamlit_app.py
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

import cv2
import numpy as np
import streamlit as st
from sqlalchemy import select

from app.config import get_settings
from app.database.db import Base, SessionLocal, engine
from app.database.models import VehicleRecord
from app.services.recognition_service import RecognitionService

st.set_page_config(page_title="SmartVision ANPR", page_icon="🚘", layout="wide")
st.title("SmartVision ANPR")
st.caption("Vehicle detection and number plate recognition")

settings = get_settings()
Base.metadata.create_all(engine)


def make_service() -> RecognitionService:
    service = RecognitionService(settings)
    # Streamlit processes one newly captured still at a time.
    service.settings.process_every_n_frames = 1
    service.settings.ocr_every_n_frames = 1
    return service


def persist_session(service: RecognitionService) -> None:
    if not service.session_id:
        return
    with SessionLocal() as db:
        for item in service.aggregator.records.values():
            row = db.scalar(
                select(VehicleRecord).where(
                    VehicleRecord.session_id == item["session_id"],
                    VehicleRecord.track_id == item["track_id"],
                )
            )
            if row is None:
                row = VehicleRecord(
                    session_id=item["session_id"],
                    track_id=item["track_id"],
                    vehicle_type=item["vehicle_type"],
                    vehicle_confidence=item["vehicle_confidence"],
                    first_seen=datetime.fromisoformat(item["first_seen"]),
                )
                db.add(row)
            row.vehicle_type = item["vehicle_type"]
            row.vehicle_confidence = item["vehicle_confidence"]
            row.plate_confidence = item.get("plate_confidence")
            row.plate_text = item.get("plate_text")
            row.ocr_confidence = item.get("ocr_confidence")
            row.status = item.get("status", "plate_not_found")
            row.updated_at = datetime.now(timezone.utc)
            row.plate_image = item.get("plate_image") if settings.store_images else None
        db.commit()


def csv_bytes(rows: list[dict]) -> bytes:
    fields = [
        "session_id", "track_id", "vehicle_type", "plate_text",
        "vehicle_confidence", "plate_confidence", "ocr_confidence",
        "status", "first_seen", "updated_at",
    ]
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    writer.writerows({key: row.get(key) for key in fields} for row in rows)
    return output.getvalue().encode("utf-8-sig")


def annotated_frame(frame: np.ndarray, result: dict) -> np.ndarray:
    image = frame.copy()
    for vehicle in result.get("active_vehicles", []):
        x1, y1, x2, y2 = vehicle["bbox"]
        label = f"{vehicle['label']} #{vehicle['track_id']} {vehicle['confidence']:.0%}"
        cv2.rectangle(image, (x1, y1), (x2, y2), (255, 150, 55), 2)
        cv2.putText(image, label, (x1, max(18, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 210, 150), 2)
    for plate in result.get("plates", []):
        x1, y1, x2, y2 = plate["bbox"]
        cv2.rectangle(image, (x1, y1), (x2, y2), (70, 220, 165), 2)
        cv2.putText(image, f"Plate #{plate['track_id']} {plate['confidence']:.0%}", (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 255, 195), 2)
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


if "anpr_service" not in st.session_state:
    st.session_state.anpr_service = make_service()
if "last_capture_hash" not in st.session_state:
    st.session_state.last_capture_hash = None
if "last_preview" not in st.session_state:
    st.session_state.last_preview = None
service: RecognitionService = st.session_state.anpr_service

with st.sidebar:
    st.header("Detection settings")
    vehicle_threshold = st.slider("Vehicle confidence", 0.05, 0.95, float(settings.vehicle_confidence), 0.05)
    plate_threshold = st.slider("Plate confidence", 0.05, 0.95, float(settings.plate_confidence), 0.05)
    ocr_threshold = st.slider("OCR confidence", 0.05, 0.99, float(settings.ocr_confidence), 0.05)
    service.vehicle.confidence = vehicle_threshold
    service.plate.confidence = plate_threshold
    settings.ocr_confidence = ocr_threshold

    if not service.running:
        if st.button("Start session", type="primary", use_container_width=True):
            service.start(str(uuid.uuid4()))
            st.session_state.last_capture_hash = None
            st.session_state.last_preview = None
            st.rerun()
    else:
        st.success(f"Session active · {service.session_id[:8]}")
        if st.button("Stop session", use_container_width=True):
            persist_session(service)
            service.stop()
            st.rerun()

status = service.status()
with st.sidebar:
    st.divider()
    st.subheader("Model readiness")
    st.write(f"Vehicle model: {'Ready' if status['vehicle_model_ready'] else 'Loads on first frame'}")
    st.write(f"Plate model: {'Ready' if status['plate_model_ready'] else 'Weights required'}")
    st.write(f"OCR engine: {'Ready' if status['ocr_ready'] else 'Loads when a plate is found'}")
    if not status["plate_model_ready"]:
        st.info("Add a dedicated plate model at models/plate_detector.pt. See docs/MODELS.md.")

if not service.running:
    st.info("Start a session, then use Capture frame below. Streamlit's camera input captures still images; use the React dashboard for continuous live video.")
else:
    captured = st.camera_input("Capture frame from your camera", key="camera_capture")
    if captured is not None:
        payload = captured.getvalue()
        fingerprint = hashlib.sha256(payload).hexdigest()
        if fingerprint != st.session_state.last_capture_hash:
            st.session_state.last_capture_hash = fingerprint
            frame = cv2.imdecode(np.frombuffer(payload, dtype=np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                st.error("The captured image could not be decoded. Please capture another frame.")
            else:
                with st.spinner("Processing captured frame…"):
                    result = service.process(frame)
                    persist_session(service)
                st.session_state.last_preview = annotated_frame(frame, result)
        else:
            st.caption("Capture a new frame to process another observation.")
    if st.session_state.last_preview is not None:
        st.image(st.session_state.last_preview, caption="Latest processed camera frame", use_container_width=True)

records = list(service.aggregator.records.values())
recognized = sum(row.get("status") == "recognized" for row in records)
plate_count = sum(row.get("plate_confidence") is not None for row in records)
counts = [len(records), plate_count, recognized, sum(row.get("status") != "recognized" for row in records)]
labels = ["Vehicles", "Plates found", "Recognized", "Manual review / pending"]
cols = st.columns(4)
for col, label, value in zip(cols, labels, counts):
    col.metric(label, value)

st.subheader("Session detections")
if records:
    st.dataframe(
        [
            {
                "Vehicle ID": row["track_id"],
                "Vehicle type": row["vehicle_type"],
                "Registration": row.get("plate_text") or "Not recognized",
                "Vehicle confidence": row.get("vehicle_confidence"),
                "Plate confidence": row.get("plate_confidence"),
                "OCR confidence": row.get("ocr_confidence"),
                "Status": row.get("status"),
                "First detected": row.get("first_seen"),
            }
            for row in records
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.download_button("Export session CSV", csv_bytes(records), "smartvision-session.csv", "text/csv")
    for row in records:
        with st.expander(f"Vehicle #{row['track_id']} · {row.get('plate_text') or 'No plate recognized'}"):
            st.write(f"Type: {row['vehicle_type']}")
            st.write(f"Status: {row.get('status', 'pending')}")
            st.write(f"Vehicle confidence: {row.get('vehicle_confidence', 0):.1%}")
            st.write(f"Plate confidence: {row.get('plate_confidence') or 0:.1%}")
            st.write(f"OCR confidence: {row.get('ocr_confidence') or 0:.1%}")
            if row.get("plate_image"):
                st.image(base64.b64decode(row["plate_image"].split(",", 1)[-1]), caption="Plate crop")
else:
    st.caption("No vehicles processed in this session yet.")
