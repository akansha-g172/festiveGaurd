from fastapi import APIRouter, HTTPException

from app.services.event_service import get_connection

router = APIRouter(prefix="/diagnostics", tags=["Diagnostics"])


@router.get("/incidents/{incident_id}")
def diagnose_incident(incident_id: str):
    with get_connection() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)).fetchone()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    incident = dict(incident)

    facts = [
        f"Endpoint {incident['endpoint']} has incident type {incident['incident_type']}.",
        f"The incident affected {incident.get('affected_request_count') or incident.get('occurrence_count') or 1} requests.",
        f"Average observed latency is {round(incident.get('average_latency') or 0, 2)} ms.",
        f"Current incident status is {incident['status']}.",
    ]

    explanations = []
    steps = []
    incident_type = incident["incident_type"]
    if incident_type in ("REPEATED_SERVER_ERRORS", "ERROR_RATE_SPIKE"):
        explanations.append("Observed server failures may indicate an application, dependency, or infrastructure failure.")
        steps.extend([
            "Inspect the related failed request messages and exception types.",
            "Check application logs around the first and last occurrence timestamps.",
            "Verify downstream dependencies and resource availability.",
        ])
    elif incident_type in ("LATENCY_ANOMALY", "SLOW_RESPONSE"):
        explanations.append("The endpoint has a higher than configured or observed response latency.")
        steps.extend([
            "Inspect database queries and external API calls on this endpoint.",
            "Review CPU, memory, connection pool, and thread usage.",
            "Compare latency across normal and slow requests.",
        ])
    elif incident_type == "TRAFFIC_SPIKE":
        explanations.append("Request volume exceeded the configured rolling traffic threshold.")
        steps.extend([
            "Check whether the increase is legitimate seasonal traffic or automated load.",
            "Inspect capacity, concurrency limits, and rate limiting.",
        ])
    else:
        explanations.append("Available telemetry is insufficient to identify a specific root cause.")
        steps.append("Review related monitoring events for additional evidence.")

    return {
        "incident_id": incident_id,
        "facts": facts,
        "potential_cause": " ".join(explanations),
        "suggested_investigation": steps,
        "provider": "deterministic-rule-engine",
    }
