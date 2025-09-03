from flask import Blueprint, request, jsonify

bp = Blueprint("feedback", __name__)


@bp.route("/feedback", methods=["POST"])
def post_feedback():
  data = request.json
  user_id = data["user_id"]
  act_id = data["activity_id"]
  liked = data["liked"]
  # TODO: save feedback
  return jsonify({"success": True}), 200
