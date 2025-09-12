# backend/tasks/generic.py
import random
import time
from contextlib import contextmanager
from typing import Iterable

from .ActivityProvider import ActivityProvider


class GenericProvider(ActivityProvider):
  """
    Emits a handful of generic, always-available activities.
    IDs are stable so provider-level caching functions across runs.
  """

  # Source “records” (stable IDs)
  _GENERIC_ACTIVITIES = [{
      "id": "read-a-book",
      "title": "Read a book",
      "category": "relax"
  }, {
      "id": "take-a-walk",
      "title": "Take a 30-minute walk",
      "category": "fitness"
  }, {
      "id": "call-a-friend",
      "title": "Call a friend",
      "category": "social"
  }, {
      "id": "cook-a-new-recipe",
      "title": "Cook a new recipe",
      "category": "home"
  }, {
      "id": "journal-15-min",
      "title": "Journal for 15 minutes",
      "category": "mindfulness"
  }, {
      "id": "learn-a-skill",
      "title": "Learn a tiny new skill",
      "category": "growth"
  }]

  @contextmanager
  def _open_data_source(self) -> Iterable[dict]:
    """
      For this generic provider, the 'data source' is just an in-memory list.
      Wrapped as a context manager to satisfy the base class `with ... as ds`.
    """
    yield list(self._GENERIC_ACTIVITIES)  # copy to avoid accidental mutation

  def _extract_activity_id(self, record: dict) -> str | None:
    # Stable, human-readable IDs power the cache in the base class.
    return record.get("id")

  def _extract_activity(self, record: dict) -> dict | None:
    """
        Simulate some processing delay and return the full activity payload.
        Any enrichment (e.g., distance, simple scoring hints) can be added here.
    """
    # Simulate variable work
    time.sleep(random.uniform(0.15, 0.5))

    # Minimal, but include fields that might help scoring/merging downstream
    return {
        "id": record["id"],
        "title": record["title"],
        "category": record.get("category"),
        "provider_version": self.VERSION,
        "where": {
            "lat": self.lat,
            "lng": self.lng
        },
        "when": self.date,
        # Optional hint: slightly favor outdoor/daytime for daytime dates, etc.
        "score_hint": 0.5,  # neutral baseline
        "metadata": {
            "stable": True,
            "suggested_duration_min": 30 if "walk" in record["id"] else 15,
        },
    }
