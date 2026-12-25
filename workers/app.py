from celery import Celery
from kombu import Queue

from workers.settings import get_settings

FAST_QUEUE = "fast"
HEAVY_QUEUE = "heavy"

redis_url = get_settings().redis_url.get_secret_value()

app = Celery(
    "attackfold",
    broker=redis_url,
    backend=redis_url,
    include=["workers.tasks.verification", "workers.tasks.sweeps", "workers.tasks.versions"],
)
app.conf.update(
    task_queues=(Queue(FAST_QUEUE), Queue(HEAVY_QUEUE)),
    task_default_queue=FAST_QUEUE,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    broker_connection_retry_on_startup=True,
)
