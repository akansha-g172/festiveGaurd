import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from app.main import app
from app.services.event_service import initialize_database

initialize_database()
client = TestClient(app)
HEADERS = {"x-festiveguard-key": os.getenv("FESTIVEGUARD_API_KEY", "local-dev-key")}


def test_health():
    assert client.get("/health").json()["status"] == "healthy"


def test_event_ingest_and_sensitive_snapshot():
    payload = {
        "project_id": "festive-store", "endpoint": "/test-sensitive", "method": "POST",
        "status_code": 500, "latency_ms": 120.5, "error_type": "TimeoutError",
        "error_message": "password=secret db timeout", 
        "request_snapshot": {"method": "POST", "path": "/test-sensitive", "headers": {"authorization": "[REDACTED]"}, "body": {"password": "[REDACTED]", "card_number": "[REDACTED]"}},
    }
    response = client.post("/api/v1/events/", json=payload, headers=HEADERS)
    assert response.status_code == 200
    event_id = response.json()["event_id"]
    detail = client.get(f"/api/v1/events/{event_id}").json()
    snapshot = detail["request_snapshot"]
    assert snapshot["body"]["password"] == "[REDACTED]"
    assert snapshot["headers"]["authorization"] == "[REDACTED]"
