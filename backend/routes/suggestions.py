from flask import Blueprint, request, jsonify
import os

bp = Blueprint("suggestions", __name__)

_DEMO_SUGGESTIONS = [
    {
        "id": "walk_park",
        "title": {
            "en": "Morning walk in the park",
            "es": "Paseo matutino en el parque",
            "fr": "Promenade matinale au parc"
        },
        "description": {
            "en": "Easy 30–45 minute loop nearby."
        },
        "lat": 42.3601,
        "lng": -71.0589
    },
    {
        "id": "museum_visit",
        "title": {
            "en": "Visit a small museum",
            "es": "Visita un pequeño museo",
            "fr": "Visitez un petit musée"
        },
        "description": {
            "en": "Check weekday hours; often less crowded."
        },
        "lat": 42.3394,
        "lng": -71.0942
    },
    {
        "id": "coffee_tasting",
        "title": {
            "en": "Coffee tasting flight",
            "es": "Cata de café",
            "fr": "Dégustation de café"
        },
        "description": {
            "en": "Try a local roaster’s sampler."
        },
        "lat": 42.3473,
        "lng": -71.0826
    },
]


def _localize(items, lang):
    lang2 = (lang or "en")[:2]
    out = []
    for a in items:
        a = dict(a)
        title = a.get("title")
        if isinstance(title, dict):
            a["title"] = title.get(lang2, title.get("en"))
        desc = a.get("description")
        if isinstance(desc, dict):
            a["description"] = desc.get(lang2, desc.get("en"))
        out.append(a)
    return out


@bp.route("/suggestions", methods=["GET"])
def get_suggestions():
    # Demo mode: never touch Firestore
    if os.getenv("DEMO_MODE", "0") == "1":
        return jsonify(
            _localize(_DEMO_SUGGESTIONS,
                      request.headers.get("Accept-Language"))), 200

    # Otherwise, try Firestore, but fail soft with demo data
    try:
        from firebase_config import db
        docs = db.collection("activities").limit(5).get()
        items = []
        for d in docs:
            a = d.to_dict() or {}
            a["id"] = d.id
            items.append(a)
        if not items:
            items = _DEMO_SUGGESTIONS
        return jsonify(_localize(items,
                                 request.headers.get("Accept-Language"))), 200
    except Exception:
        # Firestore unavailable/misconfigured: fallback to demo data
        return jsonify(
            _localize(_DEMO_SUGGESTIONS,
                      request.headers.get("Accept-Language"))), 200
