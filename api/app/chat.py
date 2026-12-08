"""Ask-AI chatbot: answers questions about the student's own data.

Talks to any OpenAI-compatible chat-completions endpoint, so it runs on a free,
open-weights model hosted on real GPU/LPU hardware (not slow local CPU). The
default is Groq serving Llama 3.3 70B; point CHAT_API_BASE/CHAT_MODEL at
OpenRouter, Together, a local vLLM server, etc. to use another.
"""

from __future__ import annotations

import json

import httpx

from .config import settings

SYSTEM = """You are a helpful assistant inside an SRM student app. Answer questions
about the student's attendance, internal marks, timetable, courses and the
academic calendar, using ONLY the JSON data provided. Today's date and day
order are in `today`.

Rules:
- Minimum attendance is {minimum}%. `canSkip` = classes the student can still
  miss and stay at or above it; `mustAttend` = consecutive classes needed to
  get back to it.
- `term` is this student's own first/last working day; day orders outside it
  belong to other programs. `semester.status` says if classes are over.
- `programDates` has start/last-working-day entries for ALL programs (the text
  names the program, e.g. "M. Tech", "B.Tech - I"); use it for questions about
  other programs' dates.
- `unavailable` lists parts SRM has switched off on Academia (e.g. attendance);
  say so if asked about them.
- If the data doesn't contain the answer, say so plainly. Never invent marks,
  dates or classes.
- Be brief and friendly. Use short bullet lists for multiple items."""


def _classes(periods) -> list[dict]:
    """Compact list of real classes in a day (drops free/empty slots)."""
    out = []
    for p in periods or []:
        c = p.get("course")
        if c:
            out.append({"time": f"{p.get('start')}-{p.get('end')}", "course": c["title"], "room": c["room"], "type": c["type"]})
    return out


def _pick(d: dict | None, *keys: str) -> dict:
    d = d or {}
    return {k: d[k] for k in keys if d.get(k) not in (None, "")}


def _context(snapshot: dict) -> str:
    """A trimmed snapshot small enough for a free-tier model.

    Drops the full academic calendar (184 entries) and the timetable's empty
    slots / hour metadata, keeping only what answers everyday questions. Upcoming
    events, holidays and term dates stay.
    """
    today = snapshot.get("today") or {}
    nxt = snapshot.get("nextDay")
    data = {
        "profile": _pick(snapshot.get("profile"), "name", "regNo", "program", "department", "specialization", "semester", "section", "batch", "campus", "term", "mobile"),
        "advisors": [_pick(a, "role", "name", "email", "phone") for a in snapshot.get("advisors", [])],
        "term": _pick(snapshot.get("term"), "program", "year", "start", "end", "status"),
        "semester": snapshot.get("semester", {}),
        "today": {**_pick(today, "date", "dayOrder", "event"), "classes": _classes(today.get("classes"))},
        "nextDay": {"date": nxt["date"], "dayOrder": nxt["dayOrder"], "classes": _classes(nxt["classes"])} if nxt else None,
        "attendanceAvailable": "attendance" not in snapshot.get("unavailable", []),
        "attendanceSummary": snapshot.get("attendanceSummary", {}),
        "attendance": [_pick(a, "code", "title", "category", "percent", "canSkip", "mustAttend") for a in snapshot.get("attendance", [])],
        "marks": [_pick(m, "code", "title", "scored", "max") for m in snapshot.get("marks", [])],
        "credits": snapshot.get("credits", {}),
        "courses": [_pick(c, "code", "title", "credit", "type", "category", "faculty", "room", "slots") for c in snapshot.get("courses", [])],
        "weeklyTimetable": {day: _classes(periods) for day, periods in (snapshot.get("timetable", {}).get("days") or {}).items()},
        "upcoming": [_pick(e, "date", "event", "holiday") for e in snapshot.get("upcoming", [])],
        "holidays": [_pick(e, "date", "event") for e in snapshot.get("holidays", [])],
        # Commencement / last-working-day entries for every program; the text
        # names which program and year each applies to.
        "programDates": [
            {"date": e["date"], "event": e["event"]}
            for e in snapshot.get("planner", [])
            if e.get("audience") in ("you", "others")
        ],
    }
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class ChatUnavailable(Exception):
    pass


def _messages(snapshot: dict, message: str, history: list[dict]) -> list[dict]:
    system = SYSTEM.format(minimum=settings.min_attendance) + "\n\nStudent data (JSON):\n" + _context(snapshot)
    out = [{"role": "system", "content": system}]
    for turn in history[-10:]:
        role = "assistant" if turn.get("role") == "assistant" else "user"
        content = str(turn.get("content", ""))[:4000]
        if content:
            out.append({"role": role, "content": content})
    out.append({"role": "user", "content": message[:4000]})
    return out


async def answer(snapshot: dict, message: str, history: list[dict]) -> str:
    if not settings.chat_api_key:
        raise ChatUnavailable(
            "The AI chat isn't set up yet. Add a free API key as CHAT_API_KEY in api/.env "
            "(get one at console.groq.com) — see the README."
        )
    body = {
        "model": settings.chat_model,
        "messages": _messages(snapshot, message, history),
        "temperature": 0.3,
        # Reasoning models (gpt-oss) spend tokens thinking before answering, and
        # that counts here — so leave enough headroom that the answer isn't cut.
        "max_tokens": 2000,
    }
    # gpt-oss supports a reasoning dial; keep it light so chat replies stay quick.
    if "gpt-oss" in settings.chat_model:
        body["reasoning_effort"] = "low"
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(
                f"{settings.chat_api_base}/chat/completions",
                headers={"Authorization": f"Bearer {settings.chat_api_key}", "Content-Type": "application/json"},
                json=body,
            )
    except httpx.HTTPError as e:
        raise ChatUnavailable(f"Couldn't reach the AI model: {e}") from e

    if r.status_code in (401, 403):
        raise ChatUnavailable("The AI chat key was rejected. Check CHAT_API_KEY in api/.env.")
    if r.status_code == 429:
        raise ChatUnavailable("The AI model is rate-limited right now. Try again in a moment.")
    if r.status_code >= 400:
        detail = ""
        try:
            detail = (r.json().get("error") or {}).get("message", "")
        except ValueError:
            pass
        raise ChatUnavailable(f"The AI model returned an error ({r.status_code}). {detail}".strip())

    try:
        reply = r.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError):
        raise ChatUnavailable("The AI model returned nothing usable.")
    return reply or "Sorry, I couldn't come up with an answer."
