def test_circuit_flow():
    from tasks.driver import run_driver
    from tasks.streamer import stream_to_ws
    circuit_id = "test123"
    run_driver(circuit_id)
    stream_to_ws(circuit_id)
