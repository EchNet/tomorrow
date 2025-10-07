# backend/infra/redis_client.py
import logging
import redis
from functools import lru_cache
from ssl import CERT_NONE

from ..config import get_app_config

logger = logging.getLogger(__name__)


def get_redis_url():
  app_config = get_app_config()
  return app_config.REDIS_URL


def get_redis_url_and_ssl_options():
  # Celery/Kombu SSL options
  redis_url = get_redis_url()
  redis_ssl_options = None
  if redis_url.startswith("rediss://"):
    # Policy may be configured down the road; CERT_NONE unblocks Heroku quickly.
    redis_ssl_options = {"ssl_cert_reqs": CERT_NONE}
  return redis_url, redis_ssl_options


def get_decorated_redis_url():
  redis_url, redis_ssl_options = get_redis_url_and_ssl_options()
  if redis_ssl_options:
    sep = "?"
    redis_url = f"{redis_url}{sep}ssl_cert_reqs=CERT_NONE"  # ssl_cert_reqs param value is symbol not its numeric value.

  logger.info(f"DECORATED REDIS url={redis_url}")
  return redis_url


@lru_cache(maxsize=1)
def _pool(redis_url: str, **kw) -> redis.ConnectionPool:
  # One pool for the whole process; cheap to create Redis clients against it.
  return redis.ConnectionPool.from_url(
      redis_url,
      health_check_interval=30,  # keep long-lived conns healthy
      max_connections=50,  # tune per dyno/worker
      **kw,
  )


def get_redis() -> redis.Redis:
  """Return a Redis client sharing the global pool (safe to call often)."""
  redis_url, redis_ssl_options = get_redis_url_and_ssl_options()

  # Merge default options with overrides
  # Keep decode_responses=True globally since values are always treated as JSON.
  options = dict(decode_responses=True, socket_timeout=5, socket_connect_timeout=5)
  if redis_ssl_options:
    options = {**options, **redis_ssl_options}

  return redis.Redis(connection_pool=_pool(redis_url, **options))


# Other helpers


def get_pipeline(transaction: bool = True) -> redis.client.Pipeline:
  return get_redis().pipeline(transaction=transaction)


def get_pubsub() -> redis.client.PubSub:
  return get_redis().pubsub()
