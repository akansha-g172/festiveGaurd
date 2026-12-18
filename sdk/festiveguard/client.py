import httpx


class FestiveGuardClient:
    def __init__(
        self,
        project_id: str,
        api_key: str,
        backend_url: str = "http://127.0.0.1:8000",
    ):
        self.project_id = project_id
        self.api_key = api_key
        self.backend_url = backend_url.rstrip("/")

    def send_event(self, event: dict):
        payload = {**event, "project_id": self.project_id}
        try:
            response = httpx.post(
                f"{self.backend_url}/api/v1/events/",
                json=payload,
                headers={"x-festiveguard-key": self.api_key},
                timeout=2.0,
            )
            response.raise_for_status()
            return True
        except (httpx.HTTPError, httpx.InvalidURL, ValueError):
            return False