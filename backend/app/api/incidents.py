from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timezone
import sqlite3

from app.services.event_service import get_connection, get_events

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("/")
def list_incidents(status: str = "all", project_id: str | None = Query(default=None)):
    with get_connection() as conn:
        where = []
        params = []
        if status != "all":
            where.append("status = ?")
            params.append(status)
        if project_id:
            where.append("project_id = ?")
            params.append(project_id)
        sql = "SELECT * FROM incidents"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY last_seen DESC"
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


@router.get("/{incident_id}")
def incident_detail(incident_id: str):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = dict(row)
    events = get_events(incident["project_id"], incident["endpoint"] if incident["endpoint"] != "*" else None, 100)
    incident["related_events"] = events
    return incident


@router.post("/{incident_id}/resolve")
def resolve_incident(incident_id: str):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE incidents SET status = 'resolved', resolved_at = ?
            WHERE incident_id = ? AND status = 'active'
        """, (datetime.now(timezone.utc).isoformat(), incident_id))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Active incident not found")
    return {"message": "Incident resolved successfully", "incident_id": incident_id}


@router.post("/{incident_id}/reopen")
def reopen_incident(incident_id: str):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE incidents SET status = 'active', resolved_at = NULL
            WHERE incident_id = ? AND status = 'resolved'
        """, (incident_id,))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Resolved incident not found")
    return {"message": "Incident reopened successfully", "incident_id": incident_id}