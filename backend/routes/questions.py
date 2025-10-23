# routes/questions.py
from flask import Blueprint, current_app, g, jsonify, request
import json, os, random

from models import Preference, db
from auth.middleware import require_auth

bp = Blueprint("questions", __name__, url_prefix="/api/questions")


@bp.route("/next", methods=["GET"])
@require_auth
def get_next_question():
  user = g.user

  questions_path = os.path.join(current_app.root_path, "data", "questions.json")
  with open(questions_path, "r", encoding="utf-8") as f:
    all_questions = json.load(f)

  answered_ids = {p.question_id for p in Preference.query.filter_by(user_id=user.id).all()}

  for q in all_questions:
    if q["id"] not in answered_ids:
      return jsonify({
          "id":
          q["id"],
          "text":
          random.choice(q["alternates"]) if ("alternates" in q) else q["question"],
      })

  return jsonify({})


@bp.route("/answer", methods=["POST"])
@require_auth
def answer_a_question():
  user_id = g.user.id
  data = request.get_json()
  question_id = data.get("question_id")
  question_text = data.get("question_text")
  answer_id = data.get("answer_id")
  answer_text = data.get("answer_text")

  pref = Preference(
      user_id=user_id,
      question_id=question_id,
      question_text=question_text,
      answer_id=answer_id,
      answer_text=answer_text,
  )
  db.session.add(pref)
  db.session.commit()

  return jsonify({"success": True})
