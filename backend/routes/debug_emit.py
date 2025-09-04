# backend/routes/debug_emit.py
from flask import Blueprint, current_app, jsonify

bp = Blueprint("debug_emit", __name__)


@bp.post("/debug/emit/<cid>")
def debug_emit(cid):
  sio = current_app.extensions["socketio"]
  room = f"circuit:{cid}"
  payload = {"type": "debug.ping", "circuit_id": cid, "note": "hello from API"}
  sio.emit("message", payload, room=room)
  return jsonify({"ok": True, "sent": payload})
