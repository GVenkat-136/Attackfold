from functools import lru_cache
from typing import Annotated, Protocol

from celery import Celery
from fastapi import Depends

from app.core.settings import get_settings
from shared import sweeps


class TaskQueue(Protocol):
    def send(self, task: str, args: list[str]) -> None: ...


def route(task: str) -> dict[str, str | int]:
    """Long jobs get their own queue, so quick checks are not stuck behind them."""
    if task == sweeps.TASK_NAME:
        return {"queue": "heavy", "expires": int(sweeps.SWEEP_LIFETIME.total_seconds())}
    return {"queue": "fast", "expires": 120}


class CeleryQueue:
    """Puts jobs in a queue. The API never runs them itself."""

    def __init__(self, redis_url: str) -> None:
        self.app = Celery(broker=redis_url)
        self.app.conf.update(task_serializer="json", broker_connection_timeout=3)

    def send(self, task: str, args: list[str]) -> None:
        self.app.send_task(
            task,
            args=args,
            **route(task),
            retry=True,
            retry_policy={"max_retries": 1},
        )


@lru_cache
def get_queue() -> TaskQueue:
    return CeleryQueue(get_settings().redis_url.get_secret_value())


Queue = Annotated[TaskQueue, Depends(get_queue)]
