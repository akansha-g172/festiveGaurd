import sqlite3
import json
import uuid
import os

from datetime import datetime, timezone, timedelta
from pathlib import Path

from app.models.event import MonitoringEvent


DB_PATH = Path(__file__).resolve().parents[2] / "festiveguard.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn, table, column, definition):
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                project_id TEXT PRIMARY KEY,
                project_name TEXT NOT NULL,
                api_key_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_events (
                event_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                method TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                latency_ms REAL NOT NULL,
                timestamp TEXT NOT NULL,
                error_type TEXT,
                error_message TEXT,
                request_snapshot TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                incident_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                occurrence_count INTEGER DEFAULT 1,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                resolved_at TEXT,
                average_latency REAL,
                affected_request_count INTEGER DEFAULT 1
            )
        """)

        _ensure_column(conn, "monitoring_events", "error_message", "TEXT")
        _ensure_column(conn, "monitoring_events", "request_snapshot", "TEXT")
        _ensure_column(conn, "incidents", "average_latency", "REAL")
        _ensure_column(conn, "incidents", "affected_request_count", "INTEGER DEFAULT 1")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_project_time ON monitoring_events(project_id, timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_events_endpoint ON monitoring_events(endpoint)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_incidents_project_status ON incidents(project_id, status)")

        now = datetime.now(timezone.utc).isoformat()
        api_key_hash = __import__("hashlib").sha256(
            os.getenv("FESTIVEGUARD_API_KEY", "local-dev-key").encode()
        ).hexdigest()
        conn.execute("""
            INSERT OR IGNORE INTO projects
            (project_id, project_name, api_key_hash, created_at, status)
            VALUES ('festive-store', 'Festive Store', ?, ?, 'active')
        """, (api_key_hash, now))


def detect_and_update_incident(conn, event):
    incident_type = None
    severity = None
    description = None

    if event.status_code >= 500:
        incident_type = "REPEATED_SERVER_ERRORS"
        if event.endpoint in ("/api/checkout", "/checkout-failure"):
            severity = "CRITICAL"
        else:
            severity = "HIGH"
        description = (
            f"Repeated server failures detected on {event.endpoint}. "
            f"Latest HTTP status: {event.status_code}."
            + (f" Error: {event.error_message}" if event.error_message else "")
        )
    elif event.latency_ms > float(os.getenv("FESTIVEGUARD_LATENCY_THRESHOLD_MS", "1000")):
        incident_type = "LATENCY_ANOMALY"
        severity = "MEDIUM"
        description = f"Slow response detected on {event.endpoint}. Latency: {event.latency_ms:.2f} ms"

    if not incident_type:
        return

    now = datetime.now(timezone.utc).isoformat()
    existing = conn.execute("""
        SELECT incident_id FROM incidents
        WHERE project_id = ? AND endpoint = ? AND incident_type = ? AND status = 'active'
    """, (event.project_id, event.endpoint, incident_type)).fetchone()

    if existing:
        stats = conn.execute("""
            SELECT COUNT(*) affected, AVG(latency_ms) average
            FROM monitoring_events WHERE project_id = ? AND endpoint = ?
        """, (event.project_id, event.endpoint)).fetchone()
        conn.execute("""
            UPDATE incidents
            SET occurrence_count = occurrence_count + 1,
                affected_request_count = ?, average_latency = ?, last_seen = ?, description = ?, severity = ?
            WHERE incident_id = ?
        """, (stats[0], stats[1], now, description, severity, existing[0]))
    else:
        conn.execute("""
            INSERT INTO incidents
            (incident_id, project_id, endpoint, incident_type, severity, description, status,
             occurrence_count, first_seen, last_seen, average_latency, affected_request_count)
            VALUES (?, ?, ?, ?, ?, ?, 'active', 1, ?, ?, ?, 1)
        """, (str(uuid.uuid4()), event.project_id, event.endpoint, incident_type, severity,
              description, now, now, event.latency_ms))


def detect_window_anomalies(conn, event):
    now = datetime.now(timezone.utc)
    window_seconds = int(os.getenv("FESTIVEGUARD_TRAFFIC_WINDOW_SECONDS", "60"))
    cutoff = (now - timedelta(seconds=window_seconds)).isoformat()

    stats = conn.execute("""
        SELECT COUNT(*) AS total_requests,
               SUM(CASE WHEN status_code >= 500 THEN 1 ELSE 0 END) AS failed_requests,
               AVG(latency_ms) AS average_latency
        FROM monitoring_events
        WHERE project_id = ? AND timestamp >= ?
    """, (event.project_id, cutoff)).fetchone()

    total = stats[0] or 0
    failed = stats[1] or 0
    error_rate = (failed / total * 100) if total else 0
    traffic_threshold = int(os.getenv("FESTIVEGUARD_TRAFFIC_SPIKE_THRESHOLD", "30"))
    error_threshold = float(os.getenv("FESTIVEGUARD_ERROR_RATE_THRESHOLD", "20"))
    min_error_requests = int(os.getenv("FESTIVEGUARD_ERROR_MIN_REQUESTS", "10"))

    anomalies = []
    if total >= traffic_threshold:
        anomalies.append({"type": "TRAFFIC_SPIKE", "severity": "MEDIUM",
                          "description": f"Unusual traffic detected: {total} requests in the last {window_seconds} seconds."})
    if total >= min_error_requests and error_rate >= error_threshold:
        anomalies.append({"type": "ERROR_RATE_SPIKE", "severity": "HIGH",
                          "description": f"High server error rate detected: {error_rate:.2f}% of requests failed in the last {window_seconds} seconds."})

    for anomaly in anomalies:
        existing = conn.execute("""
            SELECT incident_id FROM incidents
            WHERE project_id = ? AND endpoint = '*' AND incident_type = ? AND status = 'active'
        """, (event.project_id, anomaly["type"])).fetchone()

        if existing:
            conn.execute("""
                UPDATE incidents
                SET occurrence_count = occurrence_count + 1,
                    affected_request_count = ?, average_latency = ?, last_seen = ?, description = ?
                WHERE incident_id = ?
            """, (total, stats[2], now.isoformat(), anomaly["description"], existing[0]))
        else:
            conn.execute("""
                INSERT INTO incidents
                (incident_id, project_id, endpoint, incident_type, severity, description, status,
                 occurrence_count, first_seen, last_seen, average_latency, affected_request_count)
                VALUES (?, ?, '*', ?, ?, ?, 'active', 1, ?, ?, ?, ?)
            """, (str(uuid.uuid4()), event.project_id, anomaly["type"], anomaly["severity"],
                  anomaly["description"], now.isoformat(), now.isoformat(), stats[2], total))


def _sanitize_snapshot(value):
    sensitive = {"password", "passwd", "authorization", "cookie", "set-cookie", "access_token",
                 "refresh_token", "api_key", "apikey", "card", "card_number", "cvv", "cvc",
                 "payment", "credit_card", "x-api-key", "x-festiveguard-key"}
    if isinstance(value, dict):
        cleaned = {}
        for key, item in value.items():
            normal = str(key).lower().replace("-", "_")
            cleaned[key] = "[REDACTED]" if normal in sensitive else _sanitize_snapshot(item)
        return cleaned
    if isinstance(value, list):
        return [_sanitize_snapshot(item) for item in value]
    return value


def store_event(event: MonitoringEvent):
    with get_connection() as conn:
        snapshot = json.dumps(_sanitize_snapshot(event.request_snapshot or {}), ensure_ascii=False)
        cursor = conn.execute("""
            INSERT OR IGNORE INTO monitoring_events
            (event_id, project_id, endpoint, method, status_code, latency_ms, timestamp,
             error_type, error_message, request_snapshot)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event.event_id, event.project_id, event.endpoint, event.method,
            event.status_code, event.latency_ms, event.timestamp.isoformat(),
            event.error_type, event.error_message, snapshot
        ))

        if cursor.rowcount > 0:
            detect_and_update_incident(conn, event)
            detect_window_anomalies(conn, event)

    return event


def _deserialize_events(rows):
    results = []
    for row in rows:
        item = dict(row)
        try:
            item["request_snapshot"] = json.loads(item.get("request_snapshot") or "{}")
        except json.JSONDecodeError:
            item["request_snapshot"] = {}
        results.append(item)
    return results


def get_events(project_id=None, endpoint=None, limit=100, since=None):
    with get_connection() as conn:
        clauses = []
        params = []
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        if endpoint:
            clauses.append("LOWER(endpoint) LIKE LOWER(?)")
            params.append(f"%{endpoint.strip()}%")
        if since:
            clauses.append("timestamp >= ?")
            params.append(since)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        params.append(max(1, min(limit, 500)))
        rows = conn.execute(
            f"SELECT * FROM monitoring_events{where} ORDER BY timestamp DESC LIMIT ?", params
        ).fetchall()
    return _deserialize_events(rows)


def get_event(event_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM monitoring_events WHERE event_id = ?", (event_id,)).fetchone()
    if not row:
        return None
    return _deserialize_events([row])[0]