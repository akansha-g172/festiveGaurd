from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime, timezone
import uuid


class MonitoringEvent(BaseModel):
    event_id: str = Field(
        default_factory=lambda: str(uuid.uuid4())
    )

    project_id: str

    endpoint: str
    method: str

    status_code: int = Field(ge=100, le=599)
    latency_ms: float = Field(ge=0)

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    error_type: Optional[str] = None
    error_message: Optional[str] = None
    request_snapshot: Dict[str, Any] = Field(default_factory=dict)