import os
from secrets import token_hex

from flask import Flask, g, jsonify, request
from itsdangerous import BadData, URLSafeSerializer

from .game import LAST_STEP, game_state


def create_app(config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("BUTTON_SECRET_KEY") or token_hex(32),
        MAX_CONTENT_LENGTH=4096,
    )
    if config is not None:
        app.config.update(config)

    progress = URLSafeSerializer(app.config["SECRET_KEY"], salt="button-progress-v1")

    def state_response(step):
        profile = getattr(g, "button_profile", None)
        state = game_state(step, profile)
        state["progress_token"] = progress.dumps(step)
        return jsonify(state)

    @app.after_request
    def prevent_response_storage(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/button")
    def start_game():
        return state_response(0)

    @app.post("/api/button/press")
    def press_button():
        body = request.get_json(silent=True)
        token = body.get("progress_token") if isinstance(body, dict) else None
        if not isinstance(token, str):
            return jsonify(error="missing_progress_token"), 400

        try:
            step = progress.loads(token)
        except BadData:
            return jsonify(error="invalid_progress_token"), 400

        if type(step) is not int or not 0 <= step <= LAST_STEP:
            return jsonify(error="invalid_progress_token"), 400

        return state_response(min(step + 1, LAST_STEP))

    @app.errorhandler(413)
    def reject_large_request(_error):
        return jsonify(error="request_too_large"), 413

    if os.getenv("YANDEX_CLIENT_ID"):
        from .yandex import init_yandex

        init_yandex(app)

    return app
