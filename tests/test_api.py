from __future__ import annotations

from flask.testing import FlaskClient

from .conftest import category_named


def test_categories(client: FlaskClient) -> None:
    data = client.get("/api/categories").get_json()
    names = [c["name"] for c in data["categories"]]
    assert names == sorted(names)
    assert {"id", "name", "owner_id"} == set(data["categories"][0])


def test_category_with_items(client: FlaskClient) -> None:
    cat = category_named("Painting")
    data = client.get(f"/api/categories/{cat.id}").get_json()
    assert data["name"] == "Painting"
    assert {i["name"] for i in data["items"]} == {"Paint Brushes", "Paints"}


def test_item(client: FlaskClient) -> None:
    item = category_named("Painting").items[0]
    data = client.get(f"/api/items/{item.id}").get_json()
    assert data["id"] == item.id and data["category_id"] == item.category_id


def test_missing_is_json_404(client: FlaskClient) -> None:
    resp = client.get("/api/categories/9999")
    assert resp.status_code == 404
    assert resp.get_json() == {"error": "Not Found"}


def test_api_does_not_leak_emails(client: FlaskClient) -> None:
    assert "email" not in client.get("/api/categories").get_data(as_text=True)
