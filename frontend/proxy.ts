import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Optimistic check only: send visitors without a session cookie to /login.
// The API still validates the session on every request.
export function proxy(request: NextRequest) {
  const hasSession = request.cookies.has("srm_session");
  const { pathname } = request.nextUrl;

  if (!hasSession && pathname !== "/login") {
    return NextResponse.redirect(new URL("/login", request.url));
  }
  if (hasSession && pathname === "/login" && !request.nextUrl.searchParams.has("expired")) {
    return NextResponse.redirect(new URL("/", request.url));
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next|favicon.ico|.*\\.(?:png|svg|jpg|ico)$).*)"],
};
