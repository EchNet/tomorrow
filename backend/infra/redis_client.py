# backend/infra/redis_client.py
import logging
import redis
from functools import lru_cache
from ssl import CERT_NONE
from urllib.parse import urlsplit, parse_qs

from ..config import get_app_config

logger = logging.getLogger(__name__)


def _parse_query_params(s: str) -> dict:
  """Parse full URL or query string into a dict."""
  q = urlsplit(s).query or s.lstrip('?#')
  d = parse_qs(q, keep_blank_values=False, strict_parsing=False)
  return {k: vals[-1] if vals else "" for k, vals in d.items()}


def get_redis_url():
  app_config = get_app_config()
  redis_url = app_config.REDIS_URL

  # If using TLS (rediss://) and caller didn't set ssl_cert_reqs, provide one so
  # clients don't error on Heroku Redis.
  qp = _parse_query_params(redis_url)
  if redis_url.startswith("rediss://") and ("ssl_cert_reqs" not in qp):
    sep = "&" if qp else "?"
    redis_url = f"{redis_url}{sep}ssl_cert_reqs=CERT_NONE"

  logger.info(f"REDIS url={redis_url}")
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


# Keep decode_responses=True globally since values are always treated as JSON.
DEFAULT_KW = dict(decode_responses=True, socket_timeout=5, socket_connect_timeout=5)


def get_redis(**kw) -> redis.Redis:
  """Return a Redis client sharing the global pool (safe to call often)."""
  redis_url = get_redis_url()

  # Merge defaults with overrides
  merged = {**DEFAULT_KW, **kw}

  # Ensure redis-py gets an SSL setting when using rediss://
  if redis_url.startswith("rediss://") and "ssl_cert_reqs" not in merged:
    merged["ssl_cert_reqs"] = CERT_NONE

  return redis.Redis(connection_pool=_pool(redis_url, **merged), **merged)


# Other helpers


def get_pipeline(transaction: bool = True) -> redis.client.Pipeline:
  return get_redis().pipeline(transaction=transaction)


def get_pubsub() -> redis.client.PubSub:
  return get_redis().pubsub()
