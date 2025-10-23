from flask import Blueprint, g, jsonify

from auth.middleware import require_auth

bp = Blueprint("profile", __name__, url_prefix="/api")


@bp.route("/profile", methods=["GET"])
@require_auth
def get_profile():
  user = g.user
  return jsonify({
      "id": user.id,
      "email": user.email,
      "name": user.name,
      "profile": user.profile,
      "created_at": user.created_at.isoformat(),
  })
