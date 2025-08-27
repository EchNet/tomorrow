# backend/services/activity_mapper.py
import os, re, json, time, hashlib
from typing import Any, Dict
from datetime import datetime, timedelta, timezone

from ..firebase_config import db
from ..models.activity_schema import ACTIVITY_JSON_SCHEMA

try:
  from jsonschema import validate, ValidationError
  _HAS_JSONSCHEMA = True
except Exception:
  _HAS_JSONSCHEMA = False

try:
  from openai import OpenAI
  _OPENAI_OK = True
except Exception:
  _OPENAI_OK = False

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CACHE_TTL_HOURS = int(os.getenv("ACTIVITY_CACHE_TTL_HOURS", "168"))  # 7 days default

import re


def _is_lame_desc(activity: Dict[str, Any], place: Dict[str, Any]) -> bool:
  name = (activity.get("title") or place.get("name") or "").strip().lower()
  desc = (activity.get("description") or "").strip()
  if not desc: return True
  if desc.lower() == name: return True
  if len(desc) < 40: return True
  if re.match(r"^\s*(welcome to|about|located at)\b", desc, re.I): return True
  return False


def _enrich_description_ai(place: Dict[str, Any], activity: Dict[str, Any]) -> str | None:
  if not _OPENAI_OK or not OPENAI_API_KEY:
    return None
  try:
    client = OpenAI(api_key=OPENAI_API_KEY)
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
  if _HAS_JSONSCHEMA:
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


def _fallback_activity(place: Dict[str, Any]) -> Dict[str, Any]:
  indoorish = any(t in place.get("types", [])
                  for t in ("museum", "art_gallery", "restaurant", "cafe", "shopping_mall"))
  return {
      "title":
      place.get("name") or "Local spot",
      "description":
      _coalesce_description(place),
      "where": {
          "name": place.get("name") or "",
          "lat": place.get("lat"),
          "lng": place.get("lng")
      },
      "duration_min":
      90,
      "tags": ["indoors"] if indoorish else ["outdoors"],
      "urls": [
          *([{
              "type": "website",
              "title": "Website",
              "href": place["website"]
          }] if place.get("website") else []),
          *([{
              "type": "map",
              "title": "Map",
              "href": place["maps_url"]
          }] if place.get("maps_url") else []),
      ],
      "ideal_weather": ({
          "temp_c": 22,
          "wind_kph": 5,
          "precip_mm": 0,
          "cloud_pct": 30,
          "humidity_pct": 50
      } if not indoorish else {
          "temp_c": 21,
          "wind_kph": 40,
          "precip_mm": 20,
          "cloud_pct": 80,
          "humidity_pct": 60
      }),
      "weather_sigma": {
          "temp_c": 8,
          "wind_kph": 20,
          "precip_mm": 10,
          "cloud_pct": 40,
          "humidity_pct": 25
      },
      "weather_dependence":
      0.2 if indoorish else 0.8,
  }


def _openai_map_place(place: Dict[str, Any]) -> Dict[str, Any]:
  if not _OPENAI_OK or not OPENAI_API_KEY:
    return _fallback_activity(place)

  client = OpenAI(api_key=OPENAI_API_KEY)
  # Use a model that supports Structured Outputs
  model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

  system = ("You convert a Google Place into a leisure 'Activity' JSON object.\n"
            "The output MUST strictly conform to the provided JSON Schema—no extra fields, "
            "no prose, just a single JSON object. Choose reasonable duration, tags, and "
            "weather preferences. Prefer the place website and Google Maps URL in urls[].")

  user_payload = {
      "google_place": place,
      "schema":
      ACTIVITY_JSON_SCHEMA  # for reference; the real enforcement is response_format below
  }

  try:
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
  except Exception:
    # Stay resilient if parsing or API fails
    return _fallback_activity(place)


def place_to_activity(place: Dict[str, Any]) -> Dict[str, Any] | None:
  """Returns an activity dict or None if description quality bar not met (when AI available)."""
  fp = _fingerprint_place(place)
  cached = _load_cache(place["place_id"])

  if cached and cached.get("fingerprint") == fp and cached.get("activity"):
    act = cached["activity"]
    # If AI is available and the cached desc is lame, try to improve; else discard.
    if _OPENAI_OK and OPENAI_API_KEY and _is_lame_desc(act, place):
      better = _enrich_description_ai(place, act)
      if better and len(better.strip()) >= 40 and better.strip().lower() != (act.get(
          "title", "").strip().lower()):
        act["description"] = better.strip()
        _save_cache(place["place_id"], fp, act)
      else:
        return None  # discard this place
    return act

  # fresh mapping
  activity = _openai_map_place(place)

  # Require a strong description when AI is available
  if _OPENAI_OK and OPENAI_API_KEY and _is_lame_desc(activity, place):
    better = _enrich_description_ai(place, activity)
    if better and len(better.strip()) >= 40 and better.strip().lower() != (activity.get(
        "title", "").strip().lower()):
      activity["description"] = better.strip()
    else:
      return None  # discard

  # If AI is not available (dev/offline), keep the fallback you already generate.
  # Ensure URLs still get included:
  activity.setdefault("urls", [])
  if place.get("website") and not any(
      u.get("href") == place["website"] for u in activity["urls"]):
    activity["urls"].append({"type": "website", "title": "Website", "href": place["website"]})
  if place.get("maps_url") and not any(
      u.get("href") == place["maps_url"] for u in activity["urls"]):
    activity["urls"].append({"type": "map", "title": "Map", "href": place["maps_url"]})

  _save_cache(place["place_id"], fp, activity)
  return activity
