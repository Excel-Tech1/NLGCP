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
import {
  loginClientKey,
  loginThrottleDecision,
  recordLoginFailure,
  recordLoginSuccess,
} from "../../../../lib/supervisor/login-throttle";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

function isHttps(request: Request): boolean {
  if (request.url.startsWith("https://")) return true;
  const forwarded = request.headers.get("x-forwarded-proto") ?? "";
  return forwarded.split(",")[0]?.trim() === "https";
}

/**
 * Public origin for redirects. Behind the staging NGINX (or any port
 * mapping) request.url carries the container-internal 0.0.0.0:3000.
 *
 * AUD-05 trust model: NGINX is the only trusted proxy and it *overwrites*
 * X-Forwarded-Host/Proto on every location, so forwarded values arriving
 * via the deployment path are NGINX-set, never client-supplied. Even so,
 * the ``Host`` header (which NGINX forwards as ``$host``, the original
 * client Host) takes precedence here; X-Forwarded-Host is only a fallback
 * for direct/port-mapped arrivals where Host is the internal address.
 * A forged X-Forwarded-Host therefore cannot steer the redirect.
 */
function publicOrigin(request: Request): string {
  const host =
    request.headers.get("host") ||
    request.headers.get("x-forwarded-host")?.split(",")[0]?.trim() ||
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
  // AUD-03 throttling: progressive delay after repeated failures, hard
  // reject (429, no PBKDF2 work) at the window limit. Generic responses
  // only — no account/oracle information is revealed.
  const throttleKey = loginClientKey(request);
  const decision = loginThrottleDecision(throttleKey);
  if (decision.action === "reject") {
    return NextResponse.json(
      { detail: "TOO_MANY_ATTEMPTS" },
      {
        status: 429,
        headers: { "Retry-After": String(decision.retryAfterSeconds) },
      },
    );
  }
  if (decision.action === "delay") {
    await new Promise((resolve) => setTimeout(resolve, decision.delayMs));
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
    recordLoginFailure(throttleKey);
    const back = new URL("/supervisor-login", origin);
    back.searchParams.set("error", "1");
    if (next) back.searchParams.set("next", safeSupervisorNextPath(next));
    return NextResponse.redirect(back, 303);
  }
  recordLoginSuccess(throttleKey);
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
