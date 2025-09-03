# backend/auth_dev.py
from flask import Blueprint, request, session, jsonify
from functools import wraps

bp = Blueprint("auth_dev", __name__, url_prefix="/auth")


def login_required(f):

  @wraps(f)
  def w(*a, **kw):
    if "user" not in session: return jsonify({"error": "unauthorized"}), 401
    return f(*a, **kw)

  return w


@bp.post("/dev-login")
def dev_login():
  data = request.get_json() or {}
  email = (data.get("email") or "dev@example.com").strip().lower()
  name = data.get("name") or "Dev User"
  session["user"] = {"id": email, "email": email, "name": name}
  return jsonify(session["user"])


@bp.post("/logout")
def logout():
  session.clear()
  return ("", 204)


@bp.get("/me")
def me():
  return jsonify(session.get("user"))
