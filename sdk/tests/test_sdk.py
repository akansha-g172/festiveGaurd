import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from festiveguard import FestiveGuard, FestiveGuardClient
from festiveguard.middleware import _redact


def test_redaction():
    data = _redact({"password": "secret", "card_number": "4111111111111111", "name": "Ada"})
    assert data["password"] == "[REDACTED]"
    assert data["card_number"] == "[REDACTED]"
    assert data["name"] == "Ada"


def test_public_sdk_exports():
    assert FestiveGuard is not None
    assert FestiveGuardClient is not None
