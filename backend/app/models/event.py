from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime, timezone
import uuid


class MonitoringEvent(BaseModel):
    event_id: str = Field(
        default_factory=lambda: str(uuid.uuid4())
    )

    project_id: str

    endpoint: str
    method: str

    status_code: int
    latency_ms: float

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    error_type: Optional[str] = None