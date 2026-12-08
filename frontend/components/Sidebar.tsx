"use client";
import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, BookOpen, Clock, User, GraduationCap, AlertTriangle, Calculator,
  CalendarDays, CalendarClock, MessageCircle, LogOut, Library, MoreHorizontal, X,
} from "lucide-react";
import { useSnapshot } from "@/components/SnapshotProvider";
import { titleCase } from "@/lib/format";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/timetable", label: "Timetable", icon: CalendarClock },
  { href: "/attendance", label: "Attendance", icon: Clock },
  { href: "/marks", label: "Marks", icon: BookOpen },
  { href: "/gpa", label: "GPA", icon: Calculator },
  { href: "/courses", label: "Courses", icon: Library },
  { href: "/planner", label: "Planner", icon: CalendarDays },
  { href: "/chat", label: "Ask AI", icon: MessageCircle },
  { href: "/profile", label: "Profile", icon: User },
];
const MOBILE_MAIN = ["/", "/timetable", "/attendance", "/planner"];

const navClass = (active: boolean) =>
  `flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 border ${
    active ? "brand-soft" : "txt-muted border border-transparent hover-surface"
  }`;

export default function Sidebar() {
  const path = usePathname();
  const { data, logout } = useSnapshot();
  const [more, setMore] = useState(false);
  const below = data?.attendanceSummary.below ?? 0;
  const mobileMain = navItems.filter((n) => MOBILE_MAIN.includes(n.href));
  const mobileMore = navItems.filter((n) => !MOBILE_MAIN.includes(n.href));

  return (
    <>
      <aside
        className="hidden md:flex fixed top-0 left-0 h-screen w-64 z-50 flex-col"
        style={{ background: "var(--nav)", backdropFilter: "blur(22px) saturate(150%)", borderRight: "1px solid var(--border)" }}
      >
        <div className="px-6 py-5 border-b" style={{ borderColor: "var(--border)" }}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl brand-grad grid place-items-center">
              <GraduationCap size={18} className="text-white" />
            </div>
            <div>
              <p className="font-display text-base font-bold txt">SRM Portal</p>
              <p className="text-xs txt-dim">{data?.profile.term ?? "Student Dashboard"}</p>
            </div>
          </div>
        </div>

        <Link href="/profile" className="mx-4 my-4 p-4 rounded-xl block brand-soft hover:brightness-105 transition">
          <p className="text-sm font-bold txt leading-tight truncate">{data ? titleCase(data.profile.name ?? data.netId) : "…"}</p>
          <p className="text-xs mt-1 txt-muted truncate">
            {data ? [data.profile.regNo, data.profile.semester && `Sem ${data.profile.semester}`, data.profile.section].filter(Boolean).join(" · ") : " "}
          </p>
        </Link>

        <nav className="flex-1 px-3 space-y-1 overflow-y-auto">
          {navItems.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className={navClass(path === href)}>
              <Icon size={17} /> {label}
            </Link>
          ))}
        </nav>

        {below > 0 && (
          <Link href="/attendance" className="mx-4 mb-3 p-3 rounded-xl block" style={{ background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.25)" }}>
            <div className="flex items-center gap-2 mb-1">
              <AlertTriangle size={13} className="text-red-400" />
              <p className="text-xs font-semibold text-red-400">Attendance alert</p>
            </div>
            <p className="text-xs txt-muted">{below} {below === 1 ? "course is" : "courses are"} below {data?.attendanceSummary.minimum}%.</p>
          </Link>
        )}

        <button onClick={logout} className="mx-4 mb-5 flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm txt-muted hover-surface">
          <LogOut size={15} /> Log out
        </button>
      </aside>

      {/* Mobile bottom bar */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-50 grid grid-cols-5 border-t pt-2 pb-[max(0.5rem,env(safe-area-inset-bottom))]" style={{ background: "var(--nav)", backdropFilter: "blur(20px)", borderColor: "var(--border)" }}>
        {mobileMain.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href} className={`flex flex-col items-center gap-0.5 text-[10px] ${path === href ? "brand-text font-semibold" : "txt-dim"}`}>
            <Icon size={19} /> {label === "Dashboard" ? "Home" : label}
          </Link>
        ))}
        <button onClick={() => setMore(true)} className={`flex flex-col items-center gap-0.5 text-[10px] ${mobileMore.some((n) => n.href === path) ? "brand-text font-semibold" : "txt-dim"}`}>
          <MoreHorizontal size={19} /> More
        </button>
      </nav>

      {more && (
        <div className="md:hidden fixed inset-0 z-[60]" style={{ background: "rgba(0,0,0,0.5)" }} onClick={() => setMore(false)}>
          <div className="absolute bottom-0 inset-x-0 rounded-t-3xl p-4 pb-8 space-y-1" style={{ background: "var(--card-solid)", borderTop: "1px solid var(--border)" }} onClick={(e) => e.stopPropagation()}>
            <div className="flex justify-between items-center px-2 pb-2">
              <p className="text-sm font-semibold txt">More</p>
              <button aria-label="Close" onClick={() => setMore(false)} className="txt-muted"><X size={18} /></button>
            </div>
            {mobileMore.map(({ href, label, icon: Icon }) => (
              <Link key={href} href={href} onClick={() => setMore(false)} className={navClass(path === href)}>
                <Icon size={17} /> {label}
              </Link>
            ))}
            <button onClick={logout} className="w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-sm text-red-400 hover-surface">
              <LogOut size={17} /> Log out
            </button>
          </div>
        </div>
      )}
    </>
  );
}
