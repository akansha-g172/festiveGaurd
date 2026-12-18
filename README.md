# FestiveGuard

FestiveGuard is a local application reliability and monitoring platform for FastAPI applications.

## Local setup

Backend:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pytest
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Sample store:

```bash
cd sdk
pip install -e .
cd ../sample-store
PYTHONPATH=../sdk uvicorn app.main:app --port 8001
```

Generate traffic:

```bash
cd sample-store
PYTHONPATH=../sdk python app/simulate_traffic.py
```

## SDK integration

```python
from fastapi import FastAPI
from festiveguard import FestiveGuard

app = FastAPI()

FestiveGuard(
    app=app,
    project_id="your-project",
    api_key="local-dev-key",
    backend_url="http://127.0.0.1:8000",
)
```

The SDK captures method, path, query parameters, safe headers, latency, status, and exception details. Passwords, authorization, cookies, tokens, API secrets, payment fields, and card numbers are redacted. Monitoring delivery failures do not fail the monitored application.

## Local replay CLI

```bash
cd sdk
pip install -e .
festiveguard replay <event-id> --target http://127.0.0.1:8001 --backend http://127.0.0.1:8000
```

Replay is restricted to localhost targets and read-only methods. Checkout, payment, order, purchase, and charge paths are blocked.

## Threshold configuration

Environment variables:

- `FESTIVEGUARD_TRAFFIC_WINDOW_SECONDS` (default `60`)
- `FESTIVEGUARD_TRAFFIC_SPIKE_THRESHOLD` (default `30`)
- `FESTIVEGUARD_ERROR_RATE_THRESHOLD` (default `20`)
- `FESTIVEGUARD_ERROR_MIN_REQUESTS` (default `10`)
- `FESTIVEGUARD_LATENCY_THRESHOLD_MS` (default `1000`)

## Tests

```bash
cd backend
source .venv/bin/activate
pytest -q tests
cd ../sdk
PYTHONPATH=. pytest -q tests
cd ../frontend
npm run build
npm run lint
```