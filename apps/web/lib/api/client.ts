/**
 * Centralised, abort-safe, read-only HTTP client for the NLGCP FastAPI control plane.
 *
 * Strictly enforces:
 * - GET only with Accept: application/json (CORS-safe for loopback FastAPI)
 * - Per-request timeout + external AbortSignal propagation
 * - Bounded single retry on transient network failures only
 * - Explicit per-endpoint error classification (never silent fallback data)
 */

import {
  API_ENDPOINTS,
  API_REQUEST_TIMEOUT_MS,
  API_RETRY_ATTEMPTS,
  API_RETRY_DELAY_MS,
  CONTROL_API_PREFIX,
  getApiBaseUrl,
} from "./config";
import type {
  CasterClientsResponse,
  CasterMountpointsResponse,
  CasterStatusResponse,
  CorrectionEngineStatusResponse,
  DiagnosticsErrorsResponse,
  DiagnosticsSummaryResponse,
  EndpointErrorKind,
  EndpointResult,
  HealthSummaryResponse,
  InfrastructureStatusResponse,
  LivenessResponse,
  NetworkStatusResponse,
  ProcessingStatusResponse,
  ReplayStatusResponse,
  RtcmStatsResponse,
  RuntimeStatusResponse,
  ScientificReadinessResponse,
  StationRecord,
  StationsHealthResponse,
  StationsResponse,
  TelemetrySnapshot,
} from "./types";

export interface FetchOptions {
  baseUrl?: string;
  signal?: AbortSignal;
  timeoutMs?: number;
  retries?: number;
  retryDelayMs?: number;
  fetchImpl?: typeof fetch;
}

function nowIso(): string {
  return new Date().toISOString();
}

function nowPerf(): number {
  return typeof performance !== "undefined" && typeof performance.now === "function"
    ? performance.now()
    : Date.now();
}

function sleep(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException("Aborted", "AbortError"));
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(new DOMException("Aborted", "AbortError"));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

function createEmptyResult<T>(endpoint: string): EndpointResult<T> {
  return {
    endpoint,
    ok: false,
    data: null,
    statusCode: null,
    errorKind: null,
    errorMessage: null,
    latencyMs: null,
    fetchedAtUtc: "",
  };
}

export function createInitialSnapshot(baseUrl = getApiBaseUrl()): TelemetrySnapshot {
  return {
    apiBaseUrl: baseUrl,
    liveness: createEmptyResult<LivenessResponse>(API_ENDPOINTS.liveness),
    health: createEmptyResult<HealthSummaryResponse>(API_ENDPOINTS.healthSummary),
    stations: createEmptyResult<StationsResponse>(API_ENDPOINTS.stations),
    engine: createEmptyResult<CorrectionEngineStatusResponse>(API_ENDPOINTS.engineStatus),
    rtcm: createEmptyResult<RtcmStatsResponse>(API_ENDPOINTS.rtcmStats),
    casterStatus: createEmptyResult<CasterStatusResponse>(API_ENDPOINTS.casterStatus),
    mountpoints: createEmptyResult<CasterMountpointsResponse>(API_ENDPOINTS.casterMountpoints),
    clients: createEmptyResult<CasterClientsResponse>(API_ENDPOINTS.casterClients),
    diagnostics: createEmptyResult<DiagnosticsSummaryResponse>(API_ENDPOINTS.diagnostics),
    errors: createEmptyResult<DiagnosticsErrorsResponse>(API_ENDPOINTS.diagnosticsErrors(50)),
    readiness: createEmptyResult<ScientificReadinessResponse>(API_ENDPOINTS.scientificReadiness),
    replay: createEmptyResult<ReplayStatusResponse>(API_ENDPOINTS.replayStatus),
    processing: createEmptyResult<ProcessingStatusResponse>(API_ENDPOINTS.processingStatus),
    infrastructure: createEmptyResult<InfrastructureStatusResponse>(
      API_ENDPOINTS.infrastructureStatus,
    ),
    runtime: createEmptyResult<RuntimeStatusResponse>(API_ENDPOINTS.runtimeStatus),
    network: createEmptyResult<NetworkStatusResponse>(API_ENDPOINTS.networkStatus),
    stationsHealth: createEmptyResult<StationsHealthResponse>(API_ENDPOINTS.stationsHealth),
    lastAttemptUtc: null,
    lastSuccessfulApiUpdateUtc: null,
    lastDataReceivedUtc: null,
    endpointSuccessCount: 0,
    endpointTotalCount: 17,
    medianApiLatencyMs: null,
  };
}

async function fetchOnce<T>(
  baseUrl: string,
  path: string,
  options: Required<Pick<FetchOptions, "timeoutMs" | "fetchImpl">> & { signal?: AbortSignal },
): Promise<EndpointResult<T>> {
  const url = `${baseUrl}${path}`;
  const controller = new AbortController();
  let timedOut = false;

  const onOuterAbort = () => {
    controller.abort();
  };
  if (options.signal) {
    if (options.signal.aborted) {
      return {
        endpoint: path,
        ok: false,
        data: null,
        statusCode: null,
        errorKind: "aborted",
        errorMessage: "Request cancelled",
        latencyMs: null,
        fetchedAtUtc: nowIso(),
      };
    }
    options.signal.addEventListener("abort", onOuterAbort, { once: true });
  }

  const timeoutHandle = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, options.timeoutMs);

  const t0 = nowPerf();
  try {
    const response = await options.fetchImpl(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: controller.signal,
    });
    const latencyMs = Math.round((nowPerf() - t0) * 10) / 10;

    if (!response.ok) {
      return {
        endpoint: path,
        ok: false,
        data: null,
        statusCode: response.status,
        errorKind: "http_error",
        errorMessage: `HTTP ${response.status} ${response.statusText || ""}`.trim(),
        latencyMs,
        fetchedAtUtc: nowIso(),
      };
    }

    try {
      const payload = (await response.json()) as T;
      return {
        endpoint: path,
        ok: true,
        data: payload,
        statusCode: response.status,
        errorKind: null,
        errorMessage: null,
        latencyMs,
        fetchedAtUtc: nowIso(),
      };
    } catch {
      return {
        endpoint: path,
        ok: false,
        data: null,
        statusCode: response.status,
        errorKind: "parse_error",
        errorMessage: "Invalid JSON payload from control-plane API",
        latencyMs,
        fetchedAtUtc: nowIso(),
      };
    }
  } catch (err: unknown) {
    const latencyMs = Math.round((nowPerf() - t0) * 10) / 10;
    let errorKind: EndpointErrorKind = "network_error";
    let errorMessage = "Unable to reach control-plane API";

    if (timedOut) {
      errorKind = "timeout";
      errorMessage = `Request timed out after ${options.timeoutMs} ms`;
    } else if (options.signal?.aborted) {
      errorKind = "aborted";
      errorMessage = "Request cancelled";
    } else if (err instanceof Error && err.message) {
      errorMessage = err.message;
    }

    return {
      endpoint: path,
      ok: false,
      data: null,
      statusCode: null,
      errorKind,
      errorMessage,
      latencyMs: errorKind === "aborted" ? null : latencyMs,
      fetchedAtUtc: nowIso(),
    };
  } finally {
    clearTimeout(timeoutHandle);
    options.signal?.removeEventListener("abort", onOuterAbort);
  }
}

export async function fetchEndpoint<T>(
  path: string,
  options: FetchOptions = {},
): Promise<EndpointResult<T>> {
  const baseUrl = (options.baseUrl ?? getApiBaseUrl()).replace(/\/+$/, "");
  const timeoutMs = options.timeoutMs ?? API_REQUEST_TIMEOUT_MS;
  const maxRetries = options.retries ?? API_RETRY_ATTEMPTS;
  const retryDelayMs = options.retryDelayMs ?? API_RETRY_DELAY_MS;
  const fetchImpl: typeof fetch =
    options.fetchImpl ?? ((input, init) => globalThis.fetch(input, init));

  let attempt = 0;
  let result = await fetchOnce<T>(baseUrl, path, {
    timeoutMs,
    fetchImpl,
    signal: options.signal,
  });

  while (
    !result.ok &&
    result.errorKind === "network_error" &&
    attempt < maxRetries &&
    !options.signal?.aborted
  ) {
    attempt += 1;
    try {
      await sleep(retryDelayMs, options.signal);
    } catch {
      return {
        endpoint: path,
        ok: false,
        data: null,
        statusCode: null,
        errorKind: "aborted",
        errorMessage: "Request cancelled",
        latencyMs: null,
        fetchedAtUtc: nowIso(),
      };
    }
    result = await fetchOnce<T>(baseUrl, path, {
      timeoutMs,
      fetchImpl,
      signal: options.signal,
    });
  }

  return result;
}

function computeMedian(values: number[]): number | null {
  if (values.length === 0) {
    return null;
  }
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  const value =
    sorted.length % 2 === 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
  return Math.round(value * 10) / 10;
}

function deriveLastDataReceivedUtc(
  caster: CasterStatusResponse | null,
  errors: DiagnosticsErrorsResponse | null,
  replay: ReplayStatusResponse | null,
  processing: ProcessingStatusResponse | null,
): string | null {
  const candidates: string[] = [];
  if (caster?.last_stream_activity_utc) {
    candidates.push(caster.last_stream_activity_utc);
  }
  if (replay?.last_frame_published_utc) {
    candidates.push(replay.last_frame_published_utc);
  }
  if (processing?.latest_run?.completed_at_utc) {
    candidates.push(processing.latest_run.completed_at_utc);
  }
  if (errors && errors.events.length > 0) {
    const latestFault = errors.events[errors.events.length - 1]?.timestamp_utc;
    if (latestFault) {
      candidates.push(latestFault);
    }
  }
  if (candidates.length === 0) {
    return null;
  }
  let bestIso: string | null = null;
  let bestMs = -Infinity;
  for (const iso of candidates) {
    const ms = Date.parse(iso);
    if (!Number.isNaN(ms) && ms > bestMs) {
      bestMs = ms;
      bestIso = iso;
    }
  }
  return bestIso;
}

/**
 * Fetch all 17 global dashboard telemetry endpoints in parallel.
 * Preserves prior lastSuccessfulApiUpdateUtc when the current cycle fails so
 * staleness remains visible rather than reset.
 */
export async function fetchDashboardSnapshot(
  options: FetchOptions & {
    previousLastSuccessfulApiUpdateUtc?: string | null;
    errorLimit?: number;
  } = {},
): Promise<TelemetrySnapshot> {
  const baseUrl = (options.baseUrl ?? getApiBaseUrl()).replace(/\/+$/, "");
  const errorLimit = options.errorLimit ?? 50;

  const [
    liveness,
    health,
    stations,
    engine,
    rtcm,
    casterStatus,
    mountpoints,
    clients,
    diagnostics,
    errors,
    readiness,
    replay,
    processing,
    infrastructure,
    runtime,
    network,
    stationsHealth,
  ] = await Promise.all([
    fetchEndpoint<LivenessResponse>(API_ENDPOINTS.liveness, { ...options, baseUrl }),
    fetchEndpoint<HealthSummaryResponse>(API_ENDPOINTS.healthSummary, { ...options, baseUrl }),
    fetchEndpoint<StationsResponse>(API_ENDPOINTS.stations, { ...options, baseUrl }),
    fetchEndpoint<CorrectionEngineStatusResponse>(API_ENDPOINTS.engineStatus, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<RtcmStatsResponse>(API_ENDPOINTS.rtcmStats, { ...options, baseUrl }),
    fetchEndpoint<CasterStatusResponse>(API_ENDPOINTS.casterStatus, { ...options, baseUrl }),
    fetchEndpoint<CasterMountpointsResponse>(API_ENDPOINTS.casterMountpoints, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<CasterClientsResponse>(API_ENDPOINTS.casterClients, { ...options, baseUrl }),
    fetchEndpoint<DiagnosticsSummaryResponse>(API_ENDPOINTS.diagnostics, { ...options, baseUrl }),
    fetchEndpoint<DiagnosticsErrorsResponse>(API_ENDPOINTS.diagnosticsErrors(errorLimit), {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<ScientificReadinessResponse>(API_ENDPOINTS.scientificReadiness, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<ReplayStatusResponse>(API_ENDPOINTS.replayStatus, { ...options, baseUrl }),
    fetchEndpoint<ProcessingStatusResponse>(API_ENDPOINTS.processingStatus, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<InfrastructureStatusResponse>(API_ENDPOINTS.infrastructureStatus, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<RuntimeStatusResponse>(API_ENDPOINTS.runtimeStatus, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<NetworkStatusResponse>(API_ENDPOINTS.networkStatus, {
      ...options,
      baseUrl,
    }),
    fetchEndpoint<StationsHealthResponse>(API_ENDPOINTS.stationsHealth, {
      ...options,
      baseUrl,
    }),
  ]);

  const allResults: Array<EndpointResult<unknown>> = [
    liveness,
    health,
    stations,
    engine,
    rtcm,
    casterStatus,
    mountpoints,
    clients,
    diagnostics,
    errors,
    readiness,
    replay,
    processing,
    infrastructure,
    runtime,
    network,
    stationsHealth,
  ];

  const attemptUtc = nowIso();
  const successCount = allResults.filter((r) => r.ok).length;
  const latencies = allResults
    .filter((r) => r.ok && r.latencyMs !== null)
    .map((r) => r.latencyMs as number);

  const lastSuccessfulApiUpdateUtc =
    successCount > 0 ? attemptUtc : (options.previousLastSuccessfulApiUpdateUtc ?? null);

  return {
    apiBaseUrl: baseUrl,
    liveness,
    health,
    stations,
    engine,
    rtcm,
    casterStatus,
    mountpoints,
    clients,
    diagnostics,
    errors,
    readiness,
    replay,
    processing,
    infrastructure,
    runtime,
    network,
    stationsHealth,
    lastAttemptUtc: attemptUtc,
    lastSuccessfulApiUpdateUtc,
    lastDataReceivedUtc: deriveLastDataReceivedUtc(
      casterStatus.data,
      errors.data,
      replay.data,
      processing.data,
    ),
    endpointSuccessCount: successCount,
    endpointTotalCount: allResults.length,
    medianApiLatencyMs: computeMedian(latencies),
  };
}

export interface ControlActionResult {
  ok: boolean;
  statusCode: number | null;
  detail: string | null;
  payload: unknown;
}

/**
 * POST a gated control action through the server-side control proxy
 * (``/control-api<path>``). The browser sends no credential: the Next.js
 * server route attaches the API control token from its environment.
 * Control actions are never retried (non-idempotent).
 */
export async function postControlAction(
  path: string,
  body: unknown,
  options: FetchOptions = {},
): Promise<ControlActionResult> {
  // The control proxy is served by the web origin itself (Next.js route),
  // never by the API origin — always use an absolute path on this origin.
  const url = `${CONTROL_API_PREFIX}${path}`;
  const controller = new AbortController();
  const timeoutMs = options.timeoutMs ?? 15000;
  const onOuterAbort = () => controller.abort();
  if (options.signal) {
    if (options.signal.aborted) {
      return { ok: false, statusCode: null, detail: "Request cancelled", payload: null };
    }
    options.signal.addEventListener("abort", onOuterAbort, { once: true });
  }
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await (options.fetchImpl ?? globalThis.fetch)(url, {
      method: "POST",
      headers: { Accept: "application/json", "Content-Type": "application/json" },
      cache: "no-store",
      body: JSON.stringify(body ?? {}),
      signal: controller.signal,
    });
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    const detail =
      payload && typeof payload === "object" && "detail" in payload
        ? String((payload as { detail: unknown }).detail)
        : null;
    return { ok: response.ok, statusCode: response.status, detail, payload };
  } catch (err) {
    return {
      ok: false,
      statusCode: null,
      detail: err instanceof Error ? err.message : "Control request failed",
      payload: null,
    };
  } finally {
    clearTimeout(timer);
    options.signal?.removeEventListener("abort", onOuterAbort);
  }
}

/**
 * Fetch detailed provenance for a single catalogued station via GET /api/v1/stations/{station_id}.
 */
export async function fetchStationDetail(
  stationId: string,
  options: FetchOptions = {},
): Promise<EndpointResult<StationRecord>> {
  return fetchEndpoint<StationRecord>(API_ENDPOINTS.stationDetail(stationId), options);
}
