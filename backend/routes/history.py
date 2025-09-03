from flask import Blueprint, request, jsonify
import os

bp = Blueprint("history", __name__)

_DEMO_HISTORY = ["walk_park", "coffee_tasting"]


@bp.route("/history", methods=["GET"])
def get_history():
  # Demo mode: static liked activities
  if os.getenv("DEMO_MODE", "0") == "1":
    return jsonify(_DEMO_HISTORY), 200

  try:
    user_id = request.args.get("user_id")
    # TODO: fetch likes
    #liked = [aid for aid, v in docs.items() if v.get("feedback") is True]
    liked = []
    return jsonify(liked), 200
  except Exception:
    return jsonify(_DEMO_HISTORY), 200
