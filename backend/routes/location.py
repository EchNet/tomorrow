from flask import Blueprint, request, jsonify

bp = Blueprint("location", __name__)


@bp.route("/location", methods=["POST"])
def set_location():
  data = request.json
  user_id = data["user_id"]
  loc = data["location"]  # {lat, lng, date}
  lang = request.headers.get("Accept-Language", "en")
  # TODO: save last_location, preferred_language(?).
  return jsonify({"success": True}), 200
