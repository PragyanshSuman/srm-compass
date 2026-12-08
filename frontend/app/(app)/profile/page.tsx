"use client";
import { useCallback, useEffect, useState } from "react";
import { LogOut, Mail, Monitor, Phone, User, Users } from "lucide-react";
import { Card, PageHeader, WithData } from "@/components/ui";
import { useSnapshot } from "@/components/SnapshotProvider";
import { api } from "@/lib/api";
import { timeAgo, titleCase } from "@/lib/format";
import type { DeviceSession, Snapshot } from "@/lib/types";

const FIELDS: [keyof Snapshot["profile"], string][] = [
  ["regNo", "Registration number"],
  ["campus", "Campus"],
  ["term", "Current term"],
  ["program", "Program"],
  ["department", "Department"],
  ["specialization", "Specialization"],
  ["semester", "Semester"],
  ["section", "Section"],
  ["batch", "Batch"],
  ["mobile", "Mobile"],
];

function deviceName(ua: string) {
  const os = /Android/.test(ua) ? "Android" : /iPhone|iPad/.test(ua) ? "iOS" : /Windows/.test(ua) ? "Windows" : /Mac/.test(ua) ? "macOS" : /Linux/.test(ua) ? "Linux" : "Device";
  const br = /Edg\//.test(ua) ? "Edge" : /Chrome\//.test(ua) ? "Chrome" : /Firefox\//.test(ua) ? "Firefox" : /Safari\//.test(ua) ? "Safari" : "";
  return [br, os].filter(Boolean).join(" on ");
}

function Devices() {
  const [items, setItems] = useState<DeviceSession[] | null>(null);
  const load = useCallback(() => api<{ sessions: DeviceSession[] }>("/sessions").then((r) => setItems(r.sessions)).catch(() => setItems([])), []);
  useEffect(() => { load(); }, [load]);
  return (
    <Card title="Logged-in devices" icon={Monitor}>
      <ul className="divide-y divide-token">
        {(items ?? []).map((s) => (
          <li key={s.id} className="flex items-center justify-between py-2.5 text-sm gap-3">
            <div>
              <p className="txt">{deviceName(s.device)} {s.current && <span className="text-xs text-emerald-300 ml-1">this device</span>}</p>
              <p className="text-xs txt-dim">Last active {timeAgo(s.lastUsed)}</p>
            </div>
            {!s.current && (
              <button onClick={() => api(`/sessions/${s.id}`, { method: "DELETE" }).then(load)} className="text-xs text-red-300 hover:text-red-200">Sign out</button>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Profile({ d }: { d: Snapshot }) {
  const { logout } = useSnapshot();
  return (
    <div className="fade-up max-w-3xl mx-auto space-y-6">
      <PageHeader icon={User} title={titleCase(d.profile.name ?? d.netId)} sub={`${d.netId}@srmist.edu.in`} />
      <Card>
        <dl className="grid sm:grid-cols-2 gap-4">
          {FIELDS.filter(([k]) => d.profile[k]).map(([k, label]) => (
            <div key={k}>
              <dt className="text-xs txt-dim">{label}</dt>
              <dd className="text-sm txt">{d.profile[k]}</dd>
            </div>
          ))}
        </dl>
      </Card>
      {d.advisors.length > 0 && (
        <Card title="Advisors" icon={Users}>
          <div className="grid sm:grid-cols-2 gap-3">
            {d.advisors.map((a) => (
              <div key={a.role + a.name} className="rounded-xl p-4 inset border border-token">
                <p className="text-xs link">{a.role}</p>
                <p className="text-sm font-semibold txt mt-0.5">{a.name}</p>
                <div className="flex flex-wrap gap-2 mt-3">
                  {a.email && (
                    <a href={`mailto:${a.email}`} className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border border-token txt-muted hover-surface">
                      <Mail size={12} /> {a.email}
                    </a>
                  )}
                  {a.phone && (
                    <a href={`tel:${a.phone}`} className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg border border-token txt-muted hover-surface">
                      <Phone size={12} /> {a.phone}
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
      <Devices />
      <button onClick={logout} className="flex items-center gap-2 text-sm px-4 py-2.5 rounded-xl border border-token txt-muted hover-surface">
        <LogOut size={15} /> Log out
      </button>
    </div>
  );
}

export default function ProfilePage() {
  return <WithData>{(d) => <Profile d={d} />}</WithData>;
}
