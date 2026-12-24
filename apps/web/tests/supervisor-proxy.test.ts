/**
 * AUD-01: supervisor proxy gate behaviour (apps/web/proxy.ts).
 *
 * The root route "/" renders the same OpsDashboard as "/dashboard"
 * (app/page.tsx vs app/dashboard/page.tsx), so it must sit inside the
 * matcher alongside /dashboard/* and /control-api/*. Login, logout,
 * static assets, the web /health route, and customer-portal routes stay
 * outside the matcher by design.
 */
import { NextRequest } from "next/server";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { config, proxy } from "../proxy";
import {
  createSupervisorSessionValue,
  SUPERVISOR_COOKIE_NAME,
  SUPERVISOR_PASSWORD_HASH_ENV,
  SUPERVISOR_SESSION_SECRET_ENV,
} from "../lib/supervisor/session";

const SECRET = "proxy-test-session-secret-not-for-production";
const ENV_KEYS = [SUPERVISOR_PASSWORD_HASH_ENV, SUPERVISOR_SESSION_SECRET_ENV] as const;
let savedEnv: Record<string, string | undefined> = {};

function configureGate(): void {
  // supervisorConfigured() only requires non-empty values; the proxy gate
  // never verifies the password itself (login route does).
  process.env[SUPERVISOR_PASSWORD_HASH_ENV] = "pbkdf2-sha256$1$00$00";
  process.env[SUPERVISOR_SESSION_SECRET_ENV] = SECRET;
}

function clearGate(): void {
  for (const key of ENV_KEYS) delete process.env[key];
}

function validCookie(): string {
  return `${SUPERVISOR_COOKIE_NAME}=${createSupervisorSessionValue(SECRET)}`;
}

function expiredCookie(): string {
  const past = Math.floor(Date.now() / 1000) - 9 * 60 * 60;
  return `${SUPERVISOR_COOKIE_NAME}=${createSupervisorSessionValue(SECRET, past)}`;
}

function tamperedCookie(): string {
  const value = createSupervisorSessionValue(SECRET);
  const [payload, sig] = value.split(".");
  const flipped = `${sig.slice(0, -1)}${sig.endsWith("A") ? "B" : "A"}`;
  return `${SUPERVISOR_COOKIE_NAME}=${payload}.${flipped}`;
}

function runProxy(path: string, cookie?: string) {
  const headers: Record<string, string> = {};
  if (cookie) headers.cookie = cookie;
  return proxy(new NextRequest(`http://127.0.0.1:3000${path}`, { headers }));
}

beforeEach(() => {
  savedEnv = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]));
  clearGate();
});

afterEach(() => {
  clearGate();
  for (const key of ENV_KEYS) {
    const value = savedEnv[key];
    if (value === undefined) delete process.env[key];
    else process.env[key] = value;
  }
});

describe("AUD-01 supervisor proxy matcher", () => {
  it("protects the root route alongside /dashboard and /control-api", () => {
    expect(config.matcher).toEqual(["/", "/dashboard/:path*", "/control-api/:path*"]);
  });
});

describe("AUD-01 supervisor proxy gate (configured)", () => {
  beforeEach(configureGate);

  it("redirects unauthenticated GET / to supervisor login (307)", () => {
    const res = runProxy("/");
    expect(res.status).toBe(307);
    const location = res.headers.get("location") ?? "";
    expect(location).toContain("/supervisor-login");
    expect(location).toContain("next=%2F");
  });

  it("allows authenticated GET /", () => {
    const res = runProxy("/", validCookie());
    expect(res.status).toBe(200);
    expect(res.headers.get("location")).toBeNull();
  });

  it("redirects unauthenticated /dashboard and allows authenticated /dashboard/*", () => {
    expect(runProxy("/dashboard").status).toBe(307);
    expect(runProxy("/dashboard/replay").status).toBe(307);
    expect(runProxy("/dashboard", validCookie()).status).toBe(200);
    expect(runProxy("/dashboard/replay", validCookie()).status).toBe(200);
  });

  it("rejects tampered and expired cookies on / and /dashboard", () => {
    for (const cookie of [tamperedCookie(), expiredCookie()]) {
      expect(runProxy("/", cookie).status).toBe(307);
      expect(runProxy("/dashboard", cookie).status).toBe(307);
    }
  });

  it("returns 401 JSON (no redirect) for unauthenticated /control-api", () => {
    const res = runProxy("/control-api/api/v1/stations");
    expect(res.status).toBe(401);
    expect(res.headers.get("location")).toBeNull();
  });
});

describe("AUD-01 supervisor proxy gate (lab unconfigured)", () => {
  it("is a no-op for / and /dashboard when unconfigured", () => {
    expect(runProxy("/").status).toBe(200);
    expect(runProxy("/dashboard").status).toBe(200);
    expect(runProxy("/dashboard/replay").status).toBe(200);
  });
});
