"""API tests with Academia mocked out."""

import os
import tempfile

os.environ.setdefault("API_DATA_DIR", tempfile.mkdtemp())

from fastapi.testclient import TestClient  # noqa: E402

from app.academia import errors  # noqa: E402
from app.academia.client import AcademiaClient  # noqa: E402
from app.main import app  # noqa: E402
from tests.test_parsers import ATTENDANCE_PAGE, COURSES_PAGE, PLANNER_PAGE, UNIFIED_PAGE  # noqa: E402

from app.student import planner_page_name, today_ist  # noqa: E402

PAGES = {
    "My_Attendance": ATTENDANCE_PAGE,
    "My_Time_Table_2023_24": COURSES_PAGE,
    "Unified_Time_Table_2025_batch_2": UNIFIED_PAGE,
    planner_page_name(today_ist()): PLANNER_PAGE,
}


def fake_academia(monkeypatch, password_ok=True, turned_off=()):
    async def login(self, username, password):
        if not password_ok:
            raise errors.InvalidCredentials("Incorrect password. Please try again.")
        self._http.cookies.set("_iamadt_client_10002227248", "x", domain="academia.srmist.edu.in")

    async def fetch_page(self, name):
        if name in turned_off:
            raise errors.PageInaccessible(f"{name} is off")
        if name not in PAGES:
            raise errors.PageNotFound(f"no page {name}")
        return PAGES[name]

    async def logout(self):
        pass

    monkeypatch.setattr(AcademiaClient, "login", login)
    monkeypatch.setattr(AcademiaClient, "fetch_page", fetch_page)
    monkeypatch.setattr(AcademiaClient, "logout", logout)


def test_requires_login():
    c = TestClient(app)
    r = c.get("/api/student/snapshot")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "session_required"


def test_bad_password(monkeypatch):
    fake_academia(monkeypatch, password_ok=False)
    r = TestClient(app).post("/api/auth/login", json={"username": "zz9999", "password": "nope"})
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "academia_credentials_rejected"


def test_login_snapshot_logout(monkeypatch):
    fake_academia(monkeypatch)
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"username": "ab1234", "password": "pw"})
    assert r.status_code == 200, r.text
    assert r.json()["netId"] == "ab1234"
    assert "srm_session" in c.cookies

    snap = c.get("/api/student/snapshot").json()
    assert snap["profile"]["batch"] == "2"
    assert snap["attendance"][0]["canSkip"] == 5
    assert snap["attendanceSummary"]["below"] == 1
    assert snap["timetable"]["days"]["1"][0]["course"]["code"] == "21CSC406J"
    assert snap["sources"]["unified"] == "Unified_Time_Table_2025_batch_2"
    assert snap["marks"][0]["title"] == "Neural Networks"

    # Bearer token works too (for the mobile app).
    token = r.json()["token"]
    assert TestClient(app).get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    ).json()["netId"] == "ab1234"

    devices = c.get("/api/sessions").json()["sessions"]
    assert any(d["current"] for d in devices)

    assert c.post("/api/auth/logout").status_code == 200
    assert TestClient(app).get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    ).status_code == 401


def test_chat_without_key(monkeypatch):
    fake_academia(monkeypatch)
    from app import chat
    from app.config import settings

    monkeypatch.setattr(chat, "settings", settings.__class__(**{**settings.__dict__, "chat_api_key": None}))
    c = TestClient(app)
    c.post("/api/auth/login", json={"username": "ab1234", "password": "pw"})
    r = c.post("/api/student/chat", json={"message": "how is my attendance?"})
    assert r.status_code == 503
    assert r.json()["error"]["code"] == "chat_unavailable"


def test_demo_login(monkeypatch):
    from app import demo, student
    from app.routes import auth as auth_routes
    from app.config import settings

    demo_settings = settings.__class__(**{**settings.__dict__, "demo_mode": True})
    monkeypatch.setattr(auth_routes, "settings", demo_settings)
    monkeypatch.setattr(student, "settings", demo_settings)

    c = TestClient(app)
    assert c.post("/api/auth/login", json={"username": demo.DEMO_NET_ID, "password": "x"}).status_code == 200
    snap = c.get("/api/student/snapshot").json()
    assert len(snap["attendance"]) == 6
    assert snap["profile"]["name"] == "DEMO STUDENT"
    assert set(snap["timetable"]["days"]) == {"1", "2", "3", "4", "5"}
    assert len(snap["planner"]) > 60
    ml_lab = [p for p in snap["timetable"]["days"]["5"] if p["course"] and p["course"]["type"] == "Practical"]
    assert [p["slot"] for p in ml_lab] == ["P37", "P38"]
    assert c.post("/api/auth/logout").status_code == 200


def test_session_limit_flow(monkeypatch):
    async def login(self, username, password):
        raise errors.SessionLimitReached("limit", cookies={"iamcsr": "c", "_iamtt": "t"})

    async def terminate(self):
        assert self.cookies.get("_iamtt") == "t"  # restored from the pending sign-in
        self._http.cookies.set("_iamadt_client_10002227248", "ok", domain="academia.srmist.edu.in")

    monkeypatch.setattr(AcademiaClient, "login", login)
    monkeypatch.setattr(AcademiaClient, "terminate_all_sessions", terminate)
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"username": "cd5678", "password": "pw"})
    assert r.status_code == 409
    err = r.json()["error"]
    assert err["code"] == "academia_session_limit" and err["pendingId"]

    r = c.post("/api/auth/terminate-sessions", json={"pendingId": err["pendingId"]})
    assert r.status_code == 200, r.text
    assert r.json()["netId"] == "cd5678"
    assert c.get("/api/auth/me").json()["netId"] == "cd5678"

    # A pending sign-in can only be used once.
    r = c.post("/api/auth/terminate-sessions", json={"pendingId": err["pendingId"]})
    assert r.status_code == 410
    assert r.json()["error"]["code"] == "academia_pending_login_expired"


def test_attendance_turned_off(monkeypatch):
    """SRM sometimes switches My_Attendance off; everything else still loads."""
    fake_academia(monkeypatch, turned_off=("My_Attendance",))
    c = TestClient(app)
    c.post("/api/auth/login", json={"username": "ef9012", "password": "pw"})
    r = c.get("/api/student/snapshot")
    assert r.status_code == 200, r.text
    snap = r.json()
    assert snap["unavailable"] == ["attendance"]
    assert snap["attendance"] == [] and snap["marks"] == []
    assert snap["profile"]["batch"] == "2"  # from the course page
    assert snap["timetable"]["days"]["1"][0]["course"]["code"] == "21CSC406J"


def test_snapshot_extras(monkeypatch):
    from app import demo, student
    from app.routes import auth as auth_routes
    from app.config import settings

    s2 = settings.__class__(**{**settings.__dict__, "demo_mode": True})
    monkeypatch.setattr(auth_routes, "settings", s2)
    monkeypatch.setattr(student, "settings", s2)
    c = TestClient(app)
    c.post("/api/auth/login", json={"username": demo.DEMO_NET_ID, "password": "x"})
    snap = c.get("/api/student/snapshot?refresh=true").json()
    assert snap["profile"]["term"] == "AY 2026-27 ODD"
    assert [a["role"] for a in snap["advisors"]] == ["Faculty Advisor", "Academic Advisor"]
    assert snap["credits"]["courses"] == 5 and snap["credits"]["total"] == 16
    assert snap["semester"]["workingDays"] > 0 and 0 <= snap["semester"]["percent"] <= 100
    assert snap["nextDay"]["dayOrder"] in range(1, 6)
    afternoon = [h for h in snap["timetable"]["hours"] if h["from"] == "01:25"]
    assert afternoon[0]["start"] == "13:25"
