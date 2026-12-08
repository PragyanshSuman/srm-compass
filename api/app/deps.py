from __future__ import annotations

from fastapi import Cookie, Header, HTTPException

from .store import Session, sessions

COOKIE_NAME = "srm_session"


def token_from(authorization: str | None, cookie: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return cookie


def current_session(
    authorization: str | None = Header(default=None),
    srm_session: str | None = Cookie(default=None),
) -> Session:
    """Accepts the session as an httpOnly cookie (web) or a Bearer token (mobile)."""
    token = token_from(authorization, srm_session)
    session = sessions.get(token) if token else None
    if session is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "session_required", "message": "Please log in."},
        )
    return session
