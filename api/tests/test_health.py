import pytest
from fastapi.testclient import TestClient

from app.core.settings import ApiSettings
from app.main import app


def test_health() -> None:
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_settings_hide_secrets_and_ignore_others(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SESSION_SECRET", "test-value-not-real")
    monkeypatch.setenv("GROQ_API_KEY", "unused")
    settings = ApiSettings()
    assert "test-value-not-real" not in repr(settings)
    assert not hasattr(settings, "groq_api_key")
