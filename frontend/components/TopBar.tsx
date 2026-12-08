"use client";
import { Bell, Moon, Search, Sun } from "lucide-react";
import { useSnapshot } from "@/components/SnapshotProvider";
import { useTheme } from "@/lib/theme";
import { titleCase } from "@/lib/format";

function initials(name: string) {
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? "")).toUpperCase() || "ME";
}

export default function TopBar() {
  const { data } = useSnapshot();
  const { toggle } = useTheme();
  const name = data ? titleCase(data.profile.name ?? data.netId) : "…";

  return (
    <header className="sticky top-0 z-40 flex items-center gap-3 px-4 md:px-8 h-16 border-b" style={{ borderColor: "var(--border)", background: "color-mix(in srgb, var(--bg) 72%, transparent)", backdropFilter: "blur(16px)" }}>
      {data?.profile.term && (
        <span className="hidden sm:inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-xl" style={{ background: "var(--inset)", border: "1px solid var(--border)" }}>
          {data.profile.term}
        </span>
      )}

      <button
        onClick={() => window.dispatchEvent(new Event("cmdk:open"))}
        className="flex-1 max-w-xl flex items-center gap-2 rounded-xl px-3 py-2 field text-left"
      >
        <Search size={15} className="txt-dim" />
        <span className="flex-1 text-sm txt-dim">Search pages, courses, actions…</span>
        <kbd className="hidden md:inline text-[10px] px-1.5 py-0.5 rounded txt-dim" style={{ background: "var(--inset)", border: "1px solid var(--border)" }}>Ctrl K</kbd>
      </button>

      <div className="flex items-center gap-1.5 ml-auto">
        <button onClick={toggle} aria-label="Toggle theme" className="w-9 h-9 grid place-items-center rounded-xl hover-surface border" style={{ borderColor: "var(--border)" }}>
          <Sun size={16} className="only-dark txt-muted" />
          <Moon size={16} className="only-light txt-muted" />
        </button>
        <button aria-label="Notifications" className="w-9 h-9 grid place-items-center rounded-xl hover-surface border relative" style={{ borderColor: "var(--border)" }}>
          <Bell size={16} className="txt-muted" />
          <span className="absolute top-2 right-2 w-1.5 h-1.5 rounded-full" style={{ background: "var(--brand-a)" }} />
        </button>
        <div className="flex items-center gap-2 pl-1.5">
          <div className="w-9 h-9 rounded-xl brand-grad grid place-items-center text-white text-xs font-bold">{data ? initials(name) : "…"}</div>
          <div className="hidden lg:block leading-tight">
            <p className="text-sm font-semibold txt">{name}</p>
            <p className="text-[11px] txt-dim">{data?.profile.regNo ?? ""}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
