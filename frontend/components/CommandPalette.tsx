"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  BookOpen, Calculator, CalendarClock, CalendarDays, Clock, CornerDownLeft, Download, LayoutDashboard,
  Library, LogOut, MessageCircle, RefreshCw, Search, Sun, User,
} from "lucide-react";
import { useSnapshot } from "@/components/SnapshotProvider";
import { useTheme } from "@/lib/theme";
import { buildTimetableIcs, download } from "@/lib/ics";
import { shortTitle } from "@/lib/schedule";

type Cmd = { id: string; label: string; hint?: string; group: string; icon: React.ElementType; run: () => void };

export default function CommandPalette() {
  const router = useRouter();
  const { data, refresh, logout } = useSnapshot();
  const { toggle } = useTheme();
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(0);
  const [note, setNote] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const openP = useCallback(() => {
    setQ(""); setSel(0); setNote(""); setOpen(true);
    setTimeout(() => inputRef.current?.focus(), 20);
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openP(); }
      else if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("cmdk:open", openP);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("cmdk:open", openP);
    };
  }, [openP]);

  const commands = useMemo<Cmd[]>(() => {
    const go = (href: string) => () => { router.push(href); setOpen(false); };
    const pages: Cmd[] = [
      { id: "p-dash", label: "Dashboard", group: "Go to", icon: LayoutDashboard, run: go("/") },
      { id: "p-tt", label: "Timetable", group: "Go to", icon: CalendarClock, run: go("/timetable") },
      { id: "p-att", label: "Attendance", group: "Go to", icon: Clock, run: go("/attendance") },
      { id: "p-marks", label: "Marks", group: "Go to", icon: BookOpen, run: go("/marks") },
      { id: "p-gpa", label: "GPA Calculator", group: "Go to", icon: Calculator, run: go("/gpa") },
      { id: "p-courses", label: "Courses", group: "Go to", icon: Library, run: go("/courses") },
      { id: "p-plan", label: "Planner", group: "Go to", icon: CalendarDays, run: go("/planner") },
      { id: "p-chat", label: "Ask AI", group: "Go to", icon: MessageCircle, run: go("/chat") },
      { id: "p-prof", label: "Profile", group: "Go to", icon: User, run: go("/profile") },
    ];
    const courses: Cmd[] = data
      ? [...new Map(data.courses.map((c) => [c.code, c])).values()].map((c) => ({
          id: "c-" + c.code, label: c.title, hint: `${c.code} · ${shortTitle(c.title)}`, group: "Courses", icon: BookOpen, run: go("/courses"),
        }))
      : [];
    const actions: Cmd[] = [
      { id: "a-theme", label: "Toggle light / dark theme", group: "Actions", icon: Sun, run: () => { toggle(); setOpen(false); } },
      {
        id: "a-ics", label: "Export timetable to calendar (.ics)", hint: "Google / Apple Calendar", group: "Actions", icon: Download,
        run: () => {
          if (!data) return;
          const { ics, count } = buildTimetableIcs(data);
          if (count === 0) { setNote("No upcoming classes to export."); return; }
          download("srm-timetable.ics", ics); setOpen(false);
        },
      },
      { id: "a-refresh", label: "Refresh data from Academia", group: "Actions", icon: RefreshCw, run: () => { refresh(); setOpen(false); } },
      { id: "a-logout", label: "Log out", group: "Actions", icon: LogOut, run: () => { logout(); setOpen(false); } },
    ];
    return [...pages, ...courses, ...actions];
  }, [data, router, toggle, refresh, logout]);

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase();
    return s ? commands.filter((c) => (c.label + " " + (c.hint ?? "") + " " + c.group).toLowerCase().includes(s)) : commands;
  }, [q, commands]);

  if (!open) return null;

  const cur = filtered.length ? Math.min(sel, filtered.length - 1) : 0;
  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setSel(Math.min(cur + 1, filtered.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setSel(Math.max(cur - 1, 0)); }
    else if (e.key === "Enter") { e.preventDefault(); filtered[cur]?.run(); }
  };

  const groups: string[] = [];
  filtered.forEach((c) => { if (!groups.includes(c.group)) groups.push(c.group); });

  return (
    <div className="fixed inset-0 z-[80] flex items-start justify-center pt-[12vh] px-4" style={{ background: "rgba(0,0,0,0.45)", backdropFilter: "blur(2px)" }} onClick={() => setOpen(false)}>
      <div className="w-full max-w-xl card overflow-hidden" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center gap-2 px-4 border-b" style={{ borderColor: "var(--border)" }}>
          <Search size={16} className="txt-dim" />
          <input ref={inputRef} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={onKeyDown} placeholder="Search pages, courses, actions…" className="flex-1 bg-transparent py-3.5 text-sm outline-none txt" />
          <kbd className="text-[10px] px-1.5 py-0.5 rounded txt-dim" style={{ background: "var(--inset)", border: "1px solid var(--border)" }}>Esc</kbd>
        </div>
        <div className="max-h-[52vh] overflow-y-auto py-2">
          {filtered.length === 0 && <p className="text-sm txt-dim text-center py-8">No matches.</p>}
          {groups.map((g) => (
            <div key={g}>
              <p className="text-[10px] uppercase tracking-wide txt-dim px-4 py-1.5">{g}</p>
              {filtered.filter((c) => c.group === g).map((c) => {
                const active = filtered.indexOf(c) === cur;
                const Icon = c.icon;
                return (
                  <button key={c.id} onMouseEnter={() => setSel(filtered.indexOf(c))} onClick={c.run} className="w-full flex items-center gap-3 px-4 py-2.5 text-left" style={active ? { background: "var(--hover)" } : undefined}>
                    <Icon size={16} style={{ color: active ? "var(--brand-a)" : "var(--txt-muted)" }} />
                    <span className="text-sm txt flex-1 truncate">{c.label}</span>
                    {c.hint && <span className="text-[11px] txt-dim truncate">{c.hint}</span>}
                    {active && <CornerDownLeft size={13} className="txt-dim" />}
                  </button>
                );
              })}
            </div>
          ))}
        </div>
        {note && <p className="text-xs txt-muted px-4 py-2 border-t" style={{ borderColor: "var(--border)" }}>{note}</p>}
      </div>
    </div>
  );
}
