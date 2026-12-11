from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from authlib.integrations.base_client.errors import OAuthError
from flask import Flask
from flask.testing import FlaskClient

from item_catalog import create_app
from item_catalog.auth import safe_next
from item_catalog.cli import prune_demo_users
from item_catalog.extensions import db
from item_catalog.models import Category, User

from .conftest import add_user, login, make_app


def test_missing_secret_key_fails_outside_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app()


def test_logout_requires_post_and_clears_session(client: FlaskClient) -> None:
    login(client, add_user("Alice"))
    assert client.get("/auth/logout").status_code == 405
    client.post("/auth/logout")
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_logout_when_signed_out_does_not_crash(client: FlaskClient) -> None:
    # The 2018 app crashed here (KeyError): `if isLoggedIn:` tested the function object.
    resp = client.post("/auth/logout", follow_redirects=True)
    assert resp.status_code == 200
    assert "You were not signed in." in resp.get_data(as_text=True)


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/categories/1", "/categories/1"),
        ("/categories/1?", "/categories/1"),
        ("https://evil.example/", "/"),
        ("//evil.example/", "/"),
        ("javascript:alert(1)", "/"),
        (None, "/"),
    ],
)
def test_safe_next(app: Flask, target: str | None, expected: str) -> None:
    with app.test_request_context():
        assert safe_next(target) == expected


def test_demo_login_creates_isolated_user(client: FlaskClient) -> None:
    client.post("/auth/demo")
    with client.session_transaction() as sess:
        user = db.session.get(User, sess["user_id"])
    assert user is not None and user.is_demo
    assert user.name == f"Demo visitor {user.id}"


def test_demo_login_disabled_is_404(tmp_path: Path) -> None:
    app = make_app(tmp_path, DEMO_LOGIN_ENABLED=False)
    client = app.test_client()
    assert client.post("/auth/demo").status_code == 404
    assert "demo account" not in client.get("/auth/login").get_data(as_text=True)


def test_prune_demo_removes_only_old_demo_users_and_their_data(app: Flask) -> None:
    old_demo = add_user("old demo", is_demo=True)
    old_demo.created_at = old_demo.created_at - timedelta(hours=48)
    db.session.add(Category(name="Demo junk", owner=old_demo))
    new_demo = add_user("new demo", is_demo=True)
    real = add_user("real")
    real.created_at = real.created_at - timedelta(days=365)
    db.session.commit()

    assert prune_demo_users(timedelta(hours=24)) == 1
    assert db.session.get(User, old_demo.id) is None
    assert db.session.execute(db.select(Category).filter_by(name="Demo junk")).first() is None
    assert db.session.get(User, new_demo.id) is not None
    assert db.session.get(User, real.id) is not None


@pytest.fixture
def google_app(tmp_path: Path) -> Flask:
    return make_app(tmp_path, GOOGLE_CLIENT_ID="test-client", GOOGLE_CLIENT_SECRET="test-x")


def _fake_token(sub: str = "g-123", **info: Any) -> dict[str, Any]:
    return {"userinfo": {"sub": sub, "name": "Grace", "email": "grace@example.com", **info}}


def test_google_callback_creates_then_reuses_user(google_app: Flask) -> None:
    client = google_app.test_client()
    target = "item_catalog.auth.oauth.google.authorize_access_token"
    with google_app.app_context():
        with patch(target, return_value=_fake_token()):
            client.get("/auth/google/callback")
            client.post("/auth/logout")
            # Email changed at Google: still the same account, keyed by `sub`.
            with patch(target, return_value=_fake_token(email="new@example.com")):
                client.get("/auth/google/callback")
        users = db.session.execute(db.select(User).filter_by(google_sub="g-123")).scalars().all()
        assert len(users) == 1
        assert users[0].email == "new@example.com"
        with client.session_transaction() as sess:
            assert sess["user_id"] == users[0].id


def test_google_callback_error_does_not_sign_in(google_app: Flask) -> None:
    client = google_app.test_client()
    target = "item_catalog.auth.oauth.google.authorize_access_token"
    with google_app.app_context(), patch(target, side_effect=OAuthError("access_denied")):
        resp = client.get("/auth/google/callback")
    assert resp.status_code == 302
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_google_routes_404_when_not_configured(client: FlaskClient) -> None:
    assert client.get("/auth/google").status_code == 404
    assert client.get("/auth/google/callback").status_code == 404


PROXY_HEADERS = {
    "X-Forwarded-Proto": "https",
    "X-Forwarded-Host": "example.net",
    "X-Forwarded-Prefix": "/catalog",
}


def test_behind_nginx_prefix_urls_and_next_keep_prefix(tmp_path: Path) -> None:
    app = make_app(tmp_path, TRUST_PROXY=True)
    client = app.test_client()

    page = client.get("/", headers=PROXY_HEADERS).get_data(as_text=True)
    assert 'href="/catalog/static/style.css"' in page

    # Anonymous create -> login page, remembering where to come back to.
    resp = client.get("/categories/new", headers=PROXY_HEADERS)
    assert resp.headers["Location"].startswith("/catalog/auth/login?next=")
    login_path = resp.headers["Location"].removeprefix("/catalog")
    client.get(login_path, headers=PROXY_HEADERS)

    resp = client.post("/auth/demo", headers=PROXY_HEADERS)
    assert resp.headers["Location"] == "/catalog/categories/new"


def test_proxy_headers_ignored_unless_trusted(client: FlaskClient) -> None:
    page = client.get("/", headers=PROXY_HEADERS).get_data(as_text=True)
    assert 'href="/static/style.css"' in page
