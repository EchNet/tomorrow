from flask import Blueprint, request, jsonify
from ..services.places_google import GooglePlacesClient, autocomplete as ac_fn

bp = Blueprint("places", __name__, url_prefix="/api/places")
gp = GooglePlacesClient()


@bp.get("/autocomplete")
def places_autocomplete():
  q = request.args.get("input", "").strip()
  if not q:
    return jsonify({"predictions": []})
  lat = request.args.get("lat", type=float)
  lng = request.args.get("lng", type=float)
  preds = ac_fn(q, lat=lat, lng=lng)
  return jsonify({"predictions": preds})


@bp.get("/resolve")
def places_resolve():
  pid = request.args.get("place_id")
  if not pid:
    return jsonify({"error": "place_id required"}), 400
  out = gp.resolve_place(pid)
  return jsonify(out)
