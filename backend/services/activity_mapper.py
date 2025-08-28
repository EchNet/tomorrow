# backend/services/activity_mapper.py
import os, re, json, time, hashlib, logging
from typing import Any, Dict
from datetime import datetime, timedelta, timezone
from jsonschema import validate, ValidationError
from openai import OpenAI

from ..firebase_config import get_db
from ..models.activity_schema import ACTIVITY_JSON_SCHEMA

CACHE_TTL_HOURS = int(os.getenv("ACTIVITY_CACHE_TTL_HOURS", "168"))  # 7 days default

logger = logging.getLogger(__name__)

# verbs that suggest an activity (not a landmark blurb)
_ACTION_VERBS = r"(walk|hike|explore|climb|ride|paddle|kayak|cycle|bike|stroll|wander|tour|sketch|photograph|picnic|watch|listen|follow|descend|ascend|loop|sample|try|rent|launch|paddle|cast|observe|spot|visit|learn)"
_BAD_PHRASES = re.compile(
    r"( is a (museum|point of interest|establishment)\b|^located at\b|^address:| USA\b|\b\d{5}(-\d{4})?\b)",
    re.I)


def _is_lame_desc(activity: Dict[str, Any], place: Dict[str, Any]) -> bool:
  # TODO: Keep track of descriptions that get discarded.
  name = (activity.get("title") or place.get("name") or "").strip().lower()
  desc = (activity.get("description") or "").strip()
  if len(desc) < 40: return True
  if desc.lower() == name: return True
  if _BAD_PHRASES.search(desc): return True
  # require at least two action verbs
  hits = re.findall(_ACTION_VERBS, desc, flags=re.I)
  return len(hits) < 2


def get_openai_client():
  OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
  if not OPENAI_API_KEY:
    raise KeyError("Configuration errror: must define OPENAI_API_KEY")
  return OpenAI(api_key=OPENAI_API_KEY)


def _enrich_description_ai(place: Dict[str, Any], activity: Dict[str, Any]) -> str | None:
  try:
    client = get_openai_client()
    system = ("Write one short, vivid, action-oriented description for a leisure activity. "
              "Second-person, concrete verbs, 40–160 words, no emojis/markdown. "
              "Focus on what to do once there (sequence or tips).")
    user = {
        "place": {
            "name": place.get("name"),
            "types": place.get("types"),
            "editorial_summary": place.get("editorial_summary"),
            "rating": place.get("rating"),
            "user_ratings_total": place.get("user_ratings_total"),
        },
        "current_activity": {
            "title": activity.get("title"),
            "duration_min": activity.get("duration_min"),
            "tags": activity.get("tags"),
        }
    }
    resp = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {
                "role": "system",
                "content": system
            },
            {
                "role": "user",
                "content": json.dumps(user, ensure_ascii=False)
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.6,
    )
    txt = resp.choices[0].message.content
    obj = json.loads(txt)
    if isinstance(obj, dict) and "description" in obj:
      return obj["description"]
    if isinstance(obj, str):
      return obj
  except Exception:
    return None
  return None


def _fingerprint_place(p: Dict[str, Any]) -> str:
  # Hash the stable, meaningful fields — changing these should invalidate the cache
  material = {
      "place_id": p.get("place_id"),
      "name": p.get("name"),
      "types": sorted(p.get("types", [])),
      "rating": p.get("rating"),
      "user_ratings_total": p.get("user_ratings_total"),
      "price_level": p.get("price_level"),
      "website": p.get("website"),
      "maps_url": p.get("maps_url"),
      "editorial_summary": p.get("editorial_summary"),
      "formatted_address": p.get("formatted_address"),
      "lat": p.get("lat"),
      "lng": p.get("lng"),
  }
  h = hashlib.sha256(json.dumps(material, sort_keys=True,
                                ensure_ascii=False).encode("utf-8")).hexdigest()
  return h


def _cache_doc_ref(place_id: str):
  db = get_db()
  return db.collection("activities_by_place").document(place_id)


def _load_cache(place_id: str) -> Dict[str, Any] | None:
  doc = _cache_doc_ref(place_id).get()
  if not doc.exists:
    return None
  data = doc.to_dict() or {}
  # TTL check
  ts = data.get("updated_at")
  if isinstance(ts, datetime):
    age = datetime.now(timezone.utc) - ts
  else:
    age = timedelta(seconds=0)
  if age > timedelta(hours=CACHE_TTL_HOURS):
    return None
  return data


def _save_cache(place_id: str, fingerprint: str, activity: Dict[str, Any]):
  _cache_doc_ref(place_id).set(
      {
          "place_id": place_id,
          "fingerprint": fingerprint,
          "activity": activity,
          "updated_at": datetime.now(timezone.utc),
      },
      merge=True)


def _coalesce_description(place: Dict[str, Any]) -> str:
  # Prefer Google's editorial summary; otherwise synthesize a clear one-liner.
  if place.get("editorial_summary"):
    return place["editorial_summary"].strip()
  name = (place.get("name") or "This place").strip()
  addr = (place.get("formatted_address") or place.get("vicinity") or "").strip()
  t = ", ".join(place.get("types", [])[:3]).replace("_", " ")
  bits = [f"{name}"]
  if t: bits.append(f"is a {t}")
  if addr: bits.append(f"at {addr}")
  return (", ".join(bits) + ".").strip()


def _validate_or_fix(activity: Dict[str, Any], place: Dict[str, Any]) -> Dict[str, Any]:
  # Guarantee description and minimal fields before validation
  if not activity.get("description") or len(activity["description"].strip()) < 12:
    activity["description"] = _coalesce_description(place)
  try:
    validate(activity, ACTIVITY_JSON_SCHEMA)
  except ValidationError:
    # last resort: ensure required keys exist with safe defaults
    activity.setdefault("title", place.get("name", "Activity"))
    activity.setdefault("where", {
        "name": place.get("name", ""),
        "lat": place.get("lat"),
        "lng": place.get("lng")
    })
    activity.setdefault("tags", ["outdoors"])
    activity.setdefault("urls", [])
    activity.setdefault("ideal_weather", {
        "temp_c": 22,
        "wind_kph": 5,
        "precip_mm": 0,
        "cloud_pct": 30,
        "humidity_pct": 50
    })
    activity.setdefault("weather_sigma", {
        "temp_c": 8,
        "wind_kph": 20,
        "precip_mm": 10,
        "cloud_pct": 40,
        "humidity_pct": 25
    })
    activity.setdefault("weather_dependence", 0.5)
  return activity


def _openai_map_place(place: Dict[str, Any]) -> Dict[str, Any]:

  client = get_openai_client()
  # Use a model that supports Structured Outputs
  model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

  system = (
      "You convert a Google Place into a leisure 'Activity' JSON object.\n"
      "The 'description' must tell the user WHAT TO DO there in 40–160 words: "
      "give 2–3 concrete actions or a short sequence (imperatives), not a landmark blurb or address. "
      "Avoid phrases like 'is a museum/point of interest/establishment' or street addresses. "
      "If you cannot propose a distinct visitor activity a typical person can do in ~60–120 minutes, "
      "produce your best attempt but it WILL be discarded; do not invent amenities that obviously aren't plausible."
  )

  user_payload = {
      "google_place": place,
      "schema":
      ACTIVITY_JSON_SCHEMA  # for reference; the real enforcement is response_format below
  }

  resp = client.chat.completions.create(
      model=model,
      messages=[
          {
              "role": "system",
              "content": system
          },
          {
              "role": "user",
              "content": json.dumps(user_payload, ensure_ascii=False)
          },
      ],
      response_format={
          "type": "json_schema",
          "json_schema": {
              "name": "activity_schema",
              "schema": ACTIVITY_JSON_SCHEMA,
              "strict": True,
          },
      },
      temperature=0.2,
  )
  text = resp.choices[0].message.content
  return json.loads(text)


def place_to_activity(place: Dict[str, Any]) -> Dict[str, Any] | None:
  logger.info(f"place_to_activity name={place['name']} id={place['place_id']}")
  # Fast-reject forbidden types at the mapper too (belt & suspenders)
  if set(place.get("types", [])) & {
      "gym", "spa", "physiotherapist", "doctor", "hospital", "dentist", "drugstore",
      "beauty_salon", "city_hall", "local_government_office", "courthouse", "police",
      "fire_station", "embassy", "post_office", "church", "place_of_worship", "cemetery",
      "funeral_home", "school", "university", "bank", "real_estate_agency", "lawyer", "accounting"
  }:
    logger.info(f"REJECTED by poison type {place.get('types')}")
    return None

  fp = _fingerprint_place(place)
  cached = _load_cache(place["place_id"])
  if cached and cached.get("fingerprint") == fp and cached.get("activity"):
    act = cached["activity"]
    logger.info(f"  Using cached")
    if _is_lame_desc(act, place):
      logger.info(f"  Is lame, try to enrich.")
      better = _enrich_description_ai(place, act)
      if not better or _is_lame_desc({"description": better, **act}, place):
        logger.info(f"  Discard cached dud")
        return None  # discard cached dud
      act["description"] = better.strip()
      _save_cache(place["place_id"], fp, act)
    return act

  # Fresh map
  activity = _openai_map_place(place)
  logger.info(f"Convert to activity")

  # Try to enforce quality
  if _is_lame_desc(activity, place):
    better = _enrich_description_ai(place, activity)
    if not better or _is_lame_desc({"description": better, **activity}, place):
      logger.info(f"  Is lame")
      return None  # discard this place entirely
    activity["description"] = better.strip()

  logger.info(f"Made it to the home stretch")

  # (Your existing ensure URLs logic…)
  activity.setdefault("urls", [])
  if place.get("website") and not any(
      u.get("href") == place["website"] for u in activity["urls"]):
    activity["urls"].append({"type": "website", "title": "Website", "href": place["website"]})
  if place.get("maps_url") and not any(
      u.get("href") == place["maps_url"] for u in activity["urls"]):
    activity["urls"].append({"type": "map", "title": "Map", "href": place["maps_url"]})

  _save_cache(place["place_id"], fp, activity)
  return activity
