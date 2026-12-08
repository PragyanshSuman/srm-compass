"""HTTP client for SRM Academia (a Zoho Creator portal).

Login is a two-step Zoho IAM flow done with plain HTTP, no browser:

1. GET the sign-in page            -> sets the `iamcsr` CSRF cookie
2. POST signin/v2/lookup/<email>   -> returns an `identifier` and `digest`
3. POST signin/v2/primary/<identifier>/password -> sets the session cookies

After that, Academia pages are fetched from
`/srm_university/academia-academic-services/page/<PageName>` with the
session cookies. The password is used only for step 3 and is never stored.
"""

from __future__ import annotations

import re
import time
from urllib.parse import quote

import httpx

from . import errors

BASE = "https://academia.srmist.edu.in"
PORTAL_ID = "10002227248"
IAM = f"{BASE}/accounts/p/40-{PORTAL_ID}"
SERVICE_URL = f"{BASE}/portal/academia-academic-services/redirectFromLogin"
SIGNIN_PAGE = (
    f"{BASE}/accounts/p/{PORTAL_ID}/signin?hide_fp=true&servicename=ZohoCreator"
    f"&service_language=en&dcc=true&serviceurl={quote(SERVICE_URL, safe='')}"
)
PAGE_URL = f"{BASE}/srm_university/academia-academic-services/page/{{name}}"
LOGOUT_URL = (
    f"{BASE}/accounts/p/{PORTAL_ID}/logout?servicename=ZohoCreator"
    f"&serviceurl={quote(BASE, safe='')}"
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
EMAIL_DOMAIN = "@srmist.edu.in"


def normalize_email(username: str) -> str:
    """Accept a NetID (`ab1234`) or a full email and return the full email."""
    username = username.strip().lower()
    if "@" not in username:
        username += EMAIL_DOMAIN
    return username


def _cli_time() -> str:
    return str(int(time.time() * 1000))


class AcademiaClient:
    """One client per logged-in student. Holds that student's cookies."""

    def __init__(
        self,
        cookies: dict[str, str] | None = None,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,  # for tests
    ):
        self._http = httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
        )
        for name, value in (cookies or {}).items():
            self._http.cookies.set(name, value, domain="academia.srmist.edu.in")

    async def __aenter__(self) -> "AcademiaClient":
        return self

    async def __aexit__(self, *exc) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._http.aclose()

    @property
    def cookies(self) -> dict[str, str]:
        return {c.name: c.value for c in self._http.cookies.jar}

    async def _request(self, method: str, url: str, **kw) -> httpx.Response:
        try:
            return await self._http.request(method, url, **kw)
        except httpx.TimeoutException as e:
            raise errors.AcademiaUnavailable("Academia took too long to respond") from e
        except httpx.HTTPError as e:
            raise errors.AcademiaUnavailable(f"Could not reach Academia: {e}") from e

    def _csrf_headers(self) -> dict[str, str]:
        csr = self._http.cookies.get("iamcsr")
        if not csr:
            raise errors.AcademiaUnavailable("Academia did not issue a CSRF cookie")
        return {
            "x-zcsrf-token": f"iamcsrcoo={csr}",
            "Origin": BASE,
            "Referer": SIGNIN_PAGE,
        }

    # ------------------------------------------------------------------ login

    async def login(self, username: str, password: str) -> None:
        email = normalize_email(username)
        r = await self._request("GET", SIGNIN_PAGE)
        if r.status_code >= 500:
            raise errors.AcademiaUnavailable("Academia sign-in page is down")

        identifier, digest = await self._lookup(email)
        await self._password(identifier, digest, password)

    async def _lookup(self, email: str) -> tuple[str, str]:
        r = await self._request(
            "POST",
            f"{IAM}/signin/v2/lookup/{quote(email)}",
            data={
                "mode": "primary",
                "cli_time": _cli_time(),
                "servicename": "ZohoCreator",
                "service_language": "en",
                "serviceurl": SERVICE_URL,
            },
            headers=self._csrf_headers(),
        )
        body = _json(r)
        lookup = body.get("lookup") or {}
        if body.get("status_code") == 201 and lookup.get("identifier"):
            return lookup["identifier"], lookup.get("digest", "")

        code = _first_error_code(body)
        msg = body.get("localized_message") or body.get("message") or "Account lookup failed"
        if code == "U401" or "not exist" in msg.lower():
            raise errors.AccountNotFound("No Academia account exists for this email")
        if code and code.startswith("HIP") or "captcha" in msg.lower():
            raise errors.CaptchaRequired(
                "Academia wants a captcha. Log in once at academia.srmist.edu.in, then try again."
            )
        raise errors.AcademiaError(msg)

    async def _password(self, identifier: str, digest: str, password: str) -> None:
        params = (
            f"digest={quote(digest)}&cli_time={_cli_time()}&servicename=ZohoCreator"
            f"&service_language=en&serviceurl={quote(SERVICE_URL, safe='')}"
        )
        r = await self._request(
            "POST",
            f"{IAM}/signin/v2/primary/{quote(identifier)}/password?{params}",
            json={"passwordauth": {"password": password}},
            headers={**self._csrf_headers(), "Content-Type": "application/json;charset=UTF-8"},
        )
        body = _json(r)
        auth = body.get("passwordauth") or {}
        redirect = str(auth.get("redirect_uri") or "")

        if "block-sessions" in redirect:
            raise errors.SessionLimitReached(
                "Your Academia account has reached its limit of active sessions. "
                "Terminate all sessions to continue signing in. This signs you out of "
                "Academia everywhere else.",
                cookies=self.cookies,
            )
        if body.get("status_code") == 201:
            if not self._has_session_cookie():
                raise errors.AcademiaError("Academia accepted the password but issued no session")
            return

        code = _first_error_code(body)
        msg = body.get("localized_message") or body.get("message") or "Login failed"
        if code and code.startswith("HIP") or "captcha" in msg.lower():
            raise errors.CaptchaRequired(
                "Academia wants a captcha. Log in once at academia.srmist.edu.in, then try again."
            )
        if code in ("IN102", "IN107", "IN108") or "password" in msg.lower():
            raise errors.InvalidCredentials(msg)
        raise errors.AcademiaError(msg)

    def _has_session_cookie(self) -> bool:
        return any(name.startswith(("_iamadt_client_", "_iambdt_client_")) for name in self.cookies)

    async def terminate_all_sessions(self) -> None:
        """Finish a sign-in that hit the concurrent-session limit, the way
        Academia's "Terminate All Sessions" button does: DELETE the blocking
        sessions, then follow `block-sessions/next` to complete the sign-in.
        Must be called on a client holding the cookies from SessionLimitReached."""
        csr = self._http.cookies.get("iamcsr")
        if not csr:
            raise errors.PendingLoginExpired("This sign-in attempt expired. Please log in again.")
        r = await self._request(
            "DELETE",
            f"{IAM}/webclient/v1/announcement/pre/blocksessions",
            content=b"",
            headers={
                "X-ZCSRF-TOKEN": f"iamcsrcoo={quote(csr, safe='')}",
                "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
                "Origin": BASE,
                "Referer": f"{IAM}/preannouncement/block-sessions",
            },
        )
        body = _json(r)
        if body.get("code") == "Z113":
            raise errors.PendingLoginExpired("This sign-in attempt expired. Please log in again.")
        if str(body.get("status_code")) != "204":
            msg = body.get("localized_message") or body.get("message") or "Academia could not end the other sessions"
            raise errors.AcademiaError(msg)

        r = await self._request("GET", f"{IAM}/preannouncement/block-sessions/next", follow_redirects=True)
        if not self._has_session_cookie():
            raise errors.AcademiaError(
                "Other sessions were ended, but Academia did not finish signing you in. Please log in again."
            )

    async def logout(self) -> None:
        """Best effort: end the Academia session so it doesn't count against the limit."""
        try:
            await self._http.get(LOGOUT_URL, timeout=10)
        except httpx.HTTPError:
            pass

    # ------------------------------------------------------------------ pages

    async def fetch_page(self, name: str) -> str:
        """Return the inner HTML of an Academia page, decoded from its JS wrapper."""
        r = await self._request(
            "GET",
            PAGE_URL.format(name=name),
            headers={"Referer": f"{BASE}/", "X-Requested-With": "XMLHttpRequest"},
        )
        if r.status_code in (301, 302, 303, 401) or "/signin" in r.headers.get("location", ""):
            raise errors.SessionExpired("Your Academia session has expired. Please log in again.")
        if r.status_code == 404:
            raise errors.PageNotFound(f"Academia page {name} does not exist")
        if r.status_code == 403:
            raise errors.PageInaccessible(f"Academia has turned off {name} for now")
        if r.status_code >= 400:
            raise errors.AcademiaUnavailable(f"Academia returned HTTP {r.status_code} for {name}")
        html = extract_page_html(r.text)
        if html is None:
            if "signin" in r.text[:5000].lower() and "<table" not in r.text:
                raise errors.SessionExpired("Your Academia session has expired. Please log in again.")
            html = r.text
        return html


# ---------------------------------------------------------------------- helpers

_SANITIZE_RE = re.compile(r"pageSanitizer\.sanitize\('((?:[^'\\]|\\.)*)'\)", re.S)
_ZML_RE = re.compile(r'zmlvalue="([^"]*)"', re.S)
_ESCAPE_RE = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|.)", re.S)
_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def decode_js_string(s: str) -> str:
    def repl(m: re.Match) -> str:
        tok = m.group(1)
        if tok[0] in "xu" and len(tok) > 1:
            return chr(int(tok[1:], 16))
        return _SIMPLE_ESCAPES.get(tok, tok)

    return _ESCAPE_RE.sub(repl, s)


def extract_page_html(raw: str) -> str | None:
    """Academia wraps page HTML in JS (`pageSanitizer.sanitize('...')`) or in an
    HTML-escaped `zmlvalue` attribute. Return the decoded HTML, or None."""
    import html as htmllib

    m = _SANITIZE_RE.search(raw)
    if m:
        return decode_js_string(m.group(1))
    m = _ZML_RE.search(raw)
    if m:
        return htmllib.unescape(m.group(1))
    return None


def _json(r: httpx.Response) -> dict:
    try:
        data = r.json()
        return data if isinstance(data, dict) else {}
    except ValueError:
        if r.status_code >= 500:
            raise errors.AcademiaUnavailable(f"Academia returned HTTP {r.status_code}")
        return {}


def _first_error_code(body: dict) -> str | None:
    errs = body.get("errors") or []
    if errs and isinstance(errs[0], dict):
        return errs[0].get("code")
    return None
