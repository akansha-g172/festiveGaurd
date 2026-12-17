import os

from fastapi import APIRouter, HTTPException, Header, Query

from app.models.event import MonitoringEvent
from app.services.event_service import store_event, get_events

router = APIRouter(prefix="/events", tags=["Monitoring Events"])

API_KEY = os.getenv("FESTIVEGUARD_API_KEY", "local-dev-key")


@router.post("/")
def ingest_event(
    event: MonitoringEvent,
    x_festiveguard_key: str = Header(...)
):
    if x_festiveguard_key != API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid FestiveGuard API key"
        )

    store_event(event)

    return {
        "message": "Event received successfully",
        "event_id": event.event_id
    }


@router.get("/")
def list_events(
    project_id: str = Query(default=None)
):
    return get_events(project_id)