# log_config.py

import os
import sys
import logging
from logging.handlers import RotatingFileHandler

LOG_FILE_PATH = "logs/app-debug.log"
MAX_LOG_SIZE = 5 * 1024 * 1024  # 5 MB
BACKUP_COUNT = 3

_logging_was_configured = False


def configure_logging(debug: bool = False):
  """
    Configure logging for the given context.
    Parameters:
      context: "server", "cli", "worker", etc.
      debug: enable DEBUG file logging
  """
  global _logging_was_configured

  assert not _logging_was_configured
  _logging_was_configured = True

  root = logging.getLogger()
  root.setLevel(logging.DEBUG)  # Set high level so handlers can filter

  # Remove default handlers to avoid duplication
  root.handlers.clear()

  # Console handler
  ch = logging.StreamHandler(sys.stdout)

  if is_running_server() or (is_running_cli() and os.getenv("VERBOSE") == "1"):
    level = logging.INFO
  else:
    level = logging.WARN

  ch.setLevel(level)
  ch.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
  root.addHandler(ch)

  # File handler for debug mode
  if debug:
    os.makedirs(os.path.dirname(LOG_FILE_PATH), exist_ok=True)
    fh = RotatingFileHandler(LOG_FILE_PATH, maxBytes=MAX_LOG_SIZE, backupCount=BACKUP_COUNT)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(fh)

  logging.getLogger(__name__).info(f"Logging configured, console level: {level}")


def is_running_server():
  return "runserver" in sys.argv or "gunicorn" in sys.argv


def is_running_cli():
  return any(arg in sys.argv for arg in ("flask", "shell", "db", "pytest"))
