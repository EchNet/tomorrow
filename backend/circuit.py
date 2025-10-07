import uuid

def make_circuit_id() -> str:
    return uuid.uuid4().hex

def circuit_keys(circuit_id: str) -> dict:
    return {
        "control": f"circuit:{circuit_id}",
        "stream": f"stream:{circuit_id}",
        "ws_channel": f"/circuit/{circuit_id}",
    }
