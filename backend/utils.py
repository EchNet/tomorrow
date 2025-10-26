import re


def parse_dms(coord_str):
  """
    Parse a DMS string like "42°26′15″N 71°45′40″W" into decimal (lat, lon).
    Handles ASCII and Unicode symbols (′ ″), commas, and spaces.
    """
  pattern = r"""
        (\d+)[°\s]+          # degrees
        (\d+)[′'\s]+         # minutes
        ([\d.]+)[″"\s]*([NS])  # seconds + hemisphere
        [,\s]+
        (\d+)[°\s]+
        (\d+)[′'\s]+
        ([\d.]+)[″"\s]*([EW])
    """
  m = re.search(pattern, coord_str.strip(), re.IGNORECASE | re.VERBOSE)
  if not m:
    raise ValueError(f"Invalid coordinate format: {coord_str}")

  lat_deg, lat_min, lat_sec, lat_dir, lon_deg, lon_min, lon_sec, lon_dir = m.groups()
  lat_deg, lat_min, lat_sec, lon_deg, lon_min, lon_sec = map(
      float, [lat_deg, lat_min, lat_sec, lon_deg, lon_min, lon_sec])

  lat = lat_deg + lat_min / 60 + lat_sec / 3600
  lon = lon_deg + lon_min / 60 + lon_sec / 3600

  if lat_dir.upper() == 'S':
    lat = -lat
  if lon_dir.upper() == 'W':
    lon = -lon

  return lat, lon
