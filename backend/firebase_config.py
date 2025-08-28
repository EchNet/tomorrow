# Firestore-only, lazy init, clear failure if creds missing.
import os
from google.cloud import firestore
from google.auth.exceptions import DefaultCredentialsError

_db = None


def get_db() -> firestore.Client:
  global _db
  if _db is not None:
    return _db
  try:
    # Uses Application Default Credentials:
    # - GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa.json, or
    # - GCE/GKE/Cloud Run metadata, or
    # - Local gcloud auth application-default login
    project = os.getenv("GOOGLE_CLOUD_PROJECT") or os.getenv("GCLOUD_PROJECT")
    database = os.getenv("FIRESTORE_DATABASE", "(default)")
    _db = firestore.Client(project=project, database=database)
  except DefaultCredentialsError as e:
    raise RuntimeError("Firestore credentials not found. Set GOOGLE_APPLICATION_CREDENTIALS "
                       "to a service account JSON or run where ADC is available.") from e
  return _db


def verify_firestore():
  """
    Fail fast at startup with a clear message if Firestore is unreachable/misconfigured.
    Keeps it read-only, no test writes.
    """
  # This triggers credential load and a light RPC
  list(get_db().collections())
