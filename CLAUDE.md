# CLAUDE.md: item-catalog

Flask 3 rebuild of the 2018 ItemCatalog course project. `README.md` is for
humans and has the setup; this file is for agents.

## Branching

`main-only` (the ~/projects default). Switch to `dev-promote` before anything
deploys automatically from `main`.

## Rules for this repo

- **This repo is (or will be) public.** No hostnames, IPs, LAN details,
  emails or credentials in any committed file. Configuration is environment
  only; `.env` is git-ignored. Server details live in the private lab repo
  (`lab/docs/machines/falkenstine-tech.md`), not here.
- **`legacy/` is a frozen exhibit.** Don't fix, lint, format or refactor it;
  ruff and mypy exclude it. The only allowed change is removing credentials.
- The old repo (`~/projects/ItemCatalog`, GitHub `falk225/ItemCatalog`) has
  leaked credentials in its history. Never add it as a remote or merge its
  history here.
- Schema changes go through Alembic: `uv run flask --app item_catalog db migrate -m "..."`,
  then review the generated file. `tests/test_migrations.py` fails if models
  and migrations drift.
- Run before committing: `uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy`.

## Testing notes

- Tests sign in by writing `user_id` into the session (`tests/conftest.py::login`).
- Google sign-in is tested by patching `oauth.google.authorize_access_token`;
  nothing in the suite touches the network.
- `ProxyFix` only runs through the WSGI stack, so prefix tests use the test
  client with `X-Forwarded-*` headers, not `test_request_context`.
