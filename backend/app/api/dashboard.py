from fastapi import APIRouter, Query

from app.services.dashboard_service import (
    get_dashboard_summary,
    get_recent_events
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(project_id: str | None = Query(default=None)):
    return get_dashboard_summary(project_id)


@router.get("/recent-events")
def recent_events(
    limit: int = Query(default=100, ge=1, le=500),
    project_id: str | None = Query(default=None),
    endpoint: str | None = Query(default=None),
):
    return get_recent_events(limit, project_id, endpoint)