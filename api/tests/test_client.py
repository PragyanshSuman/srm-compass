"""AcademiaClient against a fake Academia (httpx.MockTransport), modelled on
the real responses seen from academia.srmist.edu.in."""

import asyncio
import json

import httpx
import pytest

from app.academia import errors
from app.academia.client import AcademiaClient

IAM = "/accounts/p/40-10002227248"


def fake_academia(*, password_ok=True, session_limit=False, delete_status="204"):
    calls: list[tuple[str, str]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        path = req.url.path
        calls.append((req.method, path))
        if path.endswith("/signin"):
            return httpx.Response(200, text="<html>signin</html>", headers={"set-cookie": "iamcsr=csr123; Path=/"})
        if "/signin/v2/lookup/" in path:
            assert req.headers["x-zcsrf-token"] == "iamcsrcoo=csr123"
            if "nobody" in path:
                return httpx.Response(200, json={"status_code": 400, "errors": [{"code": "U401"}], "localized_message": "This account does not exist."})
            return httpx.Response(200, json={"status_code": 201, "lookup": {"identifier": "ID1", "digest": "DG1"}})
        if path.endswith("/signin/v2/primary/ID1/password"):
            if json.loads(req.content)["passwordauth"]["password"] != "right":
                return httpx.Response(200, json={"status_code": 400, "errors": [{"code": "IN102"}], "localized_message": "Incorrect password. Please try again."})
            if session_limit:
                return httpx.Response(
                    200,
                    json={"status_code": 201, "passwordauth": {"redirect_uri": f"https://academia.srmist.edu.in{IAM}/preannouncement/block-sessions", "href": "x"}},
                    headers={"set-cookie": "_iamtt=tt; Path=/"},
                )
            return httpx.Response(200, json={"status_code": 201, "passwordauth": {"code": "SIGNIN_SUCCESS"}},
                                  headers={"set-cookie": "_iamadt_client_10002227248=adt; Path=/"})
        if path == f"{IAM}/webclient/v1/announcement/pre/blocksessions":
            assert req.method == "DELETE"
            assert req.headers["x-zcsrf-token"] == "iamcsrcoo=csr123"
            assert "_iamtt=tt" in req.headers.get("cookie", "")
            return httpx.Response(200, json={"status_code": delete_status} if delete_status != "Z113" else {"code": "Z113"})
        if path == f"{IAM}/preannouncement/block-sessions/next":
            return httpx.Response(302, headers={"location": "https://academia.srmist.edu.in/portal/x",
                                                "set-cookie": "_iamadt_client_10002227248=adt2; Path=/"})
        if path == "/portal/x":
            return httpx.Response(200, text="<html>portal</html>")
        return httpx.Response(404)

    return httpx.MockTransport(handler), calls


def run(coro):
    return asyncio.run(coro)


def test_login_success():
    transport, _ = fake_academia()

    async def go():
        async with AcademiaClient(transport=transport) as c:
            await c.login("ab1234", "right")
            return c.cookies

    assert run(go())["_iamadt_client_10002227248"] == "adt"


@pytest.mark.parametrize("user,pw,exc", [
    ("nobody", "right", errors.AccountNotFound),
    ("ab1234", "wrong", errors.InvalidCredentials),
])
def test_login_errors(user, pw, exc):
    transport, _ = fake_academia()

    async def go():
        async with AcademiaClient(transport=transport) as c:
            await c.login(user, pw)

    with pytest.raises(exc):
        run(go())


def test_session_limit_then_terminate():
    transport, calls = fake_academia(session_limit=True)

    async def go():
        async with AcademiaClient(transport=transport) as c:
            with pytest.raises(errors.SessionLimitReached) as ei:
                await c.login("ab1234", "right")
            pending = ei.value.cookies
        assert {"iamcsr", "_iamtt"} <= set(pending)
        # Later request, new client restored from the pending cookies.
        async with AcademiaClient(pending, transport=transport) as c:
            await c.terminate_all_sessions()
            return c.cookies

    cookies = run(go())
    assert cookies["_iamadt_client_10002227248"] == "adt2"
    assert ("DELETE", f"{IAM}/webclient/v1/announcement/pre/blocksessions") in calls


@pytest.mark.parametrize("status,exc", [("Z113", errors.PendingLoginExpired), ("500", errors.AcademiaError)])
def test_terminate_failures(status, exc):
    transport, _ = fake_academia(session_limit=True, delete_status=status)

    async def go():
        async with AcademiaClient({"iamcsr": "csr123", "_iamtt": "tt"}, transport=transport) as c:
            await c.terminate_all_sessions()

    with pytest.raises(exc):
        run(go())
