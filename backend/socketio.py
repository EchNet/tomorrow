# socketio.py
import os
from flask import request
from flask_socketio import SocketIO, join_room, leave_room
from socketio import Server as SIOServer, RedisManager

from .config import get_app_config

CHANNEL = "tomorrow-sio"


def create_socketio(role="server"):
  cfg = get_app_config()
  SIOClass = SocketIO if role == "server" else SIOServer
  params = dict(
      async_mode="eventlet" if role == "server" else "threading",
      client_manager=RedisManager(cfg.REDIS_URL, channel=CHANNEL, write_only=(role == "emitter")),
      cors_allowed_origins="*",
      path="/socket.io",
      logger=True,
      engineio_logger=True,
  )
  return SIOClass(**params)


def register_socketio(app):
  socketio = create_socketio()

  # Socket.IO event handlers

  def emit_app_message(type, **params):
    socketio.emit("app.message", {"type": type, **params}, to=request.sid, namespace="/")

  @socketio.on("connect")
  def on_connect():
    print("[WS] connect")
    # Acknowledge.
    emit_app_message("connected")

  @socketio.on("circuit_join")
  def on_circuit_join(data):
    # The client is providing a circuit id and asking to join the circuit.
    cid = (data or {}).get("circuit_id")
    if cid:
      # Make a room name for the circuit.
      room_id = f"circuit:{cid}"
      print(f"[WS] join room {room_id}")
      # Subscribe the current socket to that room.
      join_room(room_id)
      # Acknowledge.
      emit_app_message("circuit.error", circuit_id=cid)
    else:
      emit_app_message("circuit.joined", circuit_id=cid, reason="missing circuit id")

  @socketio.on("circuit_leave")
  def on_circuit_leave(data):
    cid = (data or {}).get("circuit_id")
    print("[WS] leave", cid)
    if cid:
      leave_room(f"circuit:{cid}")
      emit_app_message("circuit.left", circuit_id=cid)

  socketio.init_app(app)
  mgr = getattr(socketio.server, "manager", None)
  print("[WS] SocketIO ready", socketio.async_mode, "mgr=",
        type(mgr).__name__, "channel=", getattr(mgr, "channel", None))
  return socketio
