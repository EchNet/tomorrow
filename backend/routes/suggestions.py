from flask import Blueprint, request, jsonify
from pathlib import Path
import json, math, os, datetime as dt
from ..firebase_config import db
from ..weather import get_weather_summary

bp = Blueprint("suggestions", __name__)

# --- Load seed once ---
_SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "activities_seed.json"
with open(_SEED_PATH, "r", encoding="utf-8") as f:
  ACTIVITIES = json.load(f)


# --- Helpers ---
def haversine_m(lat1, lon1, lat2, lon2):
  R = 6371000.0
  p1, p2 = math.radians(lat1), math.radians(lat2)
  dphi = math.radians(lat2 - lat1)
  dlmb = math.radians(lon2 - lon1)
  a = math.sin(dphi / 2)**2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2)**2
  return 2 * R * math.asin(math.sqrt(a))


def weekday_name(date_str):
  y, m, d = map(int, date_str.split("-"))
  return dt.date(y, m, d).strftime("%a").lower()  # "mon".."sun"


def is_open_basic(act, date_str):
  # Very light heuristic: if any open["days"] == "daily", ok; else if it contains day name substring
  wd = weekday_name(date_str)[:3]
  for w in act.get("open", []):
    days = (w.get("days") or "").lower()
    if "daily" in days or wd in days:
      return True
  return True  # default permissive for MVP


def score_activity(act, lat, lng, prefs, date_str, liked_set, disliked_set):
  reasons, score = [], 0

  # 1) Preference match (tags)
  pref_tags = set((prefs.get("tags") or []))
  act_tags = set(act.get("tags") or [])
  tag_hits = len(pref_tags & act_tags)
  if tag_hits > 0:
    score += 3
    reasons.append(f"Matches: {', '.join(sorted(pref_tags & act_tags))}")

  # Indoor/Outdoor preference
  if prefs.get("indoor") and act.get("indoor") is True:
    score += 2
    reasons.append("Indoor")
  if prefs.get("outdoor") and act.get("indoor") is False:
    score += 2
    reasons.append("Outdoor")

  # 2) Open flag (very basic)
  if is_open_basic(act, date_str):
    score += 2
    reasons.append("Open")

  # 3) Distance
  dist = haversine_m(lat, lng, act["lat"], act["lng"])
  if dist <= 1000:
    bucket = "≤1 km"
    score += 2
  elif dist <= 3000:
    bucket = "≤3 km"
    score += 1
  else:
    bucket = ">3 km"
  reasons.append(f"{bucket}")

  # 4) Novelty (penalize disliked, slight bonus if liked)
  if act["id"] in disliked_set:
    score -= 2
    reasons.append("You disliked similar before")
  elif act["id"] in liked_set:
    score += 1
    reasons.append("Similar to what you liked")

  return score, reasons, int(dist)


def fetch_plan(user_id, date_str):
  key = f"{user_id}_{date_str}"
  snap = db.collection("plans").document(key).get()
  data = snap.to_dict() if hasattr(snap, "to_dict") else None
  return data or {}


def fetch_history(user_id):
  snap = db.collection("history").document(user_id).get()
  data = snap.to_dict() if hasattr(snap, "to_dict") else {}
  liked = {k for k, v in (data or {}).items() if v.get("feedback") is True}
  disliked = {k for k, v in (data or {}).items() if v.get("feedback") is False}
  return liked, disliked


@bp.route("/suggestions", methods=["GET"])
def get_suggestions():
  user_id = request.args.get("user_id", "demo")
  date_str = request.args.get("date")

  # Try plan first; allow lat/lng override via query for testing
  plan = {}
  if date_str:
    plan = fetch_plan(user_id, date_str)

  lat = request.args.get("lat", type=float) or plan.get("lat")
  lng = request.args.get("lng", type=float) or plan.get("lng")
  prefs = plan.get("prefs") or {}
  if not date_str:
    # default to tomorrow if not specified
    date_str = (dt.date.today() + dt.timedelta(days=1)).isoformat()

  if lat is None or lng is None:
    return jsonify({"error": "No plan found and no lat/lng provided"}), 400

  liked, disliked = fetch_history(user_id)

  weather = get_weather_summary(lat, lng, date_str)

  # Score all activities
  scored = []
  for act in ACTIVITIES:
    s, reasons, dist = score_activity(act, lat, lng, prefs, date_str, liked, disliked)
    scored.append({
        "id": act["id"],
        "title": act["title"],
        "type": act.get("type"),
        "tags": act.get("tags", []),
        "lat": act["lat"],
        "lng": act["lng"],
        "cost": act.get("cost"),
        "open": {
            "open_now": is_open_basic(act, date_str),
            "window": (act.get("open") or [{}])[0].get("window")
        },
        "distance_m": dist,
        "source": "seed",
        "reason": reasons,
        "score_explain": {
            "score": s
        },
        "weather": weather,
    })

  # Simple diversity: cap 2 per type in top results
  scored.sort(key=lambda x: x["score_explain"]["score"], reverse=True)
  type_counts, final = {}, []
  for item in scored:
    t = item.get("type") or "other"
    if type_counts.get(t, 0) < 2:
      final.append(item)
      type_counts[t] = type_counts.get(t, 0) + 1
    if len(final) >= 10:
      break

  return jsonify(final), 200
