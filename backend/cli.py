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
