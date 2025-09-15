# backend/app.py
import os
from flask import Flask
from flask_cors import CORS
from pathlib import Path

# Initialize environment.

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)

# Initialize config variables.

from .config import get_app_config

app_config = get_app_config()

# Initialize logging

from .log import configure_logging

configure_logging(verbose=app_config.VERBOSE)

# Initialize redis client

from .infra.redis_client import set_redis_url

set_redis_url(app_config.REDIS_URL)

# Create Flask app.


def create_app():
  app = Flask(__name__)

  CORS(app, resources={
      r"/channel*": {
          "origins": "*"
      },
      r"/socket.io*": {
          "origins": "*"
      },
  })

  app.config.from_object(app_config)

  # Initialize authorization.

  from .auth_dev import bp as auth_bp

  app.secret_key = app_config.SECRET_KEY
  app.register_blueprint(auth_bp)

  # Initialize API endpoints.

  from .routes import register_routes

  register_routes(app)

  # Initialize command line tools.

  from .cli import register_cli

  register_cli(app)

  return app
