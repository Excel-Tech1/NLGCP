/**
 * AUD-02: Next.js /control-api proxy (GET + POST credential handling).
 *
 * Covers the approved credential matrix: session re-check, GET read-token
 * only (control never required, never forwarded), POST both distinct
 * tokens on their designated transports, identical-token fail-closed,
 * missing-token fail-closed in supervisor-configured mode, the
 * session-gated but token-exempt /control-api/health special case, and
 * binary download streaming integrity. Synthetic sentinel token values
 * only; tests assert they never appear in responses.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import * as controlApiRoute from "../app/control-api/[...path]/route";
import { GET, POST } from "../app/control-api/[...path]/route";
import {
  createSupervisorSessionValue,
  SUPERVISOR_COOKIE_NAME,
  SUPERVISOR_PASSWORD_HASH_ENV,
  SUPERVISOR_SESSION_SECRET_ENV,
} from "../lib/supervisor/session";

const SECRET = "proxy-handler-test-secret-not-for-production";
const READ_TOKEN = "TEST-READ-TOKEN-sentinel";
const CONTROL_TOKEN = "TEST-CONTROL-TOKEN-sentinel";
const READ_ENV = "NLGCP_API_READ_TOKEN";
const CONTROL_ENV = "NLGCP_CONTROL_TOKEN";
const INTERNAL_ENV = "NLGCP_API_INTERNAL_URL";
const ENV_KEYS = [
  SUPERVISOR_PASSWORD_HASH_ENV,
  SUPERVISOR_SESSION_SECRET_ENV,
  READ_ENV,
  CONTROL_ENV,
  INTERNAL_ENV,
] as const;

let savedEnv: Record<string, string | undefined> = {};
let fetchMock: ReturnType<typeof vi.fn<typeof fetch>>;
let seenCalls: Array<{ url: string; init: RequestInit | undefined }> = [];

function jsonUpstream(body: unknown = { ok: true }, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

function validCookie(): string {
  return `${SUPERVISOR_COOKIE_NAME}=${createSupervisorSessionValue(SECRET)}`;
}

function configureGate(): void {
  process.env[SUPERVISOR_PASSWORD_HASH_ENV] = "pbkdf2-sha256$1$00$00";
  process.env[SUPERVISOR_SESSION_SECRET_ENV] = SECRET;
}

function setBothTokens(read = READ_TOKEN, control = CONTROL_TOKEN): void {
  process.env[READ_ENV] = read;
  process.env[CONTROL_ENV] = control;
}

function clearTokens(): void {
  delete process.env[READ_ENV];
  delete process.env[CONTROL_ENV];
}

async function callGet(
  segments: string[],
  opts: { cookie?: string | null; query?: string; headers?: Record<string, string> } = {},
): Promise<Response> {
  const query = opts.query ? `?${opts.query}` : "";
  const headers: Record<string, string> = { ...(opts.headers ?? {}) };
  const cookie = opts.cookie === undefined ? validCookie() : opts.cookie;
  if (cookie) headers.cookie = cookie;
  const request = new Request(
    `http://web.test/control-api/${segments.join("/")}${query}`,
    { headers },
  );
  return GET(request, { params: Promise.resolve({ path: segments }) });
}

async function callPost(
  segments: string[],
  opts: { cookie?: string | null; headers?: Record<string, string>; body?: string } = {},
): Promise<Response> {
  const headers: Record<string, string> = { ...(opts.headers ?? {}) };
  const cookie = opts.cookie === undefined ? validCookie() : opts.cookie;
  if (cookie) headers.cookie = cookie;
  const request = new Request(`http://web.test/control-api/${segments.join("/")}`, {
    method: "POST",
    headers,
    body: opts.body ?? "{}",
  });
  return POST(request, { params: Promise.resolve({ path: segments }) });
}

function upstreamHeaders(index = 0): Record<string, string> {
  return (seenCalls[index].init?.headers ?? {}) as Record<string, string>;
}

beforeEach(() => {
  savedEnv = Object.fromEntries(ENV_KEYS.map((k) => [k, process.env[k]]));
  for (const key of ENV_KEYS) delete process.env[key];
  process.env[INTERNAL_ENV] = "http://api.test:8000";
  seenCalls = [];
  fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    seenCalls.push({ url: String(input), init });
    return jsonUpstream();
  });
  vi.stubGlobal("fetch", fetchMock);
  configureGate();
});

afterEach(() => {
  vi.unstubAllGlobals();
  for (const key of ENV_KEYS) {
    const value = savedEnv[key];
    if (value === undefined) delete process.env[key];
    else process.env[key] = value;
  }
});

describe("credential matrix: distinct tokens", () => {
  beforeEach(() => setBothTokens());

  it("GET forwards only the read Authorization header (never X-control)", async () => {
    const res = await callGet(["api", "v1", "stations"]);
    expect(res.status).toBe(200);
    expect(seenCalls).toHaveLength(1);
    expect(seenCalls[0].url).toBe("http://api.test:8000/api/v1/stations");
    const headers = upstreamHeaders();
    expect(headers.Authorization).toBe(`Bearer ${READ_TOKEN}`);
    expect(headers["X-NLGCP-Control-Token"]).toBeUndefined();
  });

  it("POST forwards read Authorization and distinct X-NLGCP-Control-Token", async () => {
    const res = await callPost(["api", "v1", "replay", "pause"]);
    expect(res.status).toBe(200);
    expect(seenCalls[0].url).toBe("http://api.test:8000/api/v1/replay/pause");
    const headers = upstreamHeaders();
    expect(headers.Authorization).toBe(`Bearer ${READ_TOKEN}`);
    expect(headers["X-NLGCP-Control-Token"]).toBe(CONTROL_TOKEN);
  });

  it("never forwards browser-supplied Authorization or control headers", async () => {
    await callGet(["api", "v1", "stations"], {
      headers: {
        Authorization: "Bearer browser-supplied-read",
        "X-NLGCP-Control-Token": "browser-supplied-control",
      },
    });
    const headers = upstreamHeaders();
    expect(headers.Authorization).toBe(`Bearer ${READ_TOKEN}`);
    expect(headers["X-NLGCP-Control-Token"]).toBeUndefined();
  });
});

describe("credential matrix: missing tokens fail closed (configured mode)", () => {
  it("read configured, control absent: GET succeeds, POST 503s with no upstream call", async () => {
    process.env[READ_ENV] = READ_TOKEN;
    delete process.env[CONTROL_ENV];

    const getRes = await callGet(["api", "v1", "stations"]);
    expect(getRes.status).toBe(200);
    expect(seenCalls).toHaveLength(1);

    seenCalls = [];
    const postRes = await callPost(["api", "v1", "replay", "pause"]);
    expect(postRes.status).toBe(503);
    await expect(postRes.json()).resolves.toMatchObject({
      detail: "CONTROL_NOT_CONFIGURED",
    });
    expect(seenCalls).toHaveLength(0);
  });

  it("read absent: ordinary GET and POST return 503 READ_NOT_CONFIGURED", async () => {
    setBothTokens();
    delete process.env[READ_ENV];

    const getRes = await callGet(["api", "v1", "stations"]);
    expect(getRes.status).toBe(503);
    await expect(getRes.json()).resolves.toMatchObject({
      detail: "READ_NOT_CONFIGURED",
    });

    const postRes = await callPost(["api", "v1", "replay", "pause"]);
    expect(postRes.status).toBe(503);
    await expect(postRes.json()).resolves.toMatchObject({
      detail: "READ_NOT_CONFIGURED",
    });
    expect(seenCalls).toHaveLength(0);
  });

  it("unauthenticated GET and POST return 401 before upstream", async () => {
    setBothTokens();
    expect((await callGet(["api", "v1", "stations"], { cookie: null })).status).toBe(401);
    expect(
      (await callPost(["api", "v1", "replay", "pause"], { cookie: null })).status,
    ).toBe(401);
    expect(seenCalls).toHaveLength(0);
  });
});

describe("token distinctness: identical values rejected pre-upstream", () => {
  const SAME = "IDENTICAL-TOKEN-SENTINEL";

  beforeEach(() => setBothTokens(SAME, SAME));

  it("GET, POST, and health all return 503 TOKEN_CONFIGURATION_INVALID", async () => {
    for (const res of [
      await callGet(["api", "v1", "stations"]),
      await callPost(["api", "v1", "replay", "pause"]),
      await callGet(["health"]),
    ]) {
      expect(res.status).toBe(503);
      const bodyText = await res.text();
      expect(bodyText).toContain("TOKEN_CONFIGURATION_INVALID");
      expect(bodyText).not.toContain(SAME);
    }
    expect(seenCalls).toHaveLength(0);
  });
});

describe("special GET /control-api/health", () => {
  it("both tokens absent + authenticated: upstream health succeeds, no credentials forwarded", async () => {
    clearTokens();
    const res = await callGet(["health"]);
    expect(res.status).toBe(200);
    await expect(res.json()).resolves.toEqual({ ok: true });
    expect(seenCalls[0].url).toBe("http://api.test:8000/health");
    const headers = upstreamHeaders();
    expect(headers.Authorization).toBeUndefined();
    expect(headers["X-NLGCP-Control-Token"]).toBeUndefined();
  });

  it("tokens configured distinct: still forwards neither credential", async () => {
    setBothTokens();
    const res = await callGet(["health"]);
    expect(res.status).toBe(200);
    const headers = upstreamHeaders();
    expect(headers.Authorization).toBeUndefined();
    expect(headers["X-NLGCP-Control-Token"]).toBeUndefined();
  });

  it("unauthenticated health is rejected before upstream", async () => {
    clearTokens();
    const res = await callGet(["health"], { cookie: null });
    expect(res.status).toBe(401);
    expect(seenCalls).toHaveLength(0);
  });

  it("health with a query parameter is rejected (no query parameters allowed)", async () => {
    clearTokens();
    const res = await callGet(["health"], { query: "x=1" });
    expect(res.status).toBe(400);
    expect(seenCalls).toHaveLength(0);
  });
});

describe("allowlist, traversal, and query validation", () => {
  beforeEach(() => setBothTokens());

  it("rejects unlisted GET paths with 404 and no upstream call", async () => {
    for (const segments of [
      ["api", "v1", "replay", "datasets"],
      ["api", "v1", "processing", "datasets"],
      ["api", "v1", "network", "rover", "observation"],
      ["api", "v1", "replay", "start"],
      ["api", "v1", "unknown"],
    ]) {
      seenCalls = [];
      const res = await callGet(segments);
      expect(res.status).toBe(404);
      expect(seenCalls).toHaveLength(0);
    }
  });

  it("rejects traversal and malformed segments", async () => {
    for (const segments of [
      ["api", "v1", "stations", ".."],
      ["api", "v1", "stations", "%2e%2e"],
      ["api", "v1", "stations", "a%2fb"],
      ["api", "v1", "stations", "a\\b"],
      ["api", "v1", "", "x"],
      ["..", "..", "etc", "passwd"],
    ]) {
      seenCalls = [];
      const res = await callGet(segments);
      expect(res.status).toBe(404);
      expect(seenCalls).toHaveLength(0);
    }
  });

  it("rejects invalid run IDs and unlisted download filenames", async () => {
    for (const segments of [
      ["api", "v1", "processing", "runs", "not-a-run", "files", "solution.pos"],
      [
        "api", "v1", "processing", "runs",
        "proc-20260101T000000Z-abcdef12", "files", "passwd",
      ],
      [
        "api", "v1", "processing", "runs",
        "proc-20260101T000000Z-abcdef12", "files", "..%2fsecret",
      ],
    ]) {
      seenCalls = [];
      const res = await callGet(segments);
      expect(res.status).toBe(404);
      expect(seenCalls).toHaveLength(0);
    }
  });

  it("forwards a validated diagnostics limit and rejects invalid queries", async () => {
    const ok = await callGet(["api", "v1", "diagnostics", "errors"], {
      query: "limit=25",
    });
    expect(ok.status).toBe(200);
    expect(seenCalls[0].url).toBe(
      "http://api.test:8000/api/v1/diagnostics/errors?limit=25",
    );

    for (const query of ["limit=0", "limit=201", "limit=abc", "limit=1&limit=2"]) {
      seenCalls = [];
      const res = await callGet(["api", "v1", "diagnostics", "errors"], { query });
      expect(res.status).toBe(400);
      expect(seenCalls).toHaveLength(0);
    }

    seenCalls = [];
    const res = await callGet(["api", "v1", "stations"], { query: "foo=1" });
    expect(res.status).toBe(400);
    expect(seenCalls).toHaveLength(0);
  });

  it("exports no handlers for methods other than GET and POST", () => {
    const exportedNames = Object.keys(controlApiRoute);
    expect(exportedNames).toContain("GET");
    expect(exportedNames).toContain("POST");
    expect(exportedNames).not.toContain("PUT");
    expect(exportedNames).not.toContain("DELETE");
    expect(exportedNames).not.toContain("PATCH");
  });
});

describe("binary download streaming", () => {
  beforeEach(() => setBothTokens());

  it("streams .rtcm3 bytes intact with preserved representation headers", async () => {
    const payload = new Uint8Array([0xd3, 0x00, 0xff, 0x10, 0x7f]);
    fetchMock.mockResolvedValueOnce(
      new Response(payload, {
        status: 200,
        headers: {
          "content-type": "application/octet-stream",
          "content-disposition":
            'attachment; filename="proc-20260101T000000Z-abcdef12-generated.rtcm3"',
          "content-length": String(payload.length),
        },
      }),
    );
    const res = await callGet([
      "api", "v1", "processing", "runs",
      "proc-20260101T000000Z-abcdef12", "files", "generated.rtcm3",
    ]);
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toBe("application/octet-stream");
    expect(res.headers.get("content-disposition")).toContain("attachment");
    expect(res.headers.get("content-length")).toBe(String(payload.length));
    const bytes = new Uint8Array(await res.arrayBuffer());
    expect(bytes).toEqual(payload);
  });
});

describe("lab mode (supervisor unconfigured)", () => {
  beforeEach(() => {
    delete process.env[SUPERVISOR_PASSWORD_HASH_ENV];
    delete process.env[SUPERVISOR_SESSION_SECRET_ENV];
    clearTokens();
  });

  it("tokenless GET proceeds without Authorization upstream", async () => {
    const res = await callGet(["api", "v1", "stations"], { cookie: null });
    expect(res.status).toBe(200);
    expect(upstreamHeaders().Authorization).toBeUndefined();
  });

  it("control-only POST proceeds via X-NLGCP-Control-Token (legacy lab)", async () => {
    process.env[CONTROL_ENV] = CONTROL_TOKEN;
    const res = await callPost(["api", "v1", "replay", "pause"], { cookie: null });
    expect(res.status).toBe(200);
    const headers = upstreamHeaders();
    expect(headers["X-NLGCP-Control-Token"]).toBe(CONTROL_TOKEN);
    expect(headers.Authorization).toBeUndefined();
  });
});
