import os
import sys
from pathlib import Path

# Initialize environment.

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)


class BaseConfig:
  CORS_ALLOWED_ORIGINS = []
  DATABASE_URL = "postgresql://localhost:5432/tomorrow-dev"
  DEBUG = False
  ENTITY_BACKEND = "local"
  FIREBASE_CREDENTIALS_JSON = os.getenv("FIREBASE_CREDENTIALS_JSON", "")
  GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
  GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
  PORT = 5001
  REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
  SERVE_STATIC = False
  SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "postgresql://localhost:5432/tomorrow")
  SQLALCHEMY_TRACK_MODIFICATIONS = False
  TESTING = False
  USE_CELERY = False
  VERBOSE = os.getenv("VERBOSE") == "1"


class DevelopmentConfig(BaseConfig):
  DEBUG = True
  ENV = "dev"
  CORS_ALLOWED_ORIGINS = [
      "http://localhost:5173",
      "http://127.0.0.1:5173",
      "http://localhost:5001",
      "http://127.0.0.1:5001",
  ]


dev = DevelopmentConfig


class TestConfig(BaseConfig):
  DATABASE_URL = "postgresql://localhost:5432/d20gears_test"
  DEBUG = True
  ENV = "test"
  TESTING = True
  CORS_ALLOWED_ORIGINS = "*"


test = TestConfig


class StagingConfig(BaseConfig):
  DEBUG = False
  ENV = "staging"
  SERVE_STATIC = True
  USE_CELERY = True


staging = StagingConfig


class ProductionConfig(BaseConfig):
  DEBUG = False
  ENV = "production"
  SERVE_STATIC = True
  USE_CELERY = True
  DATABASE_URL = "postgresql://placeholder"


production = ProductionConfig


def get_app_config():
  this_module = sys.modules[__name__]
  config_key = os.getenv("APP_CONFIG", "DevelopmentConfig")
  return getattr(this_module, config_key)
