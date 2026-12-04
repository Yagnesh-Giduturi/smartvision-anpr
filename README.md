# SmartVision ANPR

Local-first real-time vehicle detection and Indian number-plate recognition. The backend uses an Ultralytics YOLO model for vehicle classes and a **separate required plate detector**, PaddleOCR for text, greedy IoU vehicle tracking, temporal voting, SQLite history, FastAPI REST/WebSocket APIs, and a React dashboard. Frames are processed in memory; images are not persisted by default.

## Reality and model requirements

The source code is complete, but pretrained weights are not bundled. On first startup the vehicle model (`yolo11n.pt`) is fetched by Ultralytics. Plate recognition stays explicitly unavailable until you supply a plate detector trained for your camera/domain. Use `models/plate_detector.pt` or set `PLATE_MODEL_PATH`. General COCO weights do not detect plates. Public plate models are often trained on non-Indian plates and can have restrictive/dataset-specific terms; verify the exact model and dataset license before use. See [model sourcing and training](docs/MODELS.md).

This project is licensed AGPL-3.0 because Ultralytics YOLO code and weights are AGPL-3.0 by default; review implications before integrating into a proprietary/commercial product. PaddleOCR is Apache-2.0. Third-party data and model terms may differ.

## Windows 11 quick start (CPU)

1. Install Python 3.10 or 3.11, Node.js 20.19+ (or 22.12+) with npm, and Git.
2. In PowerShell:

```powershell
cd "C:\Users\Admin\Documents\ChatGPT\live vehicle number plate  Detection\backend"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item ..\.env.example ..\.env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

3. Put a properly licensed trained plate detector at `models/plate_detector.pt` (details in `docs/MODELS.md`).
4. In another PowerShell window:

```powershell
cd "C:\Users\Admin\Documents\ChatGPT\live vehicle number plate  Detection\frontend"
npm install
npm run dev
```

5. Open the Vite URL (normally `http://localhost:5173`), allow camera access, select a camera, then start. The browser requires a secure context; localhost is allowed. Backend camera processing runs on the backend host, so the default is browser camera capture sent as JPEG frames to the local API. This permits browser camera selection and avoids OpenCV device-index ambiguity.

### NVIDIA GPU (optional)

Install the PyTorch build matching your installed CUDA runtime using the [official PyTorch selector](https://pytorch.org/get-started/locally/), then install the remaining dependencies with `pip install -r requirements.txt`. Do this before installing the requirements if you need a specific CUDA wheel. Set `INFERENCE_DEVICE=0` for GPU 0, `cpu` for CPU, or `auto` for automatic selection. Check `GET /api/status` for model readiness and configured device. Vite's current Node requirement is 20.19+ or 22.12+; see the [Vite setup guide](https://vite.dev/guide/).

## Features

- Browser camera chooser, start/stop, adjustable capture size/FPS.
- YOLO vehicle detections (car, motorcycle, bus, truck; optional van/auto classes from custom class names), greedy IoU tracking IDs.
- Independent plate detector, vehicle-to-plate geometric association, OCR scheduling and temporal aggregation.
- PaddleOCR primary OCR, optional EasyOCR fallback, Indian-format validation without blind character substitutions.
- WebSocket updates, SQLite per-track session history, statistics, details and CSV export.
- Configuration API, thresholds, no image persistence by default.
- Training guide, evaluation metric helper, and unit tests.

## API

See `/docs` (OpenAPI) and `docs/API.md`. REST includes `/api/status`, `/api/config`, `/api/session/start`, `/api/session/stop`, `/api/results`, `/api/history`, `/api/vehicles/{track_id}`, and `/api/export.csv`. WebSocket: `/ws/detections`. `POST /api/frame` accepts a JPEG frame encoded as base64 for the active browser camera session.

## Tests

```powershell
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

Model quality tests require annotated sample images and weights; no synthetic detections are substituted. See `docs/EVALUATION.md` for precision, recall, OCR character accuracy, complete-plate accuracy, latency, and FPS procedures. Add lawful sample images under `datasets/samples/` yourself; none are redistributed here.

## Troubleshooting

- **No plate boxes:** configure a separate trained plate model; this is an intentional honest state.
- **Camera blocked:** allow access for localhost in browser site settings and close other camera apps.
- **Torch/Ultralytics install issue:** use Python 3.10/3.11 64-bit, install the appropriate PyTorch build first, and retry.
- **Low OCR:** improve plate detector/domain training and camera framing, lighting, resolution and shutter speed. Format validation is a plausibility check, not proof of truth.
- **Slow CPU:** lower processing size/FPS in the dashboard and raise OCR interval via config.

## Privacy

The browser sends still JPEG frames only to the configured backend during an active session. Frames are discarded after inference. History stores plate text and confidence metadata in SQLite. In a Vercel deployment, camera frames leave the device and are sent to Vercel for processing; Vercel's temporary SQLite storage does not provide durable history. Review privacy and applicable requirements before using it with real traffic.

## Optional Streamlit interface

Install its dependencies from the project root and run the Streamlit dashboard:

```powershell
python -m pip install -r requirements-streamlit.txt
python -m streamlit run streamlit_app.py
```

Streamlit camera input processes one captured still image per capture; use the React dashboard for continuous live video. The Streamlit interface reuses the same detection, OCR, tracking, and SQLite history services.

## Vercel deployment

The root `vercel.json` configures the Vite dashboard and FastAPI backend as separate Vercel Services. Select the **Services** framework preset for the Vercel project. The browser API base uses `/backend`, so HTTP and WebSocket requests stay on the same deployment origin. The Vercel Python entry point is `backend/main.py`.

Vercel's writable `/tmp` storage is temporary. SQLite session history and downloaded model/OCR caches on Vercel are not durable across deployments or function instances. The repository does not contain the dedicated plate detector weights, and CPU serverless execution is not a substitute for a provisioned inference host. For a reliable live ANPR deployment, provide licensed model weights and use a persistent database plus an inference service with enough memory/compute; use Vercel for the dashboard and routing.

The Vercel backend installs only its API/runtime dependencies. The full inference stack is an optional `inference` extra because its measured function bundle exceeded Vercel's 500 MB limit (6.55 GB). The Vercel dashboard and API can run, but vehicle/plate inference is unavailable in that deployment; the API reports model readiness instead of returning fabricated detections. Local CPU/GPU inference still uses `backend/requirements.txt`.
