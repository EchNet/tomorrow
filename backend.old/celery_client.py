from celery import Celery
from backend.config import get_app_config


def get_celery_client() -> Celery:
  cfg = get_app_config()
  c = Celery(broker=cfg.REDIS_URL, backend=cfg.REDIS_URL)
  # mirror queue name if you use a non-default queue
  c.conf.task_default_queue = "tomorrow"
  c.conf.task_default_routing_key = "tomorrow"
  return c
