import os
from flask import Flask
from flask_cors import CORS
from pathlib import Path

# Load .env settings.
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)

from .log import configure_root_logging

configure_root_logging()

app = Flask(__name__)
CORS(app, resources={r"/api*": {"origins": "*"}})

from .routes import register_routes

register_routes(app)

from .auth_dev import bp as auth_bp

app.secret_key = os.getenv("SECRET_KEY", "dev-secret")
app.register_blueprint(auth_bp)

if __name__ == "__main__":
  app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
