"""Entry point for gunicorn: ``gunicorn item_catalog.wsgi:app``."""

from . import create_app

app = create_app()
