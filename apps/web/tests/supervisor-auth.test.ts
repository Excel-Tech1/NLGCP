import { pbkdf2Sync, randomBytes } from "node:crypto";

import { describe, expect, it } from "vitest";

import {
  cookieValueFromHeader,
  createSupervisorSessionValue,
  safeSupervisorNextPath,
  SUPERVISOR_COOKIE_NAME,
  SUPERVISOR_SESSION_TTL_SECONDS,
  supervisorConfigured,
  supervisorGateDecision,
  verifySupervisorPassword,
  verifySupervisorSessionValue,
} from "../lib/supervisor/session";

const SECRET = "test-session-secret-not-for-production";
const NOW = 1_800_000_000;

function makeHash(password: string): string {
  const salt = randomBytes(16);
  const derived = pbkdf2Sync(password, salt, 200_000, 32, "sha256");
  return `pbkdf2-sha256$200000$${salt.toString("hex")}$${derived.toString("hex")}`;
}

const CONFIGURED = {
  passwordHash: makeHash("correct horse battery staple"),
  sessionSecret: SECRET,
};

describe("supervisor password verification", () => {
  it("accepts the correct password against a PBKDF2 hash", () => {
    expect(
      verifySupervisorPassword(
        "correct horse battery staple",
        CONFIGURED.passwordHash,
      ),
    ).toBe(true);
  });

  it("rejects wrong, empty, and malformed inputs (fail closed)", () => {
    expect(verifySupervisorPassword("nope", CONFIGURED.passwordHash)).toBe(false);
    expect(verifySupervisorPassword("", CONFIGURED.passwordHash)).toBe(false);
    expect(verifySupervisorPassword("x", "")).toBe(false);
    expect(verifySupervisorPassword("x", "pbkdf2-sha256$abc$zz$yy")).toBe(false);
    expect(verifySupervisorPassword("x", "plaintext-password")).toBe(false);
    expect(verifySupervisorPassword("x", "pbkdf2-sha256$0$00$00")).toBe(false);
  });
});

describe("supervisor session cookie", () => {
  it("round-trips a freshly minted session", () => {
    const value = createSupervisorSessionValue(SECRET, NOW);
    expect(verifySupervisorSessionValue(value, SECRET, NOW + 60)).toBe(true);
  });

  it("rejects tampered, wrong-secret, expired, and malformed values", () => {
    const value = createSupervisorSessionValue(SECRET, NOW);
    const [payload, sig] = value.split(".");
    expect(
      verifySupervisorSessionValue(`${payload}.${sig}x`, SECRET, NOW),
    ).toBe(false);
    expect(
      verifySupervisorSessionValue(
        `${Buffer.from('{"sub":"supervisor","exp":9999999999}').toString("base64url")}.${sig}`,
        SECRET,
        NOW,
      ),
    ).toBe(false);
    expect(verifySupervisorSessionValue(value, "other-secret", NOW)).toBe(false);
    expect(
      verifySupervisorSessionValue(
        value,
        SECRET,
        NOW + SUPERVISOR_SESSION_TTL_SECONDS + 1,
      ),
    ).toBe(false);
    expect(verifySupervisorSessionValue("garbage", SECRET, NOW)).toBe(false);
    expect(verifySupervisorSessionValue(undefined, SECRET, NOW)).toBe(false);
    expect(verifySupervisorSessionValue(value, "", NOW)).toBe(false);
  });
});

describe("supervisor gate", () => {
  it("is a lab no-op when unconfigured", () => {
    const empty = { passwordHash: "", sessionSecret: "" };
    expect(supervisorConfigured(empty)).toBe(false);
    expect(supervisorConfigured(CONFIGURED)).toBe(true);
    expect(supervisorConfigured({ passwordHash: "x", sessionSecret: "" })).toBe(
      false,
    );
    expect(
      supervisorGateDecision({ cookieValue: undefined, config: empty }),
    ).toBe("allow");
  });

  it("requires a valid session when configured", () => {
    const good = createSupervisorSessionValue(SECRET, NOW);
    expect(
      supervisorGateDecision({
        cookieValue: good,
        config: CONFIGURED,
        nowSeconds: NOW + 10,
      }),
    ).toBe("allow");
    expect(
      supervisorGateDecision({
        cookieValue: undefined,
        config: CONFIGURED,
        nowSeconds: NOW + 10,
      }),
    ).toBe("login");
    expect(
      supervisorGateDecision({
        cookieValue: "forged",
        config: CONFIGURED,
        nowSeconds: NOW + 10,
      }),
    ).toBe("login");
  });

  it("parses the session cookie out of a Cookie header", () => {
    const value = createSupervisorSessionValue(SECRET, NOW);
    const header = `theme=light; ${SUPERVISOR_COOKIE_NAME}=${value}; other=1`;
    expect(cookieValueFromHeader(header, SUPERVISOR_COOKIE_NAME)).toBe(value);
    expect(cookieValueFromHeader(undefined, SUPERVISOR_COOKIE_NAME)).toBe(
      undefined,
    );
    expect(cookieValueFromHeader("a=b", SUPERVISOR_COOKIE_NAME)).toBe(undefined);
  });

  it("only honours internal dashboard paths as post-login targets", () => {
    expect(safeSupervisorNextPath("/dashboard/replay")).toBe("/dashboard/replay");
    expect(safeSupervisorNextPath("/dashboard")).toBe("/dashboard");
    expect(safeSupervisorNextPath("https://evil.example/phish")).toBe("/dashboard");
    expect(safeSupervisorNextPath("//evil.example")).toBe("/dashboard");
    expect(safeSupervisorNextPath("/login")).toBe("/dashboard");
    // AUD-01: unauthenticated "/" redirects with next=/; the fallback to
    // /dashboard is the pinned post-login behaviour for the root route.
    expect(safeSupervisorNextPath("/")).toBe("/dashboard");
    expect(safeSupervisorNextPath(undefined)).toBe("/dashboard");
  });
});
