from flask import Blueprint, request, jsonify
from ..firebase_config import db

bp = Blueprint("plan", __name__, url_prefix="/api")


@bp.route("/plan", methods=["POST"])
def post_plan():
  data = request.get_json(force=True)
  user_id = data.get("user_id", "demo")
  date = data.get("date")  # "YYYY-MM-DD"
  lat = data.get("lat")
  lng = data.get("lng")
  prefs = data.get(
      "prefs", {}
  )  # {"indoor": bool, "outdoor": bool, "cost": "$|$$|$$$", "time": "≤2h|2-4h", "tags": [...]}

  if not (date and lat is not None and lng is not None):
    return jsonify({"error": "Missing required fields: date, lat, lng"}), 400

  key = f"{user_id}_{date}"
  db.collection("plans").document(key).set(
      {
          "user_id": user_id,
          "date": date,
          "lat": float(lat),
          "lng": float(lng),
          "prefs": prefs
      },
      merge=True)

  return jsonify({"ok": True}), 200
