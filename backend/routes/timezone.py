from flask import Blueprint, request, jsonify
import os, time, requests
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

bp = Blueprint("timezone", __name__, url_prefix="/api")

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")
TZ_URL = "https://maps.googleapis.com/maps/api/timezone/json"


@bp.get("/timezone")
def timezone_for_point():
  try:
    lat = float(request.args["lat"])
    lng = float(request.args["lng"])
  except Exception:
    return jsonify({"error": "lat and lng required"}), 400

  if not GOOGLE_MAPS_API_KEY:
    return jsonify({"error": "GOOGLE_MAPS_API_KEY not set"}), 500

  ts = int(time.time())  # current UTC seconds
  r = requests.get(TZ_URL,
                   params={
                       "location": f"{lat},{lng}",
                       "timestamp": ts,
                       "key": GOOGLE_MAPS_API_KEY
                   },
                   timeout=7)
  r.raise_for_status()
  data = r.json()
  if data.get("status") != "OK":
    return jsonify({"error": f"tz api: {data.get('status')}", "details": data}), 502

  tzid = data["timeZoneId"]
  now_utc = datetime.now(timezone.utc)
  now_local = now_utc.astimezone(ZoneInfo(tzid))
  today = now_local.date()
  tomorrow = today + timedelta(days=1)

  return jsonify({
      "timeZoneId": tzid,
      "now_local_iso": now_local.isoformat(),
      "today_ymd": today.isoformat(),
      "tomorrow_ymd": tomorrow.isoformat(),
      "rawOffset": data.get("rawOffset"),
      "dstOffset": data.get("dstOffset"),
  })
