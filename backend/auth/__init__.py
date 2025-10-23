# backend/auth/__init__.py
from flask import Blueprint, jsonify, g, request, current_app
from firebase_admin import auth as firebase_auth
from models import db, User
import firebase_admin, json
from firebase_admin import credentials

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def init_firebase_auth(app):
  if firebase_admin._apps:
    return  # One time only

  cred_json = app.config.get("FIREBASE_CREDENTIALS_JSON")
  if not cred_json:
    raise RuntimeError("Missing FIREBASE_CREDENTIALS_JSON setting")

  cred_data = json.loads(cred_json)
  cred = credentials.Certificate(cred_data)
  firebase_admin.initialize_app(cred)
