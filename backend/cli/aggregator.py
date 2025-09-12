# cli/providers.py
import click
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from ..tasks.stubs import run_aggregator

logger = logging.getLogger(__name__)


def register_aggregator_cli(app):

  from ..tasks.ActivityAggregator import ActivityAggregator

  def tomorrow_iso() -> str:
    TZ = ZoneInfo("America/New_York")
    return (datetime.now(TZ).date() + timedelta(days=1)).isoformat()

  @app.cli.command("run-aggregator")
  @click.option("--providers", default=None)  # comma-separated
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  def run_aggregator_cli(providers, date, lat, lng):
    """
      Instantiate the given provider class from backend.tasks, pass (circuit_id, params),
      and run it synchronously. Results are emitted to the provider's Redis Stream.
    """
    date = date or tomorrow_iso()
    params = {"lat": lat, "lng": lng, "date": date}
    provider_list = None

    def default_module(provider_class_name: str):
      if not "." in provider_class_name:
        return f"backend.tasks.{provider_class_name}"
      else:
        return provider_class_name

    if providers:
      provider_list = [default_module(p) for p in ",".split(providers)]

    click.echo(f"START date={date} lat={lat} lng={lng}")

    run_aggregator(params, provider_list)

    click.echo(f"DONE date={date} lat={lat} lng={lng}")
