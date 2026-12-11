"""`flask seed` and `flask prune-demo`."""

from __future__ import annotations

from datetime import timedelta

import click
from flask import Flask

from .extensions import db
from .models import Category, Item, User, utcnow

SEED: dict[str, list[tuple[str, str]]] = {
    "Baseball": [
        ("Bat", "A long object used for hitting the ball. Often wooden or made of metal."),
        ("Glove", "A large leather glove or mitt that helps the player catch the ball."),
        ("Cleats", "Shoes with hard toes and spiked soles for protection and traction."),
    ],
    "Boxing": [
        ("Gloves", "Padded gloves that protect your hands and your opponent."),
        ("Wrist Wraps", "Thin strips of cloth that support your wrist."),
    ],
    "Camping": [
        ("Tent", "A simple cloth building that provides basic protection against the elements."),
        ("Sleeping Bag", "An insulated bag that keeps you warm at night."),
        ("Matches", "Small sticks that burst into flame when struck, for starting a fire."),
    ],
    "Painting": [
        ("Paint Brushes", "Small sticks with bristled tips for applying paint."),
        ("Paints", "Colored pigments for creating pictures."),
    ],
    "Road Tripping": [
        ("Car", "An automobile that travels quickly along roads."),
        ("Playlist", "Music for the long stretches between towns."),
        ("Snacks", "Necessary for morale when the trip takes a long time."),
        ("Coffee", "Keeps the driver awake so they can keep going."),
    ],
}


def seed_catalog() -> bool:
    """Add the example catalog, owned by a curator account. Returns False if data exists."""
    if db.session.execute(db.select(Category).limit(1)).first() is not None:
        return False
    curator = User(name="Catalog Curator")
    db.session.add(curator)
    for cat_name, items in SEED.items():
        cat = Category(name=cat_name, owner=curator)
        db.session.add(cat)
        for name, description in items:
            db.session.add(Item(name=name, description=description, category=cat, owner=curator))
    db.session.commit()
    return True


def prune_demo_users(older_than: timedelta) -> int:
    """Delete demo accounts (and everything they made) older than ``older_than``."""
    cutoff = utcnow() - older_than
    old = (
        db.session.execute(db.select(User).where(User.is_demo.is_(True), User.created_at < cutoff))
        .scalars()
        .all()
    )
    for user in old:
        db.session.delete(user)
    db.session.commit()
    return len(old)


def register(app: Flask) -> None:
    @app.cli.command("seed")
    def seed_command() -> None:
        """Load the example catalog (only into an empty database)."""
        if seed_catalog():
            click.echo("Seeded the example catalog.")
        else:
            click.echo("Catalog already has data; nothing seeded.")

    @app.cli.command("prune-demo")
    @click.option(
        "--hours", default=24, show_default=True, help="Delete demo users older than this."
    )
    def prune_demo_command(hours: int) -> None:
        """Delete old demo accounts and their categories and items."""
        n = prune_demo_users(timedelta(hours=hours))
        click.echo(f"Removed {n} demo user(s).")
