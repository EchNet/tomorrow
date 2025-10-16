# app.py
from flask import Flask
from flask_socketio import SocketIO
from flask_cors import CORS

# Configured in create_app.
socketio = SocketIO()


def create_app():
  # Select an application configuration based on env vars.
  from config import get_app_config
  app_config = get_app_config()

  # Configure logging.
  from log_config import configure_logging
  configure_logging(debug=app_config.DEBUG)

  # Construct Flask app.
  app = Flask(__name__)
  app.config.from_object(app_config)
  CORS(app)  # Start with permissive CORS settings.

  # Initialize database.
  from models import db
  db.init_app(app)

  # Initialize authentication.
  from auth import bp as auth_bp
  app.register_blueprint(auth_bp)

  # Initialize API.
  from routes import register_routes
  register_routes(app)

  # Initialize websockets.
  socketio.init_app(app, cors_allowed_origins=app_config.CORS_ALLOWED_ORIGINS)
  from ws import register_ws
  register_ws(socketio)

  return app
