import { describe, expect, it } from "vitest";
import { createInitialSnapshot } from "../lib/api/client";
import {
  classifyApiConnectivity,
  classifyMountpointProvenance,
  classifyOverallPlatformStatus,
  classifyRtcmFamilyState,
  classifyStationEpochProvenance,
  classifySubsystemStatus,
  getStalenessInfo,
} from "../lib/api/status";
import type {
  CasterMountpointRecord,
  StationEpochRecord,
  TelemetrySnapshot,
} from "../lib/api/types";

function makeHealthyConnectedSnapshot(): TelemetrySnapshot {
  const base = createInitialSnapshot("http://127.0.0.1:8000");
  const now = "2026-11-29T19:00:00.000Z";
  const ok = <T,>(endpoint: string, data: T) => ({
    endpoint,
    ok: true,
    data,
    statusCode: 200,
    errorKind: null,
    errorMessage: null,
    latencyMs: 2.1,
    fetchedAtUtc: now,
  });

  return {
    ...base,
    liveness: ok("/health", { status: "ok", service: "nlgcp-api" }),
    health: ok("/api/v1/health/summary", {
      timestamp_utc: now,
      service: "nlgcp-api",
      process_health: "OK",
      control_plane_separated_from_correction_plane: true,
      caster_status: "NOT_ATTACHED",
      database_status: "UNKNOWN",
      nats_status: "UNKNOWN",
      ingestor_status: "UNKNOWN",
      event_bus_stats: null,
      scientific_validity: "NOT_ASSESSED",
      operational_approved: false,
    }),
    stations: ok("/api/v1/stations", {
      count: 9,
      live_cors_ingestion_status: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
      stations: [],
    }),
    engine: ok("/api/v1/correction/engine/status", {
      timestamp_utc: now,
      decision_policy_version: "v1.0",
      phase6_operational_spatial_default: "ZERO",
      phase7_operational_vrs_mode: "VRS_GEOMETRY_ONLY",
      operational_vrs_permitted: false,
      operational_approved: false,
      operational_classification_policy: "FORBIDDEN",
      active_blockers: ["VRS_OPERATIONAL_NOT_APPROVED"],
    }),
    rtcm: ok("/api/v1/correction/rtcm/stats", {
      timestamp_utc: now,
      operational_approved: false,
      counters: {
        requests_total: 0,
        frames_encoded_total: 0,
        admission_blocked_total: 0,
      },
      message_families: [],
    }),
    casterStatus: ok("/api/v1/caster/status", {
      attached: false,
      caster_status: "NOT_RUNNING",
      network_boundary: "127.0.0.1_LOOPBACK_ONLY",
      operational_approved: false,
    }),
    mountpoints: ok("/api/v1/caster/mountpoints", { attached: false, mountpoints: [] }),
    clients: ok("/api/v1/caster/clients", { active_count: 0, sessions: [] }),
    diagnostics: ok("/api/v1/diagnostics", {
      timestamp_utc: now,
      control_plane_health: "HEALTHY",
      caster_health: { SERVICE_HEALTH: "STOPPED" },
      security_findings_summary: { open: 13, total: 14 },
    }),
    errors: ok("/api/v1/diagnostics/errors?limit=50", { count: 0, limit: 50, events: [] }),
    readiness: ok("/api/v1/readiness/scientific", {
      timestamp_utc: now,
      operational_approved: false,
      operational_classification: "FORBIDDEN",
      gates: { phase6_operational_spatial_model: "ZERO" },
      security_findings: { open: 13, total: 14 },
      notice: "Control-plane availability does NOT imply operational approval.",
    }),
    lastAttemptUtc: now,
    lastSuccessfulApiUpdateUtc: now,
    endpointSuccessCount: 11,
    endpointTotalCount: 11,
    medianApiLatencyMs: 2.1,
  };
}

describe("Subsystem status classification", () => {
  it("maps healthy, degraded, unavailable, blocked, and unknown values conservatively", () => {
    expect(classifySubsystemStatus("OK")).toBe("HEALTHY");
    expect(classifySubsystemStatus("HEALTHY_LOOPBACK")).toBe("HEALTHY");
    expect(classifySubsystemStatus("AVAILABLE_LOOPBACK")).toBe("HEALTHY");
    expect(classifySubsystemStatus("CRC_FAILURES_OBSERVED")).toBe("DEGRADED");
    expect(classifySubsystemStatus("DEGRADED_ERRORS_OBSERVED")).toBe("DEGRADED");
    expect(classifySubsystemStatus("NOT_RUNNING")).toBe("UNAVAILABLE");
    expect(classifySubsystemStatus("NOT_ATTACHED")).toBe("UNAVAILABLE");
    expect(classifySubsystemStatus("BLOCKED_EXTERNAL_ACCESS")).toBe("BLOCKED");
    expect(classifySubsystemStatus("BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS")).toBe("BLOCKED");
    expect(classifySubsystemStatus("FORBIDDEN")).toBe("BLOCKED");
    expect(classifySubsystemStatus("UNKNOWN")).toBe("UNKNOWN");
    expect(classifySubsystemStatus("NOT_ASSESSED")).toBe("UNKNOWN");
    expect(classifySubsystemStatus(null)).toBe("UNKNOWN");
    expect(classifySubsystemStatus("UNRECOGNISED_STATE")).toBe("UNKNOWN");
  });

  it("never reports operational HEALTHY for platform status merely because the API responds", () => {
    const connected = makeHealthyConnectedSnapshot();
    expect(classifyApiConnectivity(connected)).toBe("HEALTHY");

    const overall = classifyOverallPlatformStatus(connected);
    expect(overall.state).toBe("BLOCKED");
    expect(overall.label).toContain("NON-OPERATIONAL");
  });

  it("reports UNAVAILABLE when API cannot be reached and DEGRADED on partial failures", () => {
    const empty = createInitialSnapshot("http://127.0.0.1:8000");
    expect(classifyApiConnectivity(empty)).toBe("UNKNOWN");

    const failed = { ...empty, lastAttemptUtc: "2026-11-29T19:00:00.000Z" };
    expect(classifyApiConnectivity(failed)).toBe("UNAVAILABLE");
    expect(classifyOverallPlatformStatus(failed).state).toBe("UNAVAILABLE");

    const partial = {
      ...makeHealthyConnectedSnapshot(),
      endpointSuccessCount: 8,
    };
    expect(classifyApiConnectivity(partial)).toBe("DEGRADED");
    expect(classifyOverallPlatformStatus(partial).state).toBe("DEGRADED");
  });
});

describe("Data provenance & maturity classifiers", () => {
  it("distinguishes synthetic, experimental VRS, and unknown mountpoints", () => {
    const syntheticMp: CasterMountpointRecord = {
      name: "NLGCP_TEST",
      format: "RTCM 3.2",
      nav_system: "GPS+GLO",
      synthetic_only: true,
      experimental_vrs_only: false,
      operational_approved: false,
    };
    const expVrsMp: CasterMountpointRecord = {
      name: "NLGCP_VRS_EXP",
      format: "RTCM 3.2",
      nav_system: "GPS",
      synthetic_only: false,
      experimental_vrs_only: true,
      operational_approved: false,
    };
    const unknownMp: CasterMountpointRecord = {
      name: "OTHER",
      format: "RTCM 3.2",
      nav_system: "GPS",
      synthetic_only: false,
      experimental_vrs_only: false,
      operational_approved: false,
    };

    expect(classifyMountpointProvenance(syntheticMp)).toBe("SYNTHETIC");
    expect(classifyMountpointProvenance(expVrsMp)).toBe("RESEARCH_ONLY");
    expect(classifyMountpointProvenance(unknownMp)).toBe("UNKNOWN");
  });

  it("distinguishes verified archive station epochs from unverified fail-closed rows", () => {
    const verified: StationEpochRecord = {
      epoch_window: "2011_DEC",
      reference_frame: "IGS08",
      coordinate_epoch: "2011.93149",
      verification_status: "VERIFIED_IGS08_PPP_FLOAT",
      truth_ready: true,
      ecef_x_m: "6246471.24804",
      ecef_y_m: "820848.75467",
      ecef_z_m: "994267.94146",
      antenna_type: "TRM59800.00 NONE",
      receiver_type: "TRIMBLE NETR9",
    };
    const unverifiedRust: StationEpochRecord = {
      epoch_window: "2011_DEC",
      reference_frame: "IGS08",
      coordinate_epoch: "",
      verification_status: "UNVERIFIED",
      truth_ready: false,
      ecef_x_m: "",
      ecef_y_m: "",
      ecef_z_m: "",
      antenna_type: "",
      receiver_type: "",
    };

    expect(classifyStationEpochProvenance(verified)).toBe("VERIFIED_ARCHIVE");
    expect(classifyStationEpochProvenance(unverifiedRust)).toBe("UNVERIFIED");
  });

  it("separates SYNTHETICALLY_VALIDATED and DECLARED RTCM families", () => {
    const syn = classifyRtcmFamilyState("SYNTHETICALLY_VALIDATED");
    expect(syn.provenance).toBe("SYNTHETIC");
    expect(syn.state).toBe("DEGRADED");

    const declared = classifyRtcmFamilyState("DECLARED");
    expect(declared.state).toBe("UNAVAILABLE");
    expect(declared.label).toBe("DECLARED ONLY");
  });

  it("computes staleness cleanly from lastSuccessfulApiUpdateUtc", () => {
    const ts = "2026-11-29T19:00:00.000Z";
    const fresh = getStalenessInfo(ts, Date.parse("2026-11-29T19:00:10.000Z"), 35000);
    expect(fresh.isStale).toBe(false);
    expect(fresh.ageMs).toBe(10000);

    const stale = getStalenessInfo(ts, Date.parse("2026-11-29T19:01:00.000Z"), 35000);
    expect(stale.isStale).toBe(true);
    expect(stale.ageMs).toBe(60000);
  });
});
