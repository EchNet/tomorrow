# server.py
import eventlet

eventlet.monkey_patch()

from app import create_app, socketio

app = create_app()

if __name__ == "__main__":
  socketio.run(app, port=8000, use_reloader=False)
