from collections import defaultdict
from datetime import datetime, timezone
from app.ocr.validation import validate_registration

class ResultAggregator:
    """Per-session results and temporal OCR voting. Low confidence remains retryable."""
    def __init__(self): self.records={}; self.votes=defaultdict(list)
    def reset(self): self.records.clear(); self.votes.clear()
    def upsert_vehicle(self, track, session_id, plate=None, ocr_candidates=None, ocr_min=.45):
        now=datetime.now(timezone.utc).isoformat(); tid=track["track_id"]
        record=self.records.get(tid,{"session_id":session_id,"track_id":tid,"vehicle_type":track["label"],"first_seen":now})
        record.update({"vehicle_type":track["label"],"vehicle_confidence":track["confidence"],"updated_at":now})
        if plate:
            record["plate_confidence"]=plate["confidence"]
            if "image" in plate: record["plate_image"]=plate["image"]
            for candidate in ocr_candidates or []:
                text,valid=validate_registration(candidate["text"])
                if text and candidate["confidence"]>=ocr_min:
                    self.votes[tid].append({"text":text,"valid":valid,"confidence":candidate["confidence"],"time":now})
            recent=self.votes[tid][-30:]
            scores=defaultdict(float); seen=defaultdict(int)
            for vote in recent:
                scores[vote["text"]]+=vote["confidence"]*(1.2 if vote["valid"] else 1.0); seen[vote["text"]]+=1
            if scores:
                best=max(scores,key=scores.get); winning=[v for v in recent if v["text"]==best]
                conf=sum(v["confidence"] for v in winning)/len(winning)
                record.update({"plate_text":best,"ocr_confidence":conf,"status":"recognized" if len(winning)>=2 and any(v["valid"] for v in winning) and conf>=ocr_min else "low_confidence"})
            elif not record.get("plate_text"):
                record["status"]="low_confidence" if ocr_candidates else "plate_found_ocr_pending"
        elif "plate_text" not in record: record["status"]="plate_not_found"
        self.records[tid]=record
        return record
