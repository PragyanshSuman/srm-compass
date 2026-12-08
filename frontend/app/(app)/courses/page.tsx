"use client";
import { Library, MapPin, User } from "lucide-react";
import { Card, Chip, Empty, PageHeader, WithData } from "@/components/ui";
import { courseColors } from "@/lib/schedule";
import type { Course, Snapshot } from "@/lib/types";

const CAT_COLORS = ["#60a5fa", "#a78bfa", "#34d399", "#fbbf24", "#f472b6", "#22d3ee"];

/** Periods per week for a course row (theory and lab rows counted separately). */
function weeklyPeriods(d: Snapshot, c: Course) {
  return Object.values(d.timetable.days)
    .flat()
    .filter((p) => p.course?.code === c.code && p.course?.type === (c.type || c.category)).length;
}

function Courses({ d }: { d: Snapshot }) {
  const colors = courseColors(d.courses);
  const cats = Object.entries(d.credits.byCategory).sort((a, b) => b[1] - a[1]);
  const total = d.credits.total || 1;

  return (
    <div className="fade-up max-w-5xl mx-auto space-y-6">
      <PageHeader icon={Library} title="Courses" sub={`${d.credits.courses} courses · ${d.credits.total} credits${d.profile.term ? ` · ${d.profile.term}` : ""}`} />

      {cats.length > 0 && (
        <Card title="Credits by category">
          <div className="flex h-3 rounded-full overflow-hidden mb-3">
            {cats.map(([cat, cr], i) => (
              <div key={cat} style={{ width: `${(cr * 100) / total}%`, background: CAT_COLORS[i % CAT_COLORS.length] }} title={`${cat}: ${cr}`} />
            ))}
          </div>
          <div className="flex flex-wrap gap-x-5 gap-y-1.5 text-xs">
            {cats.map(([cat, cr], i) => (
              <span key={cat} className="flex items-center gap-1.5 txt-muted">
                <span className="w-2.5 h-2.5 rounded-sm" style={{ background: CAT_COLORS[i % CAT_COLORS.length] }} />
                {cat} <b className="txt">{cr}</b>
              </span>
            ))}
          </div>
        </Card>
      )}

      {d.courses.length === 0 ? (
        <Card><Empty>No registered courses found.</Empty></Card>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {d.courses.map((c) => {
            const per = weeklyPeriods(d, c);
            return (
              <div key={c.code + c.slot} className="card p-5 relative overflow-hidden">
                <div className="absolute inset-y-0 left-0 w-1" style={{ background: colors[c.code] }} />
                <div className="flex justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold txt">{c.title}</p>
                    <p className="text-xs txt-dim font-mono mt-0.5">{c.code}</p>
                  </div>
                  {c.credit != null && (
                    <div className="text-right shrink-0">
                      <p className="text-xl font-bold txt">{c.credit}</p>
                      <p className="text-[10px] txt-dim">credits</p>
                    </div>
                  )}
                </div>
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {c.type && <Chip color={colors[c.code]}>{c.type}</Chip>}
                  {c.category && <Chip>{c.category}</Chip>}
                  {per > 0 && <Chip color="#94a3b8">{per} periods / cycle</Chip>}
                </div>
                <dl className="grid grid-cols-2 gap-2 mt-4 text-xs">
                  <div className="flex items-center gap-1.5 txt-muted min-w-0"><User size={12} className="txt-dim shrink-0" /><span className="truncate">{c.faculty.replace(/\s*\(\d+\)\s*$/, "") || "—"}</span></div>
                  <div className="flex items-center gap-1.5 txt-muted"><MapPin size={12} className="txt-dim" />{c.room || "—"}</div>
                  <div className="col-span-2 txt-dim">Slots <span className="font-mono txt-muted">{c.slots.join(", ") || "—"}</span></div>
                </dl>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function CoursesPage() {
  return <WithData>{(d) => <Courses d={d} />}</WithData>;
}
