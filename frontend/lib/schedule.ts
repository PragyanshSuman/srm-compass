// Helpers for timetables: course colours, merged class blocks, and "now".
import { useEffect, useState } from "react";
import type { Course, Period } from "@/lib/types";

const PALETTE = ["#60a5fa", "#a78bfa", "#34d399", "#f472b6", "#fbbf24", "#22d3ee", "#fb923c", "#f87171", "#a3e635", "#e879f9"];

/** A stable colour per course code, in course-list order. */
export function courseColors(courses: Course[]): Record<string, string> {
  const codes = [...new Set(courses.map((c) => c.code))];
  return Object.fromEntries(codes.map((c, i) => [c, PALETTE[i % PALETTE.length]]));
}

const SMALL = new Set(["and", "of", "its", "in", "the", "for", "to", "&", "a", "an", "with"]);

/** "Neural Networks and Deep Learning" -> "NNDL". */
export function shortTitle(title: string) {
  const words = title.replace(/[^A-Za-z0-9 ]/g, " ").split(/\s+/).filter((w) => w && !SMALL.has(w.toLowerCase()));
  if (words.length === 1) return words[0].slice(0, 6);
  return words.map((w) => (/^[A-Z0-9]+$/.test(w) && w.length <= 4 ? w : w[0].toUpperCase())).join("").slice(0, 6);
}

export const minutes = (t: string) => {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
};

export function fmt12(t: string) {
  if (!t) return "";
  const [h, m] = t.split(":").map(Number);
  return `${((h + 11) % 12) + 1}:${String(m).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}

export type Block = {
  code: string;
  title: string;
  type: string;
  room: string;
  faculty: string;
  start: string;
  end: string;
  periods: number;
};

/** Merge back-to-back periods of the same class into one block. */
export function blocks(periods: Period[]): Block[] {
  const out: Block[] = [];
  for (const p of periods) {
    if (!p.course) continue;
    const last = out[out.length - 1];
    if (last && last.code === p.course.code && last.type === p.course.type && minutes(p.start) - minutes(last.end) <= 10) {
      last.end = p.end;
      last.periods += 1;
    } else {
      out.push({ ...p.course, start: p.start, end: p.end, periods: 1 });
    }
  }
  return out;
}

/** Current time, refreshed every `ms` milliseconds. */
export function useNow(ms = 30_000) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), ms);
    return () => clearInterval(id);
  }, [ms]);
  return now;
}

export const nowMinutes = (d: Date) => d.getHours() * 60 + d.getMinutes();

export function inMinutes(n: number) {
  if (n < 60) return `${n} min`;
  const h = Math.floor(n / 60);
  const m = n % 60;
  return m ? `${h} h ${m} min` : `${h} h`;
}

/** Animate a number from 0 to `value` once, on mount. */
export function useCountUp(value: number, ms = 900) {
  const [n, setN] = useState(0);
  useEffect(() => {
    let raf = 0;
    const t0 = performance.now();
    const tick = (t: number) => {
      const p = Math.min((t - t0) / ms, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      setN(value * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
      else setN(value);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, ms]);
  return n;
}
