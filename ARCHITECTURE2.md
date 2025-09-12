Tomorrow Architecture (target state)

# Components

API server (Flask).

Celery worker for the search pipeline.

Redis as Celery broker + cache + short-lived event bus (Streams) for “drip” results.

WS endpoint that relays events to the browser.

Flower dashboard for ops.

## Gaps

Implment Flower dashboard.

Use Redis Streams.

# Flow

Frontend POSTs to /circuits with {date, place, user ID}. Server returns a circuit ID + WS URL.

Frontend opens long-lived request to /circuits/{id} (the “valve”).

API enqueues the request to Celery.

Worker fans out to providers, emits results as Redis Stream records to stream:circuit:{id}; also emits status events.

WS relay consumes the stream and forwards each event to the client.

If user cancels or changes inputs: DELETE /circuits/{id} → API closes stream.

## More on cancellation

Two signals to stop fast:

* API sets kv:circuit:{id}:cancelled=1 (workers poll between chunks).

* API calls AsyncResult(task_id).revoke(terminate=True) if you persist task_ids; use as a second line of defense when you need immediate kill.

* Workers check cancel flag between processing units and before emitting each item.

* Emit a single terminal event (done or cancelled) so the UI can close the stream deterministically.

## Other ideas

Idempotency: include a stable hash(date, place, prefs); if the same request arrives while a circuit is active, either re-use that circuit or de-dupe in the worker.

# Production plan (low-cost, US & EU)

Options:

A) Render (straightforward, multiple regions)

Services:

* Web (Flask + Gunicorn + gevent, choose Virginia or Frankfurt),

* Background Worker (Celery) (same image/region),

* Redis (same region).

Run two stacks: US-East and EU-Central (Frankfurt). Point us.api… and eu.api… at each. Optionally front with Cloudflare + simple geo steering.

Render officially supports background workers + clear region choices (Oregon/Ohio/Virginia/Frankfurt/Singapore). 

B) Railway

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
Upstash: Serverless Data Platform

Fly has worldwide regions and Anycast routing to the nearest instance. 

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
