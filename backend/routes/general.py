import os
from flask import request, jsonify, send_from_directory


def register_general_routes(app):
  FRONTEND_DIST = os.path.abspath(
      os.path.join(os.path.dirname(__file__), "../..", "frontend", "dist"))

  def _built():
    return os.path.isdir(FRONTEND_DIST) and os.path.exists(
        os.path.join(FRONTEND_DIST, "index.html"))

  # --- Explicit static file routes from Vite build ---
  @app.route("/assets/<path:filename>", methods=["GET"])
  def spa_assets(filename):
    if not _built():
      return jsonify({"error": "frontend not built"}), 404
    return send_from_directory(os.path.join(FRONTEND_DIST, "assets"), filename)

  # Common top-level files Vite may emit
  @app.route("/favicon.ico", methods=["GET"])
  @app.route("/robots.txt", methods=["GET"])
  @app.route("/manifest.webmanifest", methods=["GET"])
  @app.route("/vite.svg", methods=["GET"])
  def spa_top_files():
    if not _built():
      return jsonify({"error": "frontend not built"}), 404
    # request.path starts with '/', strip it
    rel = request.path.lstrip("/")
    return send_from_directory(FRONTEND_DIST, rel)

  # Root index
  @app.route("/", methods=["GET"])
  def spa_root():
    if not _built():
      return jsonify({"error": "frontend not built"}), 404
    return send_from_directory(FRONTEND_DIST, "index.html")

  # --- SPA fallback via 404 handler (never for /api/*) ---
  @app.errorhandler(404)
  def spa_fallback(e):
    # If it's an API path, return JSON 404
    if request.path.startswith("/api/"):
      return jsonify({"error": "not found"}), 404

    # Only serve the SPA on HTML navigations
    accept = request.headers.get("Accept", "")
    if "text/html" in accept and _built():
      return send_from_directory(FRONTEND_DIST, "index.html")

    # Non-HTML 404s remain JSON
    return jsonify({"error": "not found"}), 404

  @app.route("/health", methods=["GET"])
  def health():
    return jsonify({"status": "ok"}), 200

  @app.route("/ping")
  def ping():
    return jsonify({"status": "ok"})
