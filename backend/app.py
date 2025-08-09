import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from .firebase_config import db
from .routes.location import bp as location_bp
from .routes.suggestions import bp as suggestions_bp
from .routes.feedback import bp as feedback_bp
from .routes.history import bp as history_bp

app = Flask(__name__)
CORS(app)

# Register Blueprints
app.register_blueprint(location_bp)
app.register_blueprint(suggestions_bp)
app.register_blueprint(feedback_bp)
app.register_blueprint(history_bp)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 8080)))
