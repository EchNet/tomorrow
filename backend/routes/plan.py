# backend/routes/plan.py
import os
from flask import Blueprint, request, jsonify
from ..firebase_config import get_db
from ..services.places_google import reverse_geocode_label

bp = Blueprint("plan", __name__, url_prefix="/api")


@bp.post("/plan")
def post_plan():
  j = request.get_json(silent=True) or {}
  user_id = j.get("user_id") or "demo"
  lat = j.get("lat")
  lng = j.get("lng")
  label = j.get("label")

  if lat is None or lng is None:
    return jsonify({"error": "lat and lng required"}), 400

  # Fill label if missing/empty
  if not label:
    try:
      label = reverse_geocode_label(float(lat), float(lng))["label"]
    except Exception:
      label = "Your area"

  plan = {
      "user_id": user_id,
      "date": j.get("date"),
      "lat": float(lat),
      "lng": float(lng),
      "label": label,
      "prefs": j.get("prefs") or {},
  }
  db = get_db()
  db.collection("plans").document(user_id).set(plan, merge=True)
  return jsonify(plan)


@bp.get("/plan")
def get_plan():
  user_id = request.args.get("user_id") or "demo"
  db = get_db()
  doc = db.collection("plans").document(user_id).get()
  if not doc.exists:
    return jsonify({"error": "not_found"}), 404
  return jsonify(doc.to_dict())


# Toggle dev reset endpoints with an env flag
_DEV_RESET_ENABLED = os.getenv("DEV_ENABLE_RESET", "1") == "1"


@bp.delete("/plan")
def delete_plan():
  """Delete the Plan doc for a user_id (default 'demo')."""
  user_id = request.args.get("user_id") or (request.get_json(silent=True)
                                            or {}).get("user_id") or "demo"
  if not _DEV_RESET_ENABLED:
    return jsonify({"error": "plan delete disabled"}), 403
  db = get_db()
  db.collection("plans").document(user_id).delete()
  return jsonify({"ok": True, "deleted_user_id": user_id})


# Handy clickable URL in dev: GET /api/dev/reset-plan?user_id=demo
@bp.get("/dev/reset-plan")
def dev_reset_plan():
  if not _DEV_RESET_ENABLED:
    return jsonify({"error": "plan delete disabled"}), 403
  user_id = request.args.get("user_id") or "demo"
  db = get_db()
  db.collection("plans").document(user_id).delete()
  return jsonify({"ok": True, "deleted_user_id": user_id})
