"""Demo account: sample Academia-shaped pages so the app can be tried (and
tested end to end) without real credentials. Enabled with DEMO_MODE=true;
log in with username `demo` and any password."""

from __future__ import annotations

from datetime import date, timedelta

DEMO_NET_ID = "demo"

COURSES = [
    # code, title, credit, type, faculty, slot, room, conducted, absent, tests
    ("21CSC401T", "Compiler Design", 3, "Theory", "Dr. A. Kumar", "A", "TP 401", 42, 6, [("CLA-1", 15, 12.5), ("CLA-2", 15, 13)]),
    ("21CSC402J", "Machine Learning", 4, "Theory", "Dr. R. Iyer", "B", "TP 402", 40, 12, [("CLA-1", 15, 10), ("CLA-2", 15, None)]),
    ("21CSC402J", "Machine Learning", 4, "Practical", "Dr. R. Iyer", "P37-P38-", "LAB 3", 24, 3, [("Lab-1", 10, 9)]),
    ("21CSE403T", "Cloud Computing", 3, "Theory", "Dr. S. Menon", "C", "TP 503", 38, 11, [("CLA-1", 15, 11)]),
    ("21MAB404T", "Probability & Queueing", 4, "Theory", "Dr. P. Rao", "D", "UB 210", 44, 4, [("CLA-1", 15, 14)]),
    ("21GNH405T", "Professional Ethics", 2, "Theory", "Ms. L. Thomas", "E", "UB 112", 20, 8, []),
]

HOURS = [("08:00", "08:50"), ("08:50", "09:40"), ("09:45", "10:35"), ("10:40", "11:30"), ("11:35", "12:25"),
         ("12:30", "01:20"), ("01:25", "02:15"), ("02:20", "03:10"), ("03:10", "04:00"), ("04:00", "04:50")]

GRID = {
    1: ["A", "A", "F", "F", "G", "P6", "P7", "P8", "P9", "P10"],
    2: ["P11", "P12", "P13", "P14", "P15", "B", "B", "G", "G", "A"],
    3: ["C", "C", "A", "D", "B", "P26", "P27", "P28", "P29", "P30"],
    4: ["P31", "P32", "P33", "P34", "P35", "D", "D", "B", "E", "C"],
    5: ["E", "E", "C", "F", "D", "P46", "P47", "P37", "P38", "P50"],
}


def _profile() -> str:
    rows = {
        "Registration Number": "RA0000000000000", "Name": "DEMO STUDENT",
        "Program": "B.Tech", "Department": "Computing Technologies-(D Section)",
        "Specialization": "Computer Science and Engineering", "Semester": "7", "Batch": "1",
    }
    return "<table>" + "".join(f"<tr><td>{k}:</td><td><strong>{v}</strong></td></tr>" for k, v in rows.items()) + "</table>"


def attendance_page() -> str:
    att = "".join(
        f"<tr><td>{c}<br>Regular</td><td>{t}</td><td>{ty}</td><td>{f}</td><td>{s}</td><td>{r}</td>"
        f"<td>{n}</td><td>{a}</td><td>{(n - a) * 100 / n:.2f}</td></tr>"
        for c, t, _cr, ty, f, s, r, n, a, _ in COURSES
    )
    marks = "".join(
        f"<tr><td>{c}</td><td>{ty}</td><td><table><tr>"
        + "".join(f"<td><strong>{tn}/{mx:.2f}</strong><br>{'Abs' if sc is None else f'{sc:.2f}'}</td>" for tn, mx, sc in tests)
        + "</tr></table></td></tr>"
        for c, _t, _cr, ty, _f, _s, _r, _n, _a, tests in COURSES if tests
    )
    return (
        _profile()
        + "<table><tr><td>Course Code</td><td>Course Title</td><td>Category</td><td>Faculty Name</td><td>Slot</td>"
        "<td>Room No</td><td>Hours Conducted</td><td>Hours Absent</td><td>Attn %</td></tr>" + att + "</table>"
        + "<table><tr><td>Course Code</td><td>Course Type</td><td>Test Performance</td></tr>" + marks + "</table>"
    )


def courses_page() -> str:
    rows = "".join(
        f"<tr><td>{i}</td><td>{c}</td><td>{t}</td><td>{cr}</td><td>Regular</td><td>Professional Core</td>"
        f"<td>{ty}</td><td>{f}</td><td>{s}</td><td></td><td>{r}</td><td>AY2026-27</td></tr>"
        for i, (c, t, cr, ty, f, s, r, *_rest) in enumerate(COURSES, 1)
    )
    heading = (
        "<div>College of Engineering and Technology, SRM University, Kattankulathur.</div>"
        "<div>My Time Table AY 2026-27 ODD</div>"
    )
    advisors = (
        "<table><tr><td align='center'><strong><br/>Counselor</strong><br/><font color='blue'> </font></td>"
        "<td align='center'><strong>Dr. Meera Nair<br/>Faculty Advisor</strong><br/><font color='blue'>meera.demo@example.edu</font>"
        "<br/><font color='green'>9000000001</font></td>"
        "<td align='center'><strong>Dr. Arjun Rao<br/>Academic Advisor</strong><br/><font color='blue'>arjun.demo@example.edu</font>"
        "<br/><font color='green'>9000000002</font></td></tr></table>"
    )
    return (
        heading
        + _profile()
        + "<table><tr><th>S.No</th><th>Course Code</th><th>Course Title</th><th>Credit</th><th>Regn. Type</th>"
        "<th>Category</th><th>Course Type</th><th>Faculty Name</th><th>Slot</th><th>GCR Code</th>"
        "<th>Room No.</th><th>Academic Year</th></tr>" + rows + "</table>"
        + advisors
    )


def unified_page() -> str:
    head = "<tr><td>FROM</td>" + "".join(f"<td>{a} - {b}</td>" for a, b in HOURS) + "</tr><tr><td>TO</td></tr>"
    body = "".join(f"<tr><td>Day {d}</td>" + "".join(f"<td>{s}</td>" for s in cells) + "</tr>" for d, cells in GRID.items())
    return f"<table>{head}{body}</table>"


def planner_page(today: date) -> str:
    """Three months around today: weekdays cycle day orders 1-5, with a couple
    of holidays and events so the dashboard has something to show."""
    first = date(today.year, today.month, 1)
    months = [first]
    for _ in range(2):
        m = months[-1]
        months.append(date(m.year + (m.month == 12), m.month % 12 + 1, 1))
    events = {
        first + timedelta(days=1): ("Commencement of Classes for - B.Tech - II,III,IV / M.Tech - I,II (Year)", False),
        today + timedelta(days=3): ("Founders' Day - Holiday", True),
        today + timedelta(days=9): ("Cycle Test - II begins", False),
        today + timedelta(days=20): ("Last Working Day - B. Tech - II,III,IV / M. Tech - I,II (Year)", False),
        today + timedelta(days=27): ("Last Working Day - PG Diploma First Year", False),
    }
    by_month: list[list[tuple]] = []
    do = 1
    for m in months:
        rows = []
        d = m
        while d.month == m.month:
            ev, hol = events.get(d, ("", False))
            if d.weekday() >= 5 or hol:
                rows.append((d.day, d.strftime("%a"), ev, "-"))
            else:
                rows.append((d.day, d.strftime("%a"), ev, str(do)))
                do = do % 5 + 1
            d += timedelta(days=1)
        by_month.append(rows)
    head = "<tr>" + "".join(
        f"<td>Dt</td><td>Day</td><td>{m.strftime('%b')} '{m.strftime('%y')}</td><td>DO</td><td></td>" for m in months
    ) + "</tr>"
    body = ""
    for i in range(31):
        body += "<tr>"
        for rows in by_month:
            body += "".join(f"<td>{x}</td>" for x in rows[i]) + "<td>-</td>" if i < len(rows) else "<td></td>" * 5
        body += "</tr>"
    return f"<table>{head}{body}</table>"


def pages(today: date) -> dict[str, str]:
    return {
        "attendance": attendance_page(),
        "courses": courses_page(),
        "unified": unified_page(),
        "planner": planner_page(today),
    }
