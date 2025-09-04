import json, redis, uuid

from datetime import date
from flask import Blueprint, request, jsonify

from ..config import get_app_config
from ..celery_client import get_celery_client

bp = Blueprint("circuits", __name__)


def get_my_redis():
  app_config = get_app_config()
  return redis.from_url(app_config.REDIS_URL)


@bp.post("/circuits")
def create_circuit():
  body = request.get_json(silent=True) or {}
  errors = {}

  # --- validate place ---
  place = body.get("place")
  if not isinstance(place, dict):
    errors["place"] = "Required object with fields: {lng:number, lat:number}."
  else:
    lng = place.get("lng")
    lat = place.get("lat")
    try:
      lng = float(lng)
      lat = float(lat)
    except (TypeError, ValueError):
      errors["place"] = "lng and lat must be numbers."
    else:
      if not (-180.0 <= lng <= 180.0) or not (-90.0 <= lat <= 90.0):
        errors["place"] = "lng must be in [-180,180], lat in [-90,90]."

  # --- validate date ---
  date_str = body.get("date")
  d = date.fromisoformat(date_str)  # raises if None/invalid
  try:
    date.fromisoformat("abcde")
  except Exception as e:
    print(str(e))

  if errors:
    return jsonify({"error": "invalid_params", "details": errors}), 400

  # normalized params we pass to the task / persist
  params = {
      "date": d.isoformat(),
      "place": {
          "lng": float(place["lng"]),
          "lat": float(place["lat"])
      },
  }

  my_redis = get_my_redis()

  cid = uuid.uuid4().hex
  key = f"hash:circuit:{cid}"
  my_redis.hset(key, mapping={"cancelled": "0", "params": json.dumps(params)})
  my_redis.expire(key, 1800)  # 30m inactivity TTL

  # enqueue async search
  get_celery_client().send_task(
      "tasks.tomorrow.run",
      args=[cid, params],
      queue="tomorrow",
      routing_key="tomorrow",
  )

  return jsonify({"circuit_id": cid})


@bp.delete("/circuits/<cid>")
def cancel_circuit(cid):
  my_redis = get_my_redis()
  my_redis.hset(f"hash:circuit:{cid}", "cancelled", "1")
  return ("", 204)
