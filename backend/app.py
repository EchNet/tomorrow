import os
from flask import Flask
from flask_cors import CORS
from .routes import register_routes

# Load .env settings.
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/api*": {"origins": "*"}})

register_routes(app)

if __name__ == "__main__":
  app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
