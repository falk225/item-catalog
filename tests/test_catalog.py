from __future__ import annotations

from pathlib import Path

from flask import Flask
from flask.testing import FlaskClient

from item_catalog.extensions import db
from item_catalog.models import Category, Item

from .conftest import add_user, category_named, login, make_app


def test_index_lists_seeded_categories_with_counts(client: FlaskClient) -> None:
    html = client.get("/").get_data(as_text=True)
    assert "Baseball" in html
    assert "3 items" in html
    assert "Road Tripping" in html


def test_category_page_shows_items(client: FlaskClient) -> None:
    cat = category_named("Camping")
    html = client.get(f"/categories/{cat.id}").get_data(as_text=True)
    assert "Sleeping Bag" in html
    # Anonymous visitors see no edit controls.
    assert "/edit" not in html


def test_missing_pages_return_real_404(client: FlaskClient) -> None:
    resp = client.get("/categories/9999")
    assert resp.status_code == 404
    assert "404" in resp.get_data(as_text=True)


def test_anonymous_cannot_create_and_is_sent_to_login(client: FlaskClient) -> None:
    resp = client.post("/categories/new", data={"name": "Sneaky"})
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]
    assert db.session.execute(db.select(Category).filter_by(name="Sneaky")).first() is None


def test_owner_full_lifecycle(client: FlaskClient) -> None:
    alice = add_user("Alice")
    login(client, alice)

    resp = client.post("/categories/new", data={"name": "  Fishing  "})
    assert resp.status_code == 302
    cat = category_named("Fishing")  # whitespace trimmed
    assert cat.owner_id == alice.id

    client.post(f"/categories/{cat.id}/items/new", data={"name": "Rod", "description": "Long."})
    item = db.session.execute(db.select(Item).filter_by(name="Rod")).scalar_one()
    assert item.owner_id == alice.id and item.category_id == cat.id

    client.post(f"/items/{item.id}/edit", data={"name": "Fly rod", "description": "Longer."})
    db.session.refresh(item)
    assert (item.name, item.description) == ("Fly rod", "Longer.")

    client.post(f"/categories/{cat.id}/edit", data={"name": "Fly Fishing"})
    db.session.refresh(cat)
    assert cat.name == "Fly Fishing"

    client.post(f"/items/{item.id}/delete")
    assert db.session.get(Item, item.id) is None

    client.post(f"/categories/{cat.id}/delete")
    assert db.session.get(Category, cat.id) is None


def test_deleting_category_deletes_its_items(client: FlaskClient) -> None:
    alice = add_user("Alice")
    login(client, alice)
    client.post("/categories/new", data={"name": "Tools"})
    cat = category_named("Tools")
    for name in ("Hammer", "Saw"):
        client.post(f"/categories/{cat.id}/items/new", data={"name": name})
    cat_id = cat.id

    page = client.get(f"/categories/{cat_id}/delete").get_data(as_text=True)
    assert "also deletes its 2 items" in page

    client.post(f"/categories/{cat_id}/delete")
    db.session.expire_all()
    assert db.session.execute(db.select(Item).filter_by(category_id=cat_id)).first() is None


def test_non_owner_gets_403_everywhere(client: FlaskClient) -> None:
    mallory = add_user("Mallory")
    login(client, mallory)
    cat = category_named("Boxing")
    item = cat.items[0]
    before = (cat.name, len(cat.items), item.name)

    for method, url in [
        ("get", f"/categories/{cat.id}/edit"),
        ("post", f"/categories/{cat.id}/edit"),
        ("post", f"/categories/{cat.id}/delete"),
        ("post", f"/categories/{cat.id}/items/new"),
        ("get", f"/items/{item.id}/edit"),
        ("post", f"/items/{item.id}/edit"),
        ("post", f"/items/{item.id}/delete"),
    ]:
        resp = getattr(client, method)(url, data={"name": "pwned", "description": "x"})
        assert resp.status_code == 403, (method, url)

    db.session.expire_all()
    cat = category_named("Boxing")
    assert (cat.name, len(cat.items), cat.items[0].name) == before


def test_validation_rejects_empty_and_too_long_names(client: FlaskClient) -> None:
    login(client, add_user("Alice"))
    n_before = db.session.execute(db.select(db.func.count(Category.id))).scalar_one()

    for bad in ("", "   ", "x" * 81):
        resp = client.post("/categories/new", data={"name": bad})
        assert resp.status_code == 200  # form re-rendered with an error
        assert 'class="invalid-feedback"' in resp.get_data(as_text=True)

    n_after = db.session.execute(db.select(db.func.count(Category.id))).scalar_one()
    assert n_after == n_before


def test_csrf_blocks_posts_without_token(tmp_path: Path) -> None:
    app = make_app(tmp_path, WTF_CSRF_ENABLED=True)
    client = app.test_client()
    with app.app_context():
        alice = add_user("Alice")
        login(client, alice)
        resp = client.post("/categories/new", data={"name": "No token"})
        assert resp.status_code == 400
        assert db.session.execute(db.select(Category).filter_by(name="No token")).first() is None


def test_security_headers(client: FlaskClient) -> None:
    resp = client.get("/")
    assert "frame-ancestors 'none'" in resp.headers["Content-Security-Policy"]
    assert resp.headers["X-Content-Type-Options"] == "nosniff"


def test_html_is_escaped(client: FlaskClient) -> None:
    login(client, add_user("Alice"))
    client.post("/categories/new", data={"name": "<script>alert(1)</script>"})
    html = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_healthz(app: Flask) -> None:
    assert app.test_client().get("/healthz").get_json() == {"status": "ok"}


def test_pages_load_only_local_assets(client: FlaskClient) -> None:
    """Bootstrap is served by the app itself, so the CSP can stay 'self'-only."""
    import re

    html = client.get("/").get_data(as_text=True)
    srcs = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', html)
    assert any(s.endswith("bootstrap.min.css") for s in srcs)
    assert any(s.endswith("bootstrap.bundle.min.js") for s in srcs)
    assert any(s.endswith("bootstrap-icons.min.css") for s in srcs)
    for s in srcs:
        assert s.startswith("/"), s
        assert client.get(s).status_code == 200, s
    assert "style=" not in html  # inline styles would be blocked by the CSP


def test_icon_font_is_served_locally(client: FlaskClient) -> None:
    css = client.get("/static/vendor/bootstrap-icons/bootstrap-icons.min.css")
    assert css.status_code == 200
    text = css.get_data(as_text=True)
    assert 'url("fonts/' in text  # relative, so the font loads from this app
    assert "url(http" not in text and 'url("http' not in text and "@import" not in text
    font = client.get("/static/vendor/bootstrap-icons/fonts/bootstrap-icons.woff2")
    assert font.status_code == 200


def test_category_icons() -> None:
    from item_catalog.ui import DEFAULT_ICON, category_icon, category_tone

    assert category_icon("Camping") == "tree-fill"
    assert category_icon("ROAD TRIPPING") == "car-front-fill"
    assert category_icon("Stamps") == DEFAULT_ICON
    assert {category_tone(i) for i in range(12)} == set(range(6))
