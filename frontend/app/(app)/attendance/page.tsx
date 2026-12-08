"use client";
import { useState } from "react";
import { Clock, Minus, Plus } from "lucide-react";
import { Card, Empty, PageHeader, PctBar, TurnedOff, WithData } from "@/components/ui";
import { pctColor } from "@/lib/format";
import type { AttendanceRow, Snapshot } from "@/lib/types";

/** "What if" simulator: attend or miss some upcoming classes and see the result. */
function Row({ a, min }: { a: AttendanceRow; min: number }) {
  const [attend, setAttend] = useState(0);
  const [miss, setMiss] = useState(0);
  const conducted = a.conducted + attend + miss;
  const present = a.present + attend;
  const pct = conducted ? Math.round((present * 10000) / conducted) / 100 : 0;
  const changed = attend + miss > 0;
  const color = pctColor(pct, min);

  return (
    <div className="p-4 rounded-xl inset border border-token">
      <div className="flex justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium txt truncate">{a.title || a.code}</p>
          <p className="text-xs txt-dim">
            {a.code} · {a.category} · {a.faculty || "—"}
          </p>
        </div>
        <div className="text-right shrink-0">
          <p className="text-xl font-bold" style={{ color }}>{pct}%</p>
          <p className="text-xs txt-dim">{present}/{conducted} h</p>
        </div>
      </div>
      <div className="my-3"><PctBar pct={pct} min={min} /></div>
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <p className={a.mustAttend ? "text-red-300" : "text-emerald-300"}>
          {a.mustAttend
            ? `Attend the next ${a.mustAttend} ${a.mustAttend === 1 ? "class" : "classes"} to reach ${min}%`
            : a.canSkip
              ? `You can miss ${a.canSkip} more ${a.canSkip === 1 ? "class" : "classes"} and stay above ${min}%`
              : `Right at the edge: don't miss the next class`}
        </p>
        <div className="flex items-center gap-2 txt-muted">
          <Stepper label="attend" value={attend} set={setAttend} />
          <Stepper label="miss" value={miss} set={setMiss} />
          {changed && (
            <button onClick={() => { setAttend(0); setMiss(0); }} className="link hover:link">reset</button>
          )}
        </div>
      </div>
    </div>
  );
}

function Stepper({ label, value, set }: { label: string; value: number; set: (n: number) => void }) {
  return (
    <span className="flex items-center gap-1 rounded-lg border border-token px-1.5 py-0.5">
      <button aria-label={`fewer to ${label}`} onClick={() => set(Math.max(0, value - 1))}><Minus size={12} /></button>
      <span className="w-14 text-center">{value} {label}</span>
      <button aria-label={`more to ${label}`} onClick={() => set(value + 1)}><Plus size={12} /></button>
    </span>
  );
}

function Attendance({ d }: { d: Snapshot }) {
  const s = d.attendanceSummary;
  const rows = [...d.attendance].sort((a, b) => a.percent - b.percent);
  if (d.unavailable.includes("attendance"))
    return (
      <div className="fade-up max-w-5xl mx-auto">
        <PageHeader icon={Clock} title="Attendance" />
        <TurnedOff what="attendance" />
      </div>
    );
  return (
    <div className="fade-up max-w-5xl mx-auto">
      <PageHeader icon={Clock} title="Attendance" sub={<>Overall <b style={{ color: pctColor(s.percent, s.minimum) }}>{s.percent}%</b> · minimum {s.minimum}% · use attend/miss to plan ahead</>} />
      <Card>
        {rows.length === 0 ? <Empty>No attendance recorded yet.</Empty> : (
          <div className="space-y-3">{rows.map((a) => <Row key={a.code + a.category} a={a} min={s.minimum} />)}</div>
        )}
      </Card>
    </div>
  );
}

export default function AttendancePage() {
  return <WithData>{(d) => <Attendance d={d} />}</WithData>;
}
