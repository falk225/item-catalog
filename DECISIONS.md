# Decisions

Sequential, never deleted. A reversal is a new entry referencing the old one.

## D001: Fresh repo, not a rewrite of the old one (2026-12-11)

The 2018 repo's history contains a Google OAuth client file (2018-12-15 to
2018-12-21), database passwords and a cookie-signing key; the passwords and key
are also in its final tree. The OAuth client has been deleted in Google Cloud,
and nothing the passwords protect is still running. Rewriting that history
(filter-repo + force-push) would still leave old commits reachable by SHA on
GitHub, and would have to chase every file that ever held a credential. A
fresh repo carries no history at all. The 2018 code is kept in `legacy/` as a
single fresh copy with credentials replaced; a script checked that none of
the credential values from the old history appear anywhere in this tree.

## D002: Flask 3, not FastAPI (2026-12-11)

The point of the project is a like-for-like "2018 vs 2026" comparison. Same
framework keeps the comparison about practice (secrets, auth, tests,
migrations) rather than about switching frameworks.

## D003: SQLite in production, Postgres optional (2026-12-11)

The intended host is the existing small Lightsail box (~900 MB RAM, about half
free), which serves static sites and has no database server. SQLite needs no
extra service and is ample for a demo catalog. `DATABASE_URL` accepts Postgres,
and migrations use batch mode so they work on both.

## D004: Demo accounts are per visitor and expire (2026-12-11)

A shared demo login on a public site lets one visitor delete what another
made, including the seeded catalog. Instead, each demo sign-in creates its own
account (`is_demo`), the seeded data belongs to a separate curator account
nobody can sign in as, and `flask prune-demo` (hourly timer) deletes demo
accounts older than a day, along with everything they created.

## D005: Only a category's owner adds items to it (2026-12-11)

Kept from the 2018 app. It keeps ownership simple: everything in a category
belongs to one person, so deleting a category never deletes someone else's
items.

## D006: Bootstrap 5, served by the app itself (2026-12-11)

The first cut of the rebuild dropped Bootstrap for one hand-written
stylesheet and no JavaScript. That choice was never put to Evan, and it lost
what made the 2018 app pleasant to use: colors, hover feedback and
collapsible cards. Evan chose Bootstrap 5.

It is vendored, not loaded from a CDN: `static/vendor/bootstrap/` holds the
unmodified 5.3.9 `bootstrap.min.css` and `bootstrap.bundle.min.js` from the
npm tarball, checked against the registry's sha512 before copying. A CDN would
mean loosening the `'self'`-only Content-Security-Policy and would make the
privacy page's "no third-party scripts" untrue. No jQuery: Bootstrap 5 doesn't
need it. Pages use no inline `<script>` or `style=` (the CSP blocks both, and a
test checks that every script and stylesheet is local). Light/dark follows the
OS via `static/js/theme.js`.

Cards now open on click, not on hover as in 2018, because hover doesn't exist
on touch screens; hover only highlights. To upgrade, replace the two files from
a newer npm tarball after checking its integrity hash.
