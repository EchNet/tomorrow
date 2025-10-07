import types
import pytest

import backend.infra.redis_client as rc


@pytest.fixture(autouse=True)
def fresh_state_and_stubs(monkeypatch):
  # clear the pool cache
  #rc._pool.cache_clear()

  # stub Redis client so we don't open sockets
  class DummyRedis:

    def __init__(self, *_, connection_pool=None, **kwargs):
      self.connection_pool = connection_pool
      self.kwargs = kwargs

    def pipeline(self, transaction=True):
      return f"PIPELINE(transaction={transaction})"

    def pubsub(self):
      return "PUBSUB"

  monkeypatch.setattr(rc.redis, "Redis", DummyRedis)
  yield
  #rc._pool.cache_clear()


def stub_config(url: str):
  """Make a config-like object with a REDIS_URL attribute."""
  return types.SimpleNamespace(REDIS_URL=url)


def test_parse_query_params_handles_full_and_bare_queries():
  out1 = rc._parse_query_params("https://x/y?a=1&b=two&empty=")
  assert out1 == {"a": "1", "b": "two"}

  out2 = rc._parse_query_params("?a=1&a=2&b=")
  # last-wins semantics
  assert out2 == {"a": "2"}


def test_get_redis_url_adds_ssl_cert_reqs_for_rediss(monkeypatch):
  url = "rediss://user:pass@redis.example.com:6380/0"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(url))

  out = rc.get_redis_url()
  assert out.startswith(url)
  # must add the Celery-expected token, not numeric 0
  assert "ssl_cert_reqs=CERT_NONE" in out


def test_get_redis_url_preserves_when_param_present(monkeypatch):
  url = "rediss://user:pass@h:6380/0?ssl_cert_reqs=CERT_REQUIRED"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(url))

  out = rc.get_redis_url()
  assert out == url  # unchanged


def test_get_redis_calls_pool_with_defaults_and_url(monkeypatch):
  base = "redis://localhost:6379/0"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(base))

  captured = {}

  def fake_pool(redis_url, **kw):
    captured["url"] = redis_url
    captured["kw"] = kw
    # just any object to act as a pool
    return object()

  monkeypatch.setattr(rc, "_pool", fake_pool)

  client = rc.get_redis()
  # correct URL reaches the pool
  assert captured["url"] == base
  # default kwargs are present
  assert captured["kw"]["decode_responses"] is True
  assert "socket_timeout" in captured["kw"]
  assert "socket_connect_timeout" in captured["kw"]


def test_get_redis_with_rediss_flows_param_to_pool(monkeypatch):
  rediss = "rediss://user:pass@h:6380/0"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(rediss))

  captured = {}

  def fake_pool(redis_url, **kw):
    captured["url"] = redis_url
    captured["kw"] = kw
    return object()

  monkeypatch.setattr(rc, "_pool", fake_pool)

  client = rc.get_redis()
  # URL should now include ssl_cert_reqs in its query
  assert "ssl_cert_reqs=CERT_NONE" in captured["url"]


def test_get_redis_with_rediss_flows_param_to_pool_2(monkeypatch):
  rediss = "rediss://:pe6ab854c61433296fbad2d387f0a3d350a51d78b7d63bf752a90b4c8875804c0@ec2-3-219-4-191.compute-1.amazonaws.com:24220"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(rediss))

  captured = {}

  def fake_pool(redis_url, **kw):
    captured["url"] = redis_url
    captured["kw"] = kw
    return object()

  monkeypatch.setattr(rc, "_pool", fake_pool)

  out1 = rc._parse_query_params(rediss)
  assert out1 == {}

  client = rc.get_redis()
  assert captured["url"].endswith("?ssl_cert_reqs=CERT_NONE")


def test_helpers_use_same_client(monkeypatch):
  base = "redis://localhost:6379/0"
  monkeypatch.setattr(rc, "get_app_config", lambda: stub_config(base))

  # No need to stub _pool; default is fine with DummyRedis
  client = rc.get_redis()
  p = rc.get_pipeline(transaction=False)
  s = rc.get_pubsub()

  assert isinstance(p, str) and p.startswith("PIPELINE(")
  assert s == "PUBSUB"
