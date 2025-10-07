from celery import Celery

from config import get_app_config

celery = Celery("proj", broker="redis://localhost:6379/0")
app_config = get_app_config()

celery.conf.update(
    broker_url=app_config.REDIS_URL,
    result_backend=app_config.REDIS_URL,
    task_serializer="json",
    accept_content=["json"],
    timezone="UTC",
)
celery.autodiscover_tasks(["tasks"])


@celery.on_after_configure.connect
def setup_logging(sender, **kwargs):
  from log_config import configure_logging
  configure_logging(context="worker", debug=app_config.DEBUG)
