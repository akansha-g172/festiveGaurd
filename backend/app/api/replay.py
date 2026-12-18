import time
import httpx
from urllib.parse import urlparse
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.event_service import get_event, get_connection

router = APIRouter(prefix="/replay", tags=["Request Replay"])


class ReplayRequest(BaseModel):
    target_base_url: str = Field(min_length=8, max_length=300)


@router.get("/{event_id}")
def replay_preview(event_id: str):
    event = get_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Monitoring event not found")
    snapshot = event.get("request_snapshot") or {}
    return {
        "event_id": event_id,
        "method": snapshot.get("method") or event["method"],
        "path": snapshot.get("path") or event["endpoint"],
        "query": snapshot.get("query", {}),
        "headers": snapshot.get("headers", {}),
        "body": snapshot.get("body"),
        "original_status": event["status_code"],
        "original_latency_ms": event["latency_ms"],
        "timestamp": event["timestamp"],
    }


@router.post("/{event_id}")
def execute_replay(event_id: str, request: ReplayRequest):
    event = get_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Monitoring event not found")

    target = urlparse(request.target_base_url)
    if target.scheme not in ("http", "https"):
        raise HTTPException(status_code=400, detail="Target must use HTTP or HTTPS")
    if target.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise HTTPException(status_code=400, detail="Only explicitly configured local development targets are allowed")

    snapshot = event.get("request_snapshot") or {}
    method = (snapshot.get("method") or event["method"]).upper()
    path = snapshot.get("path") or event["endpoint"]
    if not path.startswith("/"):
        raise HTTPException(status_code=400, detail="Invalid captured path")
    if method not in ("GET", "HEAD", "OPTIONS"):
        raise HTTPException(status_code=400, detail="Replay is limited to safe read-only methods")
    if any(token in path.lower() for token in ("payment", "order", "purchase", "charge")):
        raise HTTPException(status_code=400, detail="Replay blocked for payment or transaction endpoints")

    query = snapshot.get("query") or {}
    headers = snapshot.get("headers") or {}
    url = request.target_base_url.rstrip("/") + path
    started = time.perf_counter()
    try:
        response = httpx.request(method, url, params=query, headers=headers, timeout=10.0)
        replay_status = response.status_code
    except httpx.HTTPError as exc:
        replay_status = 0
        replay_error = type(exc).__name__
    latency_ms = round((time.perf_counter() - started) * 1000, 2)

    result = {
        "event_id": event_id,
        "target": url,
        "method": method,
        "original_status": event["status_code"],
        "original_latency_ms": event["latency_ms"],
        "replayed_status": replay_status,
        "replayed_latency_ms": latency_ms,
    }
    if replay_status == 0:
        result["error"] = replay_error

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS replay_records (
                replay_id TEXT PRIMARY KEY, event_id TEXT NOT NULL, target TEXT NOT NULL,
                original_status INTEGER, replayed_status INTEGER, replay_latency_ms REAL,
                timestamp TEXT NOT NULL
            )
        """)
        import uuid
        from datetime import datetime, timezone
        conn.execute("""
            INSERT INTO replay_records
            (replay_id, event_id, target, original_status, replayed_status, replay_latency_ms, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (str(uuid.uuid4()), event_id, url, event["status_code"], replay_status,
              latency_ms, datetime.now(timezone.utc).isoformat()))

    return result
