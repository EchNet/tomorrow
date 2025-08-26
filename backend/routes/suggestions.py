# routes/suggestions.py
from flask import Blueprint, request, jsonify
import json, math, os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify
from ..services.places import PlacesProvider
from ..services.scoring import RuleScorer
from ..services.weather import get_weather_vector

bp = Blueprint("suggestions", __name__, url_prefix="/api")

places = PlacesProvider()
scorer = RuleScorer()


def _build_suggestions(lat: float, lng: float, date_iso: str):
  wx_vec = get_weather_vector(lat, lng, date_iso)
  items = []
  for p in places.nearby(lat, lng):
    s, reasons = scorer.score(wx_vec, p)
    items.append({
        "id": str(uuid.uuid4()),
        "title": p["name"],
        "when": f"{date_iso}T18:00:00-04:00",
        "where": {
            "name": p["name"],
            "lat": p["lat"],
            "lng": p["lng"]
        },
        "duration_min": 90,
        "score": round(s, 3),
        "reasons": reasons,
        "tags": p.get("tags", []),
        "urls": p.get("urls", [])
    })
  items.sort(key=lambda x: x["score"], reverse=True)
  return {"suggestions": items[:5]}


# --- POST (primary) ---
@bp.route("/suggestions", methods=["POST"])
def suggestions_post():
  j = request.get_json(silent=True) or {}
  if "lat" not in j or "lng" not in j:
    return jsonify({"error": "lat and lng required"}), 400
  date_iso = j.get("date") or datetime.utcnow().date().isoformat()
  return jsonify(_build_suggestions(float(j["lat"]), float(j["lng"]), date_iso))


# --- GET for quick manual tests ---
@bp.route("/suggestions", methods=["GET"])
def suggestions_get():
  try:
    lat = float(request.args["lat"])
    lng = float(request.args["lng"])
  except (KeyError, ValueError):
    return jsonify({"error": "lat and lng query params required and must be numeric"}), 400
  date_iso = request.args.get("date") or datetime.utcnow().date().isoformat()
  return jsonify(_build_suggestions(lat, lng, date_iso))
