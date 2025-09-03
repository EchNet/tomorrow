import os
from celery import Celery
from pathlib import Path

# Load .env settings.
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)


def make_celery():
  url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
  app = Celery("tomorrow", broker=url, backend=url)
  # sensible Celery defaults
  app.conf.update(
      task_acks_late=True,
      worker_prefetch_multiplier=1,
      task_routes={"tasks.search.*": {
          "queue": "search"
      }},
      result_expires=3600,
  )
  return app


celery = make_celery()
