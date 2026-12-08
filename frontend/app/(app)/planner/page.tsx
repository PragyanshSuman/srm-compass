"use client";
import { useMemo, useState, useSyncExternalStore } from "react";
import { CalendarDays, ChevronLeft, ChevronRight, Plus, Trash2 } from "lucide-react";
import { Card, PageHeader, WithData } from "@/components/ui";
import { fmtDate } from "@/lib/format";
import type { PlannerDay, Snapshot } from "@/lib/types";

type Entry = { id: string; date: string; text: string; done: boolean };

// Personal entries stay in this browser (localStorage), per student.
const subscribe = (cb: () => void) => {
  window.addEventListener("storage", cb);
  return () => window.removeEventListener("storage", cb);
};

function useEntries(netId: string) {
  const key = `planner:${netId}`;
  const raw = useSyncExternalStore(subscribe, () => localStorage.getItem(key) ?? "[]", () => "[]");
  const entries = useMemo<Entry[]>(() => {
    try {
      return JSON.parse(raw);
    } catch {
      return [];
    }
  }, [raw]);
  const save = (next: Entry[]) => {
    localStorage.setItem(key, JSON.stringify(next));
    window.dispatchEvent(new StorageEvent("storage", { key }));
  };
  return [entries, save] as const;
}

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

function Planner({ d }: { d: Snapshot }) {
  const today = d.today.date;
  const [month, setMonth] = useState(() => {
    const t = new Date(today + "T00:00:00");
    return new Date(t.getFullYear(), t.getMonth(), 1);
  });
  const [selected, setSelected] = useState(today);
  const [text, setText] = useState("");
  const [entries, save] = useEntries(d.netId);

  const byDate = useMemo(() => Object.fromEntries(d.planner.map((p) => [p.date, p])) as Record<string, PlannerDay>, [d.planner]);

  const cells: (Date | null)[] = [];
  const lead = (month.getDay() + 6) % 7; // Monday first
  for (let i = 0; i < lead; i++) cells.push(null);
  const daysIn = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  for (let i = 1; i <= daysIn; i++) cells.push(new Date(month.getFullYear(), month.getMonth(), i));

  const sel = byDate[selected];
  const monthKey = iso(month).slice(0, 7);
  const monthEvents = d.planner.filter((p) => p.date.startsWith(monthKey) && p.event);
  const monthWorking = d.planner.filter((p) => p.date.startsWith(monthKey) && p.dayOrder && p.inTerm !== false).length;
  const selEntries = entries.filter((e) => e.date === selected);

  function add(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    save([...entries, { id: crypto.randomUUID(), date: selected, text: text.trim(), done: false }]);
    setText("");
  }

  return (
    <div className="fade-up max-w-5xl mx-auto">
      <PageHeader icon={CalendarDays} title="Planner" sub="Academic calendar with day orders, plus your own notes and deadlines" />
      <div className="grid lg:grid-cols-[1fr_320px] gap-6">
        <Card
          title={month.toLocaleDateString("en-IN", { month: "long", year: "numeric" })}
          action={
            <div className="flex gap-1">
              <button aria-label="Previous month" className="p-1.5 rounded-lg hover-surface" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))}><ChevronLeft size={16} /></button>
              <button aria-label="Next month" className="p-1.5 rounded-lg hover-surface" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))}><ChevronRight size={16} /></button>
            </div>
          }
        >
          <div className="grid grid-cols-7 gap-1 text-[11px] txt-dim mb-1">
            {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((w) => <div key={w} className="text-center">{w}</div>)}
          </div>
          <div className="grid grid-cols-7 gap-1">
            {cells.map((c, i) => {
              if (!c) return <div key={i} />;
              const k = iso(c);
              const p = byDate[k];
              const mine = entries.some((e) => e.date === k && !e.done);
              return (
                <button
                  key={k}
                  onClick={() => setSelected(k)}
                  className={`aspect-square rounded-lg p-1 text-left flex flex-col border transition ${
                    k === selected ? " brand-soft" : "border-transparent hover-surface"
                  } ${p?.holiday ? "bg-amber-500/10" : ""}`}
                >
                  <span className={`text-xs ${k === today ? "link font-bold" : "txt-muted"}`}>{c.getDate()}</span>
                  {p?.dayOrder && (
                    <span
                      className={`text-[10px] mt-auto ${p.inTerm === false ? "txt-dim line-through" : "text-emerald-300"}`}
                      title={p.inTerm === false ? "Day order for other programs, outside your term" : undefined}
                    >
                      D{p.dayOrder}
                    </span>
                  )}
                  <span className="flex gap-1 mt-0.5">
                    {p?.event && !p.holiday && p.audience !== "others" && <span className="w-1.5 h-1.5 rounded-full bg-sky-400" />}
                    {mine && <span className="w-1.5 h-1.5 rounded-full bg-violet-400" />}
                  </span>
                </button>
              );
            })}
          </div>
          <p className="text-[11px] txt-dim mt-3">D1–D5 = day order (struck out = outside your term) · amber = holiday · blue dot = event · purple dot = your note</p>

          <div className="mt-5 pt-4 border-t border-token">
            <p className="text-xs txt-muted mb-2">
              {monthWorking} of your working {monthWorking === 1 ? "day" : "days"} this month
              {d.semester.status === "over"
                ? ` · classes ended ${d.semester.end ? fmtDate(d.semester.end) : ""}`
                : d.semester.left != null && ` · ${d.semester.left} left this semester`}
            </p>
            {monthEvents.length === 0 ? (
              <p className="text-xs txt-dim">No events this month.</p>
            ) : (
              <ul className="space-y-1.5">
                {monthEvents.map((e) => (
                  <li key={e.date + e.event}>
                    <button onClick={() => setSelected(e.date)} className="flex gap-3 text-sm text-left w-full hover-surface rounded-lg px-1 py-0.5">
                      <span className="text-xs txt-dim w-14 shrink-0 pt-0.5">{fmtDate(e.date, { day: "numeric", weekday: "short" })}</span>
                      <span className={e.holiday ? "text-amber-300" : e.audience === "others" ? "txt-dim" : e.audience === "you" ? "text-sky-200" : "txt"}>
                        {e.event}
                        {e.audience === "you" && <span className="ml-1.5 text-[10px] text-sky-300">· for you</span>}
                        {e.audience === "others" && <span className="ml-1.5 text-[10px]">· other programs</span>}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </Card>

        <Card title={fmtDate(selected, { weekday: "long", day: "numeric", month: "long" })}>
          <p className="text-sm txt-muted mb-3">
            {sel?.dayOrder && sel.inTerm !== false
              ? `Day order ${sel.dayOrder}`
              : sel?.dayOrder
                ? `No classes for you (Day order ${sel.dayOrder} is for other programs)`
                : "No classes"}
            {sel?.event && (
              <span className={`block ${sel.holiday ? "text-amber-300" : sel.audience === "others" ? "txt-dim" : "txt"}`}>
                {sel.event}
                {sel.audience === "others" && " (not for your program)"}
              </span>
            )}
          </p>
          <ul className="space-y-2 mb-3">
            {selEntries.map((e) => (
              <li key={e.id} className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={e.done} onChange={() => save(entries.map((x) => (x.id === e.id ? { ...x, done: !x.done } : x)))} />
                <span className={`flex-1 ${e.done ? "line-through txt-dim" : "txt"}`}>{e.text}</span>
                <button aria-label="Delete" onClick={() => save(entries.filter((x) => x.id !== e.id))} className="txt-dim hover:text-red-300"><Trash2 size={13} /></button>
              </li>
            ))}
          </ul>
          <form onSubmit={add} className="flex gap-2">
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Add a note or deadline" className="flex-1 inset border border-token rounded-xl px-3 py-2 text-sm txt outline-none" />
            <button aria-label="Add" className="px-3 rounded-xl brand-soft link hover-surface"><Plus size={16} /></button>
          </form>
        </Card>
      </div>
    </div>
  );
}

export default function PlannerPage() {
  return <WithData>{(d) => <Planner d={d} />}</WithData>;
}
