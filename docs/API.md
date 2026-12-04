# API reference

FastAPI OpenAPI UI is available at `http://127.0.0.1:8000/docs`.

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/status` | Model readiness, errors, session status |
| GET/PUT | `/api/config` | Read/update confidence and frame scheduling thresholds |
| POST | `/api/session/start` | Start a tracking and aggregation session |
| POST | `/api/session/stop` | Persist session records and stop |
| POST | `/api/frame` | Submit `{ "image": "data:image/jpeg;base64,..." }` |
| GET | `/api/results` | Current session records and counts |
| GET | `/api/history` | Persisted records; supports search, vehicle_type, status, from_time, to_time, limit |
| GET | `/api/vehicles/{track_id}` | Read live or most recent matching track detail |
| GET | `/api/export.csv` | Download recognized history CSV (add `?status=all` for every status) |
| WS | `/ws/detections` | Snapshot on connect, then frame result broadcasts |

The browser owns camera permission/device access, sends JPEG snapshots to `POST /api/frame`, and draws returned bounding boxes over its preview. This makes the selected browser device explicit. The backend binds to localhost in the documented command.
