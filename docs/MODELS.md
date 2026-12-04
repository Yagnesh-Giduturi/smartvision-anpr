# Model sourcing and training

## Vehicle model

The Ultralytics COCO `yolo11n.pt` model is fetched on first inference when not found at `VEHICLE_MODEL_PATH`. It detects standard COCO `car`, `motorcycle`, `bus`, and `truck` categories. COCO does not define `van` or `auto-rickshaw`; add those with a custom model to enable those labels. The Ultralytics package, models, and trained weights use AGPL-3.0 by default; review their license or obtain an applicable commercial license before deployment. Sources: [Ultralytics license](https://www.ultralytics.com/license) and [YOLO11 documentation](https://docs.ultralytics.com/models/yolo11/).

## Dedicated plate model

The plate detector is an independent YOLO object detector. It expects a model with one plate class (or any class names; all predicted boxes are treated as plate candidates). The application does not download third-party weights automatically. This prevents silently using weights with unsuitable geography, undocumented training data, or incompatible terms.

Possible starting source for experimentation: [Roboflow Universe License Plate Recognition model](https://universe.roboflow.com/roboflow-universe-projects/license-plate-recognition-rxg4e/model/9), listed as CC BY 4.0 on its model page. It is not an Indian-domain accuracy guarantee. Review the model card, dataset attribution, derived data terms, and access conditions at download time. CC BY requires attribution. Test on representative Indian plate images before relying on it.

For best Indian plate results, assemble a properly licensed dataset representative of the deployment camera (front/rear, day/night, angles, occlusion, motorcycles, commercial vehicles, current plate types), label every plate bounding box, and train/validate a dedicated model. Do not scrape or redistribute images without rights. The [Indian Licence Plate Dataset in the Wild paper](https://arxiv.org/abs/2111.06054) describes a research dataset; the paper is not itself a dataset license, so contact the authors/provider for access and permitted use.

Place the resulting weights at `models/plate_detector.pt` or set `PLATE_MODEL_PATH`. Use weights exported for Ultralytics YOLO and verify their license (model framework license plus source dataset/model license).

## Train a plate model

Create a dataset config in YOLO format, e.g. `datasets/indian-plates/data.yaml`:

```yaml
path: C:/path/to/licensed/indian-plates
train: images/train
val: images/val
names:
  0: plate
```

Put normalized YOLO box labels beside images in `labels/train` and `labels/val`. Split by vehicle/camera/session rather than neighboring video frames to avoid leakage. Then (with the required AGPL compliance):

```powershell
cd backend
yolo detect train model=yolo11n.pt data=../datasets/indian-plates/data.yaml epochs=100 imgsz=960 batch=8 device=cpu
Copy-Item runs/detect/train/weights/best.pt ../models/plate_detector.pt
```

For an NVIDIA GPU, choose a compatible CUDA/PyTorch installation and pass `device=0`. Use independent held-out test scenes and report evaluation metrics rather than assuming training metrics generalize. Larger `imgsz` may help tiny plates but costs latency and memory.

## OCR

PaddleOCR English recognition is the primary engine. EasyOCR is enabled as a fallback if PaddleOCR cannot initialize. OCR output is retained as observed, normalized, validated, and temporally aggregated; ambiguous letters are never blindly rewritten.

PaddleOCR is Apache-2.0. Its pretrained OCR weights may have their own source/model-card terms; check those as part of deployment review. Official [PaddleOCR installation docs](https://www.paddleocr.ai/main/en/version3.x/installation.html).
