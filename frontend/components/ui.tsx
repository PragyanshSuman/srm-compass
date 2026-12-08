"use client";
import { AlertTriangle, Loader2, RefreshCw } from "lucide-react";
import { useSnapshot } from "@/components/SnapshotProvider";
import { pctColor, timeAgo } from "@/lib/format";
import type { Snapshot } from "@/lib/types";

export function Card({
  title, icon: Icon, action, children, className = "",
}: {
  title?: string;
  icon?: React.ElementType;
  action?: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`card p-5 md:p-6 ${className}`}>
      {(title || action) && (
        <div className="flex items-center justify-between mb-4 gap-3">
          <h2 className="text-sm font-semibold txt flex items-center gap-2">
            {Icon && <Icon size={16} style={{ color: "var(--brand-a)" }} />}
            {title}
          </h2>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageHeader({ icon: Icon, title, sub }: { icon: React.ElementType; title: string; sub?: React.ReactNode }) {
  const { data, loading, refresh } = useSnapshot();
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 mb-6">
      <div>
        <h1 className="font-display text-2xl md:text-3xl font-bold txt flex items-center gap-3">
          <Icon style={{ color: "var(--brand-a)" }} size={26} />
          {title}
        </h1>
        {sub && <p className="txt-muted mt-1 text-sm">{sub}</p>}
      </div>
      <button
        onClick={refresh}
        disabled={loading}
        className="flex items-center gap-2 text-xs px-3 py-2 rounded-xl txt-muted hover-surface border disabled:opacity-50"
        style={{ borderColor: "var(--border)" }}
        title="Fetch fresh data from Academia"
      >
        <RefreshCw size={13} className={loading ? "animate-spin" : ""} />
        {data ? `Updated ${timeAgo(data.fetchedAt)}` : "Refresh"}
      </button>
    </div>
  );
}

export function PctBar({ pct, min = 75 }: { pct: number; min?: number }) {
  const color = pctColor(pct, min);
  return (
    <div className="relative h-1.5 rounded-full" style={{ background: "var(--ring-track)" }}>
      <div className="h-full rounded-full transition-all duration-700" style={{ width: `${Math.min(pct, 100)}%`, background: color }} />
      <div className="absolute h-3 w-px" style={{ top: -3, left: `${min}%`, background: "var(--txt-dim)" }} title={`${min}% minimum`} />
    </div>
  );
}

/** Shown when SRM has switched an Academia page off. */
export function TurnedOff({ what }: { what: string }) {
  return (
    <div className="rounded-2xl p-4 text-sm flex gap-3 items-start" style={{ background: "rgba(245,158,11,0.1)", border: "1px solid rgba(245,158,11,0.28)" }}>
      <AlertTriangle size={16} className="text-amber-500 shrink-0 mt-0.5" />
      <p style={{ color: "var(--txt-muted)" }}>
        SRM has turned off the {what} page on Academia for now (&quot;Page inaccessible&quot;). It will show up here as soon as
        they turn it back on.
      </p>
    </div>
  );
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <p className="text-sm txt-dim py-6 text-center">{children}</p>;
}

/** Renders loading / error states, then `children(data)` once loaded. */
export function WithData({ children }: { children: (data: Snapshot) => React.ReactNode }) {
  const { data, error, loading, refresh } = useSnapshot();
  if (data) return <>{children(data)}</>;
  if (error)
    return (
      <div className="card p-8 text-center max-w-lg mx-auto mt-16">
        <AlertTriangle className="mx-auto text-amber-500 mb-3" />
        <p className="txt font-semibold">Couldn&apos;t load your data</p>
        <p className="text-sm txt-muted mt-1">{error.message}</p>
        <button onClick={refresh} className="mt-4 text-sm px-4 py-2 rounded-xl brand-soft">
          Try again
        </button>
      </div>
    );
  return <Skeleton note={loading ? "Fetching your data from Academia…" : ""} />;
}

function Skeleton({ note }: { note: string }) {
  const bar = "rounded-2xl animate-pulse";
  const st = { background: "var(--inset)" };
  return (
    <div className="max-w-6xl mx-auto" aria-busy="true">
      <div className="flex items-center gap-2 text-xs txt-dim mb-4">
        <Loader2 size={13} className="animate-spin" style={{ color: "var(--brand-a)" }} /> {note}
      </div>
      <div className={`${bar} h-28 mb-6`} style={st} />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {[0, 1, 2, 3].map((i) => <div key={i} className={`${bar} h-24`} style={st} />)}
      </div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className={`${bar} h-64`} style={st} />
        <div className={`${bar} h-64`} style={st} />
      </div>
    </div>
  );
}

/** Small rounded label. */
export function Chip({ children, color = "var(--txt-muted)" }: { children: React.ReactNode; color?: string }) {
  const bg = color.startsWith("#") ? `${color}1f` : `color-mix(in srgb, ${color} 15%, transparent)`;
  const bd = color.startsWith("#") ? `${color}33` : `color-mix(in srgb, ${color} 30%, transparent)`;
  return (
    <span className="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-medium whitespace-nowrap" style={{ color, background: bg, border: `1px solid ${bd}` }}>
      {children}
    </span>
  );
}
