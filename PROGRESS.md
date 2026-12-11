# Progress

**Last updated:** 2026-12-11

## Next

- [ ] Evan: create a new Google OAuth client (Web application) for the deployed
      URL; redirect URI `https://<host>/<prefix>/auth/google/callback`.
- [ ] Decide the public URL: `evanfalkenstine.net/catalog` (the nginx draft
      assumes this) or a subdomain.
- [ ] Deploy to the Lightsail box: service user, `/opt/item-catalog`,
      `/var/lib/item-catalog`, `/etc/item-catalog.env` (root, 600), systemd
      unit + prune timer, nginx location. Drafts in `deploy/`.
- [ ] Push to the NAS remote.
- [ ] **Order matters:** make the old GitHub repo `falk225/ItemCatalog` private
      *before* this repo goes public on GitHub, because DECISIONS D001 and
      CLAUDE.md describe the old repo's leaked history.
- [ ] Screenshots for the README and portfolio.

## 2026-12-11: rebuild

- New repo, no history from the old one (D001). `legacy/` holds the
  2019-01-01 tree with credentials replaced. A leak check (every credential
  value ever in the old history vs. this tree) found 0 matches.
- Flask 3 app: Authlib Google OIDC, per-visitor demo accounts, Flask-WTF CSRF,
  owner-only edits (403), SQLAlchemy 2.0 typed models, Alembic migrations,
  JSON API, CSP and other security headers, no JavaScript.
- 35 pytest tests pass; ruff, ruff format and mypy `--strict` are clean.
  Mutation spot-checks: disabling the owner check, CSRF, the open-redirect
  guard, or the prefix fix each makes its test fail.
- Smoke-tested under gunicorn (2 workers, SQLite): migrate, seed, CSRF-protected
  demo sign-in, create, 403 on another owner's category, API, headers.
- Not done: deployment, a real Google sign-in (no OAuth client exists yet),
  GitHub Actions has never run (no GitHub remote yet).
