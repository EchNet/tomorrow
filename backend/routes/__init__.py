# backend/routes/__init__.py


def register_routes(app):
  from .circuits import bp as circuits_bp
  #from .feedback import bp as feedback_bp
  from .geocode import bp as geocode_bp
  #from .history import bp as history_bp
  #from .location import bp as location_bp
  from .places import bp as places_bp
  #from .plan import bp as plan_bp
  from .profile import bp as profile_bp
  #from .plan import bp as plan_bp
  from .timezone import bp as timezone_bp
  from .weather import bp as weather_bp
  from .general import register_general_routes

  app.register_blueprint(circuits_bp)
  #app.register_blueprint(feedback_bp)
  app.register_blueprint(geocode_bp)
  #app.register_blueprint(history_bp)
  #app.register_blueprint(location_bp)
  app.register_blueprint(places_bp)
  #app.register_blueprint(plan_bp)
  app.register_blueprint(profile_bp)
  app.register_blueprint(timezone_bp)
  app.register_blueprint(weather_bp)
  register_general_routes(app)

  if app.config.get("DEBUG"):
    from .debug_emit import bp as debug_emit_bp
    app.register_blueprint(debug_emit_bp)
