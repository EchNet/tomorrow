# backend/cli/__init__.py

import logging

logger = logging.getLogger(__name__)


def register_cli(app):
  logger.info("Registering CLI tools...")

  from .providers import register_providers_cli
  register_providers_cli(app)

  from .aggregator import register_aggregator_cli
  register_aggregator_cli(app)
