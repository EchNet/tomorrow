# backend/tasks/ActivityAggregator.py
import os, importlib, json, time, logging
from typing import Iterable, Type

from .ActivityProvider import ActivityProvider
from .GooglePlacesProvider import GooglePlacesProvider
from .GenericProvider import GenericProvider
from backend.tasks import stubs as tasks_stubs  # Celery tasks (run_provider)
from ..infra.redis_client import get_redis

logger = logging.getLogger(__name__)


class ActivityAggregator:
  """
    Fan-out / Fan-in aggregator:
      * Launch providers (Celery)
      * Read their Redis Streams
      * Score + filter
      * Forward to client via a relay Redis Stream (for WebSocket delivery)
      * Track completion + cleanup
  """
  #DEFAULT_PROVIDERS = [GooglePlacesProvider, GenericProvider]
  DEFAULT_PROVIDERS = [GenericProvider]

  def __init__(self,
               params: dict,
               circuit_id: str,
               providers: Iterable[Type[ActivityProvider]] | None = None):
    self.params = params
    self.lat = float(params["lat"])
    self.lng = float(params["lng"])
    self.date = params["date"]

    # Providers may be overridden (for tests)
    self.providers = list(providers) if providers else list(self.DEFAULT_PROVIDERS)

    self.redis = get_redis()
    self.circuit_id = circuit_id  # circuit_id is minted by the web handler and injected here

    # Status/circuit keys
    self.circuit_key = f"circuit:{self.circuit_id}"
    # Each provider writes to: results:{circuit_id}:{ProviderName}
    self.stream_keys = {
        prov.__name__: f"results:{self.circuit_id}:{prov.__name__}"
        for prov in self.providers
    }
    # Relay stream for the web tier (WS) to read and forward to the client
    self.client_stream_key = f"client:{self.circuit_id}"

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
        raise TypeError(f"{p} is not an ActivityProvider subclass")
      return ProviderClass

    self.providers = [get_provider_class(p) for p in provider_class_names]
    # Refresh stream bookkeeping after override
    self.stream_keys = {
        prov.__name__: f"results:{self.circuit_id}:{prov.__name__}"
        for prov in self.providers
    }
    self.done = {prov.__name__: False for prov in self.providers}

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
      tasks_stubs.run_provider.delay(dotted, self.circuit_id, self.params)
      logger.info("Launched provider=%s circuit=%s", dotted, self.circuit_id)

  def _emit_to_client(self, event: str, data: dict):
    """Write an event for the web tier to relay via WebSocket."""
    self.redis.xadd(
        self.client_stream_key,
        {
            "json":
            json.dumps({
                "event": event,
                "data": data
            }, ensure_ascii=False, separators=(",", ":"))
        },
        maxlen=1000,
        approximate=True,
    )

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

  # -------------------- background run (Celery + WS relay) --------------------

  def run_background(self) -> dict:
    """
      Run inside a Celery worker:
        * open circuit
        * launch providers (each writes to results:{circuit_id}:{ProviderName})
        * fan-in from provider streams, score/filter, and emit to client:{circuit_id}
        * close circuit and prune provider streams
      Returns basic status for task observability.
    """
    self._open_circuit()
    start = time.time()

    try:
      self._launch_providers()
      self._emit_to_client("hello", {
          "circuit_id": self.circuit_id,
          "providers": list(self.stream_keys)
      })

      # For XREAD across multiple streams: maintain last IDs per stream
      last_ids = {name: "0-0" for name in self.stream_keys.keys()}

      while True:
        # Bail-out conditions
        if all(self.done.values()):
          self._emit_to_client("done", {"reason": "all_providers_done"})
          break
        if time.time() - start > self.hard_timeout:
          self._emit_to_client("done", {"reason": "timeout", "done": self.done})
          break

        # Build XREAD dict of {stream_key: last_id}
        streams = {self.stream_keys[name]: last_ids[name] for name in last_ids}

        # Block up to 5s waiting for new entries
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
            mtype = msg.get("status") or msg.get("type")

            if mtype in ("start", "started"):
              self._emit_to_client("provider_started", {"provider": provider_name})
              continue
            if mtype in ("done", ):
              self.done[provider_name] = True
              self._emit_to_client("provider_done", {"provider": provider_name})
              continue
            if mtype in ("error", ):
              self.done[provider_name] = True
              self._emit_to_client("provider_error", {
                  "provider": provider_name,
                  "error": msg.get("error")
              })
              continue

            # Expect activity payloads as {"activity": {...}}
            activity = msg.get("activity")
            if not activity:
              continue

            # Score/filter/forward
            sc = self.score(activity)
            if self.passes(sc):
              activity["_score"] = sc
              self._emit_to_client("item", activity)
            else:
              # Optional: diagnostics
              # self._emit_to_client("filtered", {"provider": provider_name, "score": sc, "id": activity.get("id")})
              pass

      return {"circuit_id": self.circuit_id, "done": self.done}
    finally:
      # Cleanup: mark circuit finished and (optionally) prune streams
      self._close_circuit()
      try:
        for key in self.stream_keys.values():
          # Optional delete; or rely on provider-side MAXLEN/TTL
          self.redis.delete(key)
        # You may also delete client stream here, but typically the WS relay
        # removes it after sending the final 'done' event.
        # self.redis.delete(self.client_stream_key)
      except Exception:
        logger.exception("stream cleanup failed")
