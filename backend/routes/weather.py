# backend/routes/weather.py
from flask import Blueprint, request, jsonify
from backend.weather import get_weather_summary

bp = Blueprint("weather", __name__)


@bp.route("/weather", methods=["GET"])
def weather():
  lat = request.args.get("lat", type=float)
  lng = request.args.get("lng", type=float)
  date_str = request.args.get("date")  # optional

  if lat is None or lng is None:
    return jsonify({"error": "lat and lng are required"}), 400

  try:
    summary = get_weather_summary(lat, lng, date_str)
    return jsonify(summary)
  except Exception as e:
    return jsonify({"error": str(e)}), 500
