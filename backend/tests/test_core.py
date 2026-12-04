from app.ocr.validation import validate_registration
from app.detection.tracker import VehicleTracker
from app.services.result_aggregator import ResultAggregator
from app.services.recognition_service import contains
from app.services.recognition_service import RecognitionService
from app.ocr.preprocessing import enhance_plate, image_quality
from app.services.camera_service import decode_frame
from app.utils.metrics import character_accuracy, detection_precision_recall, exact_plate_accuracy, runtime_metrics
from types import SimpleNamespace
import numpy as np
import pytest

def test_indian_registration_examples():
    for plate in ["TS09AB1234","TG09AB1234","AP39CD5678","KA03MN1234","MH12DE1433"]:
        text, valid=validate_registration(plate)
        assert text==plate and valid

def test_registration_normalization_without_guessing():
    assert validate_registration("ts 09-ab 1234")==("TS09AB1234",True)
    assert validate_registration("TS09O81234")[1] is False

def test_tracker_keeps_id_for_overlapping_repeated_detection():
    tracker=VehicleTracker()
    d=[{"bbox":[0,0,100,80],"confidence":.9,"label":"car"}]
    first=tracker.update(d)[0]["track_id"]
    next_frame=tracker.update([{"bbox":[5,2,105,82],"confidence":.88,"label":"car"}])[0]["track_id"]
    assert first==next_frame

def test_tracker_tracks_multiple_and_expires_missing():
    tracker=VehicleTracker(max_age=1)
    a=tracker.update([{"bbox":[0,0,50,40],"confidence":.9,"label":"car"},{"bbox":[100,0,160,60],"confidence":.8,"label":"bus"}])
    assert len(a)==2
    assert len(tracker.update([]))==0
    tracker.update([])
    assert not tracker.tracks

def test_plate_association_uses_containment():
    assert contains([0,0,100,100],[30,70,70,90])==1
    assert contains([0,0,50,50],[60,60,80,80])==0

def test_temporal_vote_prefers_repeatable_valid_plate():
    agg=ResultAggregator(); track={"track_id":1,"label":"car","confidence":.9}
    for text in ["TS09AB1234","TS09AB1234","TS09AB1234"]:
        record=agg.upsert_vehicle(track,"session",{"confidence":.9},[{"text":text,"confidence":.75}],.45)
    assert record["plate_text"]=="TS09AB1234" and record["status"]=="recognized"

def test_single_ocr_vote_is_not_final_verified_result():
    agg=ResultAggregator(); track={"track_id":4,"label":"car","confidence":.9}
    record=agg.upsert_vehicle(track,"session",{"confidence":.9},[{"text":"TS09AB1234","confidence":.9}],.45)
    assert record["plate_text"]=="TS09AB1234" and record["status"]=="low_confidence"

def test_multi_vehicle_processing_keeps_each_plate_separate():
    cfg=SimpleNamespace(vehicle_model_path="",plate_model_path="",vehicle_confidence=.3,plate_confidence=.3,ocr_confidence=.45,process_every_n_frames=1,ocr_every_n_frames=1,tracker_max_age=30,inference_device="cpu",store_images=False)
    svc=RecognitionService(cfg); svc.start("test-session")
    svc.vehicle.detect=lambda frame:[{"bbox":[0,0,100,100],"confidence":.9,"class_id":2,"label":"car"},{"bbox":[130,0,240,100],"confidence":.88,"class_id":2,"label":"car"}]
    svc.plate.detect=lambda frame:[{"bbox":[25,70,70,90],"confidence":.91},{"bbox":[160,70,205,90],"confidence":.86}]
    svc.ocr.read=lambda image:[{"text":"TS09AB1234","confidence":.9}]
    result=svc.process(np.zeros((120,260,3),dtype=np.uint8))
    assert len(result["active_vehicles"])==2 and len(result["plates"])==2
    assert [x["track_id"] for x in result["plates"]]==[1,2]

def test_empty_frame_has_no_fabricated_detections():
    cfg=SimpleNamespace(vehicle_model_path="",plate_model_path="",vehicle_confidence=.3,plate_confidence=.3,ocr_confidence=.45,process_every_n_frames=1,ocr_every_n_frames=1,tracker_max_age=30,inference_device="cpu",store_images=False)
    svc=RecognitionService(cfg); svc.start("empty-session"); svc.vehicle.detect=lambda frame:[]
    result=svc.process(np.zeros((40,60,3),dtype=np.uint8))
    assert result["active_vehicles"]==[] and result["vehicles"]==[] and result["plates"]==[]

def test_invalid_camera_frame_is_rejected():
    with pytest.raises(Exception): decode_frame("not-base64")

def test_preprocessing_handles_blurry_dim_crop():
    crop=np.full((24,80,3),25,dtype=np.uint8)
    enhanced=enhance_plate(crop)
    assert enhanced.ndim==3 and enhanced.shape[0]>=64
    assert image_quality(crop)["usable"]

def test_evaluation_metric_helpers():
    assert detection_precision_recall(8,2,2)=={"precision":.8,"recall":.8}
    assert character_accuracy("TS09AB1234","TS09AB1235")==.9
    assert exact_plate_accuracy(["TS09AB1234"],["TS09AB1234","AP39CD5678"])==.5
    assert runtime_metrics([100,200])["fps"]==pytest.approx(6.6667,rel=1e-3)
