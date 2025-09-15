import json, logging, os
from contextlib import contextmanager
from abc import ABC, abstractmethod

from ..infra.redis_client import get_redis

logger = logging.getLogger(__name__)


class ActivityProvider(ABC):
  """
    A ActivityProvider implements the logic of an Activity Provider worker.  It
    transmits a stream of unqualified Activities for a given time and place, assuming
    that an aggregator reads the stream and qualifies the Activities before sending
    them to the client.

    An ActivityProvider is responsible for:

     * Connecting to the data source.

     * Reading raw data and panning out Activities.

     * Caching the full Activities.

     * Generating descriptive content for each Activity.

    ActivityProvider is an abstract base class.
  """

  VERSION = "v1"  # For cache-busting.

  def __init__(self, circuit_id: str, params: dict):
    self.lat = float(params["lat"])
    self.lng = float(params["lng"])
    self.date = params["date"]
    self.circuit_id = circuit_id
    self.redis = get_redis()
    logger.info(f"INIT circuit={circuit_id} {json.dumps(params)}")

  #===========================================================================
  # Run method template.
  #===========================================================================

  def run(self):
    cid = self.circuit_id
    logger.info(f"{self.__class__.__name__} {cid} RUN")

    try:
      if not self.circuit_is_found():
        raise ValueError(f"Circuit {cid} not found, quitting.")

      with self._open_data_source() as ds:
        self._emit_start()
        for record in ds:
          if self.circuit_is_cancelled():
            logger.info(f"{self.__class__.__name__} {cid} CANCELLED")
            break
          logger.info(f"{self.__class__.__name__} {cid} GOT RECORD")

          try:
            activity_id = self._extract_activity_id(record)
            if not activity_id:
              logger.info(f"{self.__class__.__name__} {cid} NO ACTIVITY ID -- SKIP")
              continue
            logger.info(f"{self.__class__.__name__} {cid} ACTIVITY ID {activity_id}")
          except Exception as e:
            logger.exception(f"ERROR: identity extraction error, circuit={cid}")
            continue

          activity = self._check_cache(activity_id)
          if not activity:
            try:
              activity = self._extract_activity(record)
              if activity:
                logger.info(f"{self.__class__.__name__} {cid} EXTRACTED {activity_id}")
                self._set_cache(activity_id, activity)
              else:
                logger.info(f"{self.__class__.__name__} {cid} NOTHING TO EXTRACT {activity_id}")
                continue
            except Exception as e:
              logger.exception(
                  f"ERROR: data extraction error, circuit={cid}, activity={activity_id}")
              continue

          self._emit_activity(activity)
        self._emit_done()
    except Exception as e:
      logger.exception(f"ERROR: unexpected error, circuit={cid}")
      self._emit_error(str(e))
    finally:
      logger.info(f"EXIT {self.__class__.__name__}")

  #===========================================================================
  # Logic specific to data source (abstract)
  #===========================================================================

  @abstractmethod
  @contextmanager
  def _open_data_source(self):
    raise NotImplementedError()

  @abstractmethod
  def _extract_activity_id(self, record):
    raise NotImplementedError()

  @abstractmethod
  def _extract_activity(self, record):
    raise NotImplementedError()

  #===========================================================================
  # Emitting results to Redis stream.
  #===========================================================================

  # Key for streaming results to aggregator.
  @property
  def results_stream_key(self):
    return f"results:{self.circuit_id}:{self.__class__.__name__}"

  def _emit_json_str(self, obj):
    obj = {"circuit": self.circuit_id, "provider": self.__class__.__name__, **obj}
    entry_id = self.redis.xadd(self.results_stream_key, {"json": json.dumps(obj)},
                               maxlen=1000,
                               approximate=True)
    logger.debug(f"emit to {entry_id}")

  def _emit_start(self):
    logger.info(f"START circuit={self.circuit_id}")
    self._emit_json_str({"status": "started"})

  def _emit_activity(self, activity: dict):
    logger.info(f"ACTIVITY circuit={self.circuit_id}")
    self._emit_json_str({"activity": activity})

  def _emit_done(self):
    logger.info(f"DONE circuit={self.circuit_id}")
    self._emit_json_str({"status": "done"})

  def _emit_error(self, error_message):
    logger.info(f"ERROR circuit={self.circuit_id} error={error_message}")
    self._emit_json_str({"status": "error", "error": error_message})

  #===========================================================================
  # Circuit status
  #===========================================================================

  # Key for circuit status information.
  @property
  def circuit_status_key(self):
    return f"circuit:{self.circuit_id}"

  def circuit_is_found(self):
    return self.redis.exists(self.circuit_status_key) != 0

  def circuit_is_cancelled(self):
    return not self.circuit_is_found() or \
           self.redis.hget(self.circuit_status_key, "cancelled") == "1"

  #===========================================================================
  # Caching of computed Activities and other expensive data.
  #===========================================================================

  def _get_activity_cache_key(self, activity_id):
    return f"cache:{self.__class__.__name__}:{self.VERSION}:{activity_id}"

  def _check_activity_cache(self, activity_id):
    return self._check_cache(self._get_activity_cache_key(activity_id))

  def _check_cache(self, key):
    try:
      json_str = self.redis.get(key)
      return json.loads(json_str) if json_str else None
    except Exception as e:
      logger.exception(f"ERROR checking cache: key={key}")
      return None

  def _set_activity_cache(self, activity_id: str, activity: dict):
    key = self._get_activity_cache_key(activity_id)
    activity_ttl = int(os.getenv("ACTIVITY_CACHE_TTL", "86400"))  # 24h default
    return self._set_cache(key, activity, ttl_seconds=activity_ttl)

  def _set_cache(self, key: str, obj: dict, *, ttl_seconds=30 * 60):
    try:
      json_str = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
      return self.redis.setex(key, ttl_seconds, json_str)
    except Exception as e:
      logger.exception(f"ERROR setting cache: key={key}")
