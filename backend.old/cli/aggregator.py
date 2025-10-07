# backend/cli/aggregator.py
import click
import logging
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Celery task objects (have .delay)
from ..tasks.stubs import run_aggregator as run_aggregator_task

logger = logging.getLogger(__name__)


def register_aggregator_cli(app):

  TZ = ZoneInfo("America/New_York")

  def tomorrow_iso() -> str:
    return (datetime.now(TZ).date() + timedelta(days=1)).isoformat()

  def normalize_providers(csv: str | None):
    if not csv:
      return None
    parts = [p.strip() for p in csv.split(",") if p.strip()]

    # Allow bare class names by prefixing backend.tasks.
    def qualify(p: str) -> str:
      return p if "." in p else f"backend.tasks.{p}"

    return [qualify(p) for p in parts] or None

  @app.cli.command("run-aggregator")
  @click.option("--providers",
                default=None,
                help="Comma-separated dotted class paths (or bare names).")
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  @click.option("--circuit-id",
                default=None,
                help="Provide a circuit id to reuse (otherwise one is created).")
  def run_aggregator_cli(providers, date, lat, lng, circuit_id):
    """
      Enqueue the ActivityAggregator in Celery (fan-out providers, fan-in results),
      and relay results to Redis stream client:{circuit_id} for the WS layer.
    """
    date = date or tomorrow_iso()
    params = {"lat": float(lat), "lng": float(lng), "date": date}
    provider_list = normalize_providers(providers)
    cid = circuit_id or uuid.uuid4().hex

    click.echo(f"START circuit_id={cid} date={date} lat={lat} lng={lng}")
    try:
      ar = run_aggregator_task.delay(params=params, providers=provider_list, circuit_id=cid)
      click.echo(f"queued task id={ar.id} circuit_id={cid}")
      click.echo(f"attach WS at: /ws/circuits/{cid}")
    except Exception as e:
      logger.exception("Failed to enqueue run_aggregator")
      raise click.ClickException(str(e)) from e
