import time, redis
from celery import shared_task

from ..socketio import create_socketio
from ..config import get_app_config


def create_my_redis():
  app_config = get_app_config()
  return redis.from_url(app_config.REDIS_URL)


@shared_task(name="tasks.tomorrow.run", bind=True)
def run(self, circuit_id, params):
  my_redis = create_my_redis()
  sio = create_socketio(role="emitter")

  room = f"circuit:{circuit_id}"
  key = f"hash:{room}"
  print(f"[TASK] search in {room}")

  def _touch():
    SECONDS = 1800
    my_redis.expire(key, SECONDS)

  def emit_to_room(typ, **payload):
    print("[TASK EMIT]", typ, circuit_id)
    sio.emit("app.message", {
        "type": typ,
        "circuit_id": circuit_id,
        **payload
    },
             room=room,
             namespace="/")
    # keep the circuit alive while results drip
    if typ in ("circuit.start", "circuit.result", "circuit.progress"):
      _touch()

  time.sleep(1.2)  # Prevent timing issue.
  emit_to_room("circuit.start", params=params)

  def _cancelled():
    return not my_redis.exists(key) or my_redis.hget(key, "cancelled") == b"1"

  providers = ["places", "events", "hikes"]  # example
  for p in providers:
    if _cancelled():
      emit_to_room("circuit.cancelled")
      return
    for i in range(3):
      if _cancelled():
        emit_to_room("circuit.cancelled")
        return
      time.sleep(1.2)  # simulate latency
      emit_to_room("circuit.result", provider=p, item={"id": f"{p}-{i}", "score": 0.9 - 0.1 * i})
    emit_to_room("circuit.progress", provider=p, done=True)

  # close the flow with a final "that's all" message
  emit_to_room("circuit.done")
  my_redis.hset(key, "status", "done")
  my_redis.expire(key, 300)  # keep for 5m then auto-delete
