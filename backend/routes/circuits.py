# backend/http/circuits.py
import logging, json, uuid
from datetime import date
from flask import Blueprint, request, jsonify

from ..config import get_app_config
from ..celery_client import get_celery_client
from ..infra.redis_client import get_redis

bp = Blueprint("circuits", __name__)

logger = logging.getLogger(__name__)


@bp.post("/circuits")
def create_circuit():
  body = request.get_json(silent=True) or {}
  logger.info(f"create_circuit {body}")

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
  try:
    d = date.fromisoformat(date_str) if date_str else None
    if not d:
      errors["date"] = "Required ISO date (YYYY-MM-DD)."
  except Exception:
    errors["date"] = "Invalid ISO date (YYYY-MM-DD)."

  if errors:
    logger.info(f"create_circuit validation errors: {errors}")
    return jsonify({"error": "invalid_params", "details": errors}), 400

  # normalized params we pass to the task / persist  (flat shape expected by aggregator/providers)
  params = {
      "date": d.isoformat(),
      "lat": float(place["lat"]),
      "lng": float(place["lng"]),
  }

  r = get_redis()

  # circuit id minted here and shared with both client and async processors
  cid = uuid.uuid4().hex

  # circuit status hash used by providers/aggregator for cancellation, etc.
  circuit_key = f"circuit:{cid}"
  r.hset(circuit_key, mapping={"cancelled": "0", "started": "0", "params": json.dumps(params)})
  r.expire(circuit_key, 1800)  # 30m inactivity TTL

  # enqueue async aggregator (it will fan out providers and relay to client:{cid})
  get_celery_client().send_task(
      "tasks.run_aggregator",
      kwargs={
          "params": params,
          "circuit_id": cid
      },
      queue="tomorrow",
      routing_key="tomorrow",
  )

  return jsonify({"circuit_id": cid})


@bp.delete("/circuits/<cid>")
def cancel_circuit(cid):
  r = get_redis()
  r.hset(f"circuit:{cid}", "cancelled", "1")
  return ("", 204)
