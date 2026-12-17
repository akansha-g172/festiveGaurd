import sqlite3
import json
import uuid

from datetime import datetime, timezone, timedelta

from pathlib import Path
from app.models.event import MonitoringEvent


DB_PATH = Path(__file__).resolve().parents[2] / "festiveguard.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS monitoring_events (
                event_id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                endpoint TEXT NOT NULL,
                method TEXT NOT NULL,
                status_code INTEGER NOT NULL,
                latency_ms REAL NOT NULL,
                timestamp TEXT NOT NULL,
                error_type TEXT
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
                resolved_at TEXT
            )
        """)

def detect_and_update_incident(conn, event):
    incident_type = None
    severity = None
    description = None

    if event.status_code >= 500:
        incident_type = "SERVER_ERROR"
        severity = "critical"
        description = (
            f"Server error detected on {event.endpoint}. "
            f"HTTP status: {event.status_code}"
        )

    elif event.latency_ms > 1000:
        incident_type = "SLOW_RESPONSE"
        severity = "warning"
        description = (
            f"Slow response detected on {event.endpoint}. "
            f"Latency: {event.latency_ms} ms"
        )

    if not incident_type:
        return

    now = datetime.now(timezone.utc).isoformat()

    existing = conn.execute("""
        SELECT incident_id
        FROM incidents
        WHERE project_id = ?
          AND endpoint = ?
          AND incident_type = ?
          AND status = 'active'
    """, (
        event.project_id,
        event.endpoint,
        incident_type
    )).fetchone()

    if existing:
        conn.execute("""
            UPDATE incidents
            SET occurrence_count = occurrence_count + 1,
                last_seen = ?
            WHERE incident_id = ?
        """, (now, existing[0]))

    else:
        conn.execute("""
            INSERT INTO incidents (
                incident_id,
                project_id,
                endpoint,
                incident_type,
                severity,
                description,
                status,
                occurrence_count,
                first_seen,
                last_seen
            )
            VALUES (?, ?, ?, ?, ?, ?, 'active', 1, ?, ?)
        """, (
            str(uuid.uuid4()),
            event.project_id,
            event.endpoint,
            incident_type,
            severity,
            description,
            now,
            now
        ))

def detect_window_anomalies(conn, event):

    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(seconds=60)).isoformat()

    # Analyse all requests received in the last 60 seconds.
    stats = conn.execute("""
        SELECT
            COUNT(*) AS total_requests,
            SUM(
                CASE WHEN status_code >= 500
                THEN 1 ELSE 0 END
            ) AS failed_requests
        FROM monitoring_events
        WHERE project_id = ?
          AND timestamp >= ?
    """, (event.project_id, cutoff)).fetchone()

    total = stats[0] or 0
    failed = stats[1] or 0

    error_rate = (failed / total * 100) if total else 0

    anomalies = []

    # Rule 1: Traffic spike
    if total >= 30:
        anomalies.append({
            "type": "TRAFFIC_SPIKE",
            "severity": "warning",
            "description": (
                f"Unusual traffic detected: {total} requests "
                f"received in the last 60 seconds."
            )
        })

    # Rule 2: Error-rate spike
    if total >= 10 and error_rate >= 20:
        anomalies.append({
            "type": "ERROR_RATE_SPIKE",
            "severity": "critical",
            "description": (
                f"High server error rate detected: "
                f"{error_rate:.2f}% of requests failed "
                f"in the last 60 seconds."
            )
        })

    for anomaly in anomalies:

        existing = conn.execute("""
            SELECT incident_id
            FROM incidents
            WHERE project_id = ?
              AND endpoint = '*'
              AND incident_type = ?
              AND status = 'active'
        """, (
            event.project_id,
            anomaly["type"]
        )).fetchone()

        if existing:
            conn.execute("""
                UPDATE incidents
                SET last_seen = ?
                WHERE incident_id = ?
            """, (
                now.isoformat(),
                existing[0]
            ))

        else:
            conn.execute("""
                INSERT INTO incidents (
                    incident_id,
                    project_id,
                    endpoint,
                    incident_type,
                    severity,
                    description,
                    status,
                    occurrence_count,
                    first_seen,
                    last_seen
                )
                VALUES (?, ?, '*', ?, ?, ?, 'active', 1, ?, ?)
            """, (
                str(uuid.uuid4()),
                event.project_id,
                anomaly["type"],
                anomaly["severity"],
                anomaly["description"],
                now.isoformat(),
                now.isoformat()
            ))

def store_event(event: MonitoringEvent):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO monitoring_events
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event.event_id,
            event.project_id,
            event.endpoint,
            event.method,
            event.status_code,
            event.latency_ms,
            event.timestamp.isoformat(),
            event.error_type
        ))

        if cursor.rowcount > 0:
            detect_and_update_incident(conn, event)
            detect_window_anomalies(conn, event)

    return event


def get_events(project_id=None):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        if project_id:
            rows = conn.execute(
                """
                SELECT * FROM monitoring_events
                WHERE project_id = ?
                ORDER BY timestamp DESC
                LIMIT 100
                """,
                (project_id,)
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM monitoring_events
                ORDER BY timestamp DESC
                LIMIT 100
                """
            ).fetchall()

    return [dict(row) for row in rows]