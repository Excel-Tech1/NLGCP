/**
 * Supervisor login endpoint (server-only).
 *
 * Accepts a form-encoded `password` (+ optional `next`), verifies it
 * against the PBKDF2 hash in NLGCP_SUPERVISOR_PASSWORD_HASH, and on
 * success sets the httpOnly session cookie and redirects (303) to the
 * validated next path. Failures redirect back to the login page with a
 * generic error (no oracle: unknown/malformed/unconfigured all fail
 * closed; unconfigured returns 503 so an operator misconfiguration is
 * visible instead of masquerading as a wrong password).
 */
import { NextResponse } from "next/server";

import {
  createSupervisorSessionValue,
  safeSupervisorNextPath,
  SUPERVISOR_COOKIE_NAME,
  SUPERVISOR_SESSION_TTL_SECONDS,
  supervisorConfigFromEnv,
  supervisorConfigured,
  verifySupervisorPassword,
} from "../../../../lib/supervisor/session";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function isHttps(request: Request): boolean {
  if (request.url.startsWith("https://")) return true;
  const forwarded = request.headers.get("x-forwarded-proto") ?? "";
  return forwarded.split(",")[0]?.trim() === "https";
}

/**
 * Public origin for redirects. Behind the staging NGINX (or any port
 * mapping) request.url carries the container-internal 0.0.0.0:3000, so
 * derive scheme+host from X-Forwarded-* / Host headers instead.
 */
function publicOrigin(request: Request): string {
  const host =
    request.headers.get("x-forwarded-host")?.split(",")[0]?.trim() ||
    request.headers.get("host") ||
    "";
  const proto = isHttps(request) ? "https" : "http";
  return host ? `${proto}://${host}` : new URL(request.url).origin;
}

export async function POST(request: Request): Promise<NextResponse> {
  const config = supervisorConfigFromEnv();
  const origin = publicOrigin(request);
  if (!supervisorConfigured(config)) {
    return NextResponse.json(
      { detail: "SUPERVISOR_NOT_CONFIGURED" },
      { status: 503 },
    );
  }
  let password = "";
  let next: string | undefined;
  try {
    const form = await request.formData();
    password = String(form.get("password") ?? "");
    next = String(form.get("next") ?? "") || undefined;
  } catch {
    password = "";
  }
  if (!verifySupervisorPassword(password, config.passwordHash)) {
    const back = new URL("/supervisor-login", origin);
    back.searchParams.set("error", "1");
    if (next) back.searchParams.set("next", safeSupervisorNextPath(next));
    return NextResponse.redirect(back, 303);
  }
  const target = new URL(safeSupervisorNextPath(next), origin);
  const response = NextResponse.redirect(target, 303);
  response.cookies.set(
    SUPERVISOR_COOKIE_NAME,
    createSupervisorSessionValue(config.sessionSecret),
    {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      maxAge: SUPERVISOR_SESSION_TTL_SECONDS,
      secure: isHttps(request),
    },
  );
  return response;
}
