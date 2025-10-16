# backend/auth/dev_auth.py
from models import db, User


def dev_authenticate(email):
  """Backdoor login for developers in DEBUG mode."""
  user = User.query.filter_by(email=email).first()
  if not user:
    user = User(email=email, name="Dev User")
    db.session.add(user)
    db.session.commit()
  return user
