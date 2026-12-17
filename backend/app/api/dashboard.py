from fastapi import APIRouter, Query

from app.services.dashboard_service import (
    get_dashboard_summary,
    get_recent_events
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary():
    return get_dashboard_summary()


@router.get("/recent-events")
def recent_events(limit: int = Query(default=10, ge=1, le=100)):
    return get_recent_events(limit)