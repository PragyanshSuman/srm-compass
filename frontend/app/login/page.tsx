"use client";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { GraduationCap, Loader2, Lock, MonitorX, User } from "lucide-react";
import { api, ApiError } from "@/lib/api";

const HINTS: Record<string, string> = {
  academia_account_not_found: "No Academia account matches that NetID. Check the spelling.",
  academia_credentials_rejected: "Wrong password. Use your Academia password.",
  academia_captcha_required:
    "Academia wants a captcha after too many attempts. Log in once at academia.srmist.edu.in, then try here again.",
  academia_pending_login_expired: "That sign-in attempt expired. Please log in again.",
  academia_unavailable: "Academia isn't responding right now. Try again in a minute.",
  rate_limited: "Too many attempts. Wait a minute and try again.",
};

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(params.get("expired") ? "Your session expired. Please log in again." : "");

  // Set when Academia says the account is at its concurrent-session limit.
  const [pendingId, setPendingId] = useState<string | null>(null);

  function done() {
    router.replace("/");
    router.refresh();
  }

  function fail(err: unknown) {
    const e2 = err as ApiError;
    if (e2.code === "academia_session_limit" && typeof e2.details.pendingId === "string") {
      setPendingId(e2.details.pendingId);
    } else {
      setPendingId(null);
      setError(HINTS[e2.code] ?? e2.message);
    }
    setBusy(false);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/auth/login", { method: "POST", body: JSON.stringify({ username, password }) });
      done();
    } catch (err) {
      fail(err);
    }
  }

  async function terminateAll() {
    setBusy(true);
    setError("");
    try {
      await api("/auth/terminate-sessions", { method: "POST", body: JSON.stringify({ pendingId }) });
      done();
    } catch (err) {
      setPendingId(null);
      fail(err);
    }
  }

  if (pendingId) {
    return (
      <div className="card p-7 w-full max-w-sm space-y-4">
        <div className="w-11 h-11 rounded-xl flex items-center justify-center bg-amber-500/15">
          <MonitorX size={20} className="text-amber-300" />
        </div>
        <div>
          <h1 className="text-lg font-bold txt">Too many active sessions</h1>
          <p className="text-sm txt-muted mt-1">
            Your Academia account has hit its limit of active sessions. To continue signing in, terminate all
            sessions. This signs you out of Academia on every other device and browser.
          </p>
        </div>
        <button
          onClick={terminateAll}
          disabled={busy}
          className="w-full rounded-xl py-2.5 text-sm font-semibold txt disabled:opacity-60 flex items-center justify-center gap-2 bg-red-500/80 hover:bg-red-500"
        >
          {busy && <Loader2 size={15} className="animate-spin" />}
          {busy ? "Terminating sessions…" : "Terminate all sessions"}
        </button>
        <button
          onClick={() => setPendingId(null)}
          disabled={busy}
          className="w-full rounded-xl py-2.5 text-sm txt-muted border border-token hover-surface"
        >
          Cancel
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="card p-7 w-full max-w-sm space-y-4">
      <div className="flex items-center gap-3 mb-2">
        <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#3b82f6,#8b5cf6)" }}>
          <GraduationCap size={20} className="txt" />
        </div>
        <div>
          <h1 className="text-lg font-bold txt">SRM Portal</h1>
          <p className="text-xs txt-muted">Log in with your Academia account</p>
        </div>
      </div>

      <label className="block">
        <span className="text-xs txt-muted">NetID or SRM email</span>
        <div className="mt-1 flex items-center gap-2 rounded-xl px-3 border border-token inset">
          <User size={15} className="txt-dim" />
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="ab1234"
            autoComplete="username"
            autoCapitalize="none"
            required
            className="w-full bg-transparent py-2.5 text-sm txt outline-none"
          />
          <span className="text-xs txt-dim whitespace-nowrap">{username.includes("@") ? "" : "@srmist.edu.in"}</span>
        </div>
      </label>

      <label className="block">
        <span className="text-xs txt-muted">Password</span>
        <div className="mt-1 flex items-center gap-2 rounded-xl px-3 border border-token inset">
          <Lock size={15} className="txt-dim" />
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
            className="w-full bg-transparent py-2.5 text-sm txt outline-none"
          />
        </div>
      </label>

      {error && <p className="text-xs text-red-300 bg-red-500/10 border border-red-500/20 rounded-xl p-3">{error}</p>}

      <button
        disabled={busy}
        className="w-full rounded-xl py-2.5 text-sm font-semibold txt disabled:opacity-60 flex items-center justify-center gap-2"
        style={{ background: "linear-gradient(135deg,#3b82f6,#8b5cf6)" }}
      >
        {busy && <Loader2 size={15} className="animate-spin" />}
        {busy ? "Signing in to Academia…" : "Log in"}
      </button>
      <p className="text-[11px] txt-dim text-center">
        Your password is sent to Academia to sign you in and is never saved.
      </p>
    </form>
  );
}

export default function LoginPage() {
  return (
    <main className="min-h-screen flex items-center justify-center p-4">
      <Suspense>
        <LoginForm />
      </Suspense>
    </main>
  );
}
