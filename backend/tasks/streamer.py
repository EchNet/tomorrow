from app import socketio
from redis_client import get_redis
from circuit import circuit_keys
from celery_app import celery
import json

@celery.task
def stream_to_ws(circuit_id: str):
    r = get_redis()
    keys = circuit_keys(circuit_id)
    group = "streamer"
    consumer = "c1"

    try:
        r.xgroup_create(keys["stream"], group, mkstream=True, id='0-0')
    except Exception:
        pass

    while True:
        messages = r.xreadgroup(group, consumer, {keys["stream"]: '>'}, count=1, block=2000)
        for _, entries in messages:
            for _, fields in entries:
                data = json.loads(fields["json"])
                socketio.emit("record", data, namespace=keys["ws_channel"])
