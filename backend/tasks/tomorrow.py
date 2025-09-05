import hashlib, json, math, os, redis, uuid
from celery import shared_task
from datetime import datetime

from ..socketio import create_socketio
from ..config import get_app_config

from ..services.scoring import RuleScorer
from ..services.weather import get_weather_vector
from ..services.places_google import GooglePlacesClient
from ..services.activity_mapper import place_to_activity

# ---------- Cache key builders (versioned) ----------

_CACHE_VER = "v1"


def _places_key(lat: float, lng: float, radius_m: int, per_type: int, keyword_each: int):
  # round coords to 4 decimals (~11m) to keep key space reasonable
  return f"cache:places:{_CACHE_VER}:{round(lat,4)}:{round(lng,4)}:r{radius_m}:pt{per_type}:ke{keyword_each}"


def _activity_key(place: dict):
  # prefer stable Google place_id; fall back to any 'id'; otherwise hash
  pid = place.get("place_id") or place.get("id")
  if not pid:
    pid = hashlib.md5(json.dumps(place, sort_keys=True,
                                 separators=(",", ":")).encode("utf-8")).hexdigest()
  return f"cache:activity:{_CACHE_VER}:{pid}"


# ---------- Boilerplate logic for activity transmission ----------


class Emitter:

  def __init__(self, circuit_id):
    self.circuit_id = circuit_id
    app_config = get_app_config()
    self.my_redis = redis.from_url(app_config.REDIS_URL)
    self.sio = create_socketio(role="emitter")
    self.room = f"circuit:{self.circuit_id}"
    self.key = f"hash:{self.room}"
    print(f"[TASK] search in {self.room}")

  def _touch(self):
    SECONDS = 1800  # Half hour
    self.my_redis.expire(self.key, SECONDS)

  def cancelled(self):
    return not self.my_redis.exists(self.key) or self.my_redis.hget(self.key, "cancelled") == b"1"

  def _emit_to_room(self, typ, **payload):
    print("[TASK EMIT]", typ, self.circuit_id)
    message_data = {"type": typ, "circuit_id": self.circuit_id, **payload}
    self.sio.emit("app.message", message_data, room=self.room, namespace="/")

  def emit_start(self, params):
    self._emit_to_room("circuit.start", params=params)
    self._touch()

  def emit_result(self, activity):
    self._emit_to_room("circuit.result", activity=activity)
    self._touch()

  def emit_done(self):
    status = "cancelled" if self.cancelled() else "done"
    self._emit_to_room(f"circuit.{status}")

    # close the flow with a final "that's all" message
    self.my_redis.hset(self.key, "status", status)
    self.my_redis.expire(self.key, 300)  # keep for 5m then auto-delete

  def cache_get_json(self, key):
    val = self.my_redis.get(key)
    if not val:
      return None
    try:
      if isinstance(val, bytes):
        val = val.decode("utf-8")
      return json.loads(val)
    except Exception:
      return None

  def cache_set_json(self, key, obj, ttl_seconds: int):
    try:
      payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
      self.my_redis.setex(key, ttl_seconds, payload)
    except Exception:
      # best-effort cache: ignore serialization or redis hiccups
      pass


@shared_task(name="tasks.tomorrow.run", bind=True)
def run(self, circuit_id, params):
  lat = params["place"]["lat"]
  lng = params["place"]["lng"]
  date_iso = params["date"]
  emitter = Emitter(circuit_id)
  emitter.emit_start(params)
  try:
    _build_suggestions(lat, lng, date_iso, emitter)
  finally:
    emitter.emit_done()


SCORE_MIN = float(os.getenv("SUGGESTION_SCORE_MIN", "0.68"))  # adjust to taste


def _get_google_places_data(lat, lng, emitter):
  print("[TASK] fetching places")

  radius_m = int(os.getenv("PLACES_RADIUS_M", "5000"))
  per_type = int(os.getenv("PLACES_PER_TYPE", "6"))
  keyword_each = int(os.getenv("PLACES_KEYWORD_EACH", "4"))
  places_ttl = int(os.getenv("PLACES_CACHE_TTL", "900"))

  places_key = f"GP:{lat}:{lng}:{radius_m}:{per_type}:{keyword_each}"
  raw_places = emitter.cache_get_json(places_key)
  if not raw_places:
    print("[TASK] places cache miss")
    gp = GooglePlacesClient()
    raw_places = gp.search_activity_places(
        lat,
        lng,
        radius_m=radius_m,
        per_type=per_type,
        keyword_each=keyword_each,
        limit=10,  # keep all 
    )
    emitter.cache_set_json(places_key, raw_places, places_ttl)
  print(f"[TASK] fetched {len(raw_places)} places")
  return raw_places


def _get_activity_for_place(p, date_iso, emitter):
  place_id = p.get("place_id")
  if not place_id:
    raise ValueError("missing place_id")
  print(f"[TASK] mapping place {place_id} to activity")

  activity_ttl = int(os.getenv("ACTIVITY_CACHE_TTL", "86400"))  # 24h default

  key = f"P2A:{place_id}"
  activity_holder = emitter.cache_get_json(key)
  if not activity_holder:
    print(f"[TASK] activity cache miss")
    activity = None
    act = place_to_activity(p)
    if act:
      activity = {
          "name": act.get("title") or p.get("name"),
          "title": act.get("title") or p.get("name"),
          "description": act.get("description", ""),
          "where": {
              "name": p.get("name"),
              "lat": act.get("where", {}).get("lat", p.get("lat")),
              "lng": act.get("where", {}).get("lng", p.get("lng")),
          },
          "drive_min": p.get("drive_min", 15),
          "when": f"{date_iso}T18:00:00-04:00",  # adjust if you localize
          "duration_min": 90,
          "ideal_weather": act.get("ideal_weather", {}),
          "weather_sigma": act.get("weather_sigma", {}),
          "weather_dependence": act.get("weather_dependence", 0.5),
          "provider": "Places",
          "tags": act.get("tags", []),
          "urls": act.get("urls", []),
      }
    activity_holder = {"activity": activity}
    emitter.cache_set_json(key, activity, activity_ttl)
  return activity_holder.get("activity", None)


def _build_suggestions(lat: float, lng: float, date_iso: str, emitter: Emitter):

  wx_vec = get_weather_vector(lat, lng, date_iso)
  raw_places = _get_google_places_data(lat, lng, emitter)

  scorer = RuleScorer()

  for p in raw_places:
    activity = _get_activity_for_place(p, date_iso, emitter)
    if activity:
      s, reasons = scorer.score(wx_vec, activity)
      if s >= SCORE_MIN:
        activity.update({
            "id": str(uuid.uuid4()),
            "score": round(s, 3),
            "reasons": reasons,
        })
        emitter.emit_result(activity)
    if emitter.cancelled():
      break
