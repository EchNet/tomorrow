from flask import Blueprint, request, jsonify
from firebase_config import db

bp = Blueprint("history", __name__)


@bp.route("/history", methods=["GET"])
def get_history():
    user_id = request.args.get("user_id")
    docs = db.collection("suggestions").document(user_id).get().to_dict() or {}
    liked = [aid for aid, v in docs.items() if v.get("feedback") is True]
    # TODO: fetch activity details from `activities` collection
    return jsonify(liked), 200
