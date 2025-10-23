# backend/auth/middleware.py
import functools
from flask import request, jsonify, g, current_app
from firebase_admin import auth as firebase_auth
from models import db, User


def require_auth(f):
  """Decorator: verifies bearer token and loads g.user."""

  @functools.wraps(f)
  def wrapper(*args, **kwargs):
    auth_header = request.headers.get("Authorization", "")
    token = None
    if auth_header.startswith("Bearer "):
      token = auth_header.split(" ", 1)[1].strip()

    if not token:
      return jsonify({"error": "Missing or invalid Authorization header"}), 401

    # --- DEV BACKDOOR ---
    if current_app.config.get("DEBUG") and token == "dev-token":
      user = User.query.filter_by(email="dev@local").first()
      if not user:
        user = User(email="dev@local", name="Developer")
        db.session.add(user)
        db.session.commit()
      g.user = user
      return f(*args, **kwargs)

    # --- FIREBASE TOKEN VERIFICATION ---
    try:
      decoded = firebase_auth.verify_id_token(token)
      email = decoded.get("email")
      name = decoded.get("name")
      uid = decoded.get("uid")

      user = User.query.filter_by(email=email).first()
      if not user:
        user = User(email=email, name=name or email)
        db.session.add(user)
        db.session.commit()

      g.user = user
    except Exception as e:
      return jsonify({"error": f"Authentication failed: {str(e)}"}), 401

    return f(*args, **kwargs)

  return wrapper
