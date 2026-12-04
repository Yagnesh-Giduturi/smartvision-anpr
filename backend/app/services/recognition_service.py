import base64
import cv2
import numpy as np
import time
from collections import deque
from app.detection.vehicle_detector import VehicleDetector
from app.detection.plate_detector import PlateDetector
from app.detection.tracker import VehicleTracker
from app.ocr.ocr_engine import OCREngine
from app.ocr.preprocessing import enhance_plate, adaptive_threshold
from app.ocr.validation import validate_registration
from app.services.result_aggregator import ResultAggregator

def contains(box, inner):
    x1,y1,x2,y2=box; a,b,c,d=inner
    return max(0,min(x2,c)-max(x1,a))*max(0,min(y2,d)-max(y1,b)) / max(1,(c-a)*(d-b))

class RecognitionService:
    def __init__(self, settings):
        self.settings=settings
        self.vehicle=VehicleDetector(settings.vehicle_model_path, settings.vehicle_confidence, settings.inference_device)
        self.plate=PlateDetector(settings.plate_model_path, settings.plate_confidence, settings.inference_device)
        self.ocr=OCREngine(use_easyocr_fallback=True)
        self.tracker=VehicleTracker(settings.tracker_max_age); self.aggregator=ResultAggregator()
        self.session_id=None; self.frame_count=0; self.processed_frames=0; self.started_at=None; self.latencies=deque(maxlen=120)

    @property
    def running(self): return self.session_id is not None
    def start(self, session_id):
        self.session_id=session_id; self.frame_count=0; self.processed_frames=0; self.started_at=time.perf_counter(); self.latencies.clear(); self.tracker.reset(); self.aggregator.reset()
    def stop(self): self.session_id=None
    def status(self):
        durations=list(self.latencies); avg=sum(durations)/len(durations) if durations else 0.0
        return {"vehicle_model_ready":self.vehicle.ready,"vehicle_model_error":self.vehicle.error,"plate_model_configured":self.plate.configured,"plate_model_ready":self.plate.ready,"plate_model_error":self.plate.error,"ocr_ready":self.ocr.ready,"device":self.settings.inference_device,"processing_fps":(len(durations)/sum(durations) if durations and sum(durations)>0 else 0.0),"average_latency_ms":avg*1000,"running":self.running}

    def process(self, frame):
        started=time.perf_counter()
        self.frame_count+=1
        if self.frame_count % self.settings.process_every_n_frames:
            return {"session_id":self.session_id,"frame_skipped":True,"vehicles":list(self.aggregator.records.values()),"metrics":self.status()}
        dets=self.vehicle.detect(frame); tracks=self.tracker.update(dets,frame); plates=self.plate.detect(frame) if tracks else []
        self.processed_frames+=1; fresh=set()
        # Resolve overlaps globally so one plate cannot be claimed by two vehicles.
        pairings=[]
        for track in tracks:
            for p_idx,p in enumerate(plates):
                overlap=contains(track["bbox"],p["bbox"])
                if overlap>=.5: pairings.append((overlap*p["confidence"],track["track_id"],p_idx))
        assigned={}; used_plates=set()
        for _,tid,p_idx in sorted(pairings,reverse=True):
            if tid not in assigned and p_idx not in used_plates:
                assigned[tid]=plates[p_idx]; used_plates.add(p_idx)
        frame_plates=[]; vehicle_images={}
        for track in tracks:
            tid=track["track_id"]; fresh.add(tid)
            plate=assigned.get(tid)
            ocr_items=[]
            if plate:
                x1,y1,x2,y2=plate["bbox"]; h,w=frame.shape[:2]
                crop=frame[max(0,y1):min(h,y2),max(0,x1):min(w,x2)]
                if crop.size:
                    ok,encoded=cv2.imencode(".jpg",crop)
                    if ok: plate={**plate,"image":"data:image/jpeg;base64,"+base64.b64encode(encoded).decode("ascii")}
                    if self.processed_frames % self.settings.ocr_every_n_frames==0:
                        enhanced=enhance_plate(crop); ocr_items=self.ocr.read(enhanced)
                        if not any(validate_registration(x["text"])[1] and x["confidence"]>=self.settings.ocr_confidence for x in ocr_items):
                            ocr_items.extend(self.ocr.read(adaptive_threshold(enhanced)))
            record=self.aggregator.upsert_vehicle(track,self.session_id,plate,ocr_items,self.settings.ocr_confidence)
            if not plate and not self.plate.ready:
                record["status"]="plate_detector_unavailable"
            x1,y1,x2,y2=track["bbox"]; h,w=frame.shape[:2]
            vehicle_crop=frame[max(0,y1):min(h,y2),max(0,x1):min(w,x2)]
            if vehicle_crop.size:
                thumb=cv2.resize(vehicle_crop,(min(320,vehicle_crop.shape[1]),max(1,int(vehicle_crop.shape[0]*min(320,vehicle_crop.shape[1])/vehicle_crop.shape[1]))))
                ok,encoded=cv2.imencode(".jpg",thumb,[cv2.IMWRITE_JPEG_QUALITY,72])
                if ok: vehicle_images[tid]="data:image/jpeg;base64,"+base64.b64encode(encoded).decode("ascii")
            if plate:
                frame_plates.append({"bbox":plate["bbox"],"confidence":plate["confidence"],"track_id":tid})
                if self.settings.store_images and "image" in plate: record["plate_image"]=plate["image"]
        records=[]
        for item in self.aggregator.records.values():
            records.append({**item,"vehicle_image":vehicle_images.get(item["track_id"]),"plate_image":item.get("plate_image")})
        self.latencies.append(time.perf_counter()-started)
        return {"session_id":self.session_id,"frame_skipped":False,"vehicles":records,"active_vehicles":[{**t,"record":self.aggregator.records.get(t["track_id"])} for t in tracks],"plates":frame_plates,"active_track_ids":sorted(fresh),"plate_model_ready":self.plate.ready,"metrics":self.status()}
