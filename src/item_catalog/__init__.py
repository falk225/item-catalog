"""Item Catalog: categories and items, owned by the people who create them."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta
from pathlib import Path
from typing import Any

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from . import api, auth, catalog, cli, ui
from .extensions import csrf, db, migrate, oauth

MIGRATIONS_DIR = Path(__file__).parent / "migrations"


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        # Local default. Only create the instance folder when it's used: in
        # production the install directory is read-only (systemd ProtectSystem).
        Path(app.instance_path).mkdir(parents=True, exist_ok=True)
        database_url = f"sqlite:///{Path(app.instance_path) / 'catalog.db'}"

    # All configuration comes from the environment. Nothing secret lives in the repo.
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=database_url,
        GOOGLE_CLIENT_ID=os.environ.get("GOOGLE_CLIENT_ID"),
        GOOGLE_CLIENT_SECRET=os.environ.get("GOOGLE_CLIENT_SECRET"),
        DEMO_LOGIN_ENABLED=_env_flag("DEMO_LOGIN_ENABLED", default=False),
        # Where the privacy page sends questions (e.g. the operator's contact page).
        CONTACT_URL=os.environ.get("CONTACT_URL"),
        TRUST_PROXY=_env_flag("TRUST_PROXY", default=False),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=_env_flag("SESSION_COOKIE_SECURE", default=not app.debug),
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["SECRET_KEY"]:
        if not (app.debug or app.testing):
            raise RuntimeError("SECRET_KEY is not set. See .env.example.")
        # Dev only: a throwaway key, so sessions reset when the server restarts.
        app.config["SECRET_KEY"] = secrets.token_hex(32)
        app.logger.warning("SECRET_KEY not set; using a temporary dev key.")

    if app.config["TRUST_PROXY"]:
        # Behind nginx: trust X-Forwarded-{For,Proto,Host,Prefix} from one proxy,
        # so redirects and the OAuth callback URL use https and the right path.
        app.wsgi_app = ProxyFix(  # type: ignore[method-assign]
            app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
        )

    db.init_app(app)
    migrate.init_app(app, db, directory=str(MIGRATIONS_DIR), render_as_batch=True)
    csrf.init_app(app)
    oauth.init_app(app)
    if app.config["GOOGLE_CLIENT_ID"]:
        oauth.register(
            "google",
            client_id=app.config["GOOGLE_CLIENT_ID"],
            client_secret=app.config["GOOGLE_CLIENT_SECRET"],
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            # Only the account ID and display name: no email, nothing else.
            client_kwargs={"scope": "openid profile"},
        )

    app.register_blueprint(auth.bp)
    app.register_blueprint(catalog.bp)
    app.register_blueprint(api.bp)
    csrf.exempt(api.bp)  # read-only GET endpoints
    cli.register(app)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException) -> tuple[Any, int]:
        code = exc.code or 500
        if request.path.startswith("/api/"):
            return jsonify(error=exc.name), code
        return render_template("error.html", code=code, name=exc.name), code

    @app.after_request
    def security_headers(resp: Response) -> Response:
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors 'none'",
        )
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        return resp

    @app.context_processor
    def inject_globals() -> dict[str, Any]:
        from .forms import ConfirmForm

        return {"logout_form": ConfirmForm(), "demo_enabled": app.config["DEMO_LOGIN_ENABLED"]}

    app.jinja_env.globals.update(category_icon=ui.category_icon, category_tone=ui.category_tone)

    return app
