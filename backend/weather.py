# backend/weather.py
import requests
import os
from datetime import datetime

OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY")


def get_weather_summary(lat, lng, date_str=None):
  """
    Fetch a short weather summary for the given lat/lng using OpenWeather.
    Returns a dict with summary, temp_c, wind_mps, precip_mm.
    date_str is ignored for now (we just get current/near-future forecast).
    """
  if not OPENWEATHER_API_KEY:
    raise RuntimeError("OPENWEATHER_API_KEY not set in environment")

  url = "https://api.openweathermap.org/data/2.5/weather"
  params = {
      "lat": lat,
      "lon": lng,
      "appid": OPENWEATHER_API_KEY,
      "units": "metric",
  }
  r = requests.get(url, params=params, timeout=5)
  r.raise_for_status()
  data = r.json()

  summary = data["weather"][0]["description"]
  temp_c = data["main"]["temp"]
  wind_mps = data["wind"]["speed"]
  precip_mm = 0.0

  # Optional: check for precipitation in the response
  if "rain" in data and "1h" in data["rain"]:
    precip_mm = data["rain"]["1h"]
  elif "snow" in data and "1h" in data["snow"]:
    precip_mm = data["snow"]["1h"]

  return {"summary": summary, "temp_c": temp_c, "wind_mps": wind_mps, "precip_mm": precip_mm}
