/**
 * Centralised configuration for the NLGCP read-only control-plane API client.
 *
 * Strictly loopback-first (127.0.0.1) and read-only (GET with Accept header only,
 * matching apps/api/src/nlgcp_api/main.py CORSMiddleware).
 */

const FALLBACK_API_BASE_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_NLGCP_API_URL?.trim();
  // Same-origin staging builds bake in "." — translate it to "" so fetch
  // URLs are absolute paths ("/api/v1/..."). A literal "." would resolve
  // relative to the current route and break nested dashboard pages.
  if (configured === ".") {
    return "";
  }
  const raw = configured && configured.length > 0 ? configured : FALLBACK_API_BASE_URL;
  return raw.replace(/\/+$/, "");
}

export const API_REQUEST_TIMEOUT_MS = 5000;
export const API_POLL_INTERVAL_MS = 15000;
export const API_STALE_THRESHOLD_MS = 35000;
export const API_RETRY_ATTEMPTS = 1;
export const API_RETRY_DELAY_MS = 350;

/**
 * Authoritative manifest of the 14 verified read-only FastAPI application endpoints.
 */
export const API_ENDPOINTS = {
  liveness: "/health",
  healthSummary: "/api/v1/health/summary",
  stations: "/api/v1/stations",
  stationDetail: (stationId: string) =>
    `/api/v1/stations/${encodeURIComponent(stationId.trim().toUpperCase())}`,
  engineStatus: "/api/v1/correction/engine/status",
  rtcmStats: "/api/v1/correction/rtcm/stats",
  casterStatus: "/api/v1/caster/status",
  casterClients: "/api/v1/caster/clients",
  casterMountpoints: "/api/v1/caster/mountpoints",
  diagnostics: "/api/v1/diagnostics",
  diagnosticsErrors: (limit = 50) =>
    `/api/v1/diagnostics/errors?limit=${Math.max(1, Math.min(200, Math.trunc(limit)))}`,
  scientificReadiness: "/api/v1/readiness/scientific",
  replayStatus: "/api/v1/replay/status",
  processingStatus: "/api/v1/processing/status",
  processingRuns: "/api/v1/processing/runs",
  runFile: (runId: string, filename: string) =>
    `/api/v1/processing/runs/${encodeURIComponent(runId)}/files/${encodeURIComponent(filename)}`,
  stationsHealth: "/api/v1/stations/health",
  infrastructureStatus: "/api/v1/infrastructure/status",
  architecture: "/api/v1/architecture",
  experiments: "/api/v1/experiments",
  datasets: "/api/v1/datasets",
  replayDatasets: "/api/v1/replay/datasets",
  processingDatasets: "/api/v1/processing/datasets",
  roverStatus: "/api/v1/validation/rover/status",
  phase14eStatus: "/api/v1/validation/phase14e/status",
  securityFindings: "/api/v1/security/findings",
  runtimeStatus: "/api/v1/runtime/status",
  networkStatus: "/api/v1/network/status",
  // Gated control POSTs — reached only via the server-side /control-api
  // proxy (app/control-api/route.ts); the browser never holds a token.
  replayStart: "/api/v1/replay/start",
  replayPause: "/api/v1/replay/pause",
  replayResume: "/api/v1/replay/resume",
  replayStop: "/api/v1/replay/stop",
  processingRun: "/api/v1/processing/run",
  roverRun: "/api/v1/rover/run",
} as const;

/**
 * Browser-reachable prefix of the server-side control proxy.
 *
 * AUD-02: deployment builds bake ``NEXT_PUBLIC_NLGCP_API_URL="/control-api"``
 * so every browser read/download also traverses this authenticated
 * server-side proxy (which attaches the read token server-side) instead
 * of calling the FastAPI origin directly through NGINX. Lab builds leave
 * the variable unset and keep the loopback direct fallback above.
 */
export const CONTROL_API_PREFIX = "/control-api";
