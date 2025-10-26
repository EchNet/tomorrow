import click
import logging
from tasks.driver import run_driver
from tasks.streamer import stream_to_ws
from circuit import make_circuit_id
from log_config import configure_logging
from models import db


def register_cli(app):
  logger = logging.getLogger(__name__)

  @app.cli.command("ping")
  def ping():
    logger.warn("Calling logger.warn, so this should appear in the console")

  @app.cli.command("start-circuit")
  def start_circuit():
    circuit_id = make_circuit_id()
    print("Launching circuit:", circuit_id)
    run_driver.delay(circuit_id)
    stream_to_ws.delay(circuit_id)

  @app.cli.command("db-init")
  def db_init():
    with app.app_context():
      db.create_all()
      print("✅ Database tables created (if not existing).")

  @app.cli.command("db-reset")
  def db_reset():
    """Drop and recreate all tables (⚠️ destructive)."""
    with app.app_context():
      db.drop_all()
      db.create_all()
      print("🧨 Database reset complete.")

  from models import User

  @app.cli.command("create-dev-user")
  @click.argument("email")
  def create_dev_user(email):
    """Create a test user so you can exercise the profile API."""
    user = User.query.filter_by(email=email).first()
    if user:
      click.echo(f"User already exists: {user.email}")
      return
    user = User(email=email, name="Dev User", profile={}, preferences={})
    db.session.add(user)
    db.session.commit()
    click.echo(f"Created dev user: {email}")

  from services.places_google import GooglePlacesClient
  from pprint import pp
  from utils import parse_dms

  @app.cli.command("search-activity-places")
  def search_activity_places():
    google_places_client = GooglePlacesClient()
    dms = "42°26′15″N 71°45′40″W"
    lat, lng = parse_dms(dms)
    activities = google_places_client.search_activity_places(lat, lng)
    pp(activities)
