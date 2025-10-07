# routes/circuits.py

import logging, json
from datetime import date
from flask import Blueprint, request, jsonify

from circuit_service import create_and_start_circuit

bp = Blueprint("circuits", __name__)

logger = logging.getLogger(__name__)


@bp.post("/circuit")
def create_circuit():
  data = request.get_json() or {}
  logger.info(f"create_circuit {data}")

  # Latitude
  try:
    lat = float(data["lat"])
    if not (-90 <= lat <= 90):
      return jsonify({"error": "Latitude must be between -90 and 90"}), 400
  except (KeyError, TypeError, ValueError):
    return jsonify({"error": "Missing or invalid latitude"}), 400

  # Longitude
  try:
    lng = float(data["lng"])
    if not (-180 <= lng <= 180):
      return jsonify({"error": "Longitude must be between -180 and 180"}), 400
  except (KeyError, TypeError, ValueError):
    return jsonify({"error": "Missing or invalid longitude"}), 400

  # Date
  try:
    date_str = data["date"]
  except KeyError:
    return jsonify({"error": "Missing date"}), 400

  try:
    requested_date = datetime.fromisoformat(date_str).date()
  except ValueError:
    return jsonify({"error": "Date must be ISO formatted (YYYY-MM-DD)"}), 400

  # TODO: add timezone support.
  today = datetime.now().date()
  if requested_date < today + timedelta(days=1):
    return jsonify({"error": "Date must be at least tomorrow"}), 400
  if requested_date > today + timedelta(days=4):
    return jsonify({"error": "Date must be no more than 4 days from today"}), 400

  circuit_id = create_and_start_circuit(lat, lng, date_str)
  return jsonify({"circuit_id": cid})


@bp.delete("/circuit/<cid>")
def delete_circuit(cid):
  # Call out to service.
  try:
    cancel_circuit_processes(cid)
  except ValueError:
    return jsonify({"error": "Invalid circuit ID"}), 400
  return ("", 204)
