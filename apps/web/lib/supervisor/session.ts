/**
 * Supervisor session primitives (server-only; SEC-02 mitigation).
 *
 * The Mission Control dashboard is a supervisor surface: it can trigger
 * gated control POSTs through the server-side /control-api proxy. Until
 * now anything that could reach the web port could reach both. This module
 * adds a single-supervisor login:
 *
 * - Password verified against a PBKDF2-HMAC-SHA256 hash carried in the
 *   server environment (NLGCP_SUPERVISOR_PASSWORD_HASH), in the same
 *   `pbkdf2-sha256$<iterations>$<salt_hex>$<hash_hex>` format the Python
 *   caster CredentialStore and the API control-token hash use. Generate
 *   one with scripts/generate_supervisor_password_hash.py. Plaintext
 *   passwords are never configured or accepted.
 * - On success the login route sets an httpOnly session cookie whose
 *   value is `base64url(payload).base64url(HMAC-SHA256(payload, secret))`
 *   with secret from NLGCP_SUPERVISOR_SESSION_SECRET, payload
 *   {sub:"supervisor", iat, exp} (8h). Verification is constant-time.
 * - Lab behaviour is preserved when no hash is configured: the gate is a
 *   no-op and the dashboard stays open on loopback, exactly like the API
 *   read-token (NLGCP_API_READ_TOKEN unset = lab). Mutations remain
 *   gated by the API control token regardless. The staging compose file
 *   requires both variables, so a deployed supervisor surface cannot
 *   silently run unprotected.
 */
import { createHmac, pbkdf2Sync, timingSafeEqual } from "node:crypto";

export const SUPERVISOR_COOKIE_NAME = "nlgcp_supervisor_session";
export const SUPERVISOR_SESSION_TTL_SECONDS = 8 * 60 * 60;
export const SUPERVISOR_PASSWORD_HASH_ENV = "NLGCP_SUPERVISOR_PASSWORD_HASH";
export const SUPERVISOR_SESSION_SECRET_ENV = "NLGCP_SUPERVISOR_SESSION_SECRET";

export interface SupervisorConfig {
  passwordHash: string;
  sessionSecret: string;
}

export function supervisorConfigFromEnv(
  env: Record<string, string | undefined> = process.env,
): SupervisorConfig {
  return {
    passwordHash: env[SUPERVISOR_PASSWORD_HASH_ENV]?.trim() ?? "",
    sessionSecret: env[SUPERVISOR_SESSION_SECRET_ENV]?.trim() ?? "",
  };
}

/** Gate active only when BOTH the hash and the signing secret are set. */
export function supervisorConfigured(config: SupervisorConfig): boolean {
  return config.passwordHash.length > 0 && config.sessionSecret.length > 0;
}

/** Constant-time PBKDF2 verification. Malformed hashes fail closed. */
export function verifySupervisorPassword(
  password: string,
  passwordHash: string,
): boolean {
  if (!password || !passwordHash) return false;
  const parts = passwordHash.split("$");
  if (parts.length !== 4 || parts[0] !== "pbkdf2-sha256") return false;
  const iterations = Number.parseInt(parts[1], 10);
  if (!Number.isInteger(iterations) || iterations <= 0) return false;
  let salt: Buffer;
  let expected: Buffer;
  try {
    salt = Buffer.from(parts[2], "hex");
    expected = Buffer.from(parts[3], "hex");
  } catch {
    return false;
  }
  if (salt.length === 0 || expected.length === 0) return false;
  const actual = pbkdf2Sync(
    password,
    salt,
    iterations,
    expected.length,
    "sha256",
  );
  return timingSafeEqual(actual, expected);
}

function b64urlEncode(input: Buffer | string): string {
  return Buffer.from(input).toString("base64url");
}

function sign(payloadB64: string, secret: string): Buffer {
  return createHmac("sha256", secret).update(payloadB64).digest();
}

export function createSupervisorSessionValue(
  secret: string,
  nowSeconds: number = Math.floor(Date.now() / 1000),
): string {
  const payload = b64urlEncode(
    JSON.stringify({
      sub: "supervisor",
      iat: nowSeconds,
      exp: nowSeconds + SUPERVISOR_SESSION_TTL_SECONDS,
    }),
  );
  return `${payload}.${b64urlEncode(sign(payload, secret))}`;
}

export function verifySupervisorSessionValue(
  value: string | undefined,
  secret: string,
  nowSeconds: number = Math.floor(Date.now() / 1000),
): boolean {
  if (!value || !secret) return false;
  const dot = value.indexOf(".");
  if (dot <= 0) return false;
  const payloadB64 = value.slice(0, dot);
  const suppliedSig = value.slice(dot + 1);
  let supplied: Buffer;
  try {
    supplied = Buffer.from(suppliedSig, "base64url");
  } catch {
    return false;
  }
  const expected = sign(payloadB64, secret);
  if (supplied.length !== expected.length) return false;
  if (!timingSafeEqual(supplied, expected)) return false;
  try {
    const payload = JSON.parse(
      Buffer.from(payloadB64, "base64url").toString("utf-8"),
    ) as { sub?: unknown; exp?: unknown };
    return (
      payload.sub === "supervisor" &&
      typeof payload.exp === "number" &&
      payload.exp > nowSeconds
    );
  } catch {
    return false;
  }
}

/** Extract one cookie from a Cookie header (first match wins). */
export function cookieValueFromHeader(
  header: string | undefined,
  name: string,
): string | undefined {
  if (!header) return undefined;
  for (const part of header.split(";")) {
    const eq = part.indexOf("=");
    if (eq <= 0) continue;
    if (part.slice(0, eq).trim() === name) {
      return part.slice(eq + 1).trim();
    }
  }
  return undefined;
}

/**
 * Post-login target. Only internal dashboard paths are honoured
 * (open-redirect guard); anything else falls back to /dashboard.
 */
export function safeSupervisorNextPath(next: string | undefined): string {
  if (
    next &&
    next.startsWith("/dashboard") &&
    !next.startsWith("//") &&
    !next.includes("\\")
  ) {
    return next;
  }
  return "/dashboard";
}

export type SupervisorGateDecision = "allow" | "login" | "unauthorized";

/**
 * Pure gate decision shared by proxy.ts and the control-api route:
 * unconfigured => allow (lab); valid session => allow; otherwise
 * browsers get a login redirect ("login") and API callers a 401
 * ("unauthorized", decided by the caller via pathname).
 */
export function supervisorGateDecision(args: {
  cookieValue: string | undefined;
  config: SupervisorConfig;
  nowSeconds?: number;
}): SupervisorGateDecision {
  if (!supervisorConfigured(args.config)) return "allow";
  return verifySupervisorSessionValue(
    args.cookieValue,
    args.config.sessionSecret,
    args.nowSeconds,
  )
    ? "allow"
    : "login";
}
