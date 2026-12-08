"""Errors raised while talking to SRM Academia.

Each error carries a stable `code` the frontend can branch on and an HTTP
status the API layer returns.
"""


class AcademiaError(Exception):
    code = "academia_error"
    status = 502

    def __init__(self, message: str = "Academia request failed", **extra):
        super().__init__(message)
        self.message = message
        # Extra fields returned to the client alongside code/message.
        self.extra: dict = extra


class AccountNotFound(AcademiaError):
    code = "academia_account_not_found"
    status = 404


class InvalidCredentials(AcademiaError):
    code = "academia_credentials_rejected"
    status = 401


class CaptchaRequired(AcademiaError):
    """Zoho asks for a captcha after repeated failed attempts."""

    code = "academia_captcha_required"
    status = 429


class SessionLimitReached(AcademiaError):
    """The account already has the maximum number of active Academia sessions.
    `cookies` holds the half-finished sign-in, so the user can choose to
    terminate the other sessions and continue (see AcademiaClient.terminate_all_sessions)."""

    code = "academia_session_limit"
    status = 409

    def __init__(self, message: str, cookies: dict[str, str] | None = None, **extra):
        super().__init__(message, **extra)
        self.cookies = cookies or {}


class PendingLoginExpired(AcademiaError):
    code = "academia_pending_login_expired"
    status = 410


class PageInaccessible(AcademiaError):
    """Academia's admins have switched this page off ("Page inaccessible")."""

    code = "academia_page_inaccessible"
    status = 503


class PageNotFound(AcademiaError):
    code = "academia_page_not_found"
    status = 404


class SessionExpired(AcademiaError):
    code = "academia_session_expired"
    status = 401


class AcademiaUnavailable(AcademiaError):
    code = "academia_unavailable"
    status = 503
