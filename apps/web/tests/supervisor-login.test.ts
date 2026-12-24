/**
 * AUD-05: supervisor login/logout redirect origin must not be steerable
 * by forged forwarded headers. NGINX (the only trusted proxy) overwrites
 * X-Forwarded-* in deployment; the handlers additionally prefer the
 * ``Host`` header over X-Forwarded-Host so a forged forwarded host —
 * e.g. a direct-to-web request in lab — cannot steer post-login or
 * post-logout redirects to an attacker origin.
 */
import { pbkdf2Sync, randomBytes } from "node:crypto";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { POST as loginPOST } from "../app/api/supervisor/login/route";
import { POST as logoutPOST } from "../app/api/supervisor/logout/route";
import {
  SUPERVISOR_COOKIE_NAME,
  SUPERVISOR_PASSWORD_HASH_ENV,
  SUPERVISOR_SESSION_SECRET_ENV,
} from "../lib/supervisor/session";
import {
  recordLoginFailure,
  resetLoginThrottle,
} from "../lib/supervisor/login-throttle";

const PASSWORD = "correct-horse-battery-staple";
const SECRET = "login-route-test-secret-not-for-production";
const ENV_KEYS = [
  SUPERVISOR_PASSWORD_HASH_ENV,
  SUPERVISOR_SESSION_SECRET_ENV,
] as const;
let savedEnv: Record<string, string | undefined> = {};

function makeHash(password: string): string {
  const salt = randomBytes(16);
  const derived = pbkdf2Sync(password, salt, 1000, 32, "sha256");
  return `pbkdf2-sha256$1000$${salt.toString("hex")}$${derived.toString("hex")}`;
}

function loginRequest(password: string, headers: Record<string, string>): Request {
  return new Request("http://127.0.0.1:3000/api/supervisor/login", {
    method: "POST",
    headers: {
      "content-type": "application/x-www-form-urlencoded",
      ...headers,
    },
    body: `password=${encodeURIComponent(password)}`,
  });
}

beforeEach(() => {
  savedEnv = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]));
  process.env[SUPERVISOR_PASSWORD_HASH_ENV] = makeHash(PASSWORD);
  process.env[SUPERVISOR_SESSION_SECRET_ENV] = SECRET;
  resetLoginThrottle();
});

afterEach(() => {
  for (const key of ENV_KEYS) {
    const value = savedEnv[key];
    if (value === undefined) delete process.env[key];
    else process.env[key] = value;
  }
});

describe("AUD-05 login redirect origin", () => {
  it("forged X-Forwarded-Host cannot steer the post-login redirect", async () => {
    const res = await loginPOST(
      loginRequest(PASSWORD, {
        host: "legit.example.test",
        "x-forwarded-host": "evil.example.test",
      }),
    );
    expect(res.status).toBe(303);
    const location = res.headers.get("location") ?? "";
    expect(new URL(location).host).toBe("legit.example.test");
    expect(location).not.toContain("evil.example.test");
  });

  it("falls back to X-Forwarded-Host only when Host header is absent", async () => {
    // No explicit Host header: headers.get("host") is absent here, so the
    // documented X-Forwarded-Host fallback (NGINX-overwritten in
    // deployment) applies.
    const request = loginRequest(PASSWORD, {
      "x-forwarded-host": "forwarded.example.test",
    });
    expect(request.headers.get("host")).toBeNull();
    const res = await loginPOST(request);
    expect(res.status).toBe(303);
    const location = res.headers.get("location") ?? "";
    expect(new URL(location).host).toBe("forwarded.example.test");
  });

  it("forged X-Forwarded-Host cannot steer the post-logout redirect", async () => {
    const res = await logoutPOST(
      new Request("http://127.0.0.1:3000/api/supervisor/logout", {
        method: "POST",
        headers: {
          host: "legit.example.test",
          "x-forwarded-host": "evil.example.test",
        },
      }),
    );
    expect(res.status).toBe(303);
    const location = res.headers.get("location") ?? "";
    expect(new URL(location).host).toBe("legit.example.test");
    const setCookie = res.headers.get("set-cookie") ?? "";
    expect(setCookie).toContain(`${SUPERVISOR_COOKIE_NAME}=`);
    expect(setCookie).toContain("Max-Age=0");
  });

  it("hard-throttles after repeated failures (429, no cookie, Retry-After)", async () => {
    for (let i = 0; i < 10; i += 1) recordLoginFailure("203.0.113.7");
    const res = await loginPOST(
      loginRequest("wrong-password", {
        host: "legit.example.test",
        "x-forwarded-for": "203.0.113.7",
      }),
    );
    expect(res.status).toBe(429);
    expect(Number(res.headers.get("retry-after"))).toBeGreaterThan(0);
    expect(res.headers.get("set-cookie") ?? "").not.toContain(
      SUPERVISOR_COOKIE_NAME,
    );
    const body = await res.text();
    expect(body).toContain("TOO_MANY_ATTEMPTS");
    expect(body).not.toContain(PASSWORD);
  });

  it("correct password still succeeds below the throttle threshold", async () => {
    for (let i = 0; i < 4; i += 1) recordLoginFailure("203.0.113.8");
    const res = await loginPOST(
      loginRequest(PASSWORD, {
        host: "legit.example.test",
        "x-forwarded-for": "203.0.113.8",
      }),
    );
    expect(res.status).toBe(303);
    expect(res.headers.get("set-cookie") ?? "").toContain(SUPERVISOR_COOKIE_NAME);
  });

  it("wrong password redirects with generic error and sets no cookie", async () => {
    const res = await loginPOST(
      loginRequest("wrong-password", { host: "legit.example.test" }),
    );
    expect(res.status).toBe(303);
    const location = res.headers.get("location") ?? "";
    expect(location).toContain("/supervisor-login");
    expect(location).toContain("error=1");
    expect(res.headers.get("set-cookie") ?? "").not.toContain(
      SUPERVISOR_COOKIE_NAME,
    );
  });
});
