from celery import Celery
from pathlib import Path

# Load .env settings.
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)

from .config import get_app_config


def make_celery():
  app_config = get_app_config()
  redis_url = app_config.REDIS_URL
  app = Celery(
      "tomorrow",
      broker=redis_url,
      backend=redis_url,
      include=["backend.tasks.tomorrow"],
  )
  app.set_default()

  # sensible Celery defaults
  app.conf.update(task_acks_late=True,
                  task_default_queue="tomorrow",
                  task_default_routing_key="tomorrow",
                  worker_prefetch_multiplier=1,
                  task_routes={
                      "tasks.tomorrow.run": {
                          "queue": "tomorrow",
                          "routing_key": "tomorrow"
                      },
                  })
  return app


celery = make_celery()
