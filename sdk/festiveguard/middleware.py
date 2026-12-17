import time
import asyncio
from starlette.middleware.base import BaseHTTPMiddleware

from festiveguard.client import FestiveGuardClient


class FestiveGuardMiddleware(BaseHTTPMiddleware):

    def __init__(
        self,
        app,
        project_id: str,
        api_key: str,
        backend_url: str = "http://127.0.0.1:8000"
    ):
        super().__init__(app)

        self.client = FestiveGuardClient(
            project_id=project_id,
            api_key=api_key,
            backend_url=backend_url
        )

    async def dispatch(self, request, call_next):

        start_time = time.perf_counter()
        status_code = 500
        error_type = None

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response

        except Exception as exc:
            error_type = type(exc).__name__
            raise

        finally:
            latency_ms = (
                time.perf_counter() - start_time
            ) * 1000

            event = {
                "endpoint": request.url.path,
                "method": request.method,
                "status_code": status_code,
                "latency_ms": round(latency_ms, 2),
                "error_type": error_type
            }

            # Avoid blocking the application's event loop.
            asyncio.create_task(
                asyncio.to_thread(self.client.send_event, event)
            )