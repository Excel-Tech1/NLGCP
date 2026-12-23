/**
 * Server-side control proxy (supervisor experiment workflow).
 *
 * The browser calls same-origin ``/control-api/api/v1/...``; this route
 * forwards allowlisted control POSTs to the FastAPI container attaching
 * the bearer token from the *server* environment
 * (``NLGCP_CONTROL_TOKEN``). The token is never sent to, or readable by,
 * the browser. Upstream base comes from ``NLGCP_API_INTERNAL_URL``
 * (e.g. ``http://api:8000`` in Compose; loopback default for local dev).
 *
 * Deployment boundary: this proxy must only be reachable inside the
 * private deployment (SSH tunnel / loopback NGINX). When a supervisor
 * password hash + session secret are configured, proxy.ts already
 * rejects session-less requests at the edge; the check below is
 * defence-in-depth in case the matcher is ever narrowed (SEC-02).
 */
import { NextResponse } from "next/server";

import {
  cookieValueFromHeader,
  SUPERVISOR_COOKIE_NAME,
  supervisorConfigFromEnv,
  supervisorGateDecision,
} from "../../../lib/supervisor/session";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const ALLOWED_CONTROL_PATHS = new Set([
  "api/v1/replay/start",
  "api/v1/replay/pause",
  "api/v1/replay/resume",
  "api/v1/replay/stop",
  "api/v1/processing/run",
  "api/v1/rover/run",
]);

function upstreamBase(): string {
  const configured = process.env.NLGCP_API_INTERNAL_URL?.trim();
  const raw = configured && configured.length > 0 ? configured : "http://127.0.0.1:8000";
  return raw.replace(/\/+$/, "");
}

export async function POST(
  request: Request,
  context: { params: Promise<{ path: string[] }> },
): Promise<NextResponse> {
  if (
    supervisorGateDecision({
      cookieValue: cookieValueFromHeader(
        request.headers.get("cookie") ?? undefined,
        SUPERVISOR_COOKIE_NAME,
      ),
      config: supervisorConfigFromEnv(),
    }) !== "allow"
  ) {
    return NextResponse.json(
      { detail: "SUPERVISOR_AUTH_REQUIRED" },
      { status: 401 },
    );
  }
  const { path } = await context.params;
  const joined = path.join("/");
  if (!ALLOWED_CONTROL_PATHS.has(joined)) {
    return NextResponse.json({ detail: "CONTROL_PATH_NOT_ALLOWED" }, { status: 404 });
  }
  const token = process.env.NLGCP_CONTROL_TOKEN?.trim();
  if (!token) {
    return NextResponse.json(
      { detail: "CONTROL_NOT_CONFIGURED: server control token is not set" },
      { status: 503 },
    );
  }
  let body: string;
  try {
    body = await request.text();
  } catch {
    return NextResponse.json({ detail: "INVALID_BODY" }, { status: 400 });
  }
  let upstream: Response;
  try {
    upstream = await fetch(`${upstreamBase()}/${joined}`, {
      method: "POST",
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: body.length > 0 ? body : "{}",
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "CONTROL_UPSTREAM_UNREACHABLE" }, { status: 502 });
  }
  const text = await upstream.text();
  try {
    return NextResponse.json(JSON.parse(text) as unknown, { status: upstream.status });
  } catch {
    return NextResponse.json(
      { detail: `CONTROL_UPSTREAM_ERROR: HTTP ${upstream.status}` },
      { status: upstream.status >= 400 ? upstream.status : 502 },
    );
  }
}
