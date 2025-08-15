import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from .firebase_config import db
from .routes.location import bp as location_bp
from .routes.suggestions import bp as suggestions_bp
from .routes.feedback import bp as feedback_bp
from .routes.history import bp as history_bp
from .routes.plan import bp as plan_bp
from .routes.weather import bp as weather_bp

app = Flask(__name__)
CORS(app)

# Register Blueprints
app.register_blueprint(location_bp)
app.register_blueprint(suggestions_bp)
app.register_blueprint(feedback_bp)
app.register_blueprint(history_bp)
app.register_blueprint(plan_bp)
app.register_blueprint(weather_bp)

# --- static file serving for the SPA ---
FRONTEND_DIST = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend", "dist"))


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def serve(path):
  """Serve the Vite-built SPA from frontend/dist, falling back to index.html."""
  if os.path.isdir(FRONTEND_DIST):
    full_path = os.path.join(FRONTEND_DIST, path)
    if path and os.path.exists(full_path):
      return send_from_directory(FRONTEND_DIST, path)
    # SPA fallback
    return send_from_directory(FRONTEND_DIST, "index.html")
  # If frontend hasn't been built yet
  return jsonify({"error": "frontend not built"}), 404


@app.route("/health", methods=["GET"])
def health():
  return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
  app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
