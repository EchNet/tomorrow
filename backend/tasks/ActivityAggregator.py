# backend/tasks/ActivityAggregator.py
import os, importlib, json, uuid, time, logging, redis
from typing import Iterable, Type

from .ActivityProvider import ActivityProvider
from .GooglePlacesProvider import GooglePlacesProvider
from .GenericProvider import GenericProvider

logger = logging.getLogger(__name__)


def sse(event: str | None, data: dict | str) -> str:
  payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
  return (f"event: {event}\n" if event else "") + f"data: {payload}\n\n"


class ActivityAggregator:
  """
    Fan-out / Fan-in aggregator:
      * Launch providers (Celery)
      * Read their Redis Streams
      * Score + filter
      * Forward to client over SSE
      * Track completion + cleanup
  """
  DEFAULT_PROVIDERS = [GooglePlacesProvider, GenericProvider]

  def __init__(self, params: dict):
    self.params = params
    self.lat = float(params["lat"])
    self.lng = float(params["lng"])
    self.date = params["date"]

    # Providers may be overridden (for tests)
    self.providers = self.DEFAULT_PROVIDERS

    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    self.redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    self.circuit_id = str(uuid.uuid4())

    # Status/circuit keys
    self.circuit_key = f"circuit:{self.circuit_id}"
    # Each provider writes to: results:{circuit_id}:{ProviderName}
    self.stream_keys = {
        prov.__name__: f"results:{self.circuit_id}:{prov.__name__}"
        for prov in self.providers
    }

    # Completion bookkeeping
    self.done = {prov.__name__: False for prov in self.providers}

    # Scoring config
    self.threshold = float(os.getenv("AGGREGATOR_MIN_SCORE", "0.40"))

    # Overall timeout (s)
    self.hard_timeout = int(os.getenv("AGGREGATOR_TIMEOUT_SEC", "30"))

  def override_providers(self, provider_class_names):

    def get_provider_class(p):
      module_path, cls_name = p.rsplit(".", 1)
      ProviderClass = getattr(importlib.import_module(module_path), cls_name)
      if not issubclass(ProviderClass, ActivityProvider):
        raise TypeError(f"{provider} is not an ActivityProvider subclass")
      return ProviderClass

    self.providers = [get_provider_class(p) for p in provider_class_names]

  # -------------------- lifecycle helpers --------------------

  def _open_circuit(self, ttl_sec: int = 1800):
    # Mark circuit alive; providers read this to decide cancellation
    self.redis.hset(self.circuit_key, mapping={"cancelled": "0", "started": "1"})
    self.redis.expire(self.circuit_key, ttl_sec)
    logger.info("Aggregator circuit opened id=%s", self.circuit_id)

  def _close_circuit(self):
    try:
      self.redis.hset(self.circuit_key, mapping={"cancelled": "1", "finished": "1"})
      # Optionally delete keys now; or let TTL handle it
      # self.redis.delete(self.circuit_key)
    except Exception:
      logger.exception("closing circuit failed")

  def _launch_providers(self):
    for prov in self.providers:
      dotted = f"{prov.__module__}.{prov.__name__}"
      run_provider_class.delay(dotted, self.circuit_id, self.params)
      logger.info("Launched provider=%s circuit=%s", dotted, self.circuit_id)

  # -------------------- scoring / filtering --------------------

  def score(self, activity: dict) -> float:
    """
        Uniform scoring pass. Keep it simple; you can replace later.
        Uses a few soft signals if present; defaults to 0.5.
        """
    s = float(activity.get("score_hint", 0.5))
    # Nudge based on drive time if present
    drive = activity.get("place", {}).get("drive_min")
    if isinstance(drive, (int, float)):
      if drive <= 10: s += 0.1
      elif drive >= 30: s -= 0.1
    # Clamp to [0,1]
    return max(0.0, min(1.0, s))

  def passes(self, score: float) -> bool:
    return score >= self.threshold

  # -------------------- core streaming loop (SSE) --------------------

  def run(self):
    """
        SSE generator: yields text chunks ("event: ...\n data: ...\n\n").
        Wire this directly to a Flask `Response(stream_with_context(...), mimetype='text/event-stream')`.
        """
    self._open_circuit()
    start = time.time()

    # Fan-out to providers
    self._launch_providers()

    # Tell client the circuit id upfront
    yield sse("hello", {"circuit_id": self.circuit_id, "providers": list(self.stream_keys)})

    # For XREAD across multiple streams: maintain last IDs per stream
    last_ids = {name: "0-0" for name in self.stream_keys.keys()}

    try:
      while True:
        # Bail-out conditions
        if all(self.done.values()):
          yield sse("done", {"reason": "all_providers_done"})
          break
        if time.time() - start > self.hard_timeout:
          yield sse("done", {"reason": "timeout", "done": self.done})
          break

        # Build XREAD dict of {stream_key: last_id}
        streams = {self.stream_keys[name]: last_ids[name] for name in last_ids}

        # Block up to 5s for new entries
        resp = self.redis.xread(streams, block=5000, count=100)
        if not resp:
          continue

        for stream_key, entries in resp:
          # Map back to provider name
          provider_name = next((n for n, k in self.stream_keys.items() if k == stream_key), None)
          if provider_name is None:
            continue

          for xid, fields in entries:
            last_ids[provider_name] = xid
            msg = json.loads(fields.get("json", "{}"))
            mtype = msg.get("status")

            if mtype in ("start", "started"):
              yield sse("provider_started", {"provider": provider_name})
              continue
            if mtype in ("done", ):
              self.done[provider_name] = True
              yield sse("provider_done", {"provider": provider_name})
              continue
            if mtype in ("error", ):
              self.done[provider_name] = True
              yield sse("provider_error", {"provider": provider_name, "error": msg.get("error")})
              continue

            # Expect activity payloads as {"activity": {...}}
            activity = msg.get("activity")
            if not activity:
              continue

            # Score/filter/forward
            sc = self.score(activity)
            if self.passes(sc):
              activity["_score"] = sc
              yield sse("item", activity)
            else:
              # Optional: send filtered diagnostics
              # yield sse("filtered", {"provider": provider_name, "score": sc, "id": activity.get("id")})
              pass

    finally:
      # Cleanup: mark circuit finished and (optionally) prune streams
      self._close_circuit()
      try:
        for key in self.stream_keys.values():
          # Optional delete; or rely on provider-side MAXLEN/TTL
          self.redis.delete(key)
      except Exception:
        logger.exception("stream cleanup failed")
