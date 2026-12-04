"""Validate plate detection weights against a held-out YOLO dataset split."""
import argparse, json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--weights",required=True); p.add_argument("--data",required=True); p.add_argument("--split",default="test"); p.add_argument("--imgsz",type=int,default=960); p.add_argument("--device",default="cpu"); p.add_argument("--output",default="runs/plate/metrics.json"); a=p.parse_args()
    if not Path(a.weights).is_file(): p.error(f"Weights not found: {a.weights}")
    from ultralytics import YOLO
    result=YOLO(a.weights).val(data=a.data,split=a.split,imgsz=a.imgsz,device=None if a.device=="auto" else a.device)
    metrics={"precision":float(result.box.mp),"recall":float(result.box.mr),"map50":float(result.box.map50),"map50_95":float(result.box.map)}
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(metrics,indent=2),encoding="utf-8"); print(json.dumps(metrics,indent=2))

if __name__=="__main__": main()
