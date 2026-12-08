"use client";
import { BookOpen } from "lucide-react";
import { Card, Empty, PageHeader, TurnedOff, WithData } from "@/components/ui";
import type { Snapshot } from "@/lib/types";

function Marks({ d }: { d: Snapshot }) {
  return (
    <div className="fade-up max-w-5xl mx-auto">
      <PageHeader icon={BookOpen} title="Internal marks" sub="Test-wise marks published on Academia" />
      {d.unavailable.includes("attendance") ? (
        <TurnedOff what="attendance and marks" />
      ) : d.marks.length === 0 ? (
        <Card><Empty>No internal marks published yet.</Empty></Card>
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {d.marks.map((m) => {
            const pct = m.max ? (m.scored / m.max) * 100 : 0;
            return (
              <Card key={m.code + m.type}>
                <div className="flex justify-between gap-3 mb-3">
                  <div className="min-w-0">
                    <p className="text-sm font-semibold txt truncate">{m.title || m.code}</p>
                    <p className="text-xs txt-dim">{m.code} · {m.type}{m.credit ? ` · ${m.credit} credits` : ""}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-xl font-bold txt">{m.scored}<span className="text-sm txt-dim">/{m.max}</span></p>
                    <p className="text-xs txt-dim">{pct.toFixed(0)}%</p>
                  </div>
                </div>
                <table className="w-full text-xs">
                  <tbody>
                    {m.tests.map((t) => (
                      <tr key={t.name} className="border-t border-token">
                        <td className="py-1.5 txt-muted">{t.name}</td>
                        <td className="py-1.5 text-right font-mono">
                          {t.absent ? <span className="text-red-300">Absent</span> : <span className="txt">{t.score ?? "—"}</span>}
                          <span className="txt-dim"> / {t.max}</span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function MarksPage() {
  return <WithData>{(d) => <Marks d={d} />}</WithData>;
}
