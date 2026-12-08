from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .. import demo
from ..academia import errors
from ..academia.client import AcademiaClient, normalize_email
from ..config import settings
from ..deps import COOKIE_NAME, current_session
from ..store import Session, login_limiter, pending_logins, sessions

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginBody(BaseModel):
    username: str = Field(min_length=2, max_length=120, description="NetID or SRM email")
    password: str = Field(min_length=1, max_length=200)


def _start_session(net_id: str, cookies: dict[str, str], request: Request, response: Response) -> dict:
    token = sessions.create(net_id, cookies, device=request.headers.get("user-agent", ""))
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_days * 86400,
        path="/",
    )
    # The token is also returned so mobile apps can send it as a Bearer header.
    return {"ok": True, "netId": net_id, "token": token}


def _check_rate(request: Request, *keys: str) -> None:
    ip = request.client.host if request.client else "?"
    if not all(login_limiter.allow(k) for k in (f"ip:{ip}", *keys)):
        raise HTTPException(
            429, {"code": "rate_limited", "message": "Too many login attempts. Wait a minute."}
        )


@router.post("/login")
async def login(body: LoginBody, request: Request, response: Response):
    email = normalize_email(body.username)
    _check_rate(request, f"user:{email}")

    net_id = email.split("@")[0]
    if settings.demo_mode and net_id == demo.DEMO_NET_ID:
        cookies: dict[str, str] = {}
    else:
        async with AcademiaClient() as client:
            try:
                await client.login(email, body.password)  # other AcademiaErrors -> handled in main
            except errors.SessionLimitReached as e:
                # Let the student decide whether to end their other Academia sessions.
                e.extra["pendingId"] = pending_logins.add(net_id, e.cookies)
                raise
            cookies = client.cookies

    return _start_session(net_id, cookies, request, response)


class TerminateBody(BaseModel):
    pendingId: str = Field(min_length=10, max_length=100)


@router.post("/terminate-sessions")
async def terminate_sessions(body: TerminateBody, request: Request, response: Response):
    """Same as Academia's "Terminate All Sessions" button: ends every other
    Academia session for this account and completes the pending sign-in."""
    _check_rate(request)
    pending = pending_logins.pop(body.pendingId)
    if pending is None:
        raise errors.PendingLoginExpired("This sign-in attempt expired. Please log in again.")
    net_id, cookies = pending
    async with AcademiaClient(cookies) as client:
        await client.terminate_all_sessions()
        cookies = client.cookies
    return _start_session(net_id, cookies, request, response)


@router.post("/logout")
async def logout(response: Response, session: Session = Depends(current_session)):
    if session.cookies:
        async with AcademiaClient(session.cookies) as client:
            await client.logout()
    sessions.delete_id(session.id)
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
async def me(session: Session = Depends(current_session)):
    return {"netId": session.net_id, "createdAt": session.created_at}


# ---- sessions (devices) -------------------------------------------------------

sessions_router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@sessions_router.get("")
async def list_sessions(session: Session = Depends(current_session)):
    items = sessions.list_for(session.net_id)
    for s in items:
        s["current"] = session.id.startswith(s["id"])
    return {"sessions": items}


@sessions_router.delete("/{sid}")
async def revoke_session(sid: str, session: Session = Depends(current_session)):
    if len(sid) < 8 or not sessions.delete_by_prefix(session.net_id, sid):
        raise HTTPException(404, {"code": "not_found", "message": "Session not found"})
    return {"ok": True}

