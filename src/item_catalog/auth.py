"""Sign-in: Google (OpenID Connect via Authlib) and an optional demo login."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any, cast
from urllib.parse import urlsplit

from authlib.integrations.base_client.errors import OAuthError
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.wrappers import Response

from .extensions import db, oauth
from .forms import ConfirmForm
from .models import User

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.before_app_request
def load_current_user() -> None:
    user_id = session.get("user_id")
    g.user = db.session.get(User, user_id) if user_id is not None else None


def login_required[F: Callable[..., Any]](view: F) -> F:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if g.user is None:
            flash("Sign in to make changes.")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return cast(F, wrapped)


def safe_next(target: str | None) -> str:
    """Turn ?next= into a redirect URL inside this app, so it can't be an open redirect.

    ``target`` is an app-relative path (``request.full_path``, which excludes any
    mount prefix such as /catalog); the prefix is added back here.
    """
    if not target:
        return url_for("catalog.index")
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or not target.startswith("/") or target.startswith("//"):
        return url_for("catalog.index")
    return request.script_root + target.rstrip("?")


def google_enabled() -> bool:
    return bool(current_app.config.get("GOOGLE_CLIENT_ID"))


def _sign_in(user: User) -> None:
    # Start a fresh session so nothing from before sign-in carries over.
    session.clear()
    session["user_id"] = user.id
    session.permanent = True


@bp.get("/login")
def login() -> str | Response:
    if g.user is not None:
        return redirect(url_for("catalog.index"))
    session["next"] = request.args.get("next")
    return render_template(
        "login.html",
        google_enabled=google_enabled(),
        demo_enabled=current_app.config["DEMO_LOGIN_ENABLED"],
        form=ConfirmForm(),
    )


@bp.get("/google")
def google_start() -> Response:
    if not google_enabled():
        abort(404)
    redirect_uri = url_for("auth.google_callback", _external=True)
    return cast(Response, oauth.google.authorize_redirect(redirect_uri))


@bp.get("/google/callback")
def google_callback() -> Response:
    if not google_enabled():
        abort(404)
    try:
        # Exchanges the code, then validates the ID token (signature, audience,
        # issuer, expiry, nonce). Authlib also checks the state parameter.
        token = oauth.google.authorize_access_token()
    except OAuthError as exc:
        current_app.logger.warning("Google sign-in failed: %s", exc.error)
        flash("Google sign-in failed. Please try again.")
        return redirect(url_for("auth.login"))

    info = token.get("userinfo") or {}
    sub = info.get("sub")
    if not sub:
        flash("Google sign-in failed. Please try again.")
        return redirect(url_for("auth.login"))

    user = db.session.execute(db.select(User).filter_by(google_sub=sub)).scalar_one_or_none()
    if user is None:
        user = User(google_sub=sub, name=info.get("name") or "Google user")
        db.session.add(user)
    # Keep the display name current; it's shown as the owner of what you create.
    user.name = info.get("name") or user.name
    db.session.commit()

    next_url = safe_next(session.get("next"))
    _sign_in(user)
    flash(f"Signed in as {user.name}.")
    return redirect(next_url)


@bp.post("/demo")
def demo_login() -> Response:
    if not current_app.config["DEMO_LOGIN_ENABLED"]:
        abort(404)
    if not ConfirmForm().validate_on_submit():
        abort(400)
    # Each visitor gets their own throwaway account, so one visitor can't
    # edit or delete another's work. `flask prune-demo` removes old ones.
    user = User(name="Demo visitor", is_demo=True)
    db.session.add(user)
    db.session.flush()
    user.name = f"Demo visitor {user.id}"
    db.session.commit()

    next_url = safe_next(session.get("next"))
    _sign_in(user)
    flash(f"Signed in as {user.name}. Demo accounts are removed after a day.")
    return redirect(next_url)


@bp.post("/logout")
def logout() -> Response:
    if not ConfirmForm().validate_on_submit():
        abort(400)
    was_signed_in = g.user is not None
    session.clear()
    flash("Signed out." if was_signed_in else "You were not signed in.")
    return redirect(url_for("catalog.index"))


@bp.route("/account", methods=["GET", "POST"])
@login_required
def account() -> str | Response:
    """Show what we hold about you, and let you delete it all."""
    form = ConfirmForm()
    if form.validate_on_submit():
        user = g.user
        # Cascades to the user's categories and items (see models.User).
        db.session.delete(user)
        db.session.commit()
        session.clear()
        flash("Your account and everything you created have been deleted.")
        return redirect(url_for("catalog.index"))
    return render_template("account.html", form=form)
