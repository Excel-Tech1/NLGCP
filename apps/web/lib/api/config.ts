/**
 * Centralised configuration for the NLGCP read-only control-plane API client.
 *
 * Strictly loopback-first (127.0.0.1) and read-only (GET with Accept header only,
 * matching apps/api/src/nlgcp_api/main.py CORSMiddleware).
 */

const FALLBACK_API_BASE_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_NLGCP_API_URL?.trim();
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
} as const;
