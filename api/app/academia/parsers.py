"""Parse Academia page HTML into plain dicts.

Academia's markup is old table-based HTML that shifts a little each semester,
so these parsers find tables by their header text, never by position or id.
"""

from __future__ import annotations

import re
from datetime import date

from bs4 import BeautifulSoup, Tag

COURSE_CODE_RE = re.compile(r"\b(\d{2}[A-Z]{2,4}\d{3}[A-Z]{0,2})\b")


def _soup(html: str) -> BeautifulSoup:
    # html5lib repairs markup like a browser does. Academia omits opening <tr>
    # tags on data rows, which Python's built-in "html.parser" leaves broken.
    return BeautifulSoup(html, "html5lib")


def _text(el: Tag | None) -> str:
    if el is None:
        return ""
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()


def _num(s: str) -> float | None:
    m = re.search(r"-?\d+(?:\.\d+)?", s or "")
    return float(m.group()) if m else None


def _norm(h: str) -> str:
    return re.sub(r"[^a-z0-9%]", "", h.lower())


def _rows(table: Tag) -> list[Tag]:
    """Direct rows of a table, skipping rows of nested tables."""
    out = []
    for tr in table.find_all("tr"):
        if tr.find_parent("table") is table:
            out.append(tr)
    return out


def _cells(tr: Tag) -> list[Tag]:
    return [c for c in tr.find_all(["td", "th"]) if c.find_parent("tr") is tr]


def _find_table(soup: BeautifulSoup, *required: str) -> tuple[Tag, list[str], int] | None:
    """Find the innermost table having a row that contains every `required`
    header. Returns (table, normalized headers, index of header row)."""
    need = [_norm(r) for r in required]
    best = None
    for table in soup.find_all("table"):
        for i, tr in enumerate(_rows(table)):
            headers = [_norm(_text(c)) for c in _cells(tr)]
            if all(any(n in h for h in headers) for n in need):
                # Prefer innermost (fewest nested tables) match.
                depth = len(table.find_all("table"))
                if best is None or depth < best[3]:
                    best = (table, headers, i, depth)
                break
    return None if best is None else best[:3]


def _col(headers: list[str], *names: str) -> int | None:
    for name in names:
        n = _norm(name)
        for i, h in enumerate(headers):
            if h == n:
                return i
    for name in names:
        n = _norm(name)
        for i, h in enumerate(headers):
            if n in h:
                return i
    return None


def _cell(cells: list[Tag], idx: int | None) -> str:
    if idx is None or idx >= len(cells):
        return ""
    return _text(cells[idx])


# ---------------------------------------------------------------- profile


PROFILE_KEYS = {
    "registrationnumber": "regNo",
    "name": "name",
    "program": "program",
    "department": "department",
    "specialization": "specialization",
    "semester": "semester",
    "batch": "batch",
    "combobatch": "comboBatch",
    "mobile": "mobile",
    "enrollmentstatusdate": "enrollmentDate",
    "academicyear": "academicYear",
}


def parse_profile(html: str) -> dict:
    """Profile fields appear as `<td>Label:</td><td>Value</td>` pairs."""
    soup = _soup(html)
    profile: dict[str, str] = {}
    for td in soup.find_all("td"):
        label = _text(td)
        if not label.endswith(":") or len(label) > 40:
            continue
        key = PROFILE_KEYS.get(_norm(label))
        if not key or key in profile:
            continue
        nxt = td.find_next_sibling("td")
        value = _text(nxt)
        if value:
            profile[key] = value
    if "comboBatch" in profile and "batch" not in profile:
        m = re.search(r"/\s*(\d+)", profile["comboBatch"])
        if m:
            profile["batch"] = m.group(1)
    if "department" in profile:
        # "Computer Science and Engineering-(AIML) Section" -> keep, but pull section out.
        m = re.search(r"\(([A-Z0-9]+)\s*Section\)", profile["department"])
        if m:
            profile["section"] = m.group(1)
    return profile


# ---------------------------------------------------------------- attendance


def parse_attendance(html: str) -> list[dict]:
    soup = _soup(html)
    found = _find_table(soup, "Course Code", "Hours Conducted")
    if not found:
        return []
    table, h, head_i = found
    c_code = _col(h, "Course Code")
    c_title = _col(h, "Course Title")
    c_cat = _col(h, "Category")
    c_fac = _col(h, "Faculty Name", "Faculty")
    c_slot = _col(h, "Slot")
    c_room = _col(h, "Room No", "Room")
    c_cond = _col(h, "Hours Conducted")
    c_abs = _col(h, "Hours Absent")
    c_pct = _col(h, "Attn %", "Attn", "%")

    out = []
    for tr in _rows(table)[head_i + 1 :]:
        cells = _cells(tr)
        raw_code = _cell(cells, c_code)
        m = COURSE_CODE_RE.search(raw_code.upper())
        if not m:
            continue
        conducted = int(_num(_cell(cells, c_cond)) or 0)
        absent = int(_num(_cell(cells, c_abs)) or 0)
        pct = _num(_cell(cells, c_pct))
        present = max(conducted - absent, 0)
        if pct is None:
            pct = round(present * 100 / conducted, 2) if conducted else 0.0
        out.append(
            {
                "code": m.group(1),
                "title": _cell(cells, c_title),
                "category": _cell(cells, c_cat),
                "faculty": _cell(cells, c_fac),
                "slot": _cell(cells, c_slot),
                "room": _cell(cells, c_room),
                "conducted": conducted,
                "absent": absent,
                "present": present,
                "percent": pct,
            }
        )
    return out


# ---------------------------------------------------------------- marks


TEST_RE = re.compile(r"^(?P<name>.+?)\s*/\s*(?P<max>\d+(?:\.\d+)?)\s*(?P<score>.*)$")


def parse_marks(html: str) -> list[dict]:
    """Internal marks. Each course row has a nested table of tests, each cell
    reading like `FT-I/5.00 4.50` (name/max, then score or `Abs`)."""
    soup = _soup(html)
    found = _find_table(soup, "Course Code", "Test Performance")
    if not found:
        return []
    table, h, head_i = found
    c_code = _col(h, "Course Code")
    c_type = _col(h, "Course Type")
    c_perf = _col(h, "Test Performance")

    out = []
    for tr in _rows(table)[head_i + 1 :]:
        cells = _cells(tr)
        m = COURSE_CODE_RE.search(_cell(cells, c_code).upper())
        if not m:
            continue
        tests = []
        perf = cells[c_perf] if c_perf is not None and c_perf < len(cells) else None
        if perf is not None:
            test_cells = perf.find_all("td") or [perf]
            for tc in test_cells:
                t = _text(tc)
                tm = TEST_RE.match(t)
                if not tm:
                    continue
                score_txt = tm.group("score").strip()
                score = _num(score_txt)
                tests.append(
                    {
                        "name": tm.group("name").strip(),
                        "max": float(tm.group("max")),
                        "score": score,
                        "absent": score is None and "ab" in score_txt.lower(),
                    }
                )
        scored = sum(t["score"] or 0 for t in tests)
        total = sum(t["max"] for t in tests)
        out.append(
            {
                "code": m.group(1),
                "type": _cell(cells, c_type),
                "tests": tests,
                "scored": round(scored, 2),
                "max": round(total, 2),
            }
        )
    return out


# ---------------------------------------------------------------- course list


def parse_courses(html: str) -> list[dict]:
    """Registered courses with their slots (from My_Time_Table_*)."""
    soup = _soup(html)
    found = _find_table(soup, "Course Code", "Slot")
    if not found:
        return []
    table, h, head_i = found
    c_code = _col(h, "Course Code")
    c_title = _col(h, "Course Title")
    c_credit = _col(h, "Credit")
    c_cat = _col(h, "Category")
    c_type = _col(h, "Course Type")
    c_fac = _col(h, "Faculty Name", "Faculty")
    c_slot = _col(h, "Slot")
    c_room = _col(h, "Room No", "Room")

    out = []
    for tr in _rows(table)[head_i + 1 :]:
        cells = _cells(tr)
        m = COURSE_CODE_RE.search(_cell(cells, c_code).upper())
        if not m:
            continue
        slot_raw = _cell(cells, c_slot)
        out.append(
            {
                "code": m.group(1),
                "title": _cell(cells, c_title),
                "credit": _num(_cell(cells, c_credit)),
                "category": _cell(cells, c_cat),
                "type": _cell(cells, c_type),
                "faculty": _cell(cells, c_fac),
                "slot": slot_raw,
                "slots": split_slots(slot_raw),
                "room": _cell(cells, c_room),
            }
        )
    return out


def split_slots(raw: str) -> list[str]:
    return [s.strip().upper() for s in re.split(r"[-,/\s]+", raw or "") if s.strip()]


# ---------------------------------------------------------------- unified timetable


def parse_unified_timetable(html: str) -> dict:
    """The batch-wide grid: rows `Day 1`..`Day 5`, one cell per hour, each cell a
    slot like `A`, `A / X` or `P12`. Also reads the FROM/TO time rows."""
    soup = _soup(html)
    times_from: list[str] = []
    times_to: list[str] = []
    days: dict[int, list[list[str]]] = {}
    for tr in soup.find_all("tr"):
        cells = [_text(c) for c in _cells(tr)]
        if not cells:
            continue
        head = _norm(cells[0])
        if head == "from" and not times_from:
            times_from = cells[1:]
        elif head == "to" and not times_to:
            times_to = cells[1:]
        else:
            m = re.match(r"^day\s*(\d)$", cells[0].strip().lower())
            if m and int(m.group(1)) not in days:
                days[int(m.group(1))] = [split_slots(c) for c in cells[1:]]
    n = max((len(v) for v in days.values()), default=len(times_from))
    # Newer pages put the whole range ("08:00 - 08:50") in the FROM row.
    if times_from and not any(times_to):
        split = [re.split(r"\s*-\s*", t, maxsplit=1) for t in times_from]
        times_from = [x[0] for x in split]
        times_to = [x[1] if len(x) > 1 else "" for x in split]
    hours = [
        {
            "hour": i + 1,
            "from": times_from[i] if i < len(times_from) else "",
            "to": times_to[i] if i < len(times_to) else "",
        }
        for i in range(n)
    ]
    return {"hours": hours, "days": days}


# ---------------------------------------------------------------- academic planner


MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1
)}
MONTH_HDR_RE = re.compile(r"^([A-Za-z]{3})[a-z]*\s*'?\s*(\d{2,4})$")


def _month(text: str) -> tuple[int, int] | None:
    m = MONTH_HDR_RE.match(text.strip())
    if not m or m.group(1).lower() not in MONTHS:
        return None
    yr = int(m.group(2))
    return MONTHS[m.group(1).lower()], (yr + 2000 if yr < 100 else yr)


def _is_holiday(event: str, day_order: int | None, d: date) -> bool:
    """A named day without a day order: "Diwali - Holiday", "No Classes", or any
    weekday event that isn't a program milestone like an enrolment day."""
    if day_order is not None or not event:
        return False
    low = event.lower()
    if "holiday" in low or "no class" in low:
        return True
    return d.weekday() < 5 and not parse_event_scopes(event)


def parse_planner(html: str) -> list[dict]:
    """The academic planner is one wide table. Each month is a group of
    columns `Dt | Day | <Mon 'YY> | DO | (spacer)`: the month name heads the
    event column. Rows are dates 1-31; DO is the day order or `-`."""
    soup = _soup(html)
    for table in soup.find_all("table"):
        rows = _rows(table)
        for hi, tr in enumerate(rows[:5]):
            header = [_text(c) for c in _cells(tr)]
            groups = []  # (dt_col, month, year)
            for i, h in enumerate(header):
                if _norm(h) == "dt":
                    month = next((m for m in map(_month, header[i + 1 : i + 4]) if m), None)
                    if month:
                        groups.append((i, *month))
            if len(groups) < 2:
                continue
            events = []
            for row in rows[hi + 1 :]:
                cells = [_text(c) for c in _cells(row)]
                for col, month, year in groups:
                    g = cells[col : col + 4]
                    if len(g) < 2 or not g[0].isdigit():
                        continue
                    try:
                        d = date(year, month, int(g[0]))
                    except ValueError:
                        continue
                    event = g[2] if len(g) > 2 else ""
                    do_txt = g[3].strip() if len(g) > 3 else ""
                    day_order = int(do_txt) if do_txt.isdigit() else None
                    events.append(
                        {
                            "date": d.isoformat(),
                            "weekday": g[1],
                            "event": event,
                            "dayOrder": day_order,
                            "holiday": _is_holiday(event, day_order, d),
                        }
                    )
            events.sort(key=lambda e: e["date"])
            return events
    return []


# ---------------------------------------------------------------- course page extras


def parse_advisors(html: str) -> list[dict]:
    """Advisor cells on the course page:
    `<strong>Dr. X<br/>Faculty Advisor</strong><font blue>email</font><font green>phone</font>`."""
    soup = _soup(html)
    out = []
    for td in soup.find_all("td"):
        strong = td.find("strong")
        if not strong:
            continue
        parts = [p.strip() for p in strong.get_text("\n").split("\n") if p.strip()]
        if len(parts) < 2 or not re.search(r"advisor|counsel", parts[-1], re.I):
            continue
        email = phone = ""
        for font in td.find_all("font"):
            t = _text(font)
            if "@" in t and not email:
                email = t
            elif re.fullmatch(r"[+\d][\d\s-]{6,}", t) and not phone:
                phone = t
        out.append({"name": " ".join(parts[:-1]), "role": parts[-1], "email": email, "phone": phone})
    return out


def parse_course_page_meta(html: str) -> dict:
    """Campus and term from the course page heading, e.g.
    `College of Engineering and Technology, SRM University, Kattankulathur.` and
    `My Time Table AY 2026-27 ODD`."""
    text = _text(_soup(html))
    meta = {}
    m = re.search(r"Time Table\s+(AY\s*\d{4}\s*-\s*\d{2,4}\s*(?:ODD|EVEN))", text, re.I)
    if m:
        meta["term"] = re.sub(r"\s+", " ", m.group(1)).upper()
    m = re.search(r"([A-Z][A-Za-z&,.\s]{5,120}?SRM[A-Za-z,.\s]*?(?:Kattankulathur|Ramapuram|Vadapalani|Delhi NCR|Ghaziabad|Tiruchirappalli|Trichy)[^|.]*)\.?", text)
    if m:
        meta["campus"] = re.sub(r"\s+", " ", m.group(1)).strip(" .,")
    return meta


# ---------------------------------------------------------------- program-scoped calendar events
#
# One academic planner serves every program, so some events name who they are
# for, e.g. "Last Working Day - B. Tech - II,III,IV / M. Tech (Int) - II,III,IV,V /
# M. Arch & M. Des - I,II / Minor Degree (Year)" or "Last Working Day - PG Diploma
# First Year". Roman numerals are years of study.

EVENT_KINDS = [
    ("end", re.compile(r"^last\s+working\s+day\b[\s:-]*", re.I)),
    ("start", re.compile(r"^commencement\s+of\s+classes(?:\s+for)?\b[\s:-]*", re.I)),
    ("enrolment", re.compile(r"^enrol+ment\s+day(?:\s+(?:starts|ends)(?:\s+with)?)?\b[\s:-]*", re.I)),
]
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}
WORD_YEARS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}


def norm_program(name: str) -> str:
    """"B. Tech" / "B.Tech." / "b tech" -> "btech"; "M.Tech (Integrated)" -> "mtechint"."""
    n = re.sub(r"[^a-z]", "", name.lower())
    return n.replace("integrated", "int")


def _scope(segment: str) -> dict | None:
    seg = re.sub(r"\(\s*year\s*\)", "", segment, flags=re.I).strip(" -")
    if not seg:
        return None
    m = re.match(r"^(?P<progs>.+?)\s*-\s*(?P<years>[IVX]+(?:\s*,\s*[IVX]+)*)$", seg)
    if m:
        years = [ROMAN[y.strip()] for y in m.group("years").split(",") if y.strip() in ROMAN]
        progs = m.group("progs")
    else:
        m = re.match(r"^(?P<progs>.+?)\s+(?P<word>first|second|third|fourth|fifth)\s+year$", seg, re.I)
        if m:
            years, progs = [WORD_YEARS[m.group("word").lower()]], m.group("progs")
        else:
            years, progs = None, seg  # whole program, every year
    programs = [norm_program(p) for p in re.split(r"\s*&\s*", progs) if norm_program(p)]
    return {"programs": programs, "years": years} if programs else None


def parse_event_scopes(text: str) -> list[dict]:
    """Split a planner event into program-scoped parts:
    [{"kind": "end", "programs": ["btech"], "years": [2, 3, 4]}, ...].
    Events that name no program (holidays etc.) return []."""
    out: list[dict] = []
    kind = None
    for raw in text.split("/"):
        seg = raw.strip()
        for k, rx in EVENT_KINDS:
            if rx.match(seg):
                kind, seg = k, rx.sub("", seg, count=1)
                break
        if kind is None:
            continue
        scope = _scope(seg)
        if scope:
            out.append({"kind": kind, **scope})
    return out
