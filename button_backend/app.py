import os
from secrets import token_hex
from time import time_ns

from flask import Flask, g, jsonify, redirect, render_template, request, url_for
from itsdangerous import BadData, URLSafeSerializer

from .game import CHOICES_BY_STEP, LAST_STEP, game_state


LEGACY_LAST_STEP = 100


def create_app(config=None):
    app = Flask(__name__, static_url_path="/button-assets")
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("BUTTON_SECRET_KEY") or token_hex(32),
        MAX_CONTENT_LENGTH=4096,
    )
    if config is not None:
        app.config.update(config)

    progress = URLSafeSerializer(app.config["SECRET_KEY"], salt="button-progress-v1")

    def state_response(step, *, started_at=None, elapsed_minutes=0, click_count=0):
        profile = getattr(g, "button_profile", None)
        state = game_state(step, profile, elapsed_minutes=elapsed_minutes, click_count=click_count)
        state["authenticated"] = profile is not None
        state["progress_token"] = progress.dumps(
            {"step": step, "started_at": started_at, "click_count": click_count}
        )
        return jsonify(state)

    @app.after_request
    def prevent_response_storage(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def home():
        return redirect(url_for("button_page"))

    @app.get("/button/")
    def button_page():
        return render_template(
            "button.html",
            authenticated=getattr(g, "button_profile", None) is not None,
            login_available="login" in app.view_functions,
        )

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
            saved = progress.loads(token)
        except BadData:
            return jsonify(error="invalid_progress_token"), 400

        if type(saved) is int:
            if LAST_STEP < saved <= LEGACY_LAST_STEP:
                saved = LAST_STEP
            saved = {"step": saved}
        if not isinstance(saved, dict):
            return jsonify(error="invalid_progress_token"), 400

        step = saved.get("step")
        started_at = saved.get("started_at")
        click_count = saved.get("click_count", step)
        if (
            type(step) is not int
            or not 0 <= step <= LAST_STEP
            or (started_at is not None and (type(started_at) is not int or started_at < 0))
            or type(click_count) is not int
            or click_count < step
        ):
            return jsonify(error="invalid_progress_token"), 400

        if step == LAST_STEP:
            return state_response(step, started_at=started_at, click_count=click_count)

        choices = CHOICES_BY_STEP.get(step)
        if choices and not any(
            choice.get("id", choice["color"]) == body.get("choice")
            and "feedback" not in choice and not choice.get("dismiss")
            for choice in choices
        ):
            return jsonify(error="incorrect_choice"), 400

        step_clicks = body.get("step_clicks", 1)
        if type(step_clicks) is not int or step_clicks < 1:
            return jsonify(error="invalid_step_clicks"), 400

        now = time_ns() // 1_000_000
        if started_at is None:
            started_at = now
        elapsed_minutes = max(0, now - started_at) / 60_000
        return state_response(
            step + 1,
            started_at=started_at,
            elapsed_minutes=elapsed_minutes,
            click_count=click_count + step_clicks,
        )

    @app.errorhandler(413)
    def reject_large_request(_error):
        return jsonify(error="request_too_large"), 413

    if os.getenv("YANDEX_CLIENT_ID"):
        from .yandex import init_yandex

        init_yandex(app)

    return app
