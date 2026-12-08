"""Fetch a student's pages from Academia and assemble one snapshot."""

from __future__ import annotations

import asyncio
import logging
import math
import re
from datetime import date, datetime, timedelta, timezone

from . import demo
from .academia import errors, parsers
from .academia.client import AcademiaClient
from .config import settings
from .store import Session, cache, sessions

log = logging.getLogger(__name__)
IST = timezone(timedelta(hours=5, minutes=30))

# Page names that worked, so later fetches skip candidates that 404.
_resolved: dict[str, str] = {}


def today_ist() -> date:
    return datetime.now(IST).date()


def planner_page_name(today: date) -> str:
    """Odd semester runs Jul-Dec (`Academic_Planner_2026_27_ODD`), even runs Jan-Jun."""
    start = today.year if today.month >= 7 else today.year - 1
    term = "ODD" if today.month >= 7 else "EVEN"
    return f"Academic_Planner_{start}_{str(start + 1)[-2:]}_{term}"


def unified_candidates(batch: str, today: date) -> list[str]:
    """Academia's unified timetable page names are case-sensitive and not
    consistent (`..._2025_Batch_1` but `..._2025_batch_2`), so try variants."""
    years = [today.year, today.year - 1, today.year - 2]
    return [f"Unified_Time_Table_{y}_{b}atch_{batch}" for y in years for b in ("B", "b")]


async def _first_page(client: AcademiaClient, key: str, names: list[str]) -> tuple[str, str]:
    """Fetch the first page in `names` that exists. Raises the last error."""
    if key in _resolved and _resolved[key] in names:
        names = [_resolved[key]] + [n for n in names if n != _resolved[key]]
    last: Exception = errors.PageNotFound(f"None of {names} exist")
    for name in names:
        try:
            html = await client.fetch_page(name)
        except errors.PageNotFound as e:
            last = e
            continue
        _resolved[key] = name
        return name, html
    raise last


def attendance_margin(present: int, conducted: int, minimum: float) -> dict:
    """Classes you can still miss while staying at `minimum`%, or classes you
    must attend in a row to get back to it."""
    ratio = minimum / 100
    if conducted == 0:
        return {"canSkip": 0, "mustAttend": 0}
    if present / conducted >= ratio:
        return {"canSkip": max(math.floor(present / ratio - conducted), 0), "mustAttend": 0}
    return {"canSkip": 0, "mustAttend": math.ceil((ratio * conducted - present) / (1 - ratio))}


def to24(t: str) -> str:
    """Academia prints 12-hour times without AM/PM ("01:20"). Classes run
    08:00-18:10, so any hour below 8 is afternoon."""
    m = re.match(r"^(\d{1,2}):(\d{2})", t.strip())
    if not m:
        return ""
    h = int(m.group(1))
    if h < 8:
        h += 12
    return f"{h:02d}:{m.group(2)}"


def build_timetable(courses: list[dict], unified: dict) -> dict:
    """Map the batch-wide slot grid onto the student's own courses."""
    by_slot: dict[str, dict] = {}
    for c in courses:
        for s in c["slots"]:
            by_slot.setdefault(s, c)
    days = {}
    for day_order, cells in sorted(unified.get("days", {}).items()):
        periods = []
        for i, cand in enumerate(cells):
            course = next((by_slot[s] for s in cand if s in by_slot), None)
            hour = unified["hours"][i] if i < len(unified["hours"]) else {"hour": i + 1, "from": "", "to": ""}
            periods.append(
                {
                    **hour,
                    "start": to24(hour["from"]),
                    "end": to24(hour["to"]),
                    "slot": "/".join(cand),
                    "course": None
                    if course is None
                    else {
                        "code": course["code"],
                        "title": course["title"],
                        "room": course["room"],
                        "faculty": course["faculty"],
                        "type": course["type"] or course["category"],
                    },
                }
            )
        days[str(day_order)] = periods
    hours = [{**h, "start": to24(h["from"]), "end": to24(h["to"])} for h in unified.get("hours", [])]
    return {"hours": hours, "days": days}


OPTIONAL = (errors.PageInaccessible, errors.PageNotFound, errors.AcademiaUnavailable)


async def _fetch_pages(session: Session) -> tuple[dict[str, str], dict[str, str | None], list[str]]:
    """Fetch the Academia pages a snapshot is built from. Returns the pages,
    the page names used, and which parts are unavailable (e.g. SRM has turned
    the attendance page off). Only a missing course list is fatal."""
    today = today_ist()
    if settings.demo_mode and session.net_id == demo.DEMO_NET_ID:
        names = {k: "demo" for k in ("attendance", "courses", "unified", "planner")}
        return demo.pages(today), names, []

    pages = {"attendance": "", "courses": "", "unified": "", "planner": ""}
    names: dict[str, str | None] = {k: None for k in pages}
    unavailable: list[str] = []

    async with AcademiaClient(session.cookies) as client:
        att, courses = await asyncio.gather(
            client.fetch_page(settings.page_attendance),
            _first_page(client, "courses", [settings.page_courses or "My_Time_Table_2023_24"]),
            return_exceptions=True,
        )
        for r in (att, courses):
            if isinstance(r, errors.SessionExpired):
                raise r
        if isinstance(courses, Exception):
            raise courses
        names["courses"], pages["courses"] = courses
        if isinstance(att, str):
            names["attendance"], pages["attendance"] = settings.page_attendance, att
        elif isinstance(att, OPTIONAL):
            log.info("attendance unavailable: %s", att)
            unavailable.append("attendance")
        else:
            raise att

        profile = parsers.parse_profile(pages["courses"])
        batch = re.sub(r"\D", "", profile.get("batch", "")) or "1"
        unified_names = (
            [settings.page_unified.format(batch=batch)] if settings.page_unified
            else unified_candidates(batch, today)
        )
        planner_names = [settings.page_planner or planner_page_name(today)]
        results = await asyncio.gather(
            _first_page(client, f"unified_{batch}", unified_names),
            _first_page(client, "planner", planner_names),
            return_exceptions=True,
        )
        for key, r in zip(("unified", "planner"), results):
            if isinstance(r, errors.SessionExpired):
                raise r
            if isinstance(r, OPTIONAL):
                log.info("%s unavailable: %s", key, r)
                unavailable.append(key)
            elif isinstance(r, Exception):
                raise r
            else:
                names[key], pages[key] = r
        new_cookies = client.cookies

    sessions.touch(session.id, new_cookies)
    return pages, names, unavailable


async def fetch_snapshot(session: Session) -> dict:
    pages, sources, unavailable = await _fetch_pages(session)
    profile = {
        **parsers.parse_profile(pages["courses"]),
        **parsers.parse_profile(pages["attendance"]),
        **parsers.parse_course_page_meta(pages["courses"]),
    }
    advisors = parsers.parse_advisors(pages["courses"])
    attendance = parsers.parse_attendance(pages["attendance"])
    marks = parsers.parse_marks(pages["attendance"])
    courses = parsers.parse_courses(pages["courses"])
    unified = parsers.parse_unified_timetable(pages["unified"]) if pages["unified"] else {}
    planner = parsers.parse_planner(pages["planner"]) if pages["planner"] else []
    term = annotate_planner(planner, profile, today_ist())

    titles = {c["code"]: c["title"] for c in courses}
    credits = {c["code"]: c["credit"] for c in courses}
    for a in attendance:
        a.update(attendance_margin(a["present"], a["conducted"], settings.min_attendance))
        a["title"] = a["title"] or titles.get(a["code"], "")
    for m in marks:
        m["title"] = titles.get(m["code"]) or next(
            (a["title"] for a in attendance if a["code"] == m["code"]), ""
        )
        m["credit"] = credits.get(m["code"])

    total_c = sum(a["conducted"] for a in attendance)
    total_p = sum(a["present"] for a in attendance)
    timetable = build_timetable(courses, unified) if unified else {"hours": [], "days": {}}

    return {
        "fetchedAt": datetime.now(IST).isoformat(),
        "netId": session.net_id,
        "profile": profile,
        "attendance": attendance,
        "attendanceSummary": {
            "conducted": total_c,
            "present": total_p,
            "percent": round(total_p * 100 / total_c, 2) if total_c else 0.0,
            "minimum": settings.min_attendance,
            "below": sum(1 for a in attendance if a["percent"] < settings.min_attendance),
        },
        "marks": marks,
        "courses": courses,
        "credits": _credit_summary(courses),
        "advisors": advisors,
        "timetable": timetable,
        "planner": planner,
        "term": term,
        "sources": sources,
        # Parts Academia isn't serving right now, e.g. ["attendance"].
        "unavailable": unavailable,
    }


def _credit_summary(courses: list[dict]) -> dict:
    """Theory and lab rows of one course share a code; count its credits once."""
    seen: dict[str, float] = {}
    for c in courses:
        if c["credit"] is not None:
            seen.setdefault(c["code"], c["credit"])
    by_cat: dict[str, float] = {}
    for c in courses:
        if c["code"] in seen and c["category"]:
            by_cat.setdefault(c["category"], 0)
    for code, cr in seen.items():
        cat = next((c["category"] for c in courses if c["code"] == code), "") or "Other"
        by_cat[cat] = by_cat.get(cat, 0) + cr
    return {"total": sum(seen.values()), "courses": len(seen), "byCategory": by_cat}


def study_year(profile: dict, today: date) -> int | None:
    """Year of study: from the semester (7 -> 4th year), else from the
    registration number's joining year (RA23... in AY 2026-27 -> 4th year)."""
    sem = re.sub(r"\D", "", profile.get("semester", ""))
    if sem:
        return (int(sem) + 1) // 2
    m = re.match(r"^RA(\d{2})", profile.get("regNo", ""), re.I)
    if m:
        ay_start = today.year if today.month >= 7 else today.year - 1
        return ay_start - (2000 + int(m.group(1))) + 1
    return None


def annotate_planner(planner: list[dict], profile: dict, today: date) -> dict:
    """The planner serves every program. Mark each event as for everyone, for
    this student, or for other programs, and find this student's own first and
    last working day. Returns the student's term."""
    program = parsers.norm_program(profile.get("program", ""))
    year = study_year(profile, today)

    def applies(scope: dict) -> bool:
        if not program or program not in scope["programs"]:
            return False
        return scope["years"] is None or year is None or year in scope["years"]

    start = end = None
    for e in planner:
        scopes = parsers.parse_event_scopes(e["event"]) if e["event"] else []
        mine = [s for s in scopes if applies(s)]
        e["audience"] = "all" if not scopes else ("you" if mine else "others")
        for s in mine:
            if s["kind"] == "start" and start is None:
                start = e["date"]
            if s["kind"] == "end":
                end = e["date"]

    working = [e["date"] for e in planner if e["dayOrder"]]
    term = {
        "program": profile.get("program", ""),
        "year": year,
        "start": start or (working[0] if working else None),
        "end": end or (working[-1] if working else None),
        # "program": dates come from this student's own Commencement / Last
        # Working Day entries; "calendar": first/last day order in the planner.
        "startFrom": "program" if start else "calendar",
        "endFrom": "program" if end else "calendar",
    }
    for e in planner:
        e["inTerm"] = bool(
            e["dayOrder"] and term["start"] and term["end"] and term["start"] <= e["date"] <= term["end"]
        )
    return term


def _semester(planner: list[dict], term: dict, today: str) -> dict:
    """Working days (days with a day order) done and left in this student's term."""
    working = [e for e in planner if e.get("inTerm")]
    if not working:
        return {}
    done = sum(1 for e in working if e["date"] <= today)
    return {
        "start": term["start"],
        "end": term["end"],
        "endFrom": term["endFrom"],
        "workingDays": len(working),
        "done": done,
        "left": len(working) - done,
        "percent": round(done * 100 / len(working)),
        "status": "over" if today > term["end"] else "notStarted" if today < term["start"] else "inProgress",
    }


def with_today(snapshot: dict) -> dict:
    """Add today's day order and classes. Computed per request, not cached."""
    today = today_ist()
    iso = today.isoformat()
    planner = snapshot["planner"]
    term = snapshot.get("term") or {}
    entry = next((e for e in planner if e["date"] == iso), None)
    calendar_do = entry["dayOrder"] if entry else None
    # A day order outside this student's own term (e.g. after their last
    # working day) belongs to other programs: no classes for them.
    day_order = calendar_do if entry and entry.get("inTerm") else None
    classes = snapshot["timetable"]["days"].get(str(day_order), []) if day_order else []

    nxt = next((e for e in planner if e["date"] > iso and e.get("inTerm")), None)
    next_day = None
    if nxt:
        periods = snapshot["timetable"]["days"].get(str(nxt["dayOrder"]), [])
        next_day = {"date": nxt["date"], "dayOrder": nxt["dayOrder"], "classes": [p for p in periods if p["course"]]}

    relevant = [e for e in planner if e.get("audience") != "others"]
    upcoming = [e for e in relevant if e["date"] > iso and e["event"]][:8]
    holidays = [e for e in relevant if e["holiday"] and e["date"] >= iso][:10]
    return {
        **snapshot,
        "today": {
            "date": iso,
            "dayOrder": day_order,
            "calendarDayOrder": calendar_do,
            "event": entry["event"] if entry and entry.get("audience") != "others" else "",
            "classes": [p for p in classes if p["course"]],
        },
        "upcoming": upcoming,
        "nextDay": next_day,
        "holidays": holidays,
        "semester": _semester(planner, term, iso) if term.get("start") and term.get("end") else {},
    }


async def get_snapshot(session: Session, refresh: bool = False) -> dict:
    snap = None if refresh else cache.get(session.id)
    if snap is None:
        try:
            snap = await fetch_snapshot(session)
        except errors.SessionExpired:
            sessions.delete_id(session.id)
            raise
        cache.set(session.id, snap)
    return with_today(snap)
