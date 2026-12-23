/**
 * Pure status and data-provenance classifiers.
 *
 * Strictly enforces ADR-011 (fail-closed integrity):
 * - Never infers health for an unmonitored service.
 * - Never equates API reachability with full GNSS or operational readiness.
 * - Keeps synthetic, recorded, research, verified-archive, and live states distinct.
 */

import type {
  CasterMountpointRecord,
  ProvenanceClass,
  StationEpochRecord,
  SystemState,
  TelemetrySnapshot,
} from "./types";

const HEALTHY_TOKENS = new Set([
  "OK",
  "HEALTHY",
  "HEALTHY_LOOPBACK",
  "RUNNING",
  "AVAILABLE",
  "AVAILABLE_LOOPBACK",
  "CONNECTED",
  "ACTIVE_CLIENTS",
  "STREAMING",
  "VALID_TRANSPORT_FRAMES",
]);

const DEGRADED_TOKENS = new Set([
  "DEGRADED",
  "DEGRADED_ERRORS_OBSERVED",
  "CRC_FAILURES_OBSERVED",
  "CORRUPTION_OR_TRUNCATION_OBSERVED",
  "PARTIAL",
  "WARN",
  "PUBLISHED_WAITING_CLIENTS",
  "BYTES_WITHOUT_VALID_FRAMES",
]);

const BLOCKED_TOKENS = new Set([
  "BLOCKED",
  "BLOCKED_EXTERNAL_ACCESS",
  "BLOCKED_HARDWARE_ACCESS",
  "BLOCKED_INVALID_GEOMETRY",
  "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
  "FORBIDDEN",
]);

const UNAVAILABLE_TOKENS = new Set([
  "UNAVAILABLE",
  "NOT_RUNNING",
  "NOT_ATTACHED",
  "STOPPED",
  "DISCONNECTED",
  "FAILED",
  "ERROR",
  "OFFLINE",
  "NO_FRAMES",
  "EMPTY",
]);

const UNKNOWN_TOKENS = new Set(["UNKNOWN", "NOT_ASSESSED", "IDLE", ""]);

/**
 * Normalise a backend status string into the 5 canonical Operations Centre states.
 * Unrecognised strings default conservatively to UNKNOWN rather than HEALTHY.
 */
export function classifySubsystemStatus(raw: string | null | undefined): SystemState {
  if (raw === null || raw === undefined) {
    return "UNKNOWN";
  }
  const token = raw.trim().toUpperCase();
  if (HEALTHY_TOKENS.has(token)) {
    return "HEALTHY";
  }
  if (BLOCKED_TOKENS.has(token) || token.startsWith("BLOCKED_")) {
    return "BLOCKED";
  }
  if (DEGRADED_TOKENS.has(token)) {
    return "DEGRADED";
  }
  if (UNAVAILABLE_TOKENS.has(token)) {
    return "UNAVAILABLE";
  }
  if (UNKNOWN_TOKENS.has(token)) {
    return "UNKNOWN";
  }
  return "UNKNOWN";
}

/**
 * Evaluate API control-plane connectivity strictly from observed HTTP endpoint results.
 */
export function classifyApiConnectivity(snapshot: TelemetrySnapshot): SystemState {
  if (snapshot.lastAttemptUtc === null) {
    return "UNKNOWN";
  }
  const coreUp = snapshot.health.ok || snapshot.liveness.ok;
  if (!coreUp && snapshot.endpointSuccessCount === 0) {
    return "UNAVAILABLE";
  }
  if (snapshot.endpointSuccessCount === snapshot.endpointTotalCount) {
    return "HEALTHY";
  }
  if (snapshot.endpointSuccessCount > 0) {
    return "DEGRADED";
  }
  return "UNAVAILABLE";
}

export interface OverallSystemAssessment {
  state: SystemState;
  label: string;
  detail: string;
}

/**
 * Aggregate overall platform status without conflating API availability with
 * operational GNSS readiness or unmonitored backend subsystems.
 */
export function classifyOverallPlatformStatus(
  snapshot: TelemetrySnapshot,
): OverallSystemAssessment {
  const apiState = classifyApiConnectivity(snapshot);
  if (apiState === "UNKNOWN") {
    return {
      state: "UNKNOWN",
      label: "AWAITING TELEMETRY",
      detail: "Initial control-plane poll pending.",
    };
  }
  if (apiState === "UNAVAILABLE") {
    return {
      state: "UNAVAILABLE",
      label: "CONTROL PLANE OFFLINE",
      detail: `API unreachable at ${snapshot.apiBaseUrl}.`,
    };
  }
  if (apiState === "DEGRADED") {
    return {
      state: "DEGRADED",
      label: "PARTIAL TELEMETRY",
      detail: `${snapshot.endpointSuccessCount}/${snapshot.endpointTotalCount} control-plane endpoints responding.`,
    };
  }

  const health = snapshot.health.data;
  const stations = snapshot.stations.data;
  const casterAttached = snapshot.casterStatus.data?.attached === true;
  const liveCorsBlocked =
    classifySubsystemStatus(stations?.live_cors_ingestion_status) === "BLOCKED";
  // Live infrastructure probes when available; the health-summary
  // database/nats/ingestor fields are never probed by that endpoint and
  // must not be treated as evidence either way.
  const probes = snapshot.infrastructure?.data?.probes;
  const infraUnknownOrUnavailable = probes
    ? probes.some((p) => p.status !== "CONNECTED")
    : [
        classifySubsystemStatus(health?.database_status),
        classifySubsystemStatus(health?.nats_status),
        classifySubsystemStatus(health?.ingestor_status),
      ].some((s) => s === "UNKNOWN" || s === "UNAVAILABLE" || s === "DEGRADED");

  if (liveCorsBlocked) {
    return {
      state: "BLOCKED",
      label: "LAB CONTROL PLANE · NON-OPERATIONAL",
      detail:
        casterAttached && !infraUnknownOrUnavailable
          ? "Loopback lab stack active; live CORS and operational approval remain blocked."
          : "API reachable on loopback; live CORS blocked and unattached/unmonitored subsystems remain.",
    };
  }

  if (!casterAttached || infraUnknownOrUnavailable) {
    return {
      state: "DEGRADED",
      label: "SUBSYSTEMS DEGRADED OR UNMONITORED",
      detail: "Control-plane API is up, but one or more backend subsystems are unattached or unknown.",
    };
  }

  return {
    state: "DEGRADED",
    label: "RESEARCH / LAB ONLY",
    detail: "Operational approval remains strictly forbidden.",
  };
}

/**
 * Classify a mountpoint's data provenance (never operational).
 */
export function classifyMountpointProvenance(mp: CasterMountpointRecord): ProvenanceClass {
  if (mp.synthetic_only) {
    return "SYNTHETIC";
  }
  if (mp.experimental_vrs_only) {
    return "RESEARCH_ONLY";
  }
  return "UNKNOWN";
}

/**
 * Classify an epoch coordinate entry from /api/v1/stations.
 */
export function classifyStationEpochProvenance(epoch: StationEpochRecord): ProvenanceClass {
  const status = (epoch.verification_status ?? "").trim().toUpperCase();
  if (epoch.truth_ready && status.startsWith("VERIFIED_")) {
    return "VERIFIED_ARCHIVE";
  }
  if (status === "UNVERIFIED" || !epoch.truth_ready) {
    return "UNVERIFIED";
  }
  return "UNKNOWN";
}

/**
 * Classify an RTCM message family maturity status from MessageFamilyRegistry.
 */
export function classifyRtcmFamilyState(status: string | null | undefined): {
  state: SystemState;
  provenance: ProvenanceClass;
  label: string;
} {
  const token = (status ?? "").trim().toUpperCase();
  switch (token) {
    case "SYNTHETICALLY_VALIDATED":
      return {
        state: "DEGRADED",
        provenance: "SYNTHETIC",
        label: "SYNTHETICALLY VALIDATED",
      };
    case "REAL_INPUT_VALIDATED":
      return {
        state: "HEALTHY",
        provenance: "RECORDED_REPLAY",
        label: "REAL INPUT VALIDATED",
      };
    case "DECLARED":
      return {
        state: "UNAVAILABLE",
        provenance: "UNKNOWN",
        label: "DECLARED ONLY",
      };
    case "SCAFFOLDED":
      return {
        state: "UNKNOWN",
        provenance: "UNKNOWN",
        label: "SCAFFOLDED",
      };
    case "BLOCKED":
      return {
        state: "BLOCKED",
        provenance: "UNKNOWN",
        label: "BLOCKED",
      };
    default:
      return {
        state: "UNKNOWN",
        provenance: "UNKNOWN",
        label: token || "UNKNOWN",
      };
  }
}

/**
 * Determine whether the last successful API sync has exceeded the stale threshold.
 */
export function getStalenessInfo(
  lastSuccessfulApiUpdateUtc: string | null,
  nowMs: number,
  thresholdMs: number,
): { isStale: boolean; ageMs: number | null } {
  if (!lastSuccessfulApiUpdateUtc) {
    return { isStale: false, ageMs: null };
  }
  const parsed = Date.parse(lastSuccessfulApiUpdateUtc);
  if (Number.isNaN(parsed)) {
    return { isStale: false, ageMs: null };
  }
  const ageMs = Math.max(0, nowMs - parsed);
  return { isStale: ageMs > thresholdMs, ageMs };
}
