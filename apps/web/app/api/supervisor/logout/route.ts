/**
 * Supervisor logout: clears the session cookie and returns to the
 * login page. POST-only (a GET must never mutate session state).
 */
import { NextResponse } from "next/server";

import { SUPERVISOR_COOKIE_NAME } from "../../../../lib/supervisor/session";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(request: Request): Promise<NextResponse> {
  // Public origin from headers (request.url is container-internal
  // 0.0.0.0:3000 behind a port mapping / NGINX). AUD-05: Host takes
  // precedence; X-Forwarded-Host (overwritten by NGINX in deployment)
  // is only a fallback, so a forged forwarded host cannot steer it.
  const host =
    request.headers.get("host") ||
    request.headers.get("x-forwarded-host")?.split(",")[0]?.trim() ||
    "";
  const forwardedProto =
    request.headers.get("x-forwarded-proto")?.split(",")[0]?.trim() || "";
  const proto =
    forwardedProto === "https" || request.url.startsWith("https://")
      ? "https"
      : "http";
  const origin = host ? `${proto}://${host}` : new URL(request.url).origin;
  const response = NextResponse.redirect(
    new URL("/supervisor-login", origin),
    303,
  );
  response.cookies.set(SUPERVISOR_COOKIE_NAME, "", {
    httpOnly: true,
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });
  return response;
}
