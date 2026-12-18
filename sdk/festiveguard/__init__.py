from .middleware import FestiveGuardMiddleware
from .client import FestiveGuardClient


class FestiveGuard:
    def __init__(
        self,
        app,
        api_key: str,
        project_id: str = "festive-store",
        backend_url: str = "http://127.0.0.1:8000",
    ):
        app.add_middleware(
            FestiveGuardMiddleware,
            project_id=project_id,
            api_key=api_key,
            backend_url=backend_url,
        )


__all__ = ["FestiveGuard", "FestiveGuardMiddleware", "FestiveGuardClient"]