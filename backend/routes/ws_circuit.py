from flask import Blueprint
from flask_sock import Sock
import redis, json, time

from ..config import get_app_config

ws_bp = Blueprint("ws", __name__)

sock = Sock()


def get_my_redis():
  app_config = get_app_config()
  return redis.from_url(app_config.REDIS_URL)


@sock.route("/ws/circuits/<cid>")
def ws_circuit(ws, cid):
  stream = f"stream:circuit:{cid}"
  my_redis = create_my_redis()
  last_id = "0-0"  # read from the beginning; or "$" for only new
  ws.send(json.dumps({"event": "connected"}))
  while True:
    if not ws.connected: break
    # block until events arrive; 5s timeout to allow ping/close checks
    resp = my_redis.xread({stream: last_id}, count=50, block=5000)
    if not resp:
      continue
    _, entries = resp[0]
    for entry_id, kv in entries:
      last_id = entry_id
      ws.send(json.dumps({"event": kv[b"event"].decode(), "data": json.loads(kv[b"data"])}))
      if kv[b"event"] == b"done" or kv[b"event"] == b"cancelled":
        return
