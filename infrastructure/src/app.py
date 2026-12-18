import os
import json
import uuid
import hmac
import boto3

from decimal import Decimal
from datetime import datetime, timezone
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError


# --------------------------------------------------
# AWS CONFIGURATION
# --------------------------------------------------

dynamodb = boto3.resource("dynamodb")

events_table = dynamodb.Table(os.environ["EVENTS_TABLE"])
incidents_table = dynamodb.Table(os.environ["INCIDENTS_TABLE"])

API_KEY = os.environ["INGESTION_API_KEY"]


# --------------------------------------------------
# RESPONSE HELPER
# --------------------------------------------------

def decimal_serializer(value):
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)

    raise TypeError(f"Type {type(value)} not serializable")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body, default=decimal_serializer)
    }


# --------------------------------------------------
# INCIDENT MANAGEMENT
# --------------------------------------------------

def get_incidents(project_id):

    result = incidents_table.query(
        KeyConditionExpression=Key("project_id").eq(project_id)
    )

    incidents = result.get("Items", [])

    # Handle pagination.
    while "LastEvaluatedKey" in result:
        result = incidents_table.query(
            KeyConditionExpression=Key("project_id").eq(project_id),
            ExclusiveStartKey=result["LastEvaluatedKey"]
        )

        incidents.extend(result.get("Items", []))

    incidents.sort(
        key=lambda item: item.get("last_seen", ""),
        reverse=True
    )

    return incidents


def resolve_incident(project_id, incident_id):

    try:
        result = incidents_table.update_item(
            Key={
                "project_id": project_id,
                "incident_id": incident_id
            },
            UpdateExpression="""
                SET #status = :resolved,
                    resolved_at = :now
            """,
            ConditionExpression="attribute_exists(incident_id)",
            ExpressionAttributeNames={
                "#status": "status"
            },
            ExpressionAttributeValues={
                ":resolved": "resolved",
                ":now": datetime.now(timezone.utc).isoformat()
            },
            ReturnValues="ALL_NEW"
        )

        return result.get("Attributes", {})

    except ClientError as error:

        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return None

        raise


# --------------------------------------------------
# EVENT INGESTION
# --------------------------------------------------

def process_event(body):

    required_fields = [
        "project_id",
        "endpoint",
        "method",
        "status_code",
        "latency_ms"
    ]

    for field in required_fields:
        if field not in body:
            return response(400, {
                "error": f"Missing required field: {field}"
            })

    project_id = str(body["project_id"])
    endpoint = str(body["endpoint"])
    http_method = str(body["method"])

    status_code = int(body["status_code"])
    latency_ms = float(body["latency_ms"])

    if (
        not project_id
        or not endpoint.startswith("/")
        or not http_method
        or not 100 <= status_code <= 599
        or not 0 <= latency_ms < 3600000
    ):
        return response(400, {
            "error": "Invalid monitoring event"
        })

    event_id = str(body.get("event_id") or uuid.uuid4())

    timestamp = body.get("timestamp") or (
        datetime.now(timezone.utc).isoformat()
    )

    event_key = f"{timestamp}#{event_id}"

    item = {
        "project_id": project_id,
        "event_key": event_key,
        "event_id": event_id,
        "endpoint": endpoint,
        "method": http_method,
        "status_code": status_code,
        "latency_ms": Decimal(str(latency_ms)),
        "timestamp": timestamp,
        "error_type": body.get("error_type")
    }

    # Store event only once.
    try:
        events_table.put_item(
            Item=item,
            ConditionExpression=(
                "attribute_not_exists(project_id) "
                "AND attribute_not_exists(event_key)"
            )
        )

    except ClientError as error:

        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return response(200, {
                "message": "Event already processed",
                "event_id": event_id
            })

        raise

    # Event-level incident detection.
    incident_type = None
    severity = None

    if status_code >= 500:
        incident_type = "SERVER_ERROR"
        severity = "critical"

    elif latency_ms > 1000:
        incident_type = "SLOW_RESPONSE"
        severity = "warning"

    if incident_type:

        incident_id = f"{endpoint}#{incident_type}"

        incidents_table.update_item(
            Key={
                "project_id": project_id,
                "incident_id": incident_id
            },
            UpdateExpression="""
                SET endpoint = :endpoint,
                    incident_type = :type,
                    severity = :severity,
                    description = :description,
                    #status = :status,
                    last_seen = :now,
                    first_seen = if_not_exists(first_seen, :now)
                ADD occurrence_count :one
            """,
            ExpressionAttributeNames={
                "#status": "status"
            },
            ExpressionAttributeValues={
                ":endpoint": endpoint,
                ":type": incident_type,
                ":severity": severity,
                ":description": (
                    f"{incident_type} detected on {endpoint}"
                ),
                ":status": "active",
                ":now": timestamp,
                ":one": 1
            }
        )

    return response(200, {
        "message": "Event processed successfully",
        "event_id": event_id,
        "incident_type": incident_type
    })


# --------------------------------------------------
# MAIN LAMBDA HANDLER
# --------------------------------------------------

def handler(event, context):

    method = event.get("requestContext", {}).get(
        "http", {}
    ).get("method", "")

    path = event.get("rawPath", "")

    # Health check (does not require API key).
    if method == "GET" and path.endswith("/health"):
        return response(200, {
            "status": "healthy",
            "service": "FestiveGuard Cloud"
        })

    # API key authentication.
    headers = {
        key.lower(): value
        for key, value in event.get("headers", {}).items()
    }

    supplied_key = headers.get("x-api-key", "")

    if not hmac.compare_digest(supplied_key, API_KEY):
        return response(401, {
            "error": "Invalid API key"
        })

    try:

        # ------------------------------------------
        # GET /incidents
        # ------------------------------------------

        if method == "GET" and path.endswith("/incidents"):

            query_params = event.get("queryStringParameters") or {}

            project_id = query_params.get("project_id")

            if not project_id:
                return response(400, {
                    "error": "project_id is required"
                })

            incidents = get_incidents(project_id)

            return response(200, {
                "incidents": incidents,
                "count": len(incidents)
            })

        # ------------------------------------------
        # POST /incidents/resolve
        # ------------------------------------------

        if method == "POST" and path.endswith("/incidents/resolve"):

            body = json.loads(event.get("body") or "{}")

            project_id = body.get("project_id")
            incident_id = body.get("incident_id")

            if not project_id or not incident_id:
                return response(400, {
                    "error": "project_id and incident_id are required"
                })

            incident = resolve_incident(
                project_id,
                incident_id
            )

            if not incident:
                return response(404, {
                    "error": "Incident not found"
                })

            return response(200, {
                "message": "Incident resolved successfully",
                "incident": incident
            })

        # ------------------------------------------
        # POST /events
        # ------------------------------------------

        if method == "POST" and path.endswith("/events"):

            body = json.loads(event.get("body") or "{}")

            return process_event(body)

        # ------------------------------------------
        # UNKNOWN ROUTE
        # ------------------------------------------

        return response(404, {
            "error": "Route not found"
        })

    except (ValueError, TypeError, json.JSONDecodeError):
        return response(400, {
            "error": "Invalid request payload"
        })

    except Exception as error:
        print(f"Unexpected processing error: {str(error)}")

        return response(500, {
            "error": "Internal server error"
        })