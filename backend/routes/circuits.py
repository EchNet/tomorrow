from flask import Blueprint, request, jsonify
import os, uuid, redis
from tasks.search import run as search_task

bp = Blueprint("circuits", __name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


@bp.post("/circuits")
def create_circuit():
  body = request.get_json() or {}
  circuit_id = uuid.uuid4().hex
  r.setex(f"kv:circuit:{circuit_id}:cancelled", 1800, "0")  # 30m TTL
  search_task.delay(circuit_id, body)  # enqueue
  return jsonify({"circuit_id": circuit_id, "ws_url": f"/ws/circuits/{circuit_id}"})


@bp.delete("/circuits/<cid>")
def cancel_circuit(cid):
  r.set(f"kv:circuit:{cid}:cancelled", "1")
  r.xtrim(f"stream:circuit:{cid}", 0)  # nuke buffered events
  return ("", 204)
