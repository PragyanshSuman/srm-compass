"use client";
import { useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowRight, BookOpen, CalendarCheck, CalendarDays, ChevronLeft, ChevronRight, Clock, Coffee,
  GraduationCap, Layers, PartyPopper, Percent, Sparkles, Flag, CalendarClock, MessageCircle, Library, Calculator,
} from "lucide-react";
import { Card, Chip, Empty, WithData } from "@/components/ui";
import { useSnapshot } from "@/components/SnapshotProvider";
import { fmtDate, timeAgo, titleCase } from "@/lib/format";
import { blocks, courseColors, fmt12, minutes, nowMinutes, shortTitle, useCountUp, useNow } from "@/lib/schedule";
import type { Snapshot } from "@/lib/types";

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const greeting = (d: Date) => (d.getHours() < 12 ? "Good morning" : d.getHours() < 17 ? "Good afternoon" : "Good evening");

/* ---------- hero ---------- */
function Hero({ d }: { d: Snapshot }) {
  const now = useNow(60_000);
  const first = titleCase(d.profile.name ?? d.netId).split(" ")[0];
  const prog = [d.profile.semester && `Semester ${d.profile.semester}`, d.profile.program, d.profile.section && `Sec ${d.profile.section}`].filter(Boolean).join(" · ");
  return (
    <div className="card overflow-hidden relative">
      <div className="absolute inset-0 opacity-90" style={{ background: "linear-gradient(110deg, transparent 35%, color-mix(in srgb, var(--brand-a) 22%, transparent), color-mix(in srgb, var(--brand-b) 26%, transparent))" }} />
      <div className="absolute -right-10 -top-16 w-72 h-72 rounded-full blur-3xl opacity-40" style={{ background: "var(--brand-b)" }} aria-hidden />
      <div className="relative p-6 md:p-7">
        <p className="text-xs txt-muted mb-1">{fmtDate(d.today.date, { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="font-display text-3xl md:text-4xl font-bold txt">
          {greeting(now)}, <span className="brand-text">{first}</span> <span className="inline-block">👋</span>
        </h1>
        <p className="txt-muted text-sm mt-2 flex items-center gap-2"><GraduationCap size={15} /> {prog}</p>
      </div>
    </div>
  );
}

/* ---------- stat strip ---------- */
function Stat({ icon: Icon, value, label, color }: { icon: React.ElementType; value: string; label: string; color: string }) {
  return (
    <div className="flex items-center gap-3 px-3 py-3 min-w-0 sm:flex-1">
      <div className="w-10 h-10 rounded-xl grid place-items-center shrink-0" style={{ background: `color-mix(in srgb, ${color} 15%, transparent)`, color }}>
        <Icon size={18} />
      </div>
      <div className="min-w-0">
        <p className="font-display text-xl font-bold txt leading-none truncate">{value}</p>
        <p className="text-xs txt-dim mt-1 truncate">{label}</p>
      </div>
    </div>
  );
}

const StatDivider = () => <span className="hidden sm:block w-px h-10 self-center" style={{ background: "var(--border)" }} />;

function StatStrip({ d }: { d: Snapshot }) {
  const sem = d.semester;
  return (
    <div className="card p-2">
      <div className="grid grid-cols-2 sm:flex sm:flex-wrap sm:items-center">
        <Stat icon={Layers} value={`${d.credits.courses}`} label="Courses" color="var(--brand-a)" />
        <StatDivider />
        <Stat icon={GraduationCap} value={`${d.credits.total}`} label="Credits" color="#22d3ee" />
        <StatDivider />
        <Stat icon={Percent} value="—" label="CGPA · Portal" color="#a855f7" />
        <StatDivider />
        <Stat icon={Flag} value={sem.end ? fmtDate(sem.end) : "—"} label="Last working day" color="#f59e0b" />
        <Link href="/planner" className="col-span-2 sm:ml-auto mt-1 sm:mt-0 flex items-center justify-center gap-2 text-sm font-medium px-4 py-2.5 m-1 rounded-xl brand-soft">
          <CalendarDays size={15} /> Academic Calendar <ArrowRight size={14} />
        </Link>
      </div>
    </div>
  );
}

/* ---------- semester ring ---------- */
function Ring({ pct, color }: { pct: number; color: string }) {
  const n = useCountUp(pct);
  const size = 128, r = size / 2 - 9, c = 2 * Math.PI * r;
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--ring-track)" strokeWidth={9} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={9} strokeLinecap="round" strokeDasharray={`${(n / 100) * c} ${c}`} style={{ filter: `drop-shadow(0 0 6px ${color}66)` }} />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-display text-2xl font-bold txt">{Math.round(n)}%</span>
        <span className="text-[10px] txt-dim uppercase tracking-wide">done</span>
      </div>
    </div>
  );
}

function SemLine({ icon: Icon, label, value, color }: { icon: React.ElementType; label: string; value: string; color: string }) {
  return (
    <div className="flex items-start gap-2.5">
      <Icon size={15} className="mt-0.5 shrink-0" style={{ color }} />
      <div><p className="text-sm txt">{label}</p><p className="text-xs txt-dim">{value}</p></div>
    </div>
  );
}

function SemesterCard({ d }: { d: Snapshot }) {
  const sem = d.semester;
  const nextHoliday = d.holidays.find((h) => h.date > d.today.date);
  const over = sem.status === "over";
  if (!sem.workingDays) return <Card title="Semester" icon={Flag}><Empty>No academic calendar available.</Empty></Card>;
  return (
    <Card title="Semester Progress" icon={CalendarCheck}>
      <div className="flex items-center gap-5">
        <Ring pct={sem.percent ?? 0} color={over ? "#22c55e" : "var(--brand-a)"} />
        <div className="space-y-3">
          <SemLine icon={CalendarCheck} label="Classes completed" value={`${sem.done}/${sem.workingDays} working days`} color="#22c55e" />
          <SemLine icon={PartyPopper} label="Next holiday" value={nextHoliday ? `${fmtDate(nextHoliday.date)} · ${nextHoliday.event.split(" - ")[0]}` : "—"} color="#f59e0b" />
          <SemLine icon={Flag} label="Semester status" value={over ? `Classes ended ${fmtDate(sem.end!)}` : `${sem.left} working days left`} color="var(--brand-a)" />
        </div>
      </div>
    </Card>
  );
}

/* ---------- today ---------- */
function TodayCard({ d, colors }: { d: Snapshot; colors: Record<string, string> }) {
  const now = useNow();
  const t = nowMinutes(now);
  const today = blocks(d.today.classes);
  const over = d.semester.status === "over";
  const current = today.find((b) => minutes(b.start) <= t && t < minutes(b.end));
  const badge = today.length === 0 ? <Chip color="#22c55e">No classes</Chip> : <Chip color="var(--brand-a)">{today.length} classes</Chip>;
  return (
    <Card title="Today's Schedule" icon={CalendarClock} action={badge}>
      {today.length === 0 ? (
        <div className="text-center py-6">
          <div className="w-14 h-14 rounded-2xl grid place-items-center mx-auto mb-3" style={{ background: "color-mix(in srgb, #22c55e 14%, transparent)" }}>
            <Coffee size={24} className="text-emerald-500" />
          </div>
          <p className="txt font-semibold">{over ? "Classes are over for this semester 🎉" : "No classes today 🎉"}</p>
          <p className="text-sm txt-dim mt-1">Time for assignments, projects or revision.</p>
        </div>
      ) : (
        <ul className="space-y-2">
          {today.map((b) => {
            const live = minutes(b.start) <= t && t < minutes(b.end);
            return (
              <li key={b.code + b.start} className="flex items-center gap-3 p-2.5 rounded-xl" style={{ background: live ? "var(--hover)" : "transparent" }}>
                <span className="w-1.5 self-stretch rounded-full" style={{ background: colors[b.code] }} />
                <div className="w-20 text-xs txt-muted shrink-0">{fmt12(b.start)}</div>
                <div className="min-w-0 flex-1"><p className="text-sm txt truncate">{b.title}</p><p className="text-xs txt-dim">{b.room || "—"}</p></div>
                {live && <Chip color="#22c55e">now</Chip>}
                {!live && current && minutes(b.start) > t && <Chip>next</Chip>}
              </li>
            );
          })}
        </ul>
      )}
    </Card>
  );
}

/* ---------- mini calendar ---------- */
function MiniCalendar({ d }: { d: Snapshot }) {
  const [month, setMonth] = useState(() => { const t = new Date(d.today.date + "T00:00:00"); return new Date(t.getFullYear(), t.getMonth(), 1); });
  const byDate = useMemo(() => Object.fromEntries(d.planner.map((e) => [e.date, e])), [d.planner]);
  const lead = (month.getDay() + 6) % 7;
  const daysIn = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  const cells: (Date | null)[] = [...Array(lead).fill(null), ...Array.from({ length: daysIn }, (_, i) => new Date(month.getFullYear(), month.getMonth(), i + 1))];
  return (
    <Card>
      <div className="flex items-center justify-between mb-3">
        <p className="text-sm font-semibold txt flex items-center gap-2"><CalendarDays size={15} style={{ color: "var(--brand-a)" }} />{month.toLocaleDateString("en-IN", { month: "long", year: "numeric" })}</p>
        <div className="flex gap-1">
          <button aria-label="Previous month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))} className="w-7 h-7 grid place-items-center rounded-lg hover-surface txt-muted"><ChevronLeft size={15} /></button>
          <button aria-label="Next month" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))} className="w-7 h-7 grid place-items-center rounded-lg hover-surface txt-muted"><ChevronRight size={15} /></button>
        </div>
      </div>
      <div className="grid grid-cols-7 gap-1 text-center text-[10px] txt-dim mb-1">{["M", "T", "W", "T", "F", "S", "S"].map((w, i) => <div key={i}>{w}</div>)}</div>
      <div className="grid grid-cols-7 gap-1">
        {cells.map((c, i) => {
          if (!c) return <div key={i} />;
          const k = iso(c); const e = byDate[k]; const today = k === d.today.date;
          const working = e?.dayOrder && e.inTerm !== false;
          return (
            <div key={k} className="aspect-square rounded-lg grid place-items-center relative text-xs" style={today ? { background: "var(--brand-a)", color: "#fff", fontWeight: 700 } : { color: "var(--txt-muted)" }}>
              {c.getDate()}
              <span className="absolute bottom-1 flex gap-0.5">
                {working && !today && <span className="w-1 h-1 rounded-full" style={{ background: "var(--brand-a)" }} />}
                {e?.holiday && <span className="w-1 h-1 rounded-full bg-amber-500" />}
              </span>
            </div>
          );
        })}
      </div>
      <div className="flex gap-4 mt-3 text-[10px] txt-dim">
        <span className="flex items-center gap-1"><span className="w-1.5 h-1.5 rounded-full" style={{ background: "var(--brand-a)" }} /> Working day</span>
        <span className="flex items-center gap-1"><span className="w-1.5 h-1.5 rounded-full bg-amber-500" /> Holiday</span>
      </div>
    </Card>
  );
}

/* ---------- weekly timetable ---------- */
const DAY_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri"];
function WeekTimetable({ d, colors }: { d: Snapshot; colors: Record<string, string> }) {
  const [off, setOff] = useState(0);
  const byDate = useMemo(() => Object.fromEntries(d.planner.map((e) => [e.date, e])), [d.planner]);
  const base = new Date(d.today.date + "T00:00:00");
  const monday = new Date(base); monday.setDate(base.getDate() - ((base.getDay() + 6) % 7) + off * 7);
  const week = DAY_LABELS.map((_, i) => { const dt = new Date(monday); dt.setDate(monday.getDate() + i); return dt; });
  const hours = d.timetable.hours;
  const lastUsed = Math.max(0, ...Object.values(d.timetable.days).flatMap((ps) => ps.map((p, i) => (p.course ? i : -1))));
  const cols = hours.slice(0, lastUsed + 1);
  const dayOrders = week.map((dt) => { const e = byDate[iso(dt)]; return e && e.inTerm !== false ? e.dayOrder : null; });
  const anyClass = dayOrders.some((o) => o);
  const span = `${fmtDate(iso(monday))} – ${fmtDate(iso(week[4]))}`;

  return (
    <Card className="lg:col-span-2">
      <div className="flex items-center justify-between mb-4 gap-3">
        <p className="text-sm font-semibold txt flex items-center gap-2"><CalendarClock size={15} style={{ color: "var(--brand-a)" }} /> Timetable <span className="txt-dim font-normal">· this week</span></p>
        <div className="flex items-center gap-2">
          <button aria-label="Previous week" onClick={() => setOff(off - 1)} className="w-7 h-7 grid place-items-center rounded-lg hover-surface txt-muted"><ChevronLeft size={15} /></button>
          <span className="text-xs txt-muted w-28 text-center">{span}</span>
          <button aria-label="Next week" onClick={() => setOff(off + 1)} className="w-7 h-7 grid place-items-center rounded-lg hover-surface txt-muted"><ChevronRight size={15} /></button>
        </div>
      </div>
      {!anyClass ? (
        <Empty>{d.semester.status === "over" ? "No classes this week — the semester's classes are over." : "No classes scheduled this week."}</Empty>
      ) : (
        <div className="overflow-x-auto -mx-2 px-2">
          <table className="w-full border-separate border-spacing-1 text-xs min-w-[560px]">
            <thead>
              <tr>
                <th className="w-12" />
                {week.map((dt, i) => {
                  const isToday = iso(dt) === d.today.date;
                  return (
                    <th key={i} className="font-normal pb-1">
                      <div className={`text-[11px] font-semibold ${isToday ? "brand-text" : "txt"}`}>{DAY_LABELS[i]}</div>
                      <div className="text-[10px] txt-dim">{dt.getDate()} {dt.toLocaleDateString("en-IN", { month: "short" })}</div>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {cols.map((h, hi) => (
                <tr key={h.hour}>
                  <th className="text-[10px] txt-dim font-normal text-right pr-1 align-top">{fmt12(h.start).replace(/ (AM|PM)/, "")}</th>
                  {dayOrders.map((ord, di) => {
                    const p = ord ? d.timetable.days[String(ord)]?.[hi] : null;
                    const c = p?.course;
                    return (
                      <td key={di} className="h-9 align-top">
                        {c ? (
                          <div title={`${c.title} · ${c.room}`} className="h-full rounded-md px-1 flex items-center justify-center text-[10px] font-semibold text-white" style={{ background: colors[c.code] }}>
                            {shortTitle(c.title)}
                          </div>
                        ) : (
                          <div className="h-full rounded-md" style={{ background: "var(--inset)" }} />
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

/* ---------- my courses ---------- */
function CoursesCard({ d, colors }: { d: Snapshot; colors: Record<string, string> }) {
  const unique = [...new Map(d.courses.map((c) => [c.code, c])).values()];
  return (
    <Card title="My Courses" icon={BookOpen} action={<Link href="/courses" className="text-xs brand-text font-medium">View all →</Link>}>
      <ul className="space-y-2">
        {unique.map((c) => (
          <Link key={c.code} href="/courses" className="flex items-center gap-3 p-2 rounded-xl hover-surface">
            <span className="w-9 h-9 rounded-lg grid place-items-center text-[10px] font-bold text-white shrink-0" style={{ background: colors[c.code] }}>{shortTitle(c.title)}</span>
            <div className="min-w-0 flex-1"><p className="text-sm txt truncate">{c.title}</p><p className="text-[11px] txt-dim">{c.code} · {c.credit ?? "—"} credits</p></div>
            <Chip color={colors[c.code]}>{c.slots[0] ?? "—"}</Chip>
          </Link>
        ))}
      </ul>
    </Card>
  );
}

/* ---------- upcoming ---------- */
function UpcomingCard({ d }: { d: Snapshot }) {
  const items = d.upcoming;
  return (
    <Card title="Upcoming" icon={CalendarDays} action={<Link href="/planner" className="text-xs brand-text font-medium">View all →</Link>}>
      {items.length === 0 ? <Empty>Nothing on the calendar.</Empty> : (
        <ul className="space-y-2.5">
          {items.map((e) => (
            <li key={e.date + e.event} className="flex items-center gap-3">
              <div className="w-11 shrink-0 text-center">
                <p className="text-sm font-bold txt leading-none">{new Date(e.date + "T00:00:00").getDate()}</p>
                <p className="text-[10px] txt-dim uppercase">{new Date(e.date + "T00:00:00").toLocaleDateString("en-IN", { month: "short" })}</p>
              </div>
              <p className="text-sm txt flex-1 min-w-0 truncate">{e.event.split(" - ")[0]}</p>
              {e.holiday && <Chip color="#f59e0b">Holiday</Chip>}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

/* ---------- quick actions ---------- */
const ACTIONS = [
  { href: "/timetable", label: "Timetable", icon: CalendarClock },
  { href: "/attendance", label: "Attendance", icon: Clock },
  { href: "/marks", label: "Marks", icon: BookOpen },
  { href: "/gpa", label: "GPA", icon: Calculator },
  { href: "/courses", label: "Courses", icon: Library },
  { href: "/planner", label: "Planner", icon: CalendarDays },
  { href: "/chat", label: "Ask AI", icon: MessageCircle },
];
function QuickActions() {
  return (
    <Card title="Quick Actions" icon={Sparkles}>
      <div className="grid grid-cols-3 gap-2">
        {ACTIONS.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href} className="flex flex-col items-center gap-1.5 p-3 rounded-xl hover-surface border" style={{ borderColor: "var(--border)" }}>
            <Icon size={18} style={{ color: "var(--brand-a)" }} />
            <span className="text-[11px] txt-muted text-center">{label}</span>
          </Link>
        ))}
      </div>
    </Card>
  );
}

function Dashboard({ d }: { d: Snapshot }) {
  const { refresh, loading } = useSnapshot();
  const colors = courseColors(d.courses);
  return (
    <div className="fade-up max-w-6xl mx-auto space-y-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs txt-dim">Synced {timeAgo(d.fetchedAt)}</p>
        <button onClick={refresh} disabled={loading} className="text-xs txt-muted hover-surface px-3 py-1.5 rounded-lg border disabled:opacity-50" style={{ borderColor: "var(--border)" }}>
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>
      <Hero d={d} />
      <StatStrip d={d} />
      <div className="grid lg:grid-cols-3 gap-5">
        <SemesterCard d={d} />
        <TodayCard d={d} colors={colors} />
        <MiniCalendar d={d} />
      </div>
      <div className="grid lg:grid-cols-3 gap-5">
        <WeekTimetable d={d} colors={colors} />
        <CoursesCard d={d} colors={colors} />
      </div>
      <div className="grid lg:grid-cols-3 gap-5">
        <UpcomingCard d={d} />
        <div className="lg:col-span-2"><QuickActions /></div>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return <WithData>{(d) => <Dashboard d={d} />}</WithData>;
}
