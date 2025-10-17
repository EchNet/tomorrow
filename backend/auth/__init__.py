# backend/auth/__init__.py
from flask import Blueprint, jsonify, g, request, current_app
from firebase_admin import auth as firebase_auth
from models import db, User
import firebase_admin
from firebase_admin import credentials

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def init_firebase():
  # Initialize Firebase Admin only once
  if not firebase_admin._apps:
    cred_path = current_app.config.get("FIREBASE_CREDENTIALS")
    if cred_path:
      cred = credentials.Certificate(cred_path)
      firebase_admin.initialize_app(cred)


@bp.before_app_request
def maybe_authenticate():
  """
    Runs before each request to attach g.user if Authorization is valid.
    In DEBUG mode, dev login can override Firebase.
    """
  from flask import request
  token = request.headers.get("Authorization")

  if current_app.config.get("DEBUG") and request.args.get("dev_user"):
    from .dev_auth import dev_authenticate
    g.user = dev_authenticate(request.args.get("dev_user"))
    return

  if not token:
    g.user = None
    return

  try:
    token = token.split("Bearer ")[1]
    decoded = firebase_auth.verify_id_token(token)
    email = decoded.get("email")
    user = User.query.filter_by(email=email).first()
    if not user:
      user = User(email=email, name=decoded.get("name"))
      db.session.add(user)
      db.session.commit()
    g.user = user
  except Exception:
    g.user = None


@bp.route("/me")
def whoami():
  if not g.get("user"):
    return jsonify({"user": None}), 401
  u = g.user
  return jsonify({"id": u.id, "email": u.email, "name": u.name})
