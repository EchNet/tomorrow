from celery import Celery
from pathlib import Path
from ssl import CERT_NONE

# Load .env settings.
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)

from backend.infra.redis_client import get_redis_url


def make_celery():
  redis_url = get_redis_url()

  app = Celery(
      "tomorrow",
      broker=redis_url,
      backend=redis_url,
      include=["backend.tasks.stubs"],  # ensure tasks are imported/registered
  )
  app.set_default()

  # Celery/Kombu SSL options (so it won’t complain even if URL lacks params)
  if redis_url.startswith("rediss://"):
    # Choose policy via env later if you want; CERT_NONE unblocks Heroku quickly.
    app.conf.broker_use_ssl = {"ssl_cert_reqs": CERT_NONE}
    app.conf.redis_backend_use_ssl = {"ssl_cert_reqs": CERT_NONE}

  # Sensible Celery defaults
  app.conf.update(
      task_acks_late=True,
      worker_prefetch_multiplier=1,
      task_default_queue="tomorrow",
      task_default_routing_key="tomorrow",
      broker_connection_retry_on_startup=True,
      # Route our two tasks to the "tomorrow" queue (support both dotted and explicit names)
      task_routes={
          "backend.tasks.stubs.run_aggregator": {
              "queue": "tomorrow",
              "routing_key": "tomorrow"
          },
          "backend.tasks.stubs.run_provider": {
              "queue": "tomorrow",
              "routing_key": "tomorrow"
          },
          "tasks.run_aggregator": {
              "queue": "tomorrow",
              "routing_key": "tomorrow"
          },
          "tasks.run_provider": {
              "queue": "tomorrow",
              "routing_key": "tomorrow"
          },
      },
      # Optional niceties:
      result_expires=3600,  # 1 hour
      timezone="America/New_York",
      enable_utc=True,
  )
  return app


celery = make_celery()
