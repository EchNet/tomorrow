# cli/providers.py
import click
import importlib
import logging
import os
import uuid
import redis
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)


def register_providers_cli(app):

  REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

  def tomorrow_iso() -> str:
    TZ = ZoneInfo("America/New_York")
    return (datetime.now(TZ).date() + timedelta(days=1)).isoformat()

  def resolve_provider_class(name: str):
    """
      Resolve provider class name to a class in backend.tasks.
      Allows either 'MyProvider' or 'backend.tasks.some_module.MyProvider'.
    """
    import backend.tasks

    if "." in name:
      module_path, cls_name = name.rsplit(".", 1)
    else:
      module_path, cls_name = "backend.tasks", name
    module = importlib.import_module(module_path)
    try:
      return getattr(module, cls_name)
    except AttributeError as e:
      raise click.ClickException(
          f"Provider class '{cls_name}' not found in module '{module_path}'") from e

  @app.cli.command("run-provider")
  @click.argument("provider_class")  # e.g. PlacesProvider or backend.tasks.places.PlacesProvider
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  def run_provider(provider_class, date, lat, lng):
    """
      Instantiate the given provider class from backend.tasks, pass (circuit_id, params),
      and run it synchronously. Results are emitted to the provider's Redis Stream.
    """
    date = date or tomorrow_iso()
    circuit_id = str(uuid.uuid4())
    circuit_ttl = 15 * 60
    params = {"lat": lat, "lng": lng, "date": date}

    logger.info("Starting provider=%s circuit=%s params=%s", provider_class, circuit_id, params)

    # Prepare circuit key so providers don't auto-cancel
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    circuit_key = f"circuit:{circuit_id}"
    r.hset(circuit_key, mapping={"cancelled": "0"})
    r.expire(circuit_key, circuit_ttl)

    ProviderCls = resolve_provider_class(provider_class)
    provider = ProviderCls(circuit_id, params)

    try:
      provider.run()
      logger.info("Finished provider=%s circuit=%s", provider_class, circuit_id)
    finally:
      # Keep the circuit key until TTL expires (or uncomment next line to remove immediately)
      # r.delete(circuit_key)
      pass

    click.echo(
        f"provider={provider_class} circuit_id={circuit_id} date={date} lat={lat} lng={lng}")
