import json
import os

import requests
from authlib.integrations.base_client import OAuthError
from authlib.integrations.flask_client import OAuth
from cryptography.fernet import Fernet, InvalidToken
from flask import g, redirect, session, url_for


def init_yandex(app):
    app.config.update(
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    cipher = Fernet(os.environ["BUTTON_PROFILE_KEY"].encode())
    client_id = os.environ["YANDEX_CLIENT_ID"]
    callback_url = os.environ["YANDEX_REDIRECT_URI"]
    yandex = OAuth(app).register(
        "yandex",
        client_id=client_id,
        client_secret=os.environ["YANDEX_CLIENT_SECRET"],
        authorize_url="https://oauth.yandex.ru/authorize",
        access_token_url="https://oauth.yandex.ru/token",
        client_kwargs={
            "scope": "login:info login:email",
            "code_challenge_method": "S256",
        },
    )

    @app.get("/auth/login")
    def login():
        return yandex.authorize_redirect(callback_url)

    @app.get("/auth/yandex/callback")
    def callback():
        try:
            token = yandex.authorize_access_token(timeout=10)["access_token"]
            response = requests.get(
                "https://login.yandex.ru/info",
                params={"format": "json"},
                headers={"Authorization": f"OAuth {token}"},
                timeout=10,
            )
            response.raise_for_status()
            user = response.json()
        except OAuthError:
            return {"error": "authorization_failed"}, 400
        except (requests.RequestException, KeyError, ValueError):
            return {"error": "profile_unavailable"}, 502

        if not isinstance(user, dict) or user.get("client_id") != client_id:
            return {"error": "invalid_profile"}, 502

        profile = {
            "first_name": user.get("first_name"),
            "display_name": user.get("display_name"),
            "email": user.get("default_email"),
        }
        session.clear()
        session["button_profile"] = cipher.encrypt(json.dumps(profile).encode()).decode()
        return redirect(url_for("button_page"))

    @app.before_request
    def load_profile():
        payload = session.get("button_profile")
        if payload:
            try:
                g.button_profile = json.loads(cipher.decrypt(payload.encode(), ttl=3600))
            except InvalidToken:
                session.pop("button_profile", None)
