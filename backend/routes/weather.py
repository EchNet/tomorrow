# backend/routes/weather.py
from flask import Blueprint, request, jsonify
from ..services.weather import get_weather_vector

bp = Blueprint("weather", __name__, url_prefix='/api')


@bp.route("/weather", methods=["GET"])
def weather():
  lat = request.args.get("lat", type=float)
  lng = request.args.get("lng", type=float)
  date_str = request.args.get("date")

  if lat is None or lng is None:
    return jsonify({"error": "lat and lng are required"}), 400

  try:
    data = get_weather_vector(lat, lng, date_str)
    data["meta"] = {"lat": lat, "lng": lng, "date": date_str}
    return jsonify(data)
  except Exception as e:
    return jsonify({"error": str(e)}), 500
