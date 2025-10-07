# backend/runserver.py
import os

ASYNC_MODE = os.getenv("SOCKETIO_ASYNC", "eventlet").lower()
if ASYNC_MODE == "eventlet":
  import eventlet
  eventlet.monkey_patch()  # MUST occur before importing anything else
elif ASYNC_MODE == "gevent":
  from gevent import monkey
  monkey.patch_all()

from .app import create_app
from .socketio import register_socketio

app = create_app()
sio = register_socketio(app)

if __name__ == "__main__":
  # Disable Werkzeug reloader here to avoid re-import-before-patch races.
  # Use an external file watcher for auto-restart in dev.
  sio.run(
      app,
      host="0.0.0.0",
      port=int(os.getenv("PORT", 8000)),
      use_reloader=False,
      debug=True,
  )
