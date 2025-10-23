# backend/errors.py
from flask import jsonify, request
from werkzeug.exceptions import HTTPException


def register_error_handlers(app):

  @app.errorhandler(HTTPException)
  def handle_http_exception(e):
    """Return JSON for all HTTP errors (4xx, 5xx)."""
    app.logger.warning(f"HTTPException: {e} on {request.method} {request.path}")

    payload = {
        "error": e.name,
        "message": e.description,
        "status": e.code,
        "method": request.method,
        "path": request.path,
    }

    if request.args:
      payload["query"] = request.args.to_dict(flat=True)

    response = jsonify(payload)
    response.status_code = e.code
    return response

  @app.errorhandler(Exception)
  def handle_unexpected_exception(e):
    """Return JSON for uncaught exceptions."""
    app.logger.exception(f"Unhandled exception on {request.method} {request.path}: {e}")

    payload = {
        "error": "Internal Server Error",
        "message": str(e),
        "status": 500,
        "method": request.method,
        "path": request.path,
    }

    if request.args:
      payload["query"] = request.args.to_dict(flat=True)

    response = jsonify(payload)
    response.status_code = 500
    return response
