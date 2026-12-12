# Item Catalog

A small web app for browsing a catalog of categories and items. Anyone can
browse; signed-in users create their own categories and items, and only the
owner can change or delete them. There is a read-only JSON API.

I first built this in 2018 for a Udacity course. This repo is the same app
rebuilt in 2026. The original code is kept in [`legacy/`](legacy/) so the two
can be compared side by side; the comparison is the point of the project.

## Features

- Browse categories (with item counts) and the items in each
- Sign in with Google (OpenID Connect), or with a throwaway demo account
- Delete your account and everything you created, from your account page
- Create, rename and delete your own categories; add, edit and delete items in them
- JSON API: `/api/categories`, `/api/categories/<id>`, `/api/items/<id>`

## 2018 → 2026

| | 2018 | 2026 |
|---|---|---|
| **Secrets** | Database passwords, the cookie-signing key and (for a week) the Google OAuth client file were committed to the repo | Everything comes from environment variables; `.env` is git-ignored; the app refuses to start in production without `SECRET_KEY` |
| **Sign-in** | Hand-rolled OAuth flow mixing two libraries (`oauth2client`, deprecated since 2017, and `google_auth_oauthlib`); `OAUTHLIB_INSECURE_TRANSPORT=1` set at import time | Authlib OpenID Connect client: state, nonce and ID-token signature checked by the library; HTTPS-only cookies |
| **User data** | Stored name and email, keyed on email | Asks Google only for `openid profile`: stores an account ID and display name, never email. Privacy page, and self-service account deletion |
| **CSRF** | A config flag that nothing used | Flask-WTF CSRF tokens on every form; sign-out and deletes are POST-only |
| **Authorization** | Decorators that flash and redirect | `404` if it doesn't exist, `403` if it isn't yours; tested for every write route |
| **Database session** | One global SQLAlchemy session shared by every request | Flask-SQLAlchemy's per-request session; SQLAlchemy 2.0 typed models |
| **Schema changes** | `create_all()` at import time | Alembic migrations, with a test that the migrations match the models |
| **Deleting a category** | Left its items orphaned | Deletes its items too, and the confirmation page says how many |
| **Errors** | 404 page returned with status `200` | Real status codes; JSON errors under `/api/` |
| **Input** | No validation | Required, trimmed, length-limited fields |
| **Bugs** | Signing out while signed out crashed (`if isLoggedIn:` tested the function object, which is always true) | Covered by a test |
| **Front end** | Bootstrap 4, jQuery and Font Awesome from third-party CDNs; cards auto-expand on hover via inline JS | Bootstrap 5 and Bootstrap Icons served by the app itself (hash-checked, no jQuery); cards still open on hover (mouse) or tap (touch) from a small external script; a strict `'self'`-only Content-Security-Policy; light and dark themes |
| **Running it** | Flask dev server on `0.0.0.0:8000` | gunicorn behind nginx, hardened systemd unit |
| **Tests / CI** | None | pytest (42 tests), ruff, mypy `--strict`, GitHub Actions |

## Running locally

Needs Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env          # then fill in SECRET_KEY; Google is optional
uv run flask --app item_catalog db upgrade
uv run flask --app item_catalog seed
uv run flask --app item_catalog run --debug
```

Open http://localhost:5000. With `DEMO_LOGIN_ENABLED=1` you can sign in
without a Google account.

To enable Google sign-in, create an OAuth client ID (type "Web application")
in Google Cloud Console, add `http://localhost:5000/auth/google/callback` as
an authorized redirect URI, and put the ID and secret in `.env`.

## Checks

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy
```

## Deploying

The app runs at `/ItemCatalog` on an existing nginx host: gunicorn on
localhost, nginx in front, SQLite in `/var/lib/item-catalog`.

```bash
ssh <host> 'sudo bash -s' < deploy/server-setup.sh   # once: user, dirs, env file
deploy/deploy.sh <host>                               # each release (committed HEAD)
```

`deploy.sh` ships the committed tree, installs dependencies pinned by hash
from `uv.lock`, runs migrations on service start, waits for `/healthz`, and
reloads nginx only if `nginx -t` passes. Configuration lives in
`/etc/item-catalog.env` (root, mode 600); see `.env.example`. An hourly
systemd timer removes demo accounts older than a day.

## Layout

```
src/item_catalog/
  __init__.py     app factory, config, error handlers, security headers
  auth.py         Google + demo sign-in, login_required
  catalog.py      HTML pages
  api.py          JSON API
  models.py       User, Category, Item
  cli.py          flask seed, flask prune-demo
  migrations/     Alembic
tests/
legacy/           the 2018 app, credentials removed
deploy/           systemd + nginx
```
