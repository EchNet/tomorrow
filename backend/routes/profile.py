from flask import current_app, Blueprint, jsonify, request
from sqlalchemy.orm.exc import NoResultFound
from datetime import datetime

from models import db, User

bp = Blueprint("profile", __name__, url_prefix="/api")


def _compute_weight(preferences: dict) -> int:
  """Each answered question contributes weight=2 for now."""
  if not preferences:
    return 0
  return sum(2 for v in preferences.values() if v.get("status") == "answered")


@bp.route("/profile", methods=["GET"])
def get_profile():
  # For now, pick the first user (until auth integration is complete)
  user = User.query.first()
  if not user:
    return jsonify({"error": "no users"}), 404

  prefs = user.preferences or {}
  summary = {
      "answered_weight": _compute_weight(prefs),
      "answered_count": sum(1 for v in prefs.values() if v.get("status") == "answered"),
      "total_questions": len(prefs),
  }

  return jsonify({
      "id": user.id,
      "email": user.email,
      "name": user.name,
      "profile": user.profile or {},
      "preferences_summary": summary,
  })


@bp.route("/preferences/<pref_id>", methods=["PATCH"])
def update_preference(pref_id):
  user = User.query.first()  # later replace with current_user
  if not user:
    return jsonify({"error": "no users"}), 404

  data = request.get_json(force=True)
  value = data.get("value")
  status = data.get("status", "answered")

  prefs = user.preferences or {}
  prefs[pref_id] = {
      "value": value,
      "status": status,
      "updated": datetime.utcnow().isoformat(),
  }
  user.preferences = prefs

  db.session.add(user)
  db.session.commit()

  weight = _compute_weight(prefs)
  current_app.logger.info(f"Preference updated: {pref_id}={value}, weight={weight}")

  return jsonify({
      "ok": True,
      "preference": {
          pref_id: prefs[pref_id]
      },
      "answered_weight": weight,
  })
