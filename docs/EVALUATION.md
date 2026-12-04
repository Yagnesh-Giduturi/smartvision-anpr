# Evaluation protocol

No accuracy claim is made without a representative labeled test set. Keep test scenes and vehicles out of training. Report:

- Vehicle and plate detection precision/recall at a declared IoU threshold (e.g. 0.5), plus per-category results.
- OCR character accuracy (edit distance over total ground-truth characters) and exact full-plate accuracy.
- End-to-end exact plate accuracy per vehicle, including missed vehicle/plate detections as failures.
- End-to-end processing FPS and mean/p95 frame latency on declared hardware, resolution, confidence thresholds and OCR schedule.
- Results by lighting, blur, viewpoint, plate size, occlusion, and vehicle category.

This repository includes metric helpers and unit tests for deterministic non-model logic. Add a lawful labeled held-out set and run model evaluation on the actual supplied weights. A camera demo is not a benchmark.
