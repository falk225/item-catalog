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
