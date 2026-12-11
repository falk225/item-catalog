from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from flask import Flask
from flask.testing import FlaskClient

from item_catalog import create_app
from item_catalog.cli import seed_catalog
from item_catalog.extensions import db
from item_catalog.models import Category, User


def make_app(tmp_path: Path, **overrides: Any) -> Flask:
    config = {
        "TESTING": True,
        "SECRET_KEY": "test-key",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "WTF_CSRF_ENABLED": False,
        "SESSION_COOKIE_SECURE": False,
        "DEMO_LOGIN_ENABLED": True,
    }
    config.update(overrides)
    app = create_app(config)
    with app.app_context():
        db.create_all()
        seed_catalog()
    return app


@pytest.fixture
def app(tmp_path: Path) -> Iterator[Flask]:
    app = make_app(tmp_path)
    with app.app_context():
        yield app


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


def add_user(name: str = "Alice", **kwargs: Any) -> User:
    user = User(name=name, **kwargs)
    db.session.add(user)
    db.session.commit()
    return user


def login(client: FlaskClient, user: User) -> None:
    with client.session_transaction() as sess:
        sess["user_id"] = user.id


def category_named(name: str) -> Category:
    return db.session.execute(db.select(Category).filter_by(name=name)).scalar_one()
