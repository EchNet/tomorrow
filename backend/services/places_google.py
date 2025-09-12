# backend/services/places_google.py
import os, time, logging, math, requests, re
from typing import Dict, Any, List, Iterable, Iterator

logger = logging.getLogger(__name__)

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
PLACES_BASE = "https://maps.googleapis.com/maps/api/place"
GEOCODE_BASE = "https://maps.googleapis.com/maps/api/geocode/json"


def _geocode_get(params):
  if not GOOGLE_MAPS_API_KEY:
    raise RuntimeError("GOOGLE_MAPS_API_KEY not set")
  qp = dict(params)
  qp["key"] = GOOGLE_MAPS_API_KEY
  r = requests.get(GEOCODE_BASE, params=qp, timeout=7)
  r.raise_for_status()
  data = r.json()
  if data.get("status") not in ("OK", "ZERO_RESULTS"):
    raise RuntimeError(f"Geocoding error: {data.get('status')}: {data.get('error_message')}")
  return data


def _pick_name(components, type_name, short=False):
  for c in components or []:
    if type_name in c.get("types", []):
      return (c.get("short_name") if short else c.get("long_name")) or ""
  return ""


def _city_like(components):
  # prefer a city/town-level thing
  for t in ("neighborhood", "postal_town", "sublocality_level_1", "sublocality", "locality",
            "administrative_area_level_3"):
    name = _pick_name(components, t)
    if name:
      return name
  # very last resort: county, but it’s often noisy — usually skip it
  return ""


def friendly_label_from_components(components):
  """
    Build 'City, ST' from address components.
    Never return the state alone; if city-like is missing, fall back to formatted address later.
    """
  city = _city_like(components)
  state = _pick_name(components, "administrative_area_level_1", short=True)  # 'NY'
  if city and state:
    return f"{city}, {state}"
  if city:
    return city
  # no city-like part found; return empty to allow caller to fall back to formatted_address or name
  return ""


def reverse_geocode_label(lat: float, lng: float):
  data = _geocode_get({"latlng": f"{lat},{lng}"})
  results = data.get("results", [])
  if not results:
    return {"label": "Your area", "place_id": None, "components": []}

  # Prefer a result that has neighborhood/sublocality/locality types
  preferred = None
  for r in results:
    types = set(r.get("types", []))
    if {"neighborhood", "political"} & types or {"sublocality", "political"
                                                 } & types or {"locality", "political"} & types:
      preferred = r
      break
  if not preferred:
    preferred = results[0]

  comps = preferred.get("address_components", [])
  label = friendly_label_from_components(comps)
  return {"label": label, "place_id": preferred.get("place_id"), "components": comps}


class GooglePlacesError(RuntimeError):
  pass


def _get(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
  if not GOOGLE_MAPS_API_KEY:
    raise GooglePlacesError("GOOGLE_MAPS_API_KEY not set")
  qp = dict(params)
  logger.info(f"GET {qp}")
  qp["key"] = GOOGLE_MAPS_API_KEY
  r = requests.get(f"{PLACES_BASE}/{path}/json", params=qp, timeout=8)
  r.raise_for_status()
  data = r.json()
  if data.get("status") not in ("OK", "ZERO_RESULTS"):
    raise GooglePlacesError(
        f"Places API error: {data.get('status')}: {data.get('error_message')}")
  logger.info(f"GOT {data}")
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
def _csv_env(name, default):
  return [s.strip() for s in (os.getenv(name, default) or "").split(",") if s.strip()]


# Generic buckets that shouldn’t be the only types
_GENERIC_TYPES = {"point_of_interest", "establishment", "premise"}

# Keyword boosters to catch trails / niche activities (Text Search)
_KEYWORDS = _csv_env(
    "PLACES_KEYWORDS",
    "trail,hiking trail,bike trail,climbing gym,escape room,trampoline park,arcade,go kart,mini golf,kayak rental"
)

# ✅ Keep: activity-ish places (feel free to tune)
_ALLOWED_TYPES = set(
    _csv_env(
        "PLACES_ALLOWED_TYPES", "park,tourist_attraction,museum,art_gallery,library,aquarium,zoo,"
        "movie_theater,bowling_alley,amusement_park,stadium,campground,rv_park,"
        "natural_feature,trail,visitor_center,hiking_area"))

# ⛔ Hard-exclude: gyms/spas/health & civic/faith/government/education
_HARD_EXCLUDE = set(
    _csv_env(
        "PLACES_HARD_EXCLUDE",
        "gym,spa,physiotherapist,doctor,hospital,dentist,drugstore,beauty_salon,"
        "city_hall,local_government_office,courthouse,police,fire_station,embassy,post_office,"
        "church,place_of_worship,cemetery,funeral_home,school,university,bank,real_estate_agency,lawyer,accounting"
    ))

_NAME_EXCLUDE_PAT = re.compile(
    r"\b(gym|fitness|health club|spa|salon|church|chapel|ministr|temple)\b", re.I)


def _is_activity_place(types: Iterable[str], name: str | None) -> bool:
  ts = set(types or [])
  if ts & _HARD_EXCLUDE:  # any forbidden type
    return False
  if name and _NAME_EXCLUDE_PAT.search(name):  # obvious unwanted names
    return False
  # Must have at least one “real” allowed type (not just generic flags)
  if (ts & _ALLOWED_TYPES):
    return True
  # Reject if it’s only generic types like point_of_interest/establishment
  if ts and ts <= _GENERIC_TYPES:
    return False
  return False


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
    if limit not in (None, 0, "0", ""):
      filtered = filtered[:int(limit)]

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

  # include address_components so we can build a neighborhood/city label
  def details(self, place_id: str) -> Dict[str, Any]:
    fields = ",".join([
        "place_id", "name", "types", "rating", "user_ratings_total", "price_level", "url",
        "website", "editorial_summary", "opening_hours", "current_opening_hours",
        "geometry/location", "formatted_address", "business_status", "address_components"
    ])
    data = _get("details", {"place_id": place_id, "fields": fields})
    return data.get("result", {})

  def resolve_place(self, place_id: str) -> Dict[str, Any]:
    d = self.details(place_id)
    loc = d.get("geometry", {}).get("location", {})
    comps = d.get("address_components", [])
    label = friendly_label_from_components(comps) if comps else (d.get("formatted_address")
                                                                 or d.get("name") or "Your area")
    return {
        "place_id": d.get("place_id"),
        "name": d.get("name"),
        "lat": loc.get("lat"),
        "lng": loc.get("lng"),
        "label": label,
        "website": d.get("website"),
        "maps_url": d.get("url"),
        "types": d.get("types", []),
        "formatted_address": d.get("formatted_address"),
    }
    # ADDED: streaming iterator that yields places as soon as they’re available/enriched

  # Stream results as they are discovered/enriched.
  def search_activity_places_iter(
      self,
      lat: float,
      lng: float,
      *,
      radius_m: int = 4000,
      per_type: int = 6,
      keyword_each: int = 4,
      limit: int = 30,
  ) -> Iterator[Dict[str, Any]]:
    """
    ADDED:
      Streaming variant of `search_activity_places` that yields enriched place dicts
      one-by-one as soon as each is ready.

      Differences vs. the batch version:
        * Items are yielded in discovery order (types, then keywords), not globally re-ranked.
        * Filtering/dedup happen on the fly.
        * Each item is enriched (details + drive time) before yielding.
        * Stops after `limit` items have been yielded.

      Callers that need a list can still call `search_activity_places(...)` which wraps this.
    """
    yielded = 0
    seen: set[str] = set()

    # 1) Nearby for allowed types (small pages, one request per type)
    for t in _ALLOWED_TYPES:
      try:
        results = self.nearby(lat, lng, radius_m=radius_m, type_=t, max_results=per_type)
      except Exception:
        results = []
      for r in results:
        # 2) Filter on the fly
        if not _is_activity_place(r.get("types", []), r.get("name")):
          continue
        if r.get("business_status") and r["business_status"] != "OPERATIONAL":
          continue
        pid = r.get("place_id")
        if not pid or pid in seen:
          continue
        seen.add(pid)

        # 3) Enrich and yield immediately
        try:
          enriched = self._enrich_one(lat, lng, r)
        except Exception:
          # Keep base if details fail; compute drive_min as fallback
          km = _haversine_km(lat, lng, r["lat"], r["lng"])
          r["drive_min"] = estimate_drive_min_kph(km)
          enriched = r
        yield enriched
        yielded += 1
        if limit not in (None, 0, "0", "") and yielded >= int(limit):
          return
      time.sleep(0.05)  # small pacing, mirroring your existing code

    # 4) Text search for keywords (trails etc.), still streaming
    for kw in _KEYWORDS:
      try:
        results = self.textsearch(lat, lng, radius_m=radius_m, query=kw, max_results=keyword_each)
      except Exception:
        results = []
      for r in results:
        if not _is_activity_place(r.get("types", []), r.get("name")):
          continue
        if r.get("business_status") and r["business_status"] != "OPERATIONAL":
          continue
        pid = r.get("place_id")
        if not pid or pid in seen:
          continue
        seen.add(pid)

        try:
          enriched = self._enrich_one(lat, lng, r)
        except Exception:
          km = _haversine_km(lat, lng, r["lat"], r["lng"])
          r["drive_min"] = estimate_drive_min_kph(km)
          enriched = r
        yield enriched
        yielded += 1
        if limit not in (None, 0, "0", "") and yielded >= int(limit):
          return


def autocomplete(input_text: str,
                 lat: float | None = None,
                 lng: float | None = None,
                 radius_m: int = 30000,
                 sessiontoken: str | None = None) -> List[Dict[str, Any]]:
  """Google Places Autocomplete (server-side so the key stays secret)."""
  params = {"input": input_text}
  if lat is not None and lng is not None:
    params.update({"location": f"{lat},{lng}", "radius": radius_m})
  if sessiontoken:
    params["sessiontoken"] = sessiontoken
  data = _get("autocomplete", params)  # -> /place/autocomplete/json
  preds = data.get("predictions", [])
  out: List[Dict[str, Any]] = []
  for p in preds:
    fmt = p.get("structured_formatting", {})
    out.append({
        "place_id": p.get("place_id"),
        "primary": fmt.get("main_text"),
        "secondary": fmt.get("secondary_text"),
        "types": p.get("types", []),
    })
  return out
