"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, isAuthError, ApiError } from "@/lib/api";
import type { Snapshot } from "@/lib/types";

type Ctx = {
  data: Snapshot | null;
  error: ApiError | null;
  loading: boolean;
  refresh: () => Promise<void>;
  logout: () => Promise<void>;
};

const SnapshotContext = createContext<Ctx | null>(null);

export function SnapshotProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [data, setData] = useState<Snapshot | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);

  type Result = { data: Snapshot } | { error: ApiError } | { auth: true };

  const request = useCallback(async (refresh: boolean): Promise<Result> => {
    try {
      return { data: await api<Snapshot>(`/student/snapshot${refresh ? "?refresh=true" : ""}`) };
    } catch (e) {
      return isAuthError(e) ? { auth: true } : { error: e as ApiError };
    }
  }, []);

  const apply = useCallback(
    (r: Result) => {
      if ("auth" in r) {
        router.replace("/login?expired=1");
        return;
      }
      if ("data" in r) setData(r.data);
      else setError(r.error);
      setLoading(false);
    },
    [router],
  );

  useEffect(() => {
    let live = true;
    request(false).then((r) => live && apply(r));
    return () => {
      live = false;
    };
  }, [request, apply]);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    apply(await request(true));
  }, [request, apply]);

  const logout = useCallback(async () => {
    await api("/auth/logout", { method: "POST" }).catch(() => {});
    router.replace("/login");
  }, [router]);

  return (
    <SnapshotContext.Provider value={{ data, error, loading, refresh, logout }}>
      {children}
    </SnapshotContext.Provider>
  );
}

export function useSnapshot() {
  const ctx = useContext(SnapshotContext);
  if (!ctx) throw new Error("useSnapshot must be used inside SnapshotProvider");
  return ctx;
}
