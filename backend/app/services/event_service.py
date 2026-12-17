import sqlite3
import json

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


def store_event(event: MonitoringEvent):
    with get_connection() as conn:
        conn.execute("""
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