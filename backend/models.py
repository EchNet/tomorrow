# models.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class User(db.Model):
  __tablename__ = "users"

  id = db.Column(db.Integer, primary_key=True)
  email = db.Column(db.String(255), unique=True, nullable=False)
  name = db.Column(db.String(255))
  profile = db.Column(db.JSON, default={})  # editable info: nickname, home location, etc.
  created_at = db.Column(db.DateTime, default=datetime.utcnow)

  preferences = db.relationship(
      "Preference",
      back_populates="user",
      cascade="all, delete-orphan",
  )

  def __repr__(self):
    return f"<User {self.email}>"


class Preference(db.Model):
  __tablename__ = "preferences"

  id = db.Column(db.Integer, primary_key=True)
  user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
  question_id = db.Column(db.String(64), nullable=False)
  question_text = db.Column(db.String(512), nullable=False)
  answer_id = db.Column(db.Integer, nullable=False)
  answer_text = db.Column(db.String(256), nullable=False)
  created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

  user = db.relationship("User", back_populates="preferences")

  __table_args__ = (db.UniqueConstraint("user_id", "question_id", name="uq_user_question"), )

  def __repr__(self):
    return f"<Preference user={self.user_id} q={self.question_id} a={self.answer_id}>"
