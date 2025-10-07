# circuit_service.py
from circuit import make_circuit_id, circuit_keys
from redis_client import get_redis
from tasks.driver import run_driver
from tasks.streamer import stream_to_ws


def create_and_start_circuit(lat: float, lng: float, date: str) -> str:
  circuit_id = make_circuit_id()
  keys = circuit_keys(circuit_id)

  r = get_redis()
  r.hset(keys["control"], mapping={"cancelled": "0", "lat": lat, "lng": lng, "date": date})
  r.expire(keys["control"], 3600)

  run_driver.delay(circuit_id)
  stream_to_ws.delay(circuit_id)

  return circuit_id
