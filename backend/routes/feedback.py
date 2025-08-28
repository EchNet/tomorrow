from flask import Blueprint, request, jsonify
from backend.firebase_config import get_db

bp = Blueprint("feedback", __name__)


@bp.route("/feedback", methods=["POST"])
def post_feedback():
  data = request.json
  user_id = data["user_id"]
  act_id = data["activity_id"]
  liked = data["liked"]
  db = get_db()
  db.collection("suggestions").document(user_id).set({act_id: {"feedback": liked}}, merge=True)
  return jsonify({"success": True}), 200
