"""Read-only JSON API."""

from __future__ import annotations

from typing import Any

from flask import Blueprint

from .extensions import db
from .models import Category, Item

bp = Blueprint("api", __name__, url_prefix="/api")


@bp.get("/categories")
def categories() -> dict[str, Any]:
    cats = db.session.execute(db.select(Category).order_by(Category.name)).scalars()
    return {"categories": [c.to_dict() for c in cats]}


@bp.get("/categories/<int:category_id>")
def category(category_id: int) -> dict[str, Any]:
    cat = db.get_or_404(Category, category_id)
    return {**cat.to_dict(), "items": [i.to_dict() for i in cat.items]}


@bp.get("/items/<int:item_id>")
def item(item_id: int) -> dict[str, Any]:
    return dict(db.get_or_404(Item, item_id).to_dict())
