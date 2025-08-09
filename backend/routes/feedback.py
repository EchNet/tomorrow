from flask import Blueprint, request, jsonify
from backend.firebase_config import db

bp = Blueprint("feedback", __name__)


@bp.route("/feedback", methods=["POST"])
def post_feedback():
    data = request.json
    user_id = data["user_id"]
    act_id = data["activity_id"]
    liked = data["liked"]
    db.collection("suggestions").document(user_id).set(
        {act_id: {
            "feedback": liked
        }}, merge=True)
    return jsonify({"success": True}), 200
