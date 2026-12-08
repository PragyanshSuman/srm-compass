"""Parser tests against synthetic HTML shaped like Academia's pages.

When you have real pages, save them (they contain personal data, so keep them
out of git: tests/fixtures/live/ is ignored) and add cases here.
"""

from datetime import date

from app.academia import parsers
from app.academia.client import decode_js_string, extract_page_html, normalize_email
from app.student import attendance_margin, build_timetable, planner_page_name, unified_candidates

ATTENDANCE_PAGE = """
<table>
 <tr><td>Registration Number:</td><td><strong>RA2311000010001</strong></td></tr>
 <tr><td>Name:</td><td><strong>TEST STUDENT</strong></td></tr>
 <tr><td>Program:</td><td><strong>B.Tech</strong></td></tr>
 <tr><td>Department:</td><td><strong>Computing Technologies-(H Section)</strong></td></tr>
 <tr><td>Semester:</td><td><strong>7</strong></td></tr>
 <tr><td>Combo / Batch:</td><td><strong>3/2</strong></td></tr>
</table>
<table>
 <tr><td>Course Code</td><td>Course Title</td><td>Category</td><td>Faculty Name</td>
     <td>Slot</td><td>Room No</td><td>Hours Conducted</td><td>Hours Absent</td><td>Attn %</td></tr>
 <tr><td>21CSC406J<br>Regular</td><td>Neural Networks</td><td>Theory</td><td>Dr X (1)</td>
     <td>A</td><td>TP 401</td><td>40</td><td>6</td><td>85.00</td></tr>
 <tr><td>21CSC406J<br>Regular</td><td>Neural Networks</td><td>Practical</td><td>Dr X (1)</td>
     <td>P37-P38-</td><td>LAB 2</td><td>20</td><td>8</td><td>60.00</td></tr>
</table>
<table>
 <tr><td>Course Code</td><td>Course Type</td><td>Test Performance</td></tr>
 <tr><td>21CSC406J</td><td>Theory</td><td>
   <table><tr>
     <td><strong>FT-I/5.00</strong><br>4.50</td>
     <td><strong>FT-II/10.00</strong><br>Abs</td>
   </tr></table></td></tr>
</table>
"""

COURSES_PAGE = """
<table>
 <tr><td>Batch:</td><td><strong>2</strong></td></tr>
</table>
<table class="course_tbl">
 <tr><th>S.No</th><th>Course Code</th><th>Course Title</th><th>Credit</th><th>Regn. Type</th>
     <th>Category</th><th>Course Type</th><th>Faculty Name</th><th>Slot</th><th>GCR Code</th>
     <th>Room No.</th><th>Academic Year</th></tr>
 <!-- Real pages omit the opening <tr> on data rows. -->
 <td>1</td><td>21CSC406J</td><td>Neural Networks</td><td>4</td><td>Regular</td>
     <td>Professional Core</td><td>Theory</td><td>Dr X</td><td>A-</td><td></td><td>TP 401</td><td>AY2026-27</td></tr>
 <td>2</td><td>21CSC406J</td><td>Neural Networks</td><td>4</td><td>Regular</td>
     <td>Professional Core</td><td>Practical</td><td>Dr X</td><td>P37-P38-</td><td></td><td>LAB 2</td><td>AY2026-27</td></tr>
</table>
"""

UNIFIED_PAGE = """
<table>
 <tr><td>FROM</td><td>08:00 - 08:50</td><td>08:50 - 09:40</td><td>09:45 - 10:35</td></tr>
 <tr><td>TO</td></tr>
 <tr><td>Hour/Day Order</td><td>1</td><td>2</td><td>3</td></tr>
 <tr><td>Day 1</td><td>A / X</td><td>P37</td><td>P38</td></tr>
 <tr><td>Day 2</td><td>B</td><td>A</td><td>C / X</td></tr>
</table>
"""

# Real layout: each month is `Dt | Day | <Mon 'YY> | DO | spacer`.
PLANNER_PAGE = """
<table>
 <tr><td>Dt</td><td>Day</td><td>Jul '26</td><td>DO</td><td></td>
     <td>Dt</td><td>Day</td><td>Aug '26</td><td>DO</td><td></td></tr>
 <tr><td>1</td><td>Wed</td><td>Commencement of classes</td><td>1</td><td>-</td>
     <td>1</td><td>Sat</td><td>Enrolment Day</td><td>-</td><td>-</td></tr>
 <tr><td>2</td><td>Thu</td><td></td><td>2</td><td>-</td>
     <td>2</td><td>Sun</td><td></td><td>-</td><td>-</td></tr>
 <tr><td>3</td><td>Fri</td><td>Holiday - Test</td><td>-</td><td>-</td>
     <td>3</td><td>Mon</td><td></td><td>3</td><td>-</td></tr>
</table>
"""


def test_normalize_email():
    assert normalize_email("AB1234") == "ab1234@srmist.edu.in"
    assert normalize_email(" ab1234@srmist.edu.in ") == "ab1234@srmist.edu.in"


def test_extract_page_html_js_wrapper():
    raw = "<script>pageSanitizer.sanitize('\\x3Ctable\\x3E\\x3Ctr\\x3E\\x3Ctd\\x3EHi \\u00e9\\x3C/td\\x3E');</script>"
    assert extract_page_html(raw) == "<table><tr><td>Hi é</td>"
    assert decode_js_string("a\\'b\\\\c\\/d") == "a'b\\c/d"


def test_extract_page_html_zmlvalue():
    raw = '<div class="zc-pb-embed-placeholder-content" zmlvalue="&lt;table&gt;&lt;/table&gt;"></div>'
    assert extract_page_html(raw) == "<table></table>"
    assert extract_page_html("<html>nothing</html>") is None


def test_profile():
    p = parsers.parse_profile(ATTENDANCE_PAGE)
    assert p["regNo"] == "RA2311000010001"
    assert p["name"] == "TEST STUDENT"
    assert p["semester"] == "7"
    assert p["batch"] == "2"  # pulled from "Combo / Batch"
    assert p["section"] == "H"


def test_attendance():
    a = parsers.parse_attendance(ATTENDANCE_PAGE)
    assert [x["code"] for x in a] == ["21CSC406J", "21CSC406J"]
    assert a[0]["category"] == "Theory"
    assert (a[0]["conducted"], a[0]["absent"], a[0]["present"], a[0]["percent"]) == (40, 6, 34, 85.0)
    assert a[1]["slot"] == "P37-P38-"


def test_marks():
    m = parsers.parse_marks(ATTENDANCE_PAGE)
    assert len(m) == 1
    assert m[0]["code"] == "21CSC406J"
    assert m[0]["tests"][0] == {"name": "FT-I", "max": 5.0, "score": 4.5, "absent": False}
    assert m[0]["tests"][1]["absent"] is True and m[0]["tests"][1]["score"] is None
    assert (m[0]["scored"], m[0]["max"]) == (4.5, 15.0)


def test_courses_and_timetable():
    courses = parsers.parse_courses(COURSES_PAGE)
    assert [c["slots"] for c in courses] == [["A"], ["P37", "P38"]]
    assert courses[0]["credit"] == 4.0
    assert parsers.parse_profile(COURSES_PAGE)["batch"] == "2"

    unified = parsers.parse_unified_timetable(UNIFIED_PAGE)
    assert unified["hours"][0] == {"hour": 1, "from": "08:00", "to": "08:50"}
    assert unified["days"][1] == [["A", "X"], ["P37"], ["P38"]]

    tt = build_timetable(courses, unified)
    day1 = tt["days"]["1"]
    assert day1[0]["course"]["code"] == "21CSC406J" and day1[0]["course"]["type"] == "Theory"
    assert day1[1]["course"]["type"] == "Practical"
    assert tt["days"]["2"][0]["course"] is None  # slot B: not this student's


def test_planner():
    p = parsers.parse_planner(PLANNER_PAGE)
    by_date = {e["date"]: e for e in p}
    assert by_date["2026-07-01"]["dayOrder"] == 1
    assert by_date["2026-07-01"]["event"] == "Commencement of classes"
    assert by_date["2026-07-03"]["dayOrder"] is None and by_date["2026-07-03"]["holiday"]
    assert by_date["2026-08-03"]["dayOrder"] == 3
    assert by_date["2026-08-01"]["event"] == "Enrolment Day"
    assert by_date["2026-08-01"]["holiday"] is False  # weekend event, not a holiday


def test_attendance_margin():
    assert attendance_margin(34, 40, 75) == {"canSkip": 5, "mustAttend": 0}  # 34/45 = 75.5%
    assert attendance_margin(12, 20, 75) == {"canSkip": 0, "mustAttend": 12}  # 24/32 = 75%
    assert attendance_margin(0, 0, 75) == {"canSkip": 0, "mustAttend": 0}


def test_page_names():
    assert planner_page_name(date(2026, 12, 8)) == "Academic_Planner_2026_27_ODD"
    assert planner_page_name(date(2027, 3, 1)) == "Academic_Planner_2026_27_EVEN"
    c = unified_candidates("2", date(2026, 12, 8))
    assert "Unified_Time_Table_2025_Batch_2" in c and "Unified_Time_Table_2025_batch_2" in c


ADVISOR_HTML = """
<div>College of Engineering and Technology, SRM University, Kattankulathur.</div><div>My Time Table AY 2026-27 ODD</div>
<table><tr>
 <td align="center"><strong><br/>Counselor</strong><br/><font color="blue"> </font><br/><font color="green"></td>
 <td align="center"><strong>Dr. X Y<br/>Faculty Advisor</strong><br/><font color="blue">xy@srmist.edu.in</font><br/><font color="green">9000000000</td>
</tr></table>
"""


def test_advisors_and_meta():
    assert parsers.parse_advisors(ADVISOR_HTML) == [
        {"name": "Dr. X Y", "role": "Faculty Advisor", "email": "xy@srmist.edu.in", "phone": "9000000000"}
    ]
    meta = parsers.parse_course_page_meta(ADVISOR_HTML)
    assert meta == {"term": "AY 2026-27 ODD", "campus": "College of Engineering and Technology, SRM University, Kattankulathur"}


def test_to24():
    from app.student import to24
    assert [to24(t) for t in ("08:00", "12:30", "01:20", "05:30", "")] == ["08:00", "12:30", "13:20", "17:30", ""]


# Real event strings from Academic_Planner_2026_27_ODD.
LWD_SENIORS = ("Last Working Day - B. Tech - II,III,IV / M. Tech (Int) - II,III,IV,V / M. Tech - I,II / "
               "B. Arch - II,III,IV,V / B. Des - III,IV / M. Arch & M. Des - I,II / Minor Degree (Year)")
MIXED = "Enrolment Day Starts B. Arch & B. Des - I (Year) / Commencement of Classes for Minor Degree"


def test_event_scopes():
    sc = parsers.parse_event_scopes(LWD_SENIORS)
    assert sc[0] == {"kind": "end", "programs": ["btech"], "years": [2, 3, 4]}
    assert {"kind": "end", "programs": ["march", "mdes"], "years": [1, 2]} in sc
    assert sc[-1] == {"kind": "end", "programs": ["minordegree"], "years": None}
    assert parsers.parse_event_scopes(MIXED) == [
        {"kind": "enrolment", "programs": ["barch", "bdes"], "years": [1]},
        {"kind": "start", "programs": ["minordegree"], "years": None},
    ]
    assert parsers.parse_event_scopes("Last Working Day - PG Diploma First Year") == [
        {"kind": "end", "programs": ["pgdiploma"], "years": [1]}
    ]
    assert parsers.parse_event_scopes("Commencement of Classes for B. Tech - I / B .Arch & B. Des - I (Year)") == [
        {"kind": "start", "programs": ["btech"], "years": [1]},
        {"kind": "start", "programs": ["barch", "bdes"], "years": [1]},
    ]
    assert parsers.parse_event_scopes("Deepavali - Holiday") == []
    assert parsers.norm_program("M.Tech (Integrated)") == "mtechint"


def test_study_year():
    from app.student import study_year
    assert study_year({"semester": "7"}, date(2026, 12, 8)) == 4
    assert study_year({"semester": "1"}, date(2026, 12, 8)) == 1
    assert study_year({"regNo": "RA2311026010734"}, date(2026, 12, 8)) == 4
    assert study_year({"regNo": "RA2311026010734"}, date(2027, 3, 1)) == 4
    assert study_year({}, date(2026, 12, 8)) is None


def _planner(*rows):
    return [{"date": d, "weekday": "", "event": ev, "dayOrder": do, "holiday": False} for d, ev, do in rows]


def test_term_uses_students_own_last_working_day(monkeypatch):
    from app.student import annotate_planner, with_today
    import app.student as st

    planner = _planner(
        ("2026-07-21", "Commencement of Classes for - B.Tech - II,III,IV (Year)", 1),
        ("2026-07-22", "", 2),
        ("2026-08-17", "Commencement of Classes for B. Tech - I (Year)", 3),
        ("2026-11-20", "Last Working Day - B. Tech - II,III,IV (Year)", 4),
        ("2026-12-07", "Last Working Day - B.Tech - I (Year)", 5),
        ("2026-12-08", "", 1),
        ("2026-12-15", "Last Working Day - PG Diploma First Year", 2),
    )
    senior = [dict(e) for e in planner]
    term = annotate_planner(senior, {"program": "B.Tech", "semester": "7"}, date(2026, 12, 8))
    assert (term["start"], term["end"], term["endFrom"]) == ("2026-07-21", "2026-11-20", "program")
    assert [e["audience"] for e in senior][-1] == "others"
    assert [e["inTerm"] for e in senior] == [True, True, True, True, False, False, False]

    fresher = [dict(e) for e in planner]
    term1 = annotate_planner(fresher, {"program": "B.Tech", "semester": "1"}, date(2026, 12, 8))
    assert (term1["start"], term1["end"]) == ("2026-08-17", "2026-12-07")

    monkeypatch.setattr(st, "today_ist", lambda: date(2026, 12, 8))
    snap = with_today({"planner": senior, "term": term, "timetable": {"days": {"1": []}}})
    assert snap["today"]["dayOrder"] is None and snap["today"]["calendarDayOrder"] == 1
    assert snap["nextDay"] is None
    assert snap["semester"]["status"] == "over" and snap["semester"]["left"] == 0
    assert all(e["audience"] != "others" for e in snap["upcoming"])


def test_term_falls_back_to_calendar():
    from app.student import annotate_planner
    planner = _planner(("2026-07-21", "", 1), ("2026-11-30", "", 2))
    term = annotate_planner(planner, {"program": "MBA", "semester": "3"}, date(2026, 12, 8))
    assert (term["start"], term["end"], term["endFrom"]) == ("2026-07-21", "2026-11-30", "calendar")


def test_holiday_detection():
    p = parsers.parse_planner("""<table>
     <tr><td>Dt</td><td>Day</td><td>Aug '26</td><td>DO</td><td></td><td>Dt</td><td>Day</td><td>Sep '26</td><td>DO</td><td></td></tr>
     <tr><td>15</td><td>Sat</td><td>Independence Day - Holiday</td><td>-</td><td>-</td><td>14</td><td>Mon</td><td>Vinayakar Chathurthi</td><td>-</td><td>-</td></tr>
     <tr><td>24</td><td>Mon</td><td>Chancellor Birthday - No Classes</td><td>-</td><td>-</td><td>20</td><td>Sun</td><td></td><td>-</td><td>-</td></tr>
     <tr><td>20</td><td>Thu</td><td>Enrolment Day - B. Tech - II</td><td>-</td><td>-</td><td>21</td><td>Mon</td><td>Commencement of Classes for B.Tech - I</td><td>1</td><td>-</td></tr>
    </table>""")
    hol = {e["date"]: e["holiday"] for e in p}
    assert hol["2026-08-15"] and hol["2026-08-24"] and hol["2026-09-14"]
    assert not hol["2026-08-20"] and not hol["2026-09-21"] and not hol["2026-09-20"]
