/**
 * Supervisor login throttling (AUD-03 mitigation; server-only).
 *
 * Single-supervisor surface: the goal is to make online password guessing
 * and PBKDF2 CPU exhaustion expensive without handing an unauthenticated
 * attacker a permanent lockout of the only operator. Behaviour:
 *
 * - Failures are counted per client key in a fixed 15-minute window.
 * - After 5 failures, each further attempt is delayed exponentially
 *   (1s doubling to a 30s cap) *before* password verification — a correct
 *   password still succeeds after the delay, so a legitimate operator is
 *   slowed, not locked out.
 * - At 10 failures in a window, attempts are rejected outright (429 +
 *   Retry-After) until the window expires; password verification (the
 *   expensive PBKDF2) is skipped entirely.
 * - A successful login clears the key's counter immediately.
 *
 * Client identity: the first ``X-Forwarded-For`` entry. In deployment
 * NGINX overwrites XFF with ``$remote_addr`` on every location, so this
 * value is the real TCP peer (the SSH-tunnel endpoint) and cannot be
 * spoofed by the client. In lab direct-to-web use a client can spoof it;
 * lab is loopback-only and the throttle there is best-effort. When no
 * forwarded header exists the shared ``unknown`` bucket is used.
 *
 * Limitation: state is in-memory per web process. The deployment runs a
 * single web container/process, so this is exact there; a future
 * multi-instance deployment would need a shared store (e.g. Redis) —
 * documented, not silently assumed.
 */

export const LOGIN_THROTTLE_WINDOW_MS = 15 * 60 * 1000;
export const LOGIN_THROTTLE_FREE_FAILURES = 5;
export const LOGIN_THROTTLE_HARD_LIMIT = 10;
export const LOGIN_THROTTLE_BASE_DELAY_MS = 1000;
export const LOGIN_THROTTLE_MAX_DELAY_MS = 30_000;

interface ThrottleEntry {
  count: number;
  windowStartMs: number;
}

const failures = new Map<string, ThrottleEntry>();

export type LoginThrottleDecision =
  | { action: "allow" }
  | { action: "delay"; delayMs: number }
  | { action: "reject"; retryAfterSeconds: number };

export function loginClientKey(request: Request): string {
  const forwarded = request.headers.get("x-forwarded-for") ?? "";
  const first = forwarded.split(",")[0]?.trim() ?? "";
  return first || "unknown";
}

function liveEntry(key: string, nowMs: number): ThrottleEntry | undefined {
  const entry = failures.get(key);
  if (!entry) return undefined;
  if (nowMs - entry.windowStartMs >= LOGIN_THROTTLE_WINDOW_MS) {
    failures.delete(key);
    return undefined;
  }
  return entry;
}

export function loginThrottleDecision(
  key: string,
  nowMs: number = Date.now(),
): LoginThrottleDecision {
  const entry = liveEntry(key, nowMs);
  if (!entry) return { action: "allow" };
  if (entry.count >= LOGIN_THROTTLE_HARD_LIMIT) {
    const retryAfterSeconds = Math.ceil(
      (entry.windowStartMs + LOGIN_THROTTLE_WINDOW_MS - nowMs) / 1000,
    );
    return { action: "reject", retryAfterSeconds: Math.max(1, retryAfterSeconds) };
  }
  if (entry.count >= LOGIN_THROTTLE_FREE_FAILURES) {
    const delayMs = Math.min(
      LOGIN_THROTTLE_BASE_DELAY_MS * 2 ** (entry.count - LOGIN_THROTTLE_FREE_FAILURES),
      LOGIN_THROTTLE_MAX_DELAY_MS,
    );
    return { action: "delay", delayMs };
  }
  return { action: "allow" };
}

export function recordLoginFailure(key: string, nowMs: number = Date.now()): void {
  const entry = liveEntry(key, nowMs);
  if (!entry) {
    failures.set(key, { count: 1, windowStartMs: nowMs });
  } else {
    entry.count += 1;
  }
}

export function recordLoginSuccess(key: string): void {
  failures.delete(key);
}

/** Test isolation helper (also the only sanctioned external reset). */
export function resetLoginThrottle(): void {
  failures.clear();
}
