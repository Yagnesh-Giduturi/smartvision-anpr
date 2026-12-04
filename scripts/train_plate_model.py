"""Train a dedicated one-class plate detector from a licensed YOLO dataset."""
import argparse
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",required=True,help="YOLO dataset YAML")
    parser.add_argument("--model",default="yolo11n.pt",help="YOLO starting checkpoint")
    parser.add_argument("--epochs",type=int,default=100)
    parser.add_argument("--imgsz",type=int,default=960)
    parser.add_argument("--batch",type=int,default=8)
    parser.add_argument("--device",default="cpu",help="cpu, 0, or auto")
    parser.add_argument("--project",default="runs/plate")
    args=parser.parse_args()
    if not Path(args.data).is_file(): parser.error(f"Dataset YAML not found: {args.data}")
    from ultralytics import YOLO
    model=YOLO(args.model)
    result=model.train(data=args.data,epochs=args.epochs,imgsz=args.imgsz,batch=args.batch,device=None if args.device=="auto" else args.device,project=args.project,name="train")
    best=Path(result.save_dir)/"weights"/"best.pt"
    print(f"Best plate model: {best.resolve()}")

if __name__=="__main__": main()
