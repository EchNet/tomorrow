import json, os, redis

from .config import get_app_config()

r = redis.from_url(get_app_config().REDIS_URL)


class Store:
  # User prefs
  @staticmethod
  def get_user_prefs(user_id: str) -> dict:
    val = r.get(f"kv:user:{user_id}:prefs")
    return json.loads(val) if val else {}

  @staticmethod
  def set_user_prefs(user_id: str, prefs: dict):
    r.set(f"kv:user:{user_id}:prefs", json.dumps(prefs), ex=60 * 60 * 24 * 30)

  # Circuits (if you persisted them in Firestore before)
  @staticmethod
  def create_circuit(circuit_id: str, user_id: str, params: dict):
    r.hset(f"hash:circuit:{circuit_id}",
           mapping={
               "user_id": user_id,
               "params": json.dumps(params),
               "cancelled": "0"
           })
    r.sadd(f"set:user:{user_id}:circuits", circuit_id)

  @staticmethod
  def cancel_circuit(circuit_id: str):
    r.hset(f"hash:circuit:{circuit_id}", "cancelled", "1")

  @staticmethod
  def is_cancelled(circuit_id: str) -> bool:
    return r.hget(f"hash:circuit:{circuit_id}", "cancelled") == b"1"
