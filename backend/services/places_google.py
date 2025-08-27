# backend/services/places_google.py
import os, time, math, requests, re
from typing import Dict, Any, List, Iterable

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
PLACES_BASE = "https://maps.googleapis.com/maps/api/place"


class GooglePlacesError(RuntimeError):
  pass


def _get(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
  if not GOOGLE_MAPS_API_KEY:
    raise GooglePlacesError("GOOGLE_MAPS_API_KEY not set")
  qp = dict(params)
  qp["key"] = GOOGLE_MAPS_API_KEY
  r = requests.get(f"{PLACES_BASE}/{path}/json", params=qp, timeout=8)
  r.raise_for_status()
  data = r.json()
  if data.get("status") not in ("OK", "ZERO_RESULTS"):
    raise GooglePlacesError(
        f"Places API error: {data.get('status')}: {data.get('error_message')}")
  return data


def _haversine_km(lat1, lng1, lat2, lng2):
  R = 6371.0
  dlat = math.radians(lat2 - lat1)
  dlng = math.radians(lng2 - lng1)
  a = math.sin(dlat / 2)**2 + math.cos(math.radians(lat1)) * math.cos(
      math.radians(lat2)) * math.sin(dlng / 2)**2
  return 2 * R * math.asin(math.sqrt(a))


def estimate_drive_min_kph(distance_km: float, avg_kph: float = 35.0) -> int:
  return int(round((distance_km / max(avg_kph, 1e-3)) * 60))


# ---------- Config (env-overridable) ----------
def _csv_env(name: str, default: str) -> List[str]:
  v = os.getenv(name, default)
  return [s.strip() for s in v.split(",") if s.strip()]


# Strong allow-list of activity-ish place types (add/remove via env)
_ALLOWED_TYPES = _csv_env(
    "PLACES_ALLOWED_TYPES", "park,tourist_attraction,museum,art_gallery,library,aquarium,zoo,"
    "movie_theater,bowling_alley,amusement_park,stadium,campground,rv_park,gym,natural_feature")

# Hard exclusions (restaurants, lodging, retail, etc.)
_EXCLUDED_TYPES = set(
    _csv_env(
        "PLACES_EXCLUDED_TYPES",
        "restaurant,cafe,bar,night_club,bakery,meal_takeaway,meal_delivery,food,"
        "lodging,hotel,motel,store,supermarket,grocery_or_supermarket,shopping_mall,pharmacy"))

# Keyword boosters to catch trails / niche activities (Text Search)
_KEYWORDS = _csv_env(
    "PLACES_KEYWORDS",
    "trail,hiking trail,bike trail,climbing gym,escape room,trampoline park,arcade,go kart,mini golf,kayak rental"
)
_NAME_EXCLUDE_PAT = re.compile(
    r"(hotel|motel|inn|resort|restaurant|cafe|bar|grill|diner|pizza|coffee)", re.I)


def _is_activity_place(types: Iterable[str], name: str | None) -> bool:
  ts = set(types or [])
  if ts & _EXCLUDED_TYPES:  # any bad type ⇒ drop
    return False
  if name and _NAME_EXCLUDE_PAT.search(name):
    return False
  return True


class GooglePlacesClient:

  def nearby(self,
             lat: float,
             lng: float,
             *,
             radius_m: int = 4000,
             type_: str | None = None,
             max_results: int = 10) -> List[Dict[str, Any]]:
    params = {"location": f"{lat},{lng}", "radius": radius_m}
    if type_:
      params["type"] = type_
    data = _get("nearbysearch", params)
    results = data.get("results", [])[:max_results]
    out = []
    for r in results:
      out.append({
          "place_id": r["place_id"],
          "name": r.get("name"),
          "types": r.get("types", []),
          "rating": r.get("rating"),
          "user_ratings_total": r.get("user_ratings_total"),
          "price_level": r.get("price_level"),
          "lat": r["geometry"]["location"]["lat"],
          "lng": r["geometry"]["location"]["lng"],
          "vicinity": r.get("vicinity"),
          "business_status": r.get("business_status"),
      })
    return out

  def textsearch(self,
                 lat: float,
                 lng: float,
                 *,
                 radius_m: int = 4000,
                 query: str,
                 max_results: int = 10) -> List[Dict[str, Any]]:
    params = {"query": query, "location": f"{lat},{lng}", "radius": radius_m}
    data = _get("textsearch", params)
    results = data.get("results", [])[:max_results]
    out = []
    for r in results:
      out.append({
          "place_id": r["place_id"],
          "name": r.get("name"),
          "types": r.get("types", []),
          "rating": r.get("rating"),
          "user_ratings_total": r.get("user_ratings_total"),
          "price_level": r.get("price_level"),
          "lat": r["geometry"]["location"]["lat"],
          "lng": r["geometry"]["location"]["lng"],
          "formatted_address": r.get("formatted_address"),
          "business_status": r.get("business_status"),
      })
    return out

  def details(self, place_id: str) -> Dict[str, Any]:
    fields = ",".join([
        "place_id", "name", "types", "rating", "user_ratings_total", "price_level", "url",
        "website", "editorial_summary", "opening_hours", "current_opening_hours",
        "geometry/location", "formatted_address", "business_status"
    ])
    data = _get("details", {"place_id": place_id, "fields": fields})
    return data.get("result", {})

  def _enrich_one(self, lat: float, lng: float, base: Dict[str, Any]) -> Dict[str, Any]:
    d = self.details(base["place_id"]) or {}
    km = _haversine_km(lat, lng, base["lat"], base["lng"])
    return {
        **base,
        "maps_url": d.get("url"),
        "website": d.get("website"),
        "editorial_summary": (d.get("editorial_summary") or {}).get("overview"),
        "formatted_address": d.get("formatted_address") or base.get("formatted_address"),
        "drive_min": estimate_drive_min_kph(km),
        "business_status": d.get("business_status") or base.get("business_status"),
    }

  def search_activity_places(self,
                             lat: float,
                             lng: float,
                             *,
                             radius_m: int = 4000,
                             per_type: int = 6,
                             keyword_each: int = 4,
                             limit: int = 30) -> List[Dict[str, Any]]:
    """Query allowed types & keywords, filter/merge, enrich with details, limit results."""
    pools: List[Dict[str, Any]] = []

    # 1) Nearby for allowed types (one request per type, small page)
    for t in _ALLOWED_TYPES:
      try:
        pools.extend(self.nearby(lat, lng, radius_m=radius_m, type_=t, max_results=per_type))
      except Exception:
        pass
      time.sleep(0.05)

    # 2) Text search for keywords (trails etc.)
    for kw in _KEYWORDS:
      try:
        pools.extend(
            self.textsearch(lat, lng, radius_m=radius_m, query=kw, max_results=keyword_each))
      except Exception:
        pass
      time.sleep(0.05)

    # 3) Filter out non-activity places and non-operational
    filtered = []
    seen = set()
    for r in pools:
      if not _is_activity_place(r.get("types", []), r.get("name")):
        continue
      if r.get("business_status") and r["business_status"] != "OPERATIONAL":
        continue
      pid = r["place_id"]
      if pid in seen:
        continue
      seen.add(pid)
      filtered.append(r)

    if not filtered:
      return []

    # 4) Rank a bit (rating * log(1+reviews)) and trim
    def _rank_key(x):
      rat = float(x.get("rating") or 0.0)
      n = float(x.get("user_ratings_total") or 0.0)
      import math
      return rat * math.log1p(n)

    filtered.sort(key=_rank_key, reverse=True)
    filtered = filtered[:limit]

    # 5) Enrich with details
    out = []
    for r in filtered:
      try:
        out.append(self._enrich_one(lat, lng, r))
      except Exception:
        # keep base if details fail
        km = _haversine_km(lat, lng, r["lat"], r["lng"])
        r["drive_min"] = estimate_drive_min_kph(km)
        out.append(r)
      time.sleep(0.05)
    return out
