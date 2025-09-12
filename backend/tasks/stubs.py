# tasks/stubs.py
import importlib, logging
from celery import shared_task

from .ActivityAggregator import ActivityAggregator
from .ActivityProvider import ActivityProvider

logger = logging.getLogger(__name__)


#
# Run the aggregator.
# Parameters:
#   params       A dict of { lat, lng, date }
#   providers    A list of provider class names.  Optional - the aggregator has a default list.
#
@shared_task
def run_aggregator(params, providers=None):
  try:
    aggregator = ActivityAggregator(params)
    if providers:
      aggregator.override_providers(providers)
    result = aggregator.run()
    return {"status": "ok", "result": result}
  except Exception as e:
    logger.exception("run_aggregator failed")
    return {"status": "error", "error": str(e)}


#
# Run one provider.
# Parameters:
#   provider     The name of a provider class.
#   circuit_id   (string) Required for forming keys to the results and status streams.
#   params       A dict of { lat, lng, date }
#
@shared_task
def run_provider(provider: str, circuit_id: str, params: dict):
  try:
    module_path, cls_name = provider.rsplit(".", 1)
    ProviderClass = getattr(importlib.import_module(module_path), cls_name)
    if not issubclass(ProviderClass, ActivityProvider):
      raise TypeError(f"{provider} is not an ActivityProvider subclass")
    provider: ActivityProvider = ProviderClass(circuit_id, params)
    result = provider.run()
    return {"status": "ok", "result": result}
  except Exception as e:
    logger.exception(f"run_provider({provider}) failed")
    return {"status": "error", "error": str(e)}
