# backend/tasks/stubs.py
import importlib
import logging
from typing import List, Optional

from celery import shared_task

from backend.tasks.ActivityAggregator import ActivityAggregator
from backend.tasks.ActivityProvider import ActivityProvider

logger = logging.getLogger(__name__)


#
# Run the aggregator.
# Parameters:
#   params       A dict of { lat, lng, date }
#   providers    Optional list of dotted provider class names (e.g., "backend.tasks.generic.GooglePlacesProvider").
#                If provided, the aggregator will override its defaults with these.
#   circuit_id   REQUIRED: minted by the web handler; used for circuit + stream keys and to inform the client.
#
@shared_task(name="tasks.run_aggregator")
def run_aggregator(params: dict,
                   providers: Optional[List[str]] = None,
                   circuit_id: str = "") -> dict:
  if not circuit_id:
    # Web tier must mint and pass the circuit_id so it can inform the client.
    msg = "run_aggregator requires circuit_id (minted by the web handler)"
    logger.error(msg)
    return {"status": "error", "error": msg}

  try:
    agg = ActivityAggregator(params, circuit_id=circuit_id)
    if providers:
      # Aggregator resolves dotted names to classes internally.
      agg.override_providers(providers)

    result = agg.run_background()  # writes events to client:{circuit_id}
    return {"status": "ok", "circuit_id": circuit_id, "result": result}
  except Exception as e:
    logger.exception("run_aggregator failed (circuit_id=%s)", circuit_id)
    return {"status": "error", "error": str(e), "circuit_id": circuit_id}


#
# Run one provider.
# Parameters:
#   provider     Dotted provider class path, e.g., "backend.tasks.generic.GooglePlacesProvider".
#   circuit_id   REQUIRED for forming keys to the results and status streams.
#   params       A dict of { lat, lng, date }
#
@shared_task(name="tasks.run_provider")
def run_provider(provider: str, circuit_id: str, params: dict) -> dict:
  if not circuit_id:
    msg = "run_provider requires circuit_id"
    logger.error(msg)
    return {"status": "error", "error": msg}

  try:
    module_path, cls_name = provider.rsplit(".", 1)
    ProviderClass = getattr(importlib.import_module(module_path), cls_name)
    if not issubclass(ProviderClass, ActivityProvider):
      raise TypeError(f"{provider} is not an ActivityProvider subclass")

    instance: ActivityProvider = ProviderClass(circuit_id, params)
    instance.run()  # synchronous; emits to results:{circuit_id}:{ProviderClass.__name__}
    return {"status": "ok", "provider": provider, "circuit_id": circuit_id}
  except Exception as e:
    logger.exception("run_provider failed: provider=%s circuit_id=%s", provider, circuit_id)
    return {"status": "error", "error": str(e), "provider": provider, "circuit_id": circuit_id}
