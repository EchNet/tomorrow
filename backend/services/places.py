from typing import List, Dict, Any
from ..models.enums import UrlType


class PlacesProvider:

  def nearby(self, lat: float, lng: float) -> List[Dict[str, Any]]:
    # TODO: replace with Google/OSM
    return [{
        "name":
        "Quinsigamond Paddle",
        "lat":
        lat + 0.012,
        "lng":
        lng - 0.008,
        "drive_min":
        12,
        "tags": ["outdoors", "water"],
        "ideal_weather": {
            "temp_c": 24,
            "wind_kph": 6,
            "precip_mm": 0,
            "cloud_pct": 35,
            "humidity_pct": 60
        },
        "weather_sigma": {
            "temp_c": 5,
            "wind_kph": 4,
            "precip_mm": 0.5,
            "cloud_pct": 30,
            "humidity_pct": 20
        },
        "weather_dependence":
        0.9,
        "urls": [{
            "type": UrlType.MAP.value,
            "title": "Boat ramp info",
            "href": "https://example.com/quinsig-ramp"
        }, {
            "type": UrlType.SAFETY.value,
            "title": "Kayak safety checklist",
            "href": "https://example.com/kayak-safety"
        }]
    }, {
        "name":
        "City Museum",
        "lat":
        lat + 0.02,
        "lng":
        lng + 0.01,
        "drive_min":
        18,
        "tags": ["indoors", "culture"],
        "ideal_weather": {
            "temp_c": 21,
            "wind_kph": 30,
            "precip_mm": 10,
            "cloud_pct": 80,
            "humidity_pct": 50
        },
        "weather_sigma": {
            "temp_c": 15,
            "wind_kph": 50,
            "precip_mm": 20,
            "cloud_pct": 30,
            "humidity_pct": 30
        },
        "weather_dependence":
        0.2,
        "urls": [{
            "type": UrlType.INFO.value,
            "title": "Current exhibits",
            "href": "https://example.com/museum-exhibits"
        }, {
            "type": UrlType.PARKING.value,
            "title": "Parking",
            "href": "https://example.com/museum-parking"
        }]
    }]
