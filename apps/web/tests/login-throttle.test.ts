/**
 * AUD-03 login throttling: progressive delay, hard reject at the window
 * limit, reset on success, window expiry, per-source isolation. Times are
 * injected — no real sleeps and no credential values are involved.
 */
import { beforeEach, describe, expect, it } from "vitest";

import {
  LOGIN_THROTTLE_FREE_FAILURES,
  LOGIN_THROTTLE_HARD_LIMIT,
  LOGIN_THROTTLE_WINDOW_MS,
  loginClientKey,
  loginThrottleDecision,
  recordLoginFailure,
  recordLoginSuccess,
  resetLoginThrottle,
} from "../lib/supervisor/login-throttle";

const T0 = 1_700_000_000_000;

beforeEach(() => resetLoginThrottle());

function fail(key: string, times: number, at: number): void {
  for (let i = 0; i < times; i += 1) recordLoginFailure(key, at);
}

describe("login throttle decisions", () => {
  it("allows freely below the failure threshold", () => {
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({ action: "allow" });
    fail("1.2.3.4", LOGIN_THROTTLE_FREE_FAILURES - 1, T0);
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({ action: "allow" });
  });

  it("delays exponentially once the free threshold is reached", () => {
    fail("1.2.3.4", LOGIN_THROTTLE_FREE_FAILURES, T0);
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({
      action: "delay",
      delayMs: 1000,
    });
    fail("1.2.3.4", 1, T0);
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({
      action: "delay",
      delayMs: 2000,
    });
    fail("1.2.3.4", 1, T0);
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({
      action: "delay",
      delayMs: 4000,
    });
  });

  it("hard-rejects at the limit with a bounded Retry-After", () => {
    fail("1.2.3.4", LOGIN_THROTTLE_HARD_LIMIT, T0);
    const decision = loginThrottleDecision("1.2.3.4", T0 + 60_000);
    expect(decision.action).toBe("reject");
    if (decision.action === "reject") {
      expect(decision.retryAfterSeconds).toBe(
        Math.ceil((LOGIN_THROTTLE_WINDOW_MS - 60_000) / 1000),
      );
    }
  });

  it("expires the window and allows again", () => {
    fail("1.2.3.4", LOGIN_THROTTLE_HARD_LIMIT, T0);
    expect(
      loginThrottleDecision("1.2.3.4", T0 + LOGIN_THROTTLE_WINDOW_MS).action,
    ).toBe("allow");
  });

  it("success clears the counter immediately", () => {
    fail("1.2.3.4", LOGIN_THROTTLE_HARD_LIMIT - 1, T0);
    recordLoginSuccess("1.2.3.4");
    expect(loginThrottleDecision("1.2.3.4", T0)).toEqual({ action: "allow" });
  });

  it("tracks source identities independently", () => {
    fail("1.2.3.4", LOGIN_THROTTLE_HARD_LIMIT, T0);
    expect(loginThrottleDecision("1.2.3.4", T0).action).toBe("reject");
    expect(loginThrottleDecision("5.6.7.8", T0)).toEqual({ action: "allow" });
  });
});

describe("login client key", () => {
  function requestWith(headers: Record<string, string>): Request {
    return new Request("http://127.0.0.1:3000/api/supervisor/login", { headers });
  }

  it("uses the first forwarded-for entry (NGINX overwrites it in deployment)", () => {
    expect(
      loginClientKey(requestWith({ "x-forwarded-for": "203.0.113.9, 10.0.0.1" })),
    ).toBe("203.0.113.9");
  });

  it("falls back to a shared unknown bucket without the header", () => {
    expect(loginClientKey(requestWith({}))).toBe("unknown");
  });
});
