def register_ws(socketio):
    @socketio.on("connect")
    def handle_connect():
        print("WebSocket connected")
