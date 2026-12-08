"use client";
import { useMemo, useState } from "react";
import { Calculator, RotateCcw } from "lucide-react";
import { Card, Chip, Empty, PageHeader, WithData } from "@/components/ui";
import { courseColors, shortTitle } from "@/lib/schedule";
import { GRADES, gradeColor, sgpa } from "@/lib/grades";
import type { Snapshot } from "@/lib/types";

function useGrades(key: string) {
  const [map, setMap] = useState<Record<string, string>>(() => {
    if (typeof window === "undefined") return {};
    try {
      return JSON.parse(localStorage.getItem(key) ?? "{}");
    } catch {
      return {};
    }
  });
  const set = (code: string, grade: string) => {
    setMap((m) => {
      const next = { ...m };
      if (grade) next[code] = grade;
      else delete next[code];
      try {
        localStorage.setItem(key, JSON.stringify(next));
      } catch {}
      return next;
    });
  };
  const reset = () => {
    setMap({});
    try {
      localStorage.removeItem(key);
    } catch {}
  };
  return { map, set, reset };
}

function Gpa({ d }: { d: Snapshot }) {
  const courses = useMemo(() => [...new Map(d.courses.map((c) => [c.code, c])).values()], [d.courses]);
  const colors = courseColors(d.courses);
  const { map, set, reset } = useGrades(`grades:${d.netId}:${d.profile.term ?? ""}`);

  const rows = courses.map((c) => ({ ...c, grade: map[c.code] ?? "" }));
  const { sgpa: value, credits } = sgpa(rows.map((r) => ({ credit: r.credit ?? 0, grade: r.grade || null })));
  const totalCredits = courses.reduce((a, c) => a + (c.credit ?? 0), 0);
  const graded = rows.filter((r) => r.grade).length;

  return (
    <div className="fade-up max-w-4xl mx-auto">
      <PageHeader icon={Calculator} title="GPA Calculator" sub="Pick the grade you expect in each course to estimate this semester's SGPA" />

      {courses.length === 0 ? (
        <Card><Empty>No registered courses found.</Empty></Card>
      ) : (
        <div className="grid md:grid-cols-[1fr_300px] gap-5 items-start">
          <Card>
            <div className="flex items-center justify-between mb-3">
              <p className="text-sm font-semibold txt">Your courses</p>
              <button onClick={reset} className="flex items-center gap-1.5 text-xs txt-muted hover-surface px-2.5 py-1.5 rounded-lg border border-token">
                <RotateCcw size={12} /> Reset
              </button>
            </div>
            <ul className="space-y-2">
              {rows.map((c) => (
                <li key={c.code} className="flex items-center gap-3 p-2.5 rounded-xl inset">
                  <span className="w-9 h-9 rounded-lg grid place-items-center text-[10px] font-bold text-white shrink-0" style={{ background: colors[c.code] }}>{shortTitle(c.title)}</span>
                  <div className="min-w-0 flex-1">
                    <p className="text-sm txt truncate">{c.title}</p>
                    <p className="text-[11px] txt-dim">{c.code} · {c.credit ?? "—"} credits</p>
                  </div>
                  <select
                    value={c.grade}
                    onChange={(e) => set(c.code, e.target.value)}
                    className="field rounded-lg px-2.5 py-1.5 text-sm outline-none cursor-pointer"
                    style={{ color: c.grade ? gradeColor(c.grade) : "var(--txt-dim)", fontWeight: c.grade ? 700 : 400 }}
                  >
                    <option value="">Grade</option>
                    {GRADES.map((g) => <option key={g.label} value={g.label}>{g.label} ({g.points})</option>)}
                  </select>
                </li>
              ))}
            </ul>
          </Card>

          <div className="space-y-5 md:sticky md:top-20">
            <Card className="text-center">
              <p className="text-xs txt-dim uppercase tracking-wide">Estimated SGPA</p>
              <p className="font-display text-5xl font-bold my-2" style={{ color: value ? gradeColor(value >= 9 ? "O" : value >= 7 ? "A" : value >= 5 ? "C" : "F / Ab") : "var(--txt-dim)" }}>
                {graded ? value.toFixed(3) : "—"}
              </p>
              <p className="text-xs txt-muted">{graded}/{courses.length} courses · {credits}/{totalCredits} credits graded</p>
              <div className="h-1.5 rounded-full mt-4" style={{ background: "var(--ring-track)" }}>
                <div className="h-full rounded-full transition-all duration-500" style={{ width: `${(value / 10) * 100}%`, background: "linear-gradient(90deg, var(--brand-a), var(--brand-b))" }} />
              </div>
            </Card>
            <Card>
              <p className="text-sm font-semibold txt mb-2">Grade points</p>
              <div className="flex flex-wrap gap-1.5">
                {GRADES.map((g) => <Chip key={g.label} color={gradeColor(g.label)}>{g.label} = {g.points}</Chip>)}
              </div>
              <p className="text-[11px] txt-dim mt-3">Estimate only. Your official SGPA/CGPA comes from the Student Portal.</p>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

export default function GpaPage() {
  return <WithData>{(d) => <Gpa d={d} />}</WithData>;
}
