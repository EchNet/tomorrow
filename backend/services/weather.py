# services/weather.py
import requests
import os
from datetime import datetime, timezone
from functools import lru_cache

OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY")


def _get_weather(path, params):
  """
    Fetch a forecast or weather report.
  """
  if not OPENWEATHER_API_KEY:
    raise RuntimeError("OPENWEATHER_API_KEY not set in environment")

  BASE_URL = "https://api.openweathermap.org/data/2.5"

  url = f"{BASE_URL}{path}"
  params.update({
      "appid": OPENWEATHER_API_KEY,
      "units": "metric",
  })
  r = requests.get(url, params=params, timeout=5)
  r.raise_for_status()
  data = r.json()
  return data


def _normalize_weather(data):
  """
    Returns a normalized vector with keys:
      temp_c, wind_mps, precip_mm, cloud_pct, humidity_pct
  """
  summary = data["weather"][0]["description"]
  temp_c = data["main"]["temp"]
  wind_mps = data["wind"]["speed"]

  precip_mm = 0.0
  # Check for precipitation.
  if "rain" in data and "1h" in data["rain"]:
    precip_mm = data["rain"]["1h"]
  elif "snow" in data and "1h" in data["snow"]:
    precip_mm = data["snow"]["1h"]

  cloud_pct = float(data.get("clouds", {}).get("all", 0.0))
  humidity_pct = float(data.get("main", {}).get("humidity", 0.0))

  return {
      "summary": summary,
      "temp_c": temp_c,
      "wind_mps": wind_mps,
      "precip_mm": precip_mm,
      "cloud_pct": cloud_pct,
      "humidity_pct": humidity_pct,
  }


def date_iso_to_target_datetime(date_iso):
  # Parse desired date/time (default to 18:00 local if only YYYY-MM-DD provided)
  try:
    if len(date_iso) == 10:
      return datetime.fromisoformat(date_iso).replace(hour=18, minute=0, second=0, microsecond=0)
    else:
      return datetime.fromisoformat(date_iso)
  except ValueError:
    return datetime.utcnow()


@lru_cache(maxsize=256)
def get_weather_vector(lat: float, lng: float, date_iso: str) -> dict:
  """
    If the date is within the 5-day window, picks the nearest 3-hour forecast slot.
    Otherwise falls back to current conditions.
  """
  forecast = _get_weather("/forecast", {"lat": lat, "lon": lng})
  slots = forecast.get("list", [])
  if slots:
    # Find slot closest to target (OW dt_txt is UTC: "YYYY-MM-DD HH:MM:SS")
    def _epoch(dt_txt: str) -> float:
      return datetime.strptime(dt_txt,
                               "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()

    target_date = date_iso_to_target_datetime(date_iso)
    tgt_epoch = target_date.replace(tzinfo=timezone.utc).timestamp()
    best = min(slots, key=lambda s: abs(_epoch(s["dt_txt"]) - tgt_epoch))
    return _normalize_weather(best)
