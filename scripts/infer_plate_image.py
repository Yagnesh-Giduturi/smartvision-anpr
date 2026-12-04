"""Run dedicated plate detector inference on an image; saves an annotated copy."""
import argparse
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--weights",required=True); p.add_argument("--source",required=True); p.add_argument("--output",default="runs/plate/inference"); p.add_argument("--conf",type=float,default=.35); p.add_argument("--imgsz",type=int,default=960); p.add_argument("--device",default="cpu"); a=p.parse_args()
    if not Path(a.weights).is_file(): p.error(f"Weights not found: {a.weights}")
    if not Path(a.source).is_file(): p.error(f"Image not found: {a.source}")
    from ultralytics import YOLO
    results=YOLO(a.weights).predict(source=a.source,conf=a.conf,imgsz=a.imgsz,device=None if a.device=="auto" else a.device,verbose=False)
    out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    for i,result in enumerate(results):
        target=out/f"{Path(a.source).stem}_plates.jpg"
        if not result.save(filename=str(target)): raise RuntimeError(f"Could not save annotated image to {target}")
        print(f"plates={len(result.boxes)} output={target.resolve()}")

if __name__=="__main__": main()
