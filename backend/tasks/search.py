import json, time, os
from .celery_app import celery
import redis

r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
STREAM_MAXLEN = 2000  # auto-trim per circuit stream


def _emit(circuit_id, kind, payload):
  r.xadd(f"stream:circuit:{circuit_id}", {
      "event": kind,
      "data": json.dumps(payload)
  },
         maxlen=STREAM_MAXLEN,
         approximate=True)


def _cancelled(circuit_id):
  return r.get(f"kv:circuit:{circuit_id}:cancelled") == b"1"


@celery.task(name="tasks.search.run", bind=True)
def run(self, circuit_id, params):
  _emit(circuit_id, "start", {"params": params})
  providers = ["places", "events", "hikes"]  # example buckets
  for p in providers:
    if _cancelled(circuit_id):
      _emit(circuit_id, "cancelled", {})
      return
    # Fake chunking; replace with real provider calls / paging
    for i in range(3):
      if _cancelled(circuit_id):
        _emit(circuit_id, "cancelled", {})
        return
      # ... fetch a page from provider p ...
      time.sleep(0.2)  # simulate network
      _emit(circuit_id, "result", {
          "provider": p,
          "item": {
              "id": f"{p}-{i}",
              "score": 0.9 - i * 0.1
          }
      })
    _emit(circuit_id, "progress", {"provider": p, "done": True})
  _emit(circuit_id, "done", {})
