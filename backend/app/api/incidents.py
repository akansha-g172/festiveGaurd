from fastapi import APIRouter, HTTPException
import sqlite3

from app.services.event_service import get_connection

router = APIRouter(prefix="/incidents", tags=["Incidents"])

@router.get("/")
def list_incidents(status: str = "all"):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        if status == "all":
            rows = conn.execute("""
                SELECT * FROM incidents
                ORDER BY
                    CASE severity
                        WHEN 'critical' THEN 1
                        ELSE 2
                    END,
                    last_seen DESC
            """).fetchall()
        else:
            rows = conn.execute("""
                SELECT * FROM incidents
                WHERE status = ?
                ORDER BY last_seen DESC
            """, (status,)).fetchall()

    return [dict(row) for row in rows]


@router.post("/{incident_id}/resolve")
def resolve_incident(incident_id: str):
    from datetime import datetime, timezone

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE incidents
            SET status = 'resolved',
                resolved_at = ?
            WHERE incident_id = ?
              AND status = 'active'
        """, (
            datetime.now(timezone.utc).isoformat(),
            incident_id
        ))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Active incident not found"
            )

    return {
        "message": "Incident resolved successfully",
        "incident_id": incident_id
    }