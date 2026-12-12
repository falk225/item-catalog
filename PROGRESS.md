# Progress

**Last updated:** 2026-12-11 (session wrap: redesign live, portfolio card refreshed)

## Next

- [x] Linked from the portfolio site: card + write-up at
      https://evanfalkenstine.net/projects/item-catalog/; image and copy
      refreshed for the redesign (portfolio `f9be4ad`).
- [ ] Screenshots in this README (the portfolio's capture script,
      `portfolio/media-src/itemcatalog-shot.mjs`, can produce them).
- [ ] Optional, Evan: delete the old private GitHub repo `falk225/ItemCatalog`
      and the old server's Lightsail snapshot (holds the 2019 DB).
- [ ] Decide whether to record D008–D010 (see session notes): no email
      collected; mount at `/ItemCatalog` on one canonical host; commits use the
      GitHub no-reply address.

## 2026-12-11: UI polish, 2018 effects restored

- Evan: the plain Bootstrap version was "pretty ugly", and asked whether all the
  2018 effects were back. They weren't: hover-to-open, icons and input
  placeholders were missing. All three restored (D007).
- Indigo theme over Bootstrap variables (light + dark), gradient navbar, user
  dropdown (account / privacy / sign out), centered hero banners with stats,
  accordion cards with a colored icon tile per category (`ui.py` picks the
  icon from the name, the color from the id), item chips, icons on buttons,
  styled sign-in / delete / 404 pages.
- Bootstrap Icons 1.13.2 vendored (sha512 checked against npm).
- 42 tests. Playwright check (light, dark, mobile): hover opens after 180 ms, a
  quick pass doesn't, click and tap work, dropdown opens, icon font loads, no
  console errors or CSP violations.
- Deployed `f84df20`; read-only Playwright check on the live site (hover-open,
  icon font on every page, no errors; CSP header unchanged). Evan: "looks good".
- Portfolio card refreshed: home page with a card hover-opened, Bootstrap in the
  stack, 42 tests.
- Note: in auto mode `deploy/deploy.sh` is blocked by the safety classifier on
  every run; Evan approves each run explicitly.
- Live-site checks should stay read-only: demo-created categories are public
  until the hourly prune removes them (after a day). Full interactive checks
  run against a local throwaway DB instead.

## 2026-12-11: Bootstrap 5 restored

- Evan asked where the 2018 app's Bootstrap look went (colors, hover, collapse).
  The rebuild had dropped it without asking him; he chose Bootstrap 5 (D006).
- Bootstrap 5.3.9 vendored under `static/vendor/bootstrap/` (sha512 checked
  against npm). Categories and items are accordions again, flashes are
  dismissible alerts, forms show Bootstrap validation, light/dark follows the OS.
- CSP unchanged (`'self'` only); new test checks all scripts/styles are local and
  no inline `style=`. 40 tests. Browser check (Playwright, desktop light + mobile
  dark): accordion opens/closes, alert dismisses, 0 console errors or CSP
  violations.

## 2026-12-11: public on GitHub

- Old repo `falk225/ItemCatalog` made private (verified anonymously: repo
  page, old commit by SHA and API all 404).
- New public repo https://github.com/falk225/item-catalog (remote `github`;
  `origin` stays the NAS). First Actions run green: ruff, format, mypy,
  39 tests, 94% coverage.
- GitHub blocks pushes exposing Evan's email, so the 5 commits were rewritten
  to the no-reply address (content unchanged; NAS force-updated with lease).
  This repo's `user.email` is set to the no-reply address.
- Pushing needs `gh` credentials: `git -c credential.helper='!gh auth git-credential' push github main`
  (token has the `workflow` scope, required for `.github/workflows`).

## 2026-12-11: Google sign-in live; privacy page; no email

- OAuth client in the existing 2018 `ItemCatalog` Cloud project (old
  credentials all deleted first). Consent screen: External, In production,
  scopes `openid` + `userinfo.profile` only, privacy policy
  `https://evanfalkenstine.net/ItemCatalog/privacy`, redirect URI
  `https://evanfalkenstine.net/ItemCatalog/auth/google/callback`.
- Client ID/secret entered by Evan directly into `/etc/item-catalog.env`
  (never in a session). Verified: values present (lengths only), redirect
  to Google carries the right callback, scope, state and nonce; Evan signed
  in with Google successfully; no errors in the service log.
- Scope cut to `openid profile`; `users.email` dropped (migration
  `38e0a25c54ba`). Added `/privacy` and `/auth/account` (self-service delete).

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
