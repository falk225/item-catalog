# Progress

**Last updated:** 2026-12-11

## Next

- [ ] Evan: create the Google OAuth client (separate Cloud project, Web
      application, redirect URI
      `https://evanfalkenstine.net/ItemCatalog/auth/google/callback`), put the
      ID and secret in `/etc/item-catalog.env` on the server, then
      `sudo systemctl restart item-catalog` and test a real sign-in.
- [ ] Push to GitHub as a fresh public repo. **Order matters:** make the old
      GitHub repo `falk225/ItemCatalog` private *first*, because DECISIONS
      D001 and CLAUDE.md describe the old repo's leaked history.
- [ ] Link it from the portfolio site; screenshots for the README.

## 2026-12-11: deployed to evanfalkenstine.net/ItemCatalog

- `deploy/server-setup.sh` (once) and `deploy/deploy.sh` (each release).
  Server: user `itemcatalog`, code + venv in `/opt/item-catalog`, SQLite in
  `/var/lib/item-catalog`, config in `/etc/item-catalog.env` (root 600, key
  generated on the server), gunicorn on 127.0.0.1:8001, nginx snippet
  `/etc/nginx/snippets/item-catalog.conf` included from the evanfalkenstine.net
  vhost (backup: `*.bak-item-catalog`).
- Verified from outside: both sites, `/privacy.html` and the static 404 page
  unchanged; app pages, static CSS, API, app 404s; `/ItemCatalog`,
  `/itemcatalog` and `www.` redirect to `https://evanfalkenstine.net/ItemCatalog/`;
  session cookie Secure + HttpOnly; demo sign-in over HTTPS redirected back
  to the `next` page with the prefix intact. Service uses ~130 MB.
- Over HTTPS, Flask-WTF also requires a same-site `Referer` on POSTs: curl
  without `-e` gets 400; browsers send it (`Referrer-Policy: same-origin`).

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
