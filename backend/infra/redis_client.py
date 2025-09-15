# backend/infra/redis_client.py
import redis
from functools import lru_cache

DEFAULT_URL = "redis://localhost:6379/0"

# Keep decode_responses=True globally since you treat values as text/JSON.
DEFAULT_KW = dict(decode_responses=True, socket_timeout=5, socket_connect_timeout=5)

_redis_url = DEFAULT_URL


@lru_cache(maxsize=1)
def _pool(url: str = DEFAULT_URL, **kw) -> redis.ConnectionPool:
  # One pool for the whole process; cheap to create Redis clients against it.
  return redis.ConnectionPool.from_url(
      url,
      health_check_interval=30,  # keep long-lived conns healthy
      max_connections=50,  # tune per dyno/worker
      **kw)


def set_redis_url(url: str):
  """Set/replace the Redis URL at runtime (e.g., app factory), clearing the cached pool."""
  global _redis_url
  _redis_url = url
  _pool.cache_clear()


def get_redis(url: str | None = None, **kw) -> redis.Redis:
  """Return a Redis client sharing the global pool (safe to call often)."""
  if url is None:
    url = _redis_url
  # Merge defaults with overrides
  merged = {**DEFAULT_KW, **kw}
  return redis.Redis(connection_pool=_pool(url, **merged), **merged)


# Other helpers


def get_pipeline(transaction: bool = True) -> redis.client.Pipeline:
  return get_redis().pipeline(transaction=transaction)


def get_pubsub() -> redis.client.PubSub:
  return get_redis().pubsub()
