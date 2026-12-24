import pytest

from workers.app import app
from workers.settings import WorkerSettings


def test_fast_and_heavy_queues() -> None:
    assert {queue.name for queue in app.conf.task_queues} == {"fast", "heavy"}
    assert app.conf.task_default_queue == "fast"


def test_settings_hide_secrets_and_ignore_others(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_URL", "redis://:test-value-not-real@localhost:6379/0")
    monkeypatch.setenv("SESSION_SECRET", "unused")
    settings = WorkerSettings()
    assert "test-value-not-real" not in repr(settings)
    assert not hasattr(settings, "session_secret")
