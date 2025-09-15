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

  TZ = ZoneInfo("America/New_York")

  def tomorrow_iso() -> str:
    return (datetime.now(TZ).date() + timedelta(days=1)).isoformat()

  def resolve_provider_class(name: str):
    """
      Resolve provider class name to a class in backend.tasks.
      Allows either 'MyProvider' or 'backend.tasks.some_module.MyProvider'.
    """
    # Ensure package is importable (useful if running from project root)
    import backend.tasks  # noqa: F401

    if "." in name:
      module_path, cls_name = name.rsplit(".", 1)
    else:
      module_path, cls_name = "backend.tasks", name
    module = importlib.import_module(module_path)
    try:
      cls = getattr(module, cls_name)
    except AttributeError as e:
      raise click.ClickException(
          f"Provider class '{cls_name}' not found in module '{module_path}'") from e
    if not isinstance(cls, type) or not issubclass(cls, ActivityProvider):
      raise click.ClickException(f"{module_path}.{cls_name} is not an ActivityProvider subclass")
    return cls

  @app.cli.command("run-provider")
  @click.argument("provider_class")  # e.g. backend.tasks.generic.GooglePlacesProvider
  @click.option("--date",
                default=None,
                help="YYYY-MM-DD (defaults to tomorrow in America/New_York)")
  @click.option("--lat", type=float, default=42.3601, show_default=True, help="Latitude")
  @click.option("--lng", type=float, default=-71.0589, show_default=True, help="Longitude")
  @click.option("--circuit-id", default=None, help="Reuse an existing circuit id (optional)")
  @click.option("--circuit-ttl",
                type=int,
                default=15 * 60,
                show_default=True,
                help="Seconds to keep circuit key alive")
  def run_provider(provider_class, date, lat, lng, circuit_id, circuit_ttl):
    """
      Instantiate the given provider class, pass (circuit_id, params), and run it synchronously.
      Results are emitted to the provider's Redis Stream results:{circuit}:{ProviderName}
      and status is read from circuit:{circuit}.
    """
    date = date or tomorrow_iso()
    circuit_id = circuit_id or uuid.uuid4().hex
    params = {"lat": float(lat), "lng": float(lng), "date": date}

    logger.info("Starting provider=%s circuit=%s params=%s", provider_class, circuit_id, params)

    # Prepare circuit key so providers don't auto-cancel
    r = get_redis()
    circuit_key = f"circuit:{circuit_id}"
    # If reusing, don't clobber existing fields; just ensure not cancelled + TTL
    r.hset(circuit_key, mapping={"cancelled": "0"})
    r.expire(circuit_key, circuit_ttl)

    ProviderCls = resolve_provider_class(provider_class)
    provider = ProviderCls(circuit_id, params)

    try:
      provider.run()
      logger.info("Finished provider=%s circuit=%s", provider_class, circuit_id)
    finally:
      # Keep the circuit key until TTL expires (useful to allow inspection)
      # r.delete(circuit_key)
      pass

    click.echo(
        f"provider={provider_class} circuit_id={circuit_id} date={date} lat={lat} lng={lng}")
