# backend/cli/providers.py
import click
import importlib
import logging
import os
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..infra.redis_client import get_redis
from backend.tasks.ActivityProvider import ActivityProvider  # for subclass check

logger = logging.getLogger(__name__)


def register_providers_cli(app):
  from backend.tasks import GooglePlacesProvider
  from backend.tasks import GenericProvider

  TZ = ZoneInfo("America/New_York")

  def tomorrow_iso() -> str:
    return (datetime.now(TZ).date() + timedelta(days=1)).isoformat()

  def run_provider(ProviderCls, date, lat, lng, circuit=False):
    """
      Instantiate the given provider class, pass params, and run it synchronously.

      If circuit is truthy, emit results to a Redis Stream, and monitor its status.
      Otherwise, print to console.
    """
    with app.app_context():
      date = date or tomorrow_iso()
      params = {"lat": float(lat), "lng": float(lng), "date": date}

      if circuit:
        r = get_redis()
        circuit_id = uuid.uuid4().hex if circuit == True else circuit
        circuit_key = f"circuit:{circuit_id}"
        r.hset(circuit_key, mapping={"cancelled": "0"})
        r.expire(circuit_key, circuit_ttl)
      else:
        circuit_id = "NONE"

      logger.info("Starting provider=%s params=%s", ProviderCls.__name__, params)

      provider = ProviderCls(circuit_id, params)

      try:
        provider.run()
        logger.info("Finished provider=%s circuit=%s", ProviderCls.__name__, circuit_id)
      finally:
        # Keep the circuit key until TTL expires (useful to allow inspection)
        # r.delete(circuit_key)
        pass

      click.echo(
          f"provider={ProviderCls.__name__} circuit_id={circuit_id} date={date} lat={lat} lng={lng}"
      )

  @app.cli.command("run-generic-provider")
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  def run_generic_provider(date, lat, lng):
    run_provider(GenericProvider, date, lat, lng)

  @app.cli.command("run-gplaces-provider")
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  def run_gplaces_provider(date, lat, lng):
    run_provider(GooglePlacesProvider, date, lat, lng)
