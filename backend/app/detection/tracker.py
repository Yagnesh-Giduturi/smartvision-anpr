from dataclasses import dataclass
from itertools import count

def iou(a, b):
    x1=max(a[0],b[0]); y1=max(a[1],b[1]); x2=min(a[2],b[2]); y2=min(a[3],b[3])
    inter=max(0,x2-x1)*max(0,y2-y1)
    area_a=max(0,a[2]-a[0])*max(0,a[3]-a[1]); area_b=max(0,b[2]-b[0])*max(0,b[3]-b[1])
    return inter/max(1,area_a+area_b-inter)

@dataclass
class Track:
    track_id: int
    bbox: list[int]
    label: str
    confidence: float
    missed: int = 0

class VehicleTracker:
    """Greedy IoU tracker; preserves IDs through brief occlusions and expires stale tracks."""
    def __init__(self, max_age=30, match_threshold=.25):
        self.max_age=max_age; self.match_threshold=match_threshold; self.tracks={}; self.ids=count(1)

    def reset(self): self.tracks.clear(); self.ids=count(1)

    def update(self, detections, frame=None):
        candidates=sorted(((iou(t.bbox,d["bbox"]),tid,idx) for tid,t in self.tracks.items() for idx,d in enumerate(detections)), reverse=True)
        matched_tracks=set(); matched_dets=set()
        for score,tid,idx in candidates:
            if score < self.match_threshold: break
            if tid in matched_tracks or idx in matched_dets: continue
            if self.tracks[tid].label != detections[idx]["label"]: continue
            d=detections[idx]; self.tracks[tid]=Track(tid,d["bbox"],d["label"],d["confidence"])
            matched_tracks.add(tid); matched_dets.add(idx)
        for idx,d in enumerate(detections):
            if idx not in matched_dets:
                tid=next(self.ids); self.tracks[tid]=Track(tid,d["bbox"],d["label"],d["confidence"]); matched_tracks.add(tid)
        for tid in list(self.tracks):
            if tid not in matched_tracks:
                self.tracks[tid].missed+=1
                if self.tracks[tid].missed>self.max_age: del self.tracks[tid]
        return [{"bbox":t.bbox,"track_id":tid,"confidence":t.confidence,"label":t.label} for tid,t in self.tracks.items() if t.missed==0]
