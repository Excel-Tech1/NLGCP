/**
 * Server-side API proxy (supervisor experiment workflow).
 *
 * The browser calls same-origin ``/control-api/api/v1/...``; this route is
 * the single authenticated mediation point between the browser and the
 * FastAPI container (AUD-02):
 *
 * - GET (reads + downloads): session re-check, explicit allowlist,
 *   streamed pass-through. The read token (``NLGCP_API_READ_TOKEN``,
 *   server env only) is attached as ``Authorization`` — except for the
 *   special ``health`` route, which requires the session but forwards
 *   **no** credential to upstream ``/health``.
 * - POST (control): the pre-existing six-path allowlist, with **both**
 *   credentials attached server-side on distinct transports — read token
 *   in ``Authorization`` (satisfies FastAPI's router-level read-token
 *   dependency, which applies to POSTs too) and control token in
 *   ``X-NLGCP-Control-Token`` (verified by the FastAPI control gate).
 *
 * Tokens are never combined, never reused for each other's purpose, and
 * never exposed to browser JavaScript. Whenever both tokens are
 * configured they must be distinct: identical values fail closed (503)
 * before any upstream request (see ``resolveProxyCredentials``).
 *
 * Deployment boundary: this proxy must only be reachable inside the
 * private deployment (SSH tunnel / loopback NGINX). When a supervisor
 * password hash + session secret are configured, proxy.ts already
 * rejects session-less requests at the edge; the checks below are
 * defence-in-depth in case the matcher is ever narrowed (SEC-02).
 */
import { createHash, timingSafeEqual } from "node:crypto";

import { NextResponse } from "next/server";

import {
  cookieValueFromHeader,
  SUPERVISOR_COOKIE_NAME,
  supervisorConfigFromEnv,
  supervisorConfigured,
  supervisorGateDecision,
  type SupervisorConfig,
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

/** Exact GET paths exposed to the browser (joined segments, no leading /). */
const ALLOWED_READ_PATHS = new Set([
  "health",
  "api/v1/health/summary",
  "api/v1/stations",
  "api/v1/stations/health",
  "api/v1/correction/engine/status",
  "api/v1/correction/rtcm/stats",
  "api/v1/caster/status",
  "api/v1/caster/clients",
  "api/v1/caster/mountpoints",
  "api/v1/diagnostics",
  "api/v1/diagnostics/errors",
  "api/v1/readiness/scientific",
  "api/v1/replay/status",
  "api/v1/processing/status",
  "api/v1/processing/runs",
  "api/v1/infrastructure/status",
  "api/v1/architecture",
  "api/v1/experiments",
  "api/v1/datasets",
  "api/v1/validation/rover/status",
  "api/v1/validation/phase14e/status",
  "api/v1/security/findings",
  "api/v1/runtime/status",
  "api/v1/network/status",
]);

/** Mirrors the backend download contract (v1_router _RUN_FILE_ALLOWLIST). */
const RUN_FILE_ALLOWLIST = new Set([
  "processing_manifest.json",
  "solution.pos",
  "generated.rtcm3",
]);
const RUN_ID_RE = /^proc-\d{8}T\d{6}Z-[0-9a-f]{8}$/;
const SEGMENT_RE = /^[A-Za-z0-9._-]+$/;
const STATION_SEGMENT_RE = /^[A-Za-z0-9_-]{1,64}$/;

function upstreamBase(): string {
  const configured = process.env.NLGCP_API_INTERNAL_URL?.trim();
  const raw = configured && configured.length > 0 ? configured : "http://127.0.0.1:8000";
  return raw.replace(/\/+$/, "");
}

function sessionAllowed(request: Request, config: SupervisorConfig): boolean {
  return (
    supervisorGateDecision({
      cookieValue: cookieValueFromHeader(
        request.headers.get("cookie") ?? undefined,
        SUPERVISOR_COOKIE_NAME,
      ),
      config,
    }) === "allow"
  );
}

interface ProxyCredentials {
  readToken?: string;
  controlToken?: string;
}

type CredentialResolution =
  | { ok: true; credentials: ProxyCredentials }
  | { ok: false; response: NextResponse };

/**
 * Resolve the server-side API credentials for one proxied request.
 *
 * - Distinctness: whenever BOTH tokens are configured, identical values
 *   fail closed (503) before forwarding — for GET, POST, and health alike.
 *   Comparison is over SHA-256 digests with ``timingSafeEqual``; no token
 *   value, prefix, length, or hash is logged or returned.
 * - Presence (supervisor-configured mode only): read token required for
 *   every non-health route; control token additionally required for POST.
 *   The special health route requires neither (session still required,
 *   checked by the caller) and forwards neither.
 * - Lab mode (supervisor unconfigured): presence checks are skipped, so
 *   tokenless reads and legacy control-only POSTs behave as before.
 */
function resolveProxyCredentials(args: {
  config: SupervisorConfig;
  method: "GET" | "POST";
  isHealth: boolean;
}): CredentialResolution {
  const readToken = process.env.NLGCP_API_READ_TOKEN?.trim() ?? "";
  const controlToken = process.env.NLGCP_CONTROL_TOKEN?.trim() ?? "";

  if (readToken && controlToken) {
    const a = createHash("sha256").update(readToken).digest();
    const b = createHash("sha256").update(controlToken).digest();
    if (timingSafeEqual(a, b)) {
      return {
        ok: false,
        response: NextResponse.json(
          { detail: "TOKEN_CONFIGURATION_INVALID" },
          { status: 503 },
        ),
      };
    }
  }

  if (!args.isHealth && supervisorConfigured(args.config)) {
    if (!readToken) {
      return {
        ok: false,
        response: NextResponse.json({ detail: "READ_NOT_CONFIGURED" }, { status: 503 }),
      };
    }
    if (args.method === "POST" && !controlToken) {
      return {
        ok: false,
        response: NextResponse.json(
          { detail: "CONTROL_NOT_CONFIGURED" },
          { status: 503 },
        ),
      };
    }
  }

  return {
    ok: true,
    credentials: {
      readToken: readToken || undefined,
      controlToken: controlToken || undefined,
    },
  };
}

function segmentsAreWellFormed(segments: string[]): boolean {
  return (
    segments.length > 0 &&
    segments.every(
      (s) => s.length > 0 && s !== "." && s !== ".." && SEGMENT_RE.test(s),
    )
  );
}

type ReadRouteKind = "health" | "read" | "download" | null;

function classifyReadPath(segments: string[], joined: string): ReadRouteKind {
  if (joined === "health") return "health";
  if (ALLOWED_READ_PATHS.has(joined)) return "read";
  if (
    segments.length === 4 &&
    segments[0] === "api" &&
    segments[1] === "v1" &&
    segments[2] === "stations" &&
    STATION_SEGMENT_RE.test(segments[3])
  ) {
    return "read";
  }
  if (
    segments.length === 7 &&
    segments[0] === "api" &&
    segments[1] === "v1" &&
    segments[2] === "processing" &&
    segments[3] === "runs" &&
    RUN_ID_RE.test(segments[4]) &&
    segments[5] === "files" &&
    RUN_FILE_ALLOWLIST.has(segments[6])
  ) {
    return "download";
  }
  return null;
}

/** Validate GET query params; returns the string to forward ("" or "?limit=n"). */
function validateReadQuery(
  request: Request,
  joined: string,
): { ok: true; query: string } | { ok: false } {
  const params = new URL(request.url).searchParams;
  if (joined === "api/v1/diagnostics/errors") {
    const limits = params.getAll("limit");
    if (limits.length === 0) {
      return [...params.keys()].length === 0
        ? { ok: true, query: "" }
        : { ok: false };
    }
    if (limits.length !== 1 || [...params.keys()].some((k) => k !== "limit")) {
      return { ok: false };
    }
    if (!/^[0-9]+$/.test(limits[0])) return { ok: false };
    const value = Number.parseInt(limits[0], 10);
    if (value < 1 || value > 200) return { ok: false };
    return { ok: true, query: `?limit=${value}` };
  }
  return params.size === 0 ? { ok: true, query: "" } : { ok: false };
}

const FORWARDED_RESPONSE_HEADERS = [
  "content-type",
  "content-disposition",
  "content-length",
  "etag",
  "last-modified",
] as const;

/**
 * Stream an upstream GET response (JSON or binary download) without
 * buffering or decoding. Only allowlisted representation headers are
 * copied; hop-by-hop and credential headers never cross this boundary.
 */
function streamUpstreamResponse(upstream: Response): Response {
  const headers = new Headers();
  for (const name of FORWARDED_RESPONSE_HEADERS) {
    const value = upstream.headers.get(name);
    if (value !== null) headers.set(name, value);
  }
  return new Response(upstream.body, { status: upstream.status, headers });
}

export async function GET(
  request: Request,
  context: { params: Promise<{ path: string[] }> },
): Promise<Response> {
  const config = supervisorConfigFromEnv();
  if (!sessionAllowed(request, config)) {
    return NextResponse.json({ detail: "SUPERVISOR_AUTH_REQUIRED" }, { status: 401 });
  }
  const { path } = await context.params;
  if (!segmentsAreWellFormed(path)) {
    return NextResponse.json({ detail: "READ_PATH_NOT_ALLOWED" }, { status: 404 });
  }
  const joined = path.join("/");
  const kind = classifyReadPath(path, joined);
  if (kind === null) {
    return NextResponse.json({ detail: "READ_PATH_NOT_ALLOWED" }, { status: 404 });
  }
  const query = validateReadQuery(request, joined);
  if (!query.ok) {
    return NextResponse.json({ detail: "INVALID_QUERY" }, { status: 400 });
  }
  const isHealth = kind === "health";
  const resolved = resolveProxyCredentials({ config, method: "GET", isHealth });
  if (!resolved.ok) return resolved.response;
  const { readToken } = resolved.credentials;

  const upstreamPath = isHealth ? "health" : joined;
  const headers: Record<string, string> = {
    Accept: kind === "download" ? "*/*" : "application/json",
  };
  if (!isHealth && readToken) {
    headers.Authorization = `Bearer ${readToken}`;
  }
  let upstream: Response;
  try {
    upstream = await fetch(`${upstreamBase()}/${upstreamPath}${query.query}`, {
      method: "GET",
      headers,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ detail: "READ_UPSTREAM_UNREACHABLE" }, { status: 502 });
  }
  return streamUpstreamResponse(upstream);
}

export async function POST(
  request: Request,
  context: { params: Promise<{ path: string[] }> },
): Promise<NextResponse> {
  const config = supervisorConfigFromEnv();
  if (!sessionAllowed(request, config)) {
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
  const resolved = resolveProxyCredentials({ config, method: "POST", isHealth: false });
  if (!resolved.ok) return resolved.response;
  const { readToken, controlToken } = resolved.credentials;
  if (!controlToken) {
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
    const headers: Record<string, string> = {
      Accept: "application/json",
      "Content-Type": "application/json",
      "X-NLGCP-Control-Token": controlToken,
    };
    if (readToken) {
      headers.Authorization = `Bearer ${readToken}`;
    }
    upstream = await fetch(`${upstreamBase()}/${joined}`, {
      method: "POST",
      headers,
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
