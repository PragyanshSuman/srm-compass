// Browser-side API client. Requests go to /api/* on this origin, which
// next.config.ts rewrites to the FastAPI backend, so the httpOnly session
// cookie is sent automatically.

export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
  }
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      credentials: "same-origin",
      ...init,
      headers: { "Content-Type": "application/json", ...(init.headers || {}) },
    });
  } catch {
    throw new ApiError(0, "network", "Can't reach the server. Is the API running?");
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = body?.error ?? {};
    throw new ApiError(res.status, err.code ?? "error", err.message ?? `Request failed (${res.status})`, err);
  }
  return body as T;
}

export const isAuthError = (e: unknown) =>
  e instanceof ApiError &&
  e.status === 401 &&
  ["session_required", "academia_session_expired"].includes(e.code);
