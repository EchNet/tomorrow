from flask import Blueprint, request, jsonify
from ..services.places_google import reverse_geocode_label

bp = Blueprint("geocode", __name__, url_prefix="/api")


@bp.get("/geocode/reverse")
def geocode_reverse():
  try:
    lat = float(request.args["lat"])
    lng = float(request.args["lng"])
  except Exception:
    return jsonify({"error": "lat and lng required"}), 400
  out = reverse_geocode_label(lat, lng)
  return jsonify(out)
