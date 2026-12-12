"""HTML pages: browse categories and items; owners create, edit and delete."""

from __future__ import annotations

from flask import Blueprint, abort, flash, g, redirect, render_template, url_for
from sqlalchemy import func
from sqlalchemy.orm import selectinload
from werkzeug.wrappers import Response

from .auth import login_required
from .extensions import db
from .forms import CategoryForm, ConfirmForm, ItemForm
from .models import Category, Item

bp = Blueprint("catalog", __name__)


def get_owned[M: (Category, Item)](model: type[M], obj_id: int) -> M:
    """404 if it doesn't exist, 403 if the signed-in user doesn't own it."""
    obj = db.session.get(model, obj_id)
    if obj is None:
        abort(404)
    if obj.owner_id != g.user.id:
        abort(403)
    return obj


@bp.get("/")
def index() -> str:
    rows = db.session.execute(
        db.select(Category, func.count(Item.id))
        .outerjoin(Item)
        .options(selectinload(Category.items), selectinload(Category.owner))
        .group_by(Category.id)
        .order_by(Category.name)
    ).all()
    return render_template("index.html", rows=rows)


@bp.get("/categories/<int:category_id>")
def category(category_id: int) -> str:
    cat = db.get_or_404(Category, category_id)
    return render_template("category.html", category=cat, confirm=ConfirmForm())


@bp.route("/categories/new", methods=["GET", "POST"])
@login_required
def category_new() -> str | Response:
    form = CategoryForm()
    if form.validate_on_submit():
        cat = Category(name=form.name.data.strip(), owner=g.user)
        db.session.add(cat)
        db.session.commit()
        flash(f"Created {cat.name}.")
        return redirect(url_for("catalog.category", category_id=cat.id))
    return render_template("form.html", form=form, title="New category")


@bp.route("/categories/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
def category_edit(category_id: int) -> str | Response:
    cat = get_owned(Category, category_id)
    form = CategoryForm(obj=cat)
    if form.validate_on_submit():
        cat.name = form.name.data.strip()
        db.session.commit()
        flash(f"Saved {cat.name}.")
        return redirect(url_for("catalog.category", category_id=cat.id))
    return render_template("form.html", form=form, title=f"Edit {cat.name}")


@bp.route("/categories/<int:category_id>/delete", methods=["GET", "POST"])
@login_required
def category_delete(category_id: int) -> str | Response:
    cat = get_owned(Category, category_id)
    form = ConfirmForm()
    if form.validate_on_submit():
        db.session.delete(cat)
        db.session.commit()
        flash(f"Deleted {cat.name}.")
        return redirect(url_for("catalog.index"))
    n = len(cat.items)
    detail = f"This also deletes its {n} item{'s' if n != 1 else ''}." if n else None
    return render_template("confirm_delete.html", form=form, thing=cat.name, detail=detail)


@bp.route("/categories/<int:category_id>/items/new", methods=["GET", "POST"])
@login_required
def item_new(category_id: int) -> str | Response:
    # Same rule as the 2018 app: a category's owner curates its items.
    cat = get_owned(Category, category_id)
    form = ItemForm()
    if form.validate_on_submit():
        item = Item(
            name=form.name.data.strip(),
            description=(form.description.data or "").strip(),
            category=cat,
            owner=g.user,
        )
        db.session.add(item)
        db.session.commit()
        flash(f"Added {item.name}.")
        return redirect(url_for("catalog.category", category_id=cat.id))
    return render_template("form.html", form=form, title=f"New item in {cat.name}")


@bp.route("/items/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def item_edit(item_id: int) -> str | Response:
    item = get_owned(Item, item_id)
    form = ItemForm(obj=item)
    if form.validate_on_submit():
        item.name = form.name.data.strip()
        item.description = (form.description.data or "").strip()
        db.session.commit()
        flash(f"Saved {item.name}.")
        return redirect(url_for("catalog.category", category_id=item.category_id))
    return render_template("form.html", form=form, title=f"Edit {item.name}")


@bp.route("/items/<int:item_id>/delete", methods=["GET", "POST"])
@login_required
def item_delete(item_id: int) -> str | Response:
    item = get_owned(Item, item_id)
    form = ConfirmForm()
    if form.validate_on_submit():
        category_id = item.category_id
        db.session.delete(item)
        db.session.commit()
        flash(f"Deleted {item.name}.")
        return redirect(url_for("catalog.category", category_id=category_id))
    return render_template("confirm_delete.html", form=form, thing=item.name, detail=None)


@bp.get("/privacy")
def privacy() -> str:
    return render_template("privacy.html")
