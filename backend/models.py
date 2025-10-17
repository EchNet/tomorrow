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
  preferences = db.Column(db.JSON, default={})  # per-question responses with status/value
  created_at = db.Column(db.DateTime, default=datetime.utcnow)

  def __repr__(self):
    return f"<User {self.email}>"
