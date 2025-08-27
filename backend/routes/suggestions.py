# routes/suggestions.py
from flask import Blueprint, request, jsonify
import json, math, os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify
from ..services.scoring import RuleScorer
from ..services.weather import get_weather_vector
from ..services.places_google import GooglePlacesClient
from ..services.activity_mapper import place_to_activity

bp = Blueprint("suggestions", __name__, url_prefix="/api")

gp = GooglePlacesClient()
scorer = RuleScorer()

from ..services.places_google import GooglePlacesClient
from ..services.activity_mapper import place_to_activity
# ... existing imports ...

gp = GooglePlacesClient()
SCORE_MIN = float(os.getenv("SUGGESTION_SCORE_MIN", "0.68"))  # adjust to taste


def _build_suggestions(lat: float, lng: float, date_iso: str):
  wx_vec = get_weather_vector(lat, lng, date_iso)

  raw_places = gp.search_activity_places(
      lat,
      lng,
      radius_m=int(os.getenv("PLACES_RADIUS_M", "5000")),
      per_type=int(os.getenv("PLACES_PER_TYPE", "6")),
      keyword_each=int(os.getenv("PLACES_KEYWORD_EACH", "4")),
      limit=0,  # <-- keep all; we'll prune by score
  )

  candidates = []
  for p in raw_places:
    act = place_to_activity(p)
    if not act:
      continue  # discard if AI couldn't produce a good description
    candidates.append({
        "name": act.get("title") or p.get("name"),
        "lat": act.get("where", {}).get("lat", p.get("lat")),
        "lng": act.get("where", {}).get("lng", p.get("lng")),
        "drive_min": p.get("drive_min", 15),
        "tags": act.get("tags", []),
        "ideal_weather": act.get("ideal_weather", {}),
        "weather_sigma": act.get("weather_sigma", {}),
        "weather_dependence": act.get("weather_dependence", 0.5),
        "urls": act.get("urls", []),
        "description": act.get("description", ""),
    })

  items = []
  for c in candidates:
    s, reasons = scorer.score(wx_vec, c)
    if s < SCORE_MIN:
      continue
    items.append({
        "id": str(uuid.uuid4()),
        "title": c["name"],
        "description": c.get("description", ""),
        "when": f"{date_iso}T18:00:00-04:00",  # adjust if you localize
        "where": {
            "name": c["name"],
            "lat": c["lat"],
            "lng": c["lng"]
        },
        "duration_min": 90,
        "score": round(s, 3),
        "reasons": reasons,
        "tags": c.get("tags", []),
        "urls": c.get("urls", []),
    })

  items.sort(key=lambda x: x["score"], reverse=True)
  return {"suggestions": items, "meta": {"lat": lat, "lng": lng, "date": date_iso}}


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
