from flask import Blueprint, request, jsonify
from firebase_config import db
import requests

bp = Blueprint("suggestions", __name__)


@bp.route("/suggestions", methods=["GET"])
def get_suggestions():
    user_id = request.args.get("user_id")
    lang = request.headers.get("Accept-Language", "en")
    user_doc = db.collection("users").document(user_id).get().to_dict()
    loc = user_doc["last_location"]
    # TODO: call Google Places, OpenWeather, maybe Eventbrite,
    #       translate descriptions via Google Translate
    suggestions = [
        # placeholder
        {
            "id": "act1",
            "title": {
                "en": "Sample Activity"
            },
            "lat": 0,
            "lng": 0
        }
    ]
    # Localize titles
    for a in suggestions:
        a["title"] = a["title"].get(lang[:2], a["title"]["en"])
    return jsonify(suggestions), 200
