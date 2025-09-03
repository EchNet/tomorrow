Here’s a concrete, low-friction plan to convert the “tomorrow” flow from sync → async with Celery, add cancellable streaming (“open the valve”), and keep dev easy while giving you a clear, inexpensive prod path for US+EU.

1) Architecture (target state)

Pieces

Flask API (kept).

Celery worker(s) for the search pipeline.

Redis as Celery broker + short-lived event bus (Streams) for “drip” results.

WebSocket (or SSE) endpoint that relays Redis events to the browser.

Optional: Flower dashboard for ops.

Flow

Frontend POSTs /circuits with {date, place, prefs}. Server returns circuit_id + ws_url.

Frontend opens WS to /ws/circuits/{circuit_id} (the “valve”).

API enqueues search_activities(circuit_id, params) to Celery.

Worker fans out to sources (e.g., “providers”), emits results as Redis Stream records to stream:circuit:{id}; also emits progress/done/error.

WS relay consumes the stream and forwards each event to the client.

If user cancels or changes inputs: DELETE /circuits/{id} (or POST /circuits/{id}/cancel) → API flips kv:circuit:{id}:cancelled=1, revokes the task, trims streams, and closes the WS.

2) Minimal code skeleton (Flask + Celery + Redis Streams)

celery_app.py

from celery import Celery
import os

def make_celery():
    url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    app = Celery("tomorrow", broker=url, backend=url)
    # sensible Celery defaults
    app.conf.update(
        task_acks_late=True, worker_prefetch_multiplier=1,
        task_routes={"tasks.search.*": {"queue": "search"}},
        result_expires=3600,
    )
    return app

celery = make_celery()


tasks/search.py

import json, time, os
from .celery_app import celery
import redis

r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
STREAM_MAXLEN = 2000  # auto-trim per circuit stream

def _emit(circuit_id, kind, payload):
    r.xadd(f"stream:circuit:{circuit_id}", {"event": kind, "data": json.dumps(payload)}, maxlen=STREAM_MAXLEN, approximate=True)

def _cancelled(circuit_id):
    return r.get(f"kv:circuit:{circuit_id}:cancelled") == b"1"

@celery.task(name="tasks.search.run", bind=True)
def run(self, circuit_id, params):
    _emit(circuit_id, "start", {"params": params})
    providers = ["places", "events", "hikes"]  # example buckets
    for p in providers:
        if _cancelled(circuit_id): 
            _emit(circuit_id, "cancelled", {})
            return
        # Fake chunking; replace with real provider calls / paging
        for i in range(3):
            if _cancelled(circuit_id): 
                _emit(circuit_id, "cancelled", {})
                return
            # ... fetch a page from provider p ...
            time.sleep(0.2)  # simulate network
            _emit(circuit_id, "result", {"provider": p, "item": {"id": f"{p}-{i}", "score": 0.9-i*0.1}})
        _emit(circuit_id, "progress", {"provider": p, "done": True})
    _emit(circuit_id, "done", {})


api/circuits.py (Flask routes)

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


WebSocket relay (Flask-Sock)

from flask import Blueprint
from flask_sock import Sock
import os, redis, json, time

sock = Sock()
ws_bp = Blueprint("ws", __name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))

@sock.route("/ws/circuits/<cid>")
def ws_circuit(ws, cid):
    stream = f"stream:circuit:{cid}"
    last_id = "0-0"  # read from the beginning; or "$" for only new
    ws.send(json.dumps({"event": "connected"}))
    while True:
        if not ws.connected: break
        # block until events arrive; 5s timeout to allow ping/close checks
        resp = r.xread({stream: last_id}, count=50, block=5000)
        if not resp: 
            continue
        _, entries = resp[0]
        for entry_id, kv in entries:
            last_id = entry_id
            ws.send(json.dumps({"event": kv[b"event"].decode(), "data": json.loads(kv[b"data"])}))
            if kv[b"event"] == b"done" or kv[b"event"] == b"cancelled":
                return


Client (very high level)

POST /circuits → store circuit_id, connect WS, render incremental results.

On “Cancel”: DELETE /circuits/{id}, close WS.

On “Modify”: cancel previous circuit, create a new circuit (fresh id).

Keep your existing heartbeat; WS handler can send a ping every ~20s.

3) Dev environment—keep it simple

Option A (no Docker)

brew services start redis (macOS).

.env:

REDIS_URL=redis://localhost:6379/0

CELERY_BROKER_URL=$REDIS_URL (if you prefer explicit)

Run:

flask run (or gunicorn -k gevent app:app)

celery -A celery_app.celery worker -Q search --concurrency=4

Optional: flower -A celery_app.celery --port=5555

Option B (docker-compose)

Services: web (Flask), worker (Celery), redis, flower. One file, one make up.

For quick local fallback (e.g., teaching/demo), you can enable Celery’s eager mode:

celery.conf.task_always_eager = os.getenv("CELERY_EAGER") == "1"


(You’ll still emit to Redis Streams so the WS demo works exactly the same.)

4) Cancellation & correctness details

Two signals to stop fast:

API sets kv:circuit:{id}:cancelled=1 (workers poll between chunks).

API calls AsyncResult(task_id).revoke(terminate=True) if you persist task_ids; use as a second line of defense when you need immediate kill.

Workers must check cancel flag between pages/providers and before emitting each chunk.

Emit a single terminal event (done or cancelled) so the UI can close the stream deterministically.

Idempotency: include a stable hash(date, place, prefs); if the same request arrives while a circuit is active, either re-use that circuit or de-dupe in the worker.

5) Production plan (low-cost, US & EU)

You have three good, inexpensive paths. Pick 1 now; keep 2nd as a migration path.

A) Render (straightforward, multiple regions)

Services:

Web (Flask + Gunicorn + gevent, choose Virginia or Frankfurt),

Background Worker (Celery) (same image/region),

Redis (same region).

Run two stacks: US-East and EU-Central (Frankfurt). Point us.api… and eu.api… at each. Optionally front with Cloudflare + simple geo steering.

Render officially supports background workers + clear region choices (Oregon/Ohio/Virginia/Frankfurt/Singapore). 
Render
+2
Render
+2

B) Railway (what you’ve been using)

Create a Web service, a Celery worker service, and Redis in the chosen region; duplicate the project in an EU region when needed.

Railway has working templates and community examples for Celery + Redis. 
Railway
Railway Help Station
Stack Overflow
Reddit

For geo, mirror the stack (US + EU), use subdomains or Cloudflare Worker for latency routing.

C) Fly.io (true multi-region, still inexpensive)

Deploy web + worker in 2 regions (e.g., iad and fra) on Fly Machines; put a Redis close to workers.

Use Upstash for Redis on Fly for managed Redis with global replicas (lowest latency to both regions). Note: Celery uses blocking pops (BRPOP); Upstash supports these, but per-request billing means idle workers still generate traffic—watch costs. 
Fly
Upstash: Serverless Data Platform
+1
GitHub

Fly has worldwide regions and Anycast routing to the nearest instance. 
Fly

Pick now: Given your cost/effort goals, I’d start with Render:

Smallest amount of yak-shaving to get Web + Worker + Redis in Virginia and Frankfurt.

Easy rollback and clear dashboards.

Later, move to Fly.io if you need “one app, many regions” behavior.

6) Deploy checklists

Common env

REDIS_URL

CORS_ORIGINS (your Vite domain)

WEBSOCKETS_ENABLED=1

SECRET_KEY (Flask)

LOG_LEVEL

Render/Railway run commands

Web: gunicorn -k gevent -w 1 app:app --timeout 120

Worker: celery -A celery_app.celery worker -Q search --concurrency=2

Flower (optional): flower -A celery_app.celery --url_prefix=/ops/flower

Health & ops

Add /healthz on web and a Celery ping endpoint (celery -A ... inspect ping on deploy).

Log a single line on start/progress/result/done/cancelled with circuit_id to correlate.

7) Migration steps (1–2 days of code)

Add Celery/Redis deps; create celery_app.py.

Move existing sync search into tasks/search.py and chunk work by provider/page.

Add circuits API + WS relay with Redis Streams.

Wire cancel path + task revocation.

Add dev Procfile or docker-compose.yml.

Deploy to Render (US-E + EU-FRA stacks), test valve open/cancel/modify.

Optional: add Cloudflare subdomains us.api…/eu.api… and client-side nearest selection by user location.
