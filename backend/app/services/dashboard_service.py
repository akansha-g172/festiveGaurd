import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

DB_PATH = Path(__file__).resolve().parents[2] / "festiveguard.db"


def get_dashboard_summary():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT
                COUNT(*) AS total_requests,
                SUM(CASE WHEN status_code >= 400 THEN 1 ELSE 0 END) AS failed_requests,
                AVG(latency_ms) AS avg_latency,
                SUM(CASE WHEN latency_ms > 1000 THEN 1 ELSE 0 END) AS slow_requests
            FROM monitoring_events
        """).fetchone()

        total = row["total_requests"] or 0
        failed = row["failed_requests"] or 0

        error_rate = (failed / total * 100) if total else 0

        cutoff = (
            datetime.now(timezone.utc) - timedelta(hours=1)
        ).isoformat()

        incidents = conn.execute("""
            SELECT COUNT(DISTINCT endpoint)
            FROM monitoring_events
            WHERE timestamp >= ?
              AND (status_code >= 500 OR latency_ms > 1000)
        """, (cutoff,)).fetchone()[0]

    return {
        "total_requests": total,
        "failed_requests": failed,
        "error_rate": round(error_rate, 2),
        "avg_latency_ms": round(row["avg_latency"] or 0, 2),
        "slow_requests": row["slow_requests"] or 0,
        "active_incidents": incidents or 0
    }


def get_recent_events(limit=10):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM monitoring_events
            ORDER BY timestamp DESC
            LIMIT ?
        """, (limit,)).fetchall()

    return [dict(row) for row in rows]