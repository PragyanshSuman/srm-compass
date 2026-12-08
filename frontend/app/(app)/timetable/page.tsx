"use client";
import { useState } from "react";
import { CalendarClock, CalendarPlus, LayoutGrid, List, MapPin } from "lucide-react";
import { Card, Chip, Empty, PageHeader, WithData } from "@/components/ui";
import { blocks, courseColors, fmt12, minutes, nowMinutes, shortTitle, useNow } from "@/lib/schedule";
import { buildTimetableIcs, download } from "@/lib/ics";
import type { Snapshot } from "@/lib/types";

/** Week grid: rows are day orders, columns are hours. */
function Grid({ d, colors }: { d: Snapshot; colors: Record<string, string> }) {
  const now = useNow();
  const t = nowMinutes(now);
  const days = Object.keys(d.timetable.days).sort();
  const hours = d.timetable.hours;
  const todayDo = String(d.today.dayOrder ?? "");
  // Drop trailing hours nobody in this timetable has classes in (e.g. evening L slots).
  const lastUsed = Math.max(0, ...days.flatMap((k) => d.timetable.days[k].map((p, i) => (p.course ? i : -1))));
  const cols = hours.slice(0, lastUsed + 1);

  return (
    <div className="overflow-x-auto -mx-2 px-2">
      <table className="w-full border-separate border-spacing-1 text-xs min-w-[720px]">
        <thead>
          <tr>
            <th className="w-16" />
            {cols.map((h) => {
              const live = todayDo && h.start && minutes(h.start) <= t && t < minutes(h.end);
              return (
                <th key={h.hour} className={`font-normal text-[10px] pb-1 ${live ? "text-emerald-300" : "txt-dim"}`}>
                  <div className="txt-muted text-[11px] font-semibold">{h.hour}</div>
                  {fmt12(h.start).replace(/ (AM|PM)/, "")}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {days.map((k) => (
            <tr key={k}>
              <th className={`text-left text-xs font-semibold pr-1 ${k === todayDo ? "link" : "txt-muted"}`}>
                Day {k}
                {k === todayDo && <div className="text-[9px] text-emerald-300 font-normal">today</div>}
              </th>
              {cols.map((h, i) => {
                const p = d.timetable.days[k][i];
                const c = p?.course;
                const live = k === todayDo && h.start && minutes(h.start) <= t && t < minutes(h.end);
                return (
                  <td key={h.hour} className="h-14 align-top">
                    {c ? (
                      <div
                        title={`${c.title} · ${c.type} · ${c.room} · ${c.faculty}`}
                        className={`h-full rounded-lg px-1.5 py-1 flex flex-col justify-between ${live ? "ring-2 ring-emerald-400/70" : ""}`}
                        style={{ background: `${colors[c.code]}26`, borderLeft: `3px solid ${colors[c.code]}` }}
                      >
                        <span className="font-semibold txt leading-tight">{shortTitle(c.title)}</span>
                        <span className="text-[10px] txt-muted truncate">{c.room}</span>
                      </div>
                    ) : (
                      <div className={`h-full rounded-lg ${k === todayDo ? "inset" : "inset"}`} />
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DayList({ d, colors }: { d: Snapshot; colors: Record<string, string> }) {
  const days = Object.keys(d.timetable.days).sort();
  const [day, setDay] = useState(String(d.today.dayOrder ?? days[0] ?? "1"));
  const items = blocks(d.timetable.days[day] ?? []);
  return (
    <>
      <div className="flex gap-2 mb-4 overflow-x-auto">
        {days.map((k) => (
          <button
            key={k}
            onClick={() => setDay(k)}
            className={`px-4 py-2 rounded-xl text-sm whitespace-nowrap border ${k === day ? "brand-soft  link" : "border-token txt-muted "}`}
          >
            Day {k}
            {String(d.today.dayOrder) === k && <span className="ml-1 text-[10px] text-emerald-300">today</span>}
          </button>
        ))}
      </div>
      {items.length === 0 ? (
        <Empty>No classes on Day {day}.</Empty>
      ) : (
        <ul className="space-y-2">
          {items.map((b) => (
            <li key={b.code + b.start} className="flex items-center gap-4 p-3 rounded-xl inset">
              <div className="w-1.5 self-stretch rounded-full" style={{ background: colors[b.code] }} />
              <div className="w-32 shrink-0 text-xs txt-muted">
                <p className="txt font-semibold">{fmt12(b.start)}</p>
                <p>to {fmt12(b.end)}</p>
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-sm txt truncate">{b.title}</p>
                <p className="text-xs txt-dim flex items-center gap-1 flex-wrap">
                  <MapPin size={11} /> {b.room || "—"} · {b.faculty}
                </p>
              </div>
              <Chip color={colors[b.code]}>{b.type}</Chip>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function Timetable({ d }: { d: Snapshot }) {
  const [view, setView] = useState<"grid" | "list">("grid");
  const colors = courseColors(d.courses);
  const empty = Object.keys(d.timetable.days).length === 0;
  const legend = [...new Map(d.courses.map((c) => [c.code, c])).values()];
  const [exported, setExported] = useState(false);
  const exportIcs = () => {
    const { ics, count } = buildTimetableIcs(d);
    if (!count) return;
    download("srm-timetable.ics", ics);
    setExported(true);
    setTimeout(() => setExported(false), 2500);
  };

  return (
    <div className="fade-up max-w-6xl mx-auto">
      <PageHeader
        icon={CalendarClock}
        title="Timetable"
        sub={[
          d.semester.status === "over"
            ? "Classes are over for this semester"
            : d.today.dayOrder
              ? `Today is Day ${d.today.dayOrder}`
              : "No classes today",
          d.profile.batch && `Batch ${d.profile.batch}`,
        ].filter(Boolean).join(" · ")}
      />
      {empty ? (
        <Card><Empty>Couldn&apos;t build your timetable from Academia.</Empty></Card>
      ) : (
        <Card
          action={
            <div className="flex items-center gap-2">
              <button onClick={exportIcs} className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-xl brand-soft">
                <CalendarPlus size={13} /> {exported ? "Downloaded ✓" : "Add to Calendar"}
              </button>
              <div className="flex rounded-xl border border-token p-0.5 text-xs">
                {([["grid", LayoutGrid, "Week"], ["list", List, "Day"]] as const).map(([v, Icon, label]) => (
                  <button key={v} onClick={() => setView(v)} className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg ${view === v ? "inset txt" : "txt-muted"}`}>
                    <Icon size={13} /> {label}
                  </button>
                ))}
              </div>
            </div>
          }
          title={view === "grid" ? "Week by day order" : "Day view"}
        >
          {view === "grid" ? <Grid d={d} colors={colors} /> : <DayList d={d} colors={colors} />}
          {view === "grid" && (
            <div className="flex flex-wrap gap-x-4 gap-y-2 mt-4 pt-4 border-t border-token">
              {legend.map((c) => (
                <span key={c.code} className="flex items-center gap-1.5 text-xs txt-muted">
                  <span className="w-2.5 h-2.5 rounded-sm" style={{ background: colors[c.code] }} />
                  <b className="txt">{shortTitle(c.title)}</b> {c.title}
                </span>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

export default function TimetablePage() {
  return <WithData>{(d) => <Timetable d={d} />}</WithData>;
}
