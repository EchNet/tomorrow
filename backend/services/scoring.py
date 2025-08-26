from math import exp
from typing import Dict, Tuple, List

WEATHER_DIMS = ("temp_c", "wind_mps", "precip_mm", "cloud_pct", "humidity_pct")


def _gauss(delta: float, sigma: float) -> float:
  if sigma <= 0:  # hard match
    return 1.0 if abs(delta) < 1e-6 else 0.0
  return exp(-(delta / sigma)**2)


def weather_similarity(current: Dict, ideal: Dict, sigma: Dict) -> float:
  sim = 1.0
  for dim in WEATHER_DIMS:
    d = (current.get(dim) or 0) - (ideal.get(dim) or 0)
    s = sigma.get(dim, 999.0)  # large sigma => unimportant
    sim *= _gauss(d, s)
  return sim  # 0..1


class RuleScorer:
  """Blend of weather match, drive affinity, and small bias hook."""

  def __init__(self, w_drive=0.25, w_weather=0.6, w_bias=0.15):
    self.w_drive = w_drive
    self.w_weather = w_weather
    self.w_bias = w_bias

  @staticmethod
  def drive_affinity(drive_min: int) -> float:
    if drive_min <= 10:
      return 1.0
    if drive_min >= 40:
      return 0.0
    t = (drive_min - 10) / 30.0
    return 1 - (3 * t * t - 2 * t * t * t)

  def score(self, current_weather: Dict, place: Dict) -> Tuple[float, List[str]]:
    sim = weather_similarity(current_weather, place["ideal_weather"], place["weather_sigma"])
    dep = place.get("weather_dependence", 0.5)
    wx = (1 - dep) + dep * sim  # if not weather-dependent, pull toward 1

    drive = self.drive_affinity(place["drive_min"])
    bias = 1.0 if "outdoors" in place.get("tags", ()) else 0.85  # tiny bias

    score = self.w_weather * wx + self.w_drive * drive + self.w_bias * bias
    score = max(0.0, min(score, 1.0))
    reasons = [
        f"Weather match {sim:.2f} (dependence {dep:.2f})",
        f"Drive time {place['drive_min']} min (affinity {drive:.2f})"
    ]
    return score, reasons
