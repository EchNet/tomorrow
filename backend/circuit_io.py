# circuit_io.py
import json
import logging
from redis_client import get_redis
from circuit import circuit_keys


class CircuitEmitter:
  """Responsible for sending records to a circuit's downstream consumers."""

  def __init__(self, circuit_id: str):
    self.circuit_id = circuit_id
    self._r = get_redis()
    self._keys = circuit_keys(circuit_id)
    self.logger = logging.getLogger(f"CircuitEmitter[{circuit_id}]")
    self.count = 0

  def emit(self, record: dict):
    """Emit a record to the circuit's stream."""
    self._r.xadd(self._keys["stream"], {"json": json.dumps(record)})
    self.count += 1
    self.logger.debug(f"Emitted record #{self.count}: {record.get('title')}")

  def emit_many(self, records: list[dict]):
    """Optional helper to emit multiple records."""
    for record in records:
      self.emit(record)

  def close(self):
    """Optional: clean up or mark stream as complete."""
    self.logger.debug(f"Closed emitter after {self.count} record(s)")
    self._r.hset(self._keys["control"], mapping={"complete": "1"})


class MockEmitter(CircuitEmitter):
  """Used in tests or offline modes."""

  def __init__(self, circuit_id: str):
    super().__init__(circuit_id)
    self.emitted = []

  def emit(self, record: dict):
    self.emitted.append(record)
