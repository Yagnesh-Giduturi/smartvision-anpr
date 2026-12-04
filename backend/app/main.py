import asyncio, csv, io, uuid, logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select
from app.config import get_settings
from app.database.db import Base, engine, SessionLocal
from app.database.models import VehicleRecord
from app.schemas import DetectionConfig, FrameRequest
from app.services.camera_service import decode_frame, discover_cameras
from app.services.recognition_service import RecognitionService

settings=get_settings(); service=RecognitionService(settings); sockets=set(); session_lock=asyncio.Lock()
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger=logging.getLogger("smartvision")

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
    service.stop()

app=FastAPI(title="SmartVision ANPR",version="1.0.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origin_list,allow_credentials=True,allow_methods=["*"],allow_headers=["*"])

async def broadcast(message):
    dead=[]
    for ws in list(sockets):
        try: await ws.send_json(message)
        except Exception: dead.append(ws)
    for ws in dead: sockets.discard(ws)

def persist_records():
    with SessionLocal() as db:
        for item in service.aggregator.records.values():
            row=db.scalar(select(VehicleRecord).where(VehicleRecord.session_id==item["session_id"],VehicleRecord.track_id==item["track_id"]))
            if row is None:
                row=VehicleRecord(session_id=item["session_id"],track_id=item["track_id"],vehicle_type=item["vehicle_type"],vehicle_confidence=item["vehicle_confidence"],first_seen=datetime.fromisoformat(item["first_seen"]))
                db.add(row)
            row.vehicle_type=item["vehicle_type"]; row.vehicle_confidence=item["vehicle_confidence"]; row.plate_confidence=item.get("plate_confidence"); row.plate_text=item.get("plate_text"); row.ocr_confidence=item.get("ocr_confidence"); row.status=item.get("status","plate_not_found"); row.updated_at=datetime.now(timezone.utc)
            row.plate_image=item.get("plate_image") if settings.store_images else None
        db.commit()

@app.get("/api/status")
@app.get("/api/health")
async def get_status(): return {**service.status(),"session_id":service.session_id}

@app.get("/api/cameras")
async def list_cameras():
    return {"cameras":await run_in_threadpool(discover_cameras),"browser_camera_access":True,"note":"The frontend uses browser camera permissions and device selection."}

@app.get("/api/config")
async def get_config(): return {"vehicle_confidence":settings.vehicle_confidence,"plate_confidence":settings.plate_confidence,"ocr_confidence":settings.ocr_confidence,"process_every_n_frames":settings.process_every_n_frames,"ocr_every_n_frames":settings.ocr_every_n_frames}

@app.put("/api/config")
async def update_config(config:DetectionConfig):
    settings.vehicle_confidence=config.vehicle_confidence; settings.plate_confidence=config.plate_confidence; settings.ocr_confidence=config.ocr_confidence
    settings.process_every_n_frames=config.process_every_n_frames; settings.ocr_every_n_frames=config.ocr_every_n_frames
    service.vehicle.confidence=settings.vehicle_confidence; service.plate.confidence=settings.plate_confidence
    return await get_config()

@app.post("/api/session/start")
@app.post("/api/camera/start")
async def start_session():
    async with session_lock:
        if service.running: return {"session_id":service.session_id,"already_running":True}
        session_id=str(uuid.uuid4()); service.start(session_id)
        return {"session_id":session_id,"already_running":False}

@app.post("/api/session/stop")
@app.post("/api/camera/stop")
async def stop_session():
    persist_records(); session_id=service.session_id; service.stop()
    return {"stopped":True,"session_id":session_id,"records":len(service.aggregator.records)}

@app.post("/api/frame")
async def process_frame(payload:FrameRequest):
    if not service.running: raise HTTPException(409,"Start a camera session before sending frames")
    try: frame=decode_frame(payload.image)
    except Exception as exc: raise HTTPException(400,str(exc)) from exc
    result=await run_in_threadpool(service.process,frame)
    persist_records()
    await broadcast(result)
    return result

@app.get("/api/results")
@app.get("/api/detections")
async def get_results(): return {"session_id":service.session_id,"vehicles":list(service.aggregator.records.values()),"stats":stats_for(list(service.aggregator.records.values()))}

@app.get("/api/statistics")
async def get_statistics(): return {**stats_for(list(service.aggregator.records.values())),"processing_fps":service.status()["processing_fps"],"average_latency_ms":service.status()["average_latency_ms"]}

def stats_for(rows):
    return {"vehicles":len(rows),"plates":sum(1 for r in rows if r.get("plate_confidence") is not None),"recognized":sum(1 for r in rows if r.get("status")=="recognized"),"unrecognized":sum(1 for r in rows if r.get("status")!="recognized"),"cars":sum(1 for r in rows if r.get("vehicle_type")=="car"),"bikes":sum(1 for r in rows if r.get("vehicle_type")=="motorcycle"),"buses":sum(1 for r in rows if r.get("vehicle_type")=="bus"),"trucks":sum(1 for r in rows if r.get("vehicle_type")=="truck")}

@app.get("/api/history")
async def history(search:str|None=None,vehicle_type:str|None=None,status:str|None=None,from_time:datetime|None=None,to_time:datetime|None=None,limit:int=500):
    with SessionLocal() as db:
        stmt=select(VehicleRecord).order_by(VehicleRecord.first_seen.desc()).limit(min(max(limit,1),2000))
        if search: stmt=stmt.where(VehicleRecord.plate_text.ilike(f"%{search}%"))
        if vehicle_type: stmt=stmt.where(VehicleRecord.vehicle_type==vehicle_type)
        if status: stmt=stmt.where(VehicleRecord.status==status)
        if from_time: stmt=stmt.where(VehicleRecord.first_seen>=from_time)
        if to_time: stmt=stmt.where(VehicleRecord.first_seen<=to_time)
        return {"vehicles":[serialize(r) for r in db.scalars(stmt).all()]}

def serialize(row):
    return {"track_id":row.track_id,"session_id":row.session_id,"vehicle_type":row.vehicle_type,"vehicle_confidence":row.vehicle_confidence,"plate_confidence":row.plate_confidence,"plate_text":row.plate_text,"ocr_confidence":row.ocr_confidence,"status":row.status,"first_seen":row.first_seen.isoformat() if row.first_seen else None,"updated_at":row.updated_at.isoformat() if row.updated_at else None,"plate_image":row.plate_image}

@app.get("/api/vehicles/{track_id}")
@app.get("/api/detections/{track_id}")
async def vehicle_detail(track_id:int,session_id:str|None=None):
    live=service.aggregator.records.get(track_id)
    if live and (session_id is None or live["session_id"]==session_id): return live
    with SessionLocal() as db:
        stmt=select(VehicleRecord).where(VehicleRecord.track_id==track_id)
        if session_id: stmt=stmt.where(VehicleRecord.session_id==session_id)
        row=db.scalar(stmt.order_by(VehicleRecord.first_seen.desc()))
        if not row: raise HTTPException(404,"Vehicle record not found")
        return serialize(row)

@app.get("/api/export.csv")
@app.get("/api/export/csv")
async def export_csv(status:str="recognized"):
    with SessionLocal() as db:
        stmt=select(VehicleRecord).order_by(VehicleRecord.first_seen)
        if status!="all": stmt=stmt.where(VehicleRecord.status==status)
        rows=[serialize(r) for r in db.scalars(stmt).all()]
    output=io.StringIO(); fields=["session_id","track_id","vehicle_type","plate_text","vehicle_confidence","plate_confidence","ocr_confidence","status","first_seen","updated_at"]
    writer=csv.DictWriter(output,fieldnames=fields); writer.writeheader(); writer.writerows({k:r.get(k) for k in fields} for r in rows)
    return StreamingResponse(iter([output.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=smartvision-anpr.csv"})

@app.websocket("/ws/detections")
async def detections_ws(ws:WebSocket):
    await ws.accept(); sockets.add(ws)
    try:
        await ws.send_json({"type":"snapshot","session_id":service.session_id,"vehicles":list(service.aggregator.records.values())})
        while True: await ws.receive_text()
    except WebSocketDisconnect: sockets.discard(ws)
