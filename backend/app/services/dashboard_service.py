import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[2] / "festiveguard.db"


def _connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_dashboard_summary(project_id=None):
    with _connection() as conn:
        where = " WHERE project_id = ?" if project_id else ""
        params = (project_id,) if project_id else ()
        row = conn.execute(f"""
            SELECT COUNT(*) total_requests,
                   SUM(CASE WHEN status_code >= 400 THEN 1 ELSE 0 END) failed_requests,
                   SUM(CASE WHEN status_code < 400 THEN 1 ELSE 0 END) successful_requests,
                   AVG(latency_ms) avg_latency
            FROM monitoring_events{where}
        """, params).fetchone()
        incident_where = " WHERE status = 'active'"
        incident_params = ()
        if project_id:
            incident_where += " AND project_id = ?"
            incident_params = (project_id,)
        active_incidents = conn.execute(
            f"SELECT COUNT(*) FROM incidents{incident_where}", incident_params
        ).fetchone()[0]
        slowest = conn.execute(f"""
            SELECT endpoint, COUNT(*) request_count,
                   ROUND(AVG(latency_ms), 2) avg_latency_ms,
                   ROUND(MAX(latency_ms), 2) max_latency_ms
            FROM monitoring_events{where}
            GROUP BY endpoint
            ORDER BY avg_latency_ms DESC LIMIT 5
        """, params).fetchall()

    total = row["total_requests"] or 0
    failed = row["failed_requests"] or 0
    successful = row["successful_requests"] or 0
    avg_latency = round(row["avg_latency"] or 0, 2)
    error_rate = round((failed / total * 100) if total else 0, 2)
    health = "healthy" if active_incidents == 0 else "degraded"
    if error_rate >= 30:
        health = "critical"

    return {
        "total_requests": total,
        "successful_requests": successful,
        "failed_requests": failed,
        "error_rate": error_rate,
        "avg_latency_ms": avg_latency,
        "slowest_endpoints": [dict(item) for item in slowest],
        "active_incidents": active_incidents or 0,
        "application_health": health,
    }


def get_recent_events(limit=10, project_id=None, endpoint=None):
    with _connection() as conn:
        clauses = []
        params = []
        if project_id:
            clauses.append("project_id = ?")
            params.append(project_id)
        if endpoint:
            clauses.append("endpoint = ?")
            params.append(endpoint)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        params.append(limit)
        rows = conn.execute(
            f"SELECT * FROM monitoring_events{where} ORDER BY timestamp DESC LIMIT ?", params
        ).fetchall()
    return [dict(row) for row in rows]