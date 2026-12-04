# Development and verification log

## Environment

- Windows 11, Python 3.11.9, Node.js 24.22.1, npm 11.19.1.
- CPU-only PyTorch; no CUDA-capable GPU was available in this environment.
- Python dependencies installed in `backend/.venv`; frontend dependencies installed in `frontend/node_modules`.
- `pip check` reports no broken requirements. OpenCV is constrained to 4.x and NumPy to 1.x for compatibility with the selected PaddlePaddle CPU package.

## Checks completed

- Backend core tests: 12 passed (`backend/tests/test_core.py`).
- Python bytecode compilation: `backend/app`, `backend/tests`, and `scripts` compile successfully.
- Backend application import: `SmartVision ANPR` loaded with 23 routes.
- Frontend unit tests: 4 passed across 2 files.
- Frontend production build: passed with Vite 8.3.8.
- The API TestClient tests are present, but could not be executed in this host's command environment: even a minimal standalone `asyncio.run(asyncio.sleep(0))` and minimal FastAPI TestClient invocation stalled. This appears to be an execution-host limitation; API behavior should be rechecked with `run_tests.bat` and a local Uvicorn run on the target Windows machine.

## Model and camera verification limits

- The YOLO vehicle model is downloaded by Ultralytics at first inference, so no pretrained weights are committed to the project.
- A separate plate detector is mandatory. No plate weights or licensed representative Indian-plate evaluation images were supplied, so plate inference and recognition quality have not been measured. The API reports the plate detector as unavailable until a compatible model is provided.
- No live camera was available to this verification process. Browser permission, camera selection, and real-time end-to-end behavior must be checked on the target machine.
- The app does not generate placeholder detections. Accuracy metrics must be measured with licensed, annotated, held-out images using `docs/EVALUATION.md`.

## Known operational note

Install `backend/requirements-easyocr.txt` only if the optional EasyOCR fallback is needed. PaddleOCR remains the primary OCR engine. Model terms and dataset rights must be checked for the exact weights used; see `docs/MODELS.md`.
