# backend/tasks/generic.py
import json, os, logging
from contextlib import contextmanager
from typing import Iterable, Iterator

from .ActivityProvider import ActivityProvider
from ..services.activity_mapper import place_to_activity
from ..services.places_google import GooglePlacesClient

logger = logging.getLogger(__name__)


class GooglePlacesProvider(ActivityProvider):
  """
    Use Google Places as a source of Activities.  Use AI to identify and describe 
    Activities based on place data.
  """

  VERSION = "v1"  # For cache-busting.

  @contextmanager
  def _open_data_source(self) -> Iterable[dict]:
    """
      For this provider, the data source is a cached Google Places / Points
      of Interest API call. 
      # ADDED: On cache MISS, stream results *as they arrive* from GooglePlacesClient.search_activity_places_iter(...)
    """
    lat = self.lat
    lng = self.lng
    date = self.date

    logger.info(f"OPEN fetching places @ {lat},{lng}")

    radius_m = int(os.getenv("PLACES_RADIUS_M", "5000"))
    per_type = int(os.getenv("PLACES_PER_TYPE", "6"))
    keyword_each = int(os.getenv("PLACES_KEYWORD_EACH", "4"))
    places_ttl = int(os.getenv("PLACES_CACHE_TTL", "900"))
    limit = int(os.getenv("PLACES_LIMIT", "20"))  # ADDED: optional cap for streaming

    # round coords to 3 decimals to keep key space reasonable
    places_key = f"GP:{round(lat,3)}:{round(lng,3)}:{radius_m}:{per_type}:{keyword_each}:{limit}"

    raw_places = self._check_cache(places_key)
    if raw_places:
      logger.info("GP CACHE HIT")
      # On cache hit, yield the full list immediately.
      yield [*raw_places]
      return

    logger.info("GP CACHE MISS")
    gp = GooglePlacesClient()

    stream_iter: Iterator[dict] = gp.search_activity_places_iter(
        lat,
        lng,
        radius_m=radius_m,
        per_type=per_type,
        keyword_each=keyword_each,
        limit=limit,
    )

    # Wrap the iterator so we can yield ASAP and still persist a bulk cache when done.
    def streaming_source() -> Iterator[dict]:
      acc = []
      yielded = 0
      for place in stream_iter:
        acc.append(place)
        yielded += 1
        yield place  # <-- stream to ActivityProvider.run() immediately
        if yielded >= limit:
          break
      # After the stream completes, write the bulk cache for next time
      try:
        self._set_cache(places_key, acc, ttl_seconds=places_ttl)
      except Exception:
        logger.exception("Failed to set places cache")

    # Provide the streaming iterator as the data source
    yield streaming_source()

  def _extract_activity_id(self, record: dict) -> str | None:
    place_id = record.get("place_id", None)
    return f"GP:{place_id}" if place_id else None

  def _extract_activity(self, record: dict) -> dict | None:
    activity = place_to_activity(record)
    if not activity:
      return None
    logger.info(json.dumps(activity))
    activity.update({
        "id": self._extract_activity_id(record),
        "title": record.get("title"),
        "category": record.get("category"),
        "provider": f"{self.__class__.__name__}:{self.VERSION}",
        "params": {
            "lat": self.lat,
            "lng": self.lng,
            "date": self.date,
        },
        "place": {
            "formatted_address": record.get("formatted_address"),
            "google_place_id": record.get("place_id"),
            "drive_min": record.get("drive_min", 15),
        },
        "score_hint": 0.5,
        "suggested_duration_min": 90,
        "weather_dependence": 0.5,
    })
    return activity
