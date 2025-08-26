from flask import Blueprint, request, jsonify
from backend.firebase_config import db

bp = Blueprint("location", __name__)


@bp.route("/location", methods=["POST"])
def set_location():
  data = request.json
  user_id = data["user_id"]
  loc = data["location"]  # {lat, lng, date}
  lang = request.headers.get("Accept-Language", "en")
  db.collection("users").document(user_id).set({
      "last_location": loc,
      "preferred_language": lang
  },
                                               merge=True)
  return jsonify({"success": True}), 200
