# backend/routes/__init__.py

from .location import bp as location_bp
from .suggestions import bp as suggestions_bp
from .feedback import bp as feedback_bp
from .history import bp as history_bp
from .plan import bp as plan_bp
from .weather import bp as weather_bp
from .general import register_general_routes


def register_routes(app):
  app.register_blueprint(location_bp)
  app.register_blueprint(suggestions_bp)
  app.register_blueprint(feedback_bp)
  app.register_blueprint(history_bp)
  app.register_blueprint(plan_bp)
  app.register_blueprint(weather_bp)
  register_general_routes(app)
