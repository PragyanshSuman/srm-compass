// Build an iCalendar (.ics) file of the student's upcoming classes so they can
// import it into Google/Apple/Outlook calendars with a reminder before each class.
import { blocks, minutes } from "@/lib/schedule";
import type { Snapshot } from "@/lib/types";

const pad = (n: number) => String(n).padStart(2, "0");

/** Floating local datetime stamp: YYYYMMDDTHHMMSS (no TZ = calendar's local time). */
function stamp(dateIso: string, hhmm: string) {
  return dateIso.replace(/-/g, "") + "T" + hhmm.replace(":", "") + "00";
}

function esc(s: string) {
  return (s || "").replace(/[\\;,]/g, (c) => "\\" + c).replace(/\n/g, "\\n");
}

export function buildTimetableIcs(d: Snapshot): { ics: string; count: number } {
  const byDate = Object.fromEntries(d.planner.map((e) => [e.date, e]));
  const start = d.term.start && d.term.start > d.today.date ? d.term.start : d.today.date;
  const end = d.term.end ?? d.today.date;
  const events: string[] = [];
  let count = 0;

  for (let dt = new Date(start + "T00:00:00"); ; dt.setDate(dt.getDate() + 1)) {
    const iso = `${dt.getFullYear()}-${pad(dt.getMonth() + 1)}-${pad(dt.getDate())}`;
    if (iso > end) break;
    const entry = byDate[iso];
    if (!entry || entry.inTerm === false || !entry.dayOrder) continue;
    const periods = d.timetable.days[String(entry.dayOrder)] ?? [];
    for (const b of blocks(periods)) {
      if (!b.start || !b.end || minutes(b.end) <= minutes(b.start)) continue;
      count++;
      events.push(
        [
          "BEGIN:VEVENT",
          `UID:${iso}-${b.code}-${b.start.replace(":", "")}@srm-portal`,
          `DTSTART:${stamp(iso, b.start)}`,
          `DTEND:${stamp(iso, b.end)}`,
          `SUMMARY:${esc(b.title)}`,
          `LOCATION:${esc(b.room || "")}`,
          `DESCRIPTION:${esc([b.code, b.type, b.faculty].filter(Boolean).join(" · "))}`,
          "BEGIN:VALARM",
          "TRIGGER:-PT15M",
          "ACTION:DISPLAY",
          `DESCRIPTION:${esc(b.title)} in 15 min`,
          "END:VALARM",
          "END:VEVENT",
        ].join("\r\n"),
      );
    }
  }

  const ics = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//SRM Portal//Timetable//EN",
    "CALSCALE:GREGORIAN",
    `X-WR-CALNAME:${esc(`Classes · ${d.profile.term ?? "SRM"}`)}`,
    ...events,
    "END:VCALENDAR",
  ].join("\r\n");
  return { ics, count };
}

export function download(filename: string, text: string, type = "text/calendar") {
  const url = URL.createObjectURL(new Blob([text], { type: `${type};charset=utf-8` }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
