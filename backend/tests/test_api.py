import os
os.environ.setdefault("DATABASE_PATH",":memory:")

from fastapi.testclient import TestClient
import app.main as main

def test_health_and_config_routes():
    with TestClient(main.app) as client:
        health=client.get("/api/health")
        assert health.status_code==200
        assert "plate_model_ready" in health.json()
        config=client.get("/api/config")
        assert config.status_code==200 and config.json()["vehicle_confidence"]>0

def test_session_lifecycle_and_invalid_frame():
    with TestClient(main.app) as client:
        started=client.post("/api/camera/start")
        assert started.status_code==200 and started.json()["session_id"]
        assert client.post("/api/frame",json={"image":"bad"}).status_code==400
        stopped=client.post("/api/camera/stop")
        assert stopped.status_code==200 and stopped.json()["stopped"] is True

def test_camera_list_and_websocket_contract(monkeypatch):
    monkeypatch.setattr(main,"discover_cameras",lambda:[{"index":0,"label":"Test Camera"}])
    with TestClient(main.app) as client:
        assert client.get("/api/cameras").json()["cameras"][0]["index"]==0
        with client.websocket_connect("/ws/detections") as ws:
            snapshot=ws.receive_json()
            assert snapshot["type"]=="snapshot"

def test_csv_export_route():
    with TestClient(main.app) as client:
        response=client.get("/api/export/csv")
        assert response.status_code==200
        assert "text/csv" in response.headers["content-type"]
        assert "plate_text" in response.text
