import asyncio
import os
import time
import re
from base64 import b64decode

from starlette.middleware.base import BaseHTTPMiddleware

from festiveguard.client import FestiveGuardClient


SENSITIVE_NAMES = {
    "password", "passwd", "secret", "authorization", "cookie", "set-cookie",
    "access_token", "refresh_token", "api_key", "apikey", "card", "card_number",
    "cvv", "cvc", "payment", "credit_card", "x-api-key", "x-festiveguard-key",
}


def _redact(value, key=""):
    if key.lower().replace("-", "_") in SENSITIVE_NAMES:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(item, key) for item in value]
    if isinstance(value, str):
        text = value
        for pattern in (r"(?i)(password|passwd|secret|token|authorization)\s*[:=]\s*[^\s,;]+",
                        r"\b\d{12,19}\b"):
            text = re.sub(pattern, "[REDACTED]", text)
        return text
    return value


class FestiveGuardMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, project_id: str, api_key: str,
                 backend_url: str = "http://127.0.0.1:8000"):
        super().__init__(app)
        self.project_id = project_id
        self.client = FestiveGuardClient(project_id, api_key, backend_url)
        self.backend_url = backend_url.rstrip("/")

    async def dispatch(self, request, call_next):
        if request.url.path.startswith("/api/v1/"):
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        error_type = None
        error_message = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        except Exception as exc:
            error_type = type(exc).__name__
            error_message = _redact(str(exc))
            raise
        finally:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)

            query = _redact(dict(request.query_params.multi_items()))
            headers = {}
            for name, value in request.headers.items():
                normal = name.lower().replace("-", "_")
                if normal not in SENSITIVE_NAMES and name.lower() not in (
                    "authorization", "cookie", "x-api-key", "x-festiveguard-key"
                ):
                    headers[name] = _redact(value, name)

            body = None
            try:
                raw_body = await request.body()
                if raw_body:
                    content_type = request.headers.get("content-type", "")
                    if "json" in content_type:
                        import json
                        body = _redact(json.loads(raw_body))
                    else:
                        body = "[CAPTURED TEXT]"
            except Exception:
                body = None

            event = {
                "endpoint": request.url.path,
                "method": request.method,
                "status_code": status_code,
                "latency_ms": latency_ms,
                "error_type": error_type,
                "error_message": error_message,
                "request_snapshot": {
                    "method": request.method,
                    "path": request.url.path,
                    "query": query,
                    "headers": headers,
                    "body": body,
                },
            }
            asyncio.create_task(asyncio.to_thread(self.client.send_event, event))