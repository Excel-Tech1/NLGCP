/**
 * Supervisor gate (Next 16 proxy convention, formerly middleware).
 *
 * Protects the Mission Control dashboard at the root route (``/`` renders
 * the same dashboard as ``/dashboard`` — AUD-01) and ``/dashboard/*``, plus
 * the server-side control proxy (/control-api/*). When a supervisor password
 * hash + session secret are configured (server env only), requests need
 * a valid httpOnly session cookie (see lib/supervisor/session.ts);
 * unauthenticated dashboard hits redirect to /supervisor-login and
 * control-api hits get an honest 401. When unconfigured this is a lab
 * no-op, matching the API read-token convention; the staging compose
 * requires both variables so deployments cannot run open by accident.
 */
import { NextResponse, type NextRequest } from "next/server";

import {
  cookieValueFromHeader,
  SUPERVISOR_COOKIE_NAME,
  supervisorConfigFromEnv,
  supervisorGateDecision,
} from "./lib/supervisor/session";

export function proxy(request: NextRequest) {
  const decision = supervisorGateDecision({
    cookieValue: cookieValueFromHeader(
      request.headers.get("cookie") ?? undefined,
      SUPERVISOR_COOKIE_NAME,
    ),
    config: supervisorConfigFromEnv(),
  });
  if (decision === "allow") {
    return NextResponse.next();
  }
  const { pathname } = request.nextUrl;
  if (pathname.startsWith("/control-api")) {
    return NextResponse.json(
      { detail: "SUPERVISOR_AUTH_REQUIRED" },
      { status: 401 },
    );
  }
  const loginUrl = request.nextUrl.clone();
  loginUrl.pathname = "/supervisor-login";
  loginUrl.search = `?next=${encodeURIComponent(pathname + request.nextUrl.search)}`;
  return NextResponse.redirect(loginUrl);
}

export default proxy;

export const config = {
  matcher: ["/", "/dashboard/:path*", "/control-api/:path*"],
};
