# backend/socketio.py
import os
import json
import logging
from ssl import CERT_NONE
from typing import Dict, Set

from flask import request
from flask_socketio import SocketIO, join_room, leave_room
from socketio import Server as SIOServer, RedisManager

from .infra.redis_client import get_redis, get_redis_url

CHANNEL = "tomorrow-sio"
logger = logging.getLogger(__name__)

# In-process registry so we don’t spawn multiple watchers for the same circuit
_active_watchers: Set[str] = set()


def create_socketio(role="server"):
  write_only = role != "server"  # Choose between server mode and emitter mode.
  SIOClass = SIOServer if write_only else SocketIO
  redis_url = get_redis_url()

  redis_options = {}
  if redis_url.startswith("rediss://"):
    redis_options["ssl_cert_reqs"] = CERT_NONE  # TODO: strict verification.

  client_manager = RedisManager(
      redis_url,
      channel=CHANNEL,
      write_only=write_only,
      redis_options=redis_options,
  )

  params = dict(
      async_mode="eventlet" if role == "server" else "threading",
      client_manager=client_manager,
      cors_allowed_origins="*",
      path="/socket.io",
      logger=bool(os.getenv("SIO_LOGGER", "0") == "1"),
      engineio_logger=bool(os.getenv("SIO_ENGINEIO_LOGGER", "0") == "1"),
  )
  return SIOClass(**params)


def register_socketio(app):
  socketio = create_socketio()

  def emit_app_message(event_type: str, **params):
    socketio.emit("app.message", {"type": event_type, **params}, to=request.sid, namespace="/")

  def _room_id(cid: str) -> str:
    return f"circuit:{cid}"

  def _stream_key(cid: str) -> str:
    return f"client:{cid}"

  def _start_circuit_watcher(cid: str):
    """Spawn a background task that relays Redis Stream -> Socket.IO room."""
    if cid in _active_watchers:
      return
    _active_watchers.add(cid)

    def _run():
      r = get_redis()
      key = _stream_key(cid)
      room = _room_id(cid)
      # last_id = "0-0"  # use "$" to only receive new entries after join
      last_id = "$"
      try:
        # Tell room we’re watching
        socketio.emit("circuit.event", {
            "event": "connected",
            "data": {
                "circuit_id": cid
            }
        },
                      room=room)

        while True:
          # Block up to 10s for new entries
          resp = r.xread({key: last_id}, count=100, block=10_000)
          if not resp:
            # optional heartbeat
            socketio.emit("circuit.event", {"event": "heartbeat", "data": {}}, room=room)
            continue

          _, entries = resp[0]
          for entry_id, fields in entries:
            last_id = entry_id
            payload = fields.get("json")
            if not payload:
              continue
            # Forward 1:1 (payload is already {"event": "...", "data": {...}})
            socketio.emit("circuit.event", json.loads(payload), room=room)

            try:
              parsed = json.loads(payload)
              if parsed.get("event") in ("done", "cancelled"):
                return
            except Exception:
              # ignore malformed JSON
              pass
      except Exception as e:
        logger.exception("circuit watcher failed (cid=%s)", cid)
      finally:
        # cleanup: best-effort delete the client stream
        try:
          r.delete(key)
        except Exception:
          pass
        _active_watchers.discard(cid)

    socketio.start_background_task(_run)

  # ---------------- Socket.IO event handlers ----------------

  @socketio.on("connect")
  def on_connect():
    logger.info("[WS] connect sid=%s", request.sid)
    emit_app_message("connected")

  @socketio.on("disconnect")
  def on_disconnect():
    logger.info("[WS] disconnect sid=%s", request.sid)

  @socketio.on("circuit_join")
  def on_circuit_join(data):
    cid = (data or {}).get("circuit_id")
    if not cid:
      emit_app_message("circuit.error", reason="missing circuit id")
      return
    room = _room_id(cid)
    join_room(room)
    logger.info("[WS] join room %s sid=%s", room, request.sid)
    # Start watcher if not running
    _start_circuit_watcher(cid)
    emit_app_message("circuit.joined", circuit_id=cid)

  @socketio.on("circuit_leave")
  def on_circuit_leave(data):
    cid = (data or {}).get("circuit_id")
    room = _room_id(cid) if cid else None
    if room:
      leave_room(room)
      logger.info("[WS] leave room %s sid=%s", room, request.sid)
      emit_app_message("circuit.left", circuit_id=cid)
    else:
      emit_app_message("circuit.error", reason="missing circuit id")

  socketio.init_app(app)
  mgr = getattr(socketio.server, "manager", None)
  logger.info("[WS] SocketIO ready async=%s mgr=%s channel=%s", socketio.async_mode,
              type(mgr).__name__, getattr(mgr, "channel", None))
  return socketio
