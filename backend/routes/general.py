import os
from flask import jsonify, send_from_directory


def register_general_routes(app):

  # --- static file serving for the SPA ---
  FRONTEND_DIST = os.path.abspath(
      os.path.join(os.path.dirname(__file__), "../..", "frontend", "dist"))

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
