import { describe, expect, it, vi } from "vitest";
import {
  fetchDashboardSnapshot,
  fetchEndpoint,
  fetchStationDetail,
  postControlAction,
} from "../lib/api/client";
import { API_ENDPOINTS, getApiBaseUrl } from "../lib/api/config";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("Centralised read-only API client", () => {
  it("sends strictly GET with Accept: application/json and parses valid JSON", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      jsonResponse({ status: "ok", service: "nlgcp-api" }),
    );

    const res = await fetchEndpoint<{ status: string; service: string }>("/health", {
      baseUrl: "http://127.0.0.1:8000/",
      fetchImpl: fetchMock,
      retries: 0,
    });

    expect(res.ok).toBe(true);
    expect(res.statusCode).toBe(200);
    expect(res.data).toEqual({ status: "ok", service: "nlgcp-api" });
    expect(res.latencyMs).not.toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [calledUrl, init] = fetchMock.mock.calls[0];
    expect(calledUrl).toBe("http://127.0.0.1:8000/health");
    expect(init?.method).toBe("GET");
    expect(init?.headers).toEqual({ Accept: "application/json" });
    expect(init?.cache).toBe("no-store");
  });

  it("classifies HTTP 404/500 errors explicitly without retrying HTTP errors", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValue(jsonResponse({ detail: "Not found" }, 404));

    const res = await fetchStationDetail("NONEXISTENT", {
      baseUrl: "http://127.0.0.1:8000",
      fetchImpl: fetchMock,
      retries: 1,
    });

    expect(res.ok).toBe(false);
    expect(res.errorKind).toBe("http_error");
    expect(res.statusCode).toBe(404);
    expect(res.data).toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("retries once on transient network error and recovers cleanly", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(jsonResponse({ status: "ok", service: "nlgcp-api" }));

    const res = await fetchEndpoint<{ status: string }>("/health", {
      baseUrl: "http://127.0.0.1:8000",
      fetchImpl: fetchMock,
      retries: 1,
      retryDelayMs: 5,
    });

    expect(res.ok).toBe(true);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("classifies request timeouts explicitly", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockImplementation(
      (_input, init) =>
        new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            reject(new DOMException("Aborted", "AbortError"));
          });
        }),
    );

    const res = await fetchEndpoint("/health", {
      baseUrl: "http://127.0.0.1:8000",
      fetchImpl: fetchMock,
      timeoutMs: 15,
      retries: 0,
    });

    expect(res.ok).toBe(false);
    expect(res.errorKind).toBe("timeout");
    expect(res.errorMessage).toContain("timed out");
  });

  it("honours external AbortSignal cancellation immediately", async () => {
    const controller = new AbortController();
    controller.abort();
    const fetchMock = vi.fn<typeof fetch>();

    const res = await fetchEndpoint("/health", {
      baseUrl: "http://127.0.0.1:8000",
      signal: controller.signal,
      fetchImpl: fetchMock,
    });

    expect(res.ok).toBe(false);
    expect(res.errorKind).toBe("aborted");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("aggregates all 17 dashboard endpoints and preserves separate API sync vs stream data timestamps", async () => {
    const streamUtc = "2026-11-29T18:55:12.000Z";
    const routes: Record<string, unknown> = {
      "/health": { status: "ok", service: "nlgcp-api" },
      "/api/v1/health/summary": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        service: "nlgcp-api",
        process_health: "OK",
        control_plane_separated_from_correction_plane: true,
        caster_status: "RUNNING",
        database_status: "AVAILABLE_LOOPBACK",
        nats_status: "AVAILABLE_LOOPBACK",
        ingestor_status: "HEALTHY_LOOPBACK",
        event_bus_stats: null,
        scientific_validity: "NOT_ASSESSED",
        operational_approved: false,
      },
      "/api/v1/stations": {
        count: 1,
        live_cors_ingestion_status: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        stations: [],
      },
      "/api/v1/correction/engine/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        decision_policy_version: "v1.0",
        phase6_operational_spatial_default: "ZERO",
        phase7_operational_vrs_mode: "VRS_GEOMETRY_ONLY",
        operational_vrs_permitted: false,
        operational_approved: false,
        operational_classification_policy: "FORBIDDEN",
        active_blockers: ["VRS_OPERATIONAL_NOT_APPROVED"],
      },
      "/api/v1/correction/rtcm/stats": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        operational_approved: false,
        counters: { requests_total: 3, frames_encoded_total: 3, admission_blocked_total: 0 },
        message_families: [],
      },
      "/api/v1/caster/status": {
        attached: true,
        caster_status: "RUNNING",
        network_boundary: "127.0.0.1_LOOPBACK_ONLY",
        operational_approved: false,
        last_stream_activity_utc: streamUtc,
      },
      "/api/v1/caster/mountpoints": { attached: true, mountpoints: [] },
      "/api/v1/caster/clients": { active_count: 0, sessions: [] },
      "/api/v1/diagnostics": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        control_plane_health: "HEALTHY",
        caster_health: { SERVICE_HEALTH: "HEALTHY" },
        security_findings_summary: { open: 13, total: 14 },
      },
      "/api/v1/diagnostics/errors?limit=50": { count: 0, limit: 50, events: [] },
      "/api/v1/readiness/scientific": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        operational_approved: false,
        operational_classification: "FORBIDDEN",
        gates: { phase6_operational_spatial_model: "ZERO" },
        security_findings: { open: 13, total: 14 },
        notice: "Read-only",
      },
      "/api/v1/replay/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        attached: false,
        session_id: null,
        replay_state: "IDLE",
        source_classification: "HISTORICAL_REPLAY",
        safety_notice: "HISTORICAL DATA REPLAY — NOT LIVE CORS",
        live_cors: false,
        operational_approved: false,
        selected_dataset: null,
        available_datasets: [],
        started_at_utc: null,
        completed_or_stopped_at_utc: null,
        last_frame_published_utc: null,
        first_historical_timestamp_utc: null,
        last_historical_timestamp_utc: null,
        current_historical_timestamp_utc: null,
        replay_speed: 1.0,
        loop_enabled: false,
        progress: { frames_replayed: 0, total_frames: 0, progress_pct: 0, bytes_replayed: 0 },
        stations: [],
        message_type_counts: {},
        caster: {
          attached: false,
          caster_status: "NOT_ATTACHED",
          active_clients: 0,
          rtcm_frames_received: 0,
          rtcm_frames_transmitted: 0,
          crc_failures: 0,
          network_boundary: "127.0.0.1_LOOPBACK_ONLY",
        },
        event_bus: { attached: false, events_published: 0 },
        caster_frames_published: 0,
        errors: [],
        warnings: [],
      },
      "/api/v1/processing/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        attached: false,
        processing_state: "IDLE",
        active_run_id: null,
        pipeline_classification: "GNSS_PROCESSING",
        correction_classification: "GENERATED_CORRECTIONS",
        safety_notice: "HISTORICAL GNSS PROCESSING — RESEARCH VALIDATION ONLY (NOT LIVE CORS)",
        live_cors: false,
        operational_approved: false,
        engine: {
          pipeline_version: "phase14c-gnss-processing-v1.0",
          rtklib_tag: "v2.4.2-p13",
          rtklib_commit: "71db0ffa0d9735697c6adfd06fdf766d0e5ce807",
        },
        available_datasets: [],
        latest_run: null,
        recent_runs: [],
        total_runs_recorded: 0,
        event_bus: { attached: false, events_emitted: 0 },
        caster: { attached: false, frames_published: 0 },
        warnings: [],
        errors: [],
      },
      "/api/v1/infrastructure/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        probes: [],
        connected: [],
        configured_count: 0,
        note: "probe",
        operational_approved: false,
      },
      "/api/v1/runtime/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        state: "NOT_ATTACHED",
        reason: "test",
        caster: "NOT_ATTACHED",
        replay: "NOT_ATTACHED",
        processing: "NOT_ATTACHED",
        control_enabled: false,
        operational_approved: false,
        operational_classification: "FORBIDDEN",
      },
      "/api/v1/network/status": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        attached: false,
        status: "NOT_ATTACHED",
        reason: "test",
        classification: "RESEARCH_VALIDATION_ONLY",
        operational_approved: false,
      },
      "/api/v1/stations/health": {
        timestamp_utc: "2026-11-29T19:00:00Z",
        count: 0,
        live_cors_ingestion_status: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        stations: [],
        operational_approved: false,
      },
    };

    const fetchMock = vi.fn<typeof fetch>().mockImplementation(async (input) => {
      const url = String(input);
      const path = url.replace("http://127.0.0.1:8000", "");
      if (path in routes) {
        return jsonResponse(routes[path]);
      }
      return jsonResponse({ detail: "not found" }, 404);
    });

    const snap = await fetchDashboardSnapshot({
      baseUrl: "http://127.0.0.1:8000",
      fetchImpl: fetchMock,
      retries: 0,
    });

    expect(snap.endpointSuccessCount).toBe(17);
    expect(snap.endpointTotalCount).toBe(17);
    expect(snap.lastSuccessfulApiUpdateUtc).not.toBeNull();
    expect(snap.lastDataReceivedUtc).toBe(streamUtc);
    expect(snap.medianApiLatencyMs).not.toBeNull();
  });

  it("invokes default globalThis.fetch with globalThis receiver (never Illegal invocation in browsers)", async () => {
    const originalFetch = globalThis.fetch;
    const strictFetch = function (this: unknown) {
      if (this !== globalThis) {
        throw new TypeError("Failed to execute 'fetch' on 'Window': Illegal invocation");
      }
      return Promise.resolve(jsonResponse({ status: "ok", service: "nlgcp-api" }));
    } as typeof fetch;

    globalThis.fetch = strictFetch;
    try {
      const res = await fetchEndpoint<{ status: string }>("/health", {
        baseUrl: "http://127.0.0.1:8000",
        retries: 0,
      });
      expect(res.ok).toBe(true);
      expect(res.data?.status).toBe("ok");
    } finally {
      globalThis.fetch = originalFetch;
    }
  });

  it("preserves prior lastSuccessfulApiUpdateUtc on outage without fabricating data", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockRejectedValue(new TypeError("Connection refused"));
    const prevSuccess = "2026-11-29T18:50:00.000Z";

    const snap = await fetchDashboardSnapshot({
      baseUrl: "http://127.0.0.1:8000",
      fetchImpl: fetchMock,
      retries: 0,
      previousLastSuccessfulApiUpdateUtc: prevSuccess,
    });

    expect(snap.endpointSuccessCount).toBe(0);
    expect(snap.lastSuccessfulApiUpdateUtc).toBe(prevSuccess);
    expect(snap.health.data).toBeNull();
    expect(snap.health.errorKind).toBe("network_error");
  });

  it("same-origin staging base '.' resolves to empty (absolute paths)", () => {
    const previous = process.env.NEXT_PUBLIC_NLGCP_API_URL;
    process.env.NEXT_PUBLIC_NLGCP_API_URL = ".";
    try {
      expect(getApiBaseUrl()).toBe("");
    } finally {
      if (previous === undefined) delete process.env.NEXT_PUBLIC_NLGCP_API_URL;
      else process.env.NEXT_PUBLIC_NLGCP_API_URL = previous;
    }
  });

  it("deploy build base '/control-api' routes browser reads through the authenticated proxy", () => {
    const previous = process.env.NEXT_PUBLIC_NLGCP_API_URL;
    process.env.NEXT_PUBLIC_NLGCP_API_URL = "/control-api";
    try {
      // AUD-02: fetchEndpoint resolves base + API path to
      // /control-api/api/v1/... (the Next server-side proxy), and
      // download hrefs built from getApiBaseUrl() land under the same
      // authenticated prefix.
      expect(getApiBaseUrl()).toBe("/control-api");
      expect(`${getApiBaseUrl()}${API_ENDPOINTS.runFile("proc-20260101T000000Z-abcdef12", "solution.pos")}`).toBe(
        "/control-api/api/v1/processing/runs/proc-20260101T000000Z-abcdef12/files/solution.pos",
      );
    } finally {
      if (previous === undefined) delete process.env.NEXT_PUBLIC_NLGCP_API_URL;
      else process.env.NEXT_PUBLIC_NLGCP_API_URL = previous;
    }
  });

  it("control actions POST via the same-origin server proxy with no browser credential", async () => {
    let seenUrl = "";
    let seenInit: RequestInit | undefined;
    const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
      seenUrl = String(input);
      seenInit = init as RequestInit;
      return jsonResponse({ accepted: true }, 200);
    });
    const res = await postControlAction(
      "/api/v1/replay/start",
      { dataset_id: "2024-01-26_igs20_exp_vrs", speed: 100 },
      { fetchImpl: fetchMock },
    );
    expect(res.ok).toBe(true);
    expect(seenUrl).toBe("/control-api/api/v1/replay/start");
    expect(seenInit?.method).toBe("POST");
    const headers = seenInit?.headers as Record<string, string>;
    expect(headers.Authorization).toBeUndefined();
    expect(JSON.parse(String(seenInit?.body))).toEqual({
      dataset_id: "2024-01-26_igs20_exp_vrs",
      speed: 100,
    });
  });

  it("control action surfaces API rejection detail without retrying", async () => {
    const fetchMock = vi
      .fn<typeof fetch>()
      .mockResolvedValue(jsonResponse({ detail: "CONTROL_DISABLED" }, 403));
    const res = await postControlAction("/api/v1/replay/pause", {}, { fetchImpl: fetchMock });
    expect(res.ok).toBe(false);
    expect(res.statusCode).toBe(403);
    expect(res.detail).toBe("CONTROL_DISABLED");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });
});
