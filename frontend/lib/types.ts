// Shapes returned by the FastAPI backend (api/app/student.py).

export type Profile = Partial<{
  regNo: string;
  name: string;
  program: string;
  department: string;
  specialization: string;
  semester: string;
  batch: string;
  section: string;
  mobile: string;
  academicYear: string;
  campus: string;
  term: string;
}>;

export type Advisor = { name: string; role: string; email: string; phone: string };

export type AttendanceRow = {
  code: string;
  title: string;
  category: string;
  faculty: string;
  slot: string;
  room: string;
  conducted: number;
  absent: number;
  present: number;
  percent: number;
  canSkip: number;
  mustAttend: number;
};

export type MarkTest = { name: string; max: number; score: number | null; absent: boolean };

export type MarkRow = {
  code: string;
  title: string;
  type: string;
  credit: number | null;
  tests: MarkTest[];
  scored: number;
  max: number;
};

export type Course = {
  code: string;
  title: string;
  credit: number | null;
  category: string;
  type: string;
  faculty: string;
  slot: string;
  slots: string[];
  room: string;
};

export type Hour = { hour: number; from: string; to: string; start: string; end: string };

export type Period = {
  hour: number;
  from: string;
  to: string;
  start: string; // 24h "13:25"
  end: string;
  slot: string;
  course: null | { code: string; title: string; room: string; faculty: string; type: string };
};

export type PlannerDay = {
  date: string; // YYYY-MM-DD
  weekday: string;
  event: string;
  dayOrder: number | null;
  holiday: boolean;
  audience?: "all" | "you" | "others"; // who a program-specific event is for
  inTerm?: boolean; // day order falls inside this student's own term
};

export type Snapshot = {
  fetchedAt: string;
  netId: string;
  profile: Profile;
  attendance: AttendanceRow[];
  attendanceSummary: { conducted: number; present: number; percent: number; minimum: number; below: number };
  marks: MarkRow[];
  courses: Course[];
  credits: { total: number; courses: number; byCategory: Record<string, number> };
  advisors: Advisor[];
  timetable: { hours: Hour[]; days: Record<string, Period[]> };
  planner: PlannerDay[];
  today: { date: string; dayOrder: number | null; calendarDayOrder: number | null; event: string; classes: Period[] };
  term: { program: string; year: number | null; start: string | null; end: string | null; startFrom: string; endFrom: string };
  upcoming: PlannerDay[];
  nextDay: { date: string; dayOrder: number; classes: Period[] } | null;
  holidays: PlannerDay[];
  semester: Partial<{
    start: string;
    end: string;
    endFrom: "program" | "calendar";
    workingDays: number;
    done: number;
    left: number;
    percent: number;
    status: "notStarted" | "inProgress" | "over";
  }>;
  // Parts Academia isn't serving right now, e.g. ["attendance"].
  unavailable: string[];
};

export type DeviceSession = {
  id: string;
  createdAt: number;
  lastUsed: number;
  device: string;
  current: boolean;
};
