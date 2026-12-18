from fastapi import APIRouter, HTTPException

from app.services.event_service import get_connection
from app.services.dashboard_service import get_dashboard_summary

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("/")
def list_projects():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


@router.get("/{project_id}")
def project_detail(project_id: str):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")
    return dict(row)


@router.get("/{project_id}/metrics")
def project_metrics(project_id: str):
    with get_connection() as conn:
        exists = conn.execute("SELECT 1 FROM projects WHERE project_id = ?", (project_id,)).fetchone()
    if not exists:
        raise HTTPException(status_code=404, detail="Project not found")
    return get_dashboard_summary(project_id)
