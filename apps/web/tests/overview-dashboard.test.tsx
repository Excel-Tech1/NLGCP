import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import OpsDashboard from "../app/ops-dashboard";
import { buildNineSubsystemMatrix } from "../components/overview/SubsystemHealthMatrix";
import { MissionControlShell } from "../components/shell/MissionControlShell";
import { TelemetryProvider } from "../components/shell/TelemetryProvider";
import { createInitialSnapshot } from "../lib/api/client";
import type { TelemetrySnapshot } from "../lib/api/types";

vi.mock("next/navigation", () => ({
  usePathname: () => "/",
}));

function makeFullOverviewSnapshot(): TelemetrySnapshot {
  const base = createInitialSnapshot("http://127.0.0.1:8000");
  const now = "2026-11-29T19:30:00.000Z";
  const ok = <T,>(endpoint: string, data: T) => ({
    endpoint,
    ok: true,
    data,
    statusCode: 200,
    errorKind: null,
    errorMessage: null,
    latencyMs: 2.4,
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
      caster_status: "RUNNING",
      database_status: "AVAILABLE_LOOPBACK",
      nats_status: "AVAILABLE_LOOPBACK",
      ingestor_status: "HEALTHY_LOOPBACK",
      event_bus_stats: {
        schema_version: "nlgcp.events.v1",
        retained: 31,
        max_retained: 2048,
        published_total: 232,
        evicted_total: 0,
        handler_errors_total: 0,
      },
      scientific_validity: "NOT_ASSESSED",
      operational_approved: false,
    }),
    stations: ok("/api/v1/stations", {
      count: 3,
      live_cors_ingestion_status: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
      stations: [
        {
          station_id: "OSGF",
          live_stream_connected: false,
          scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
          epochs: [
            {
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
            },
          ],
        },
        {
          station_id: "RUST",
          live_stream_connected: false,
          scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
          epochs: [
            {
              epoch_window: "2011_MAR",
              reference_frame: "IGS05",
              coordinate_epoch: "2011.21642",
              verification_status: "VERIFIED_IGS05_PPP_FLOAT",
              truth_ready: true,
              ecef_x_m: "6308859.06364",
              ecef_y_m: "772229.93020",
              ecef_z_m: "530354.45979",
              antenna_type: "TRM59800.00 NONE",
              receiver_type: "TRIMBLE NETR8",
            },
            {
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
            },
          ],
        },
        {
          station_id: "UNVR",
          live_stream_connected: false,
          scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
          epochs: [
            {
              epoch_window: "2011_DEC",
              reference_frame: "IGS08",
              coordinate_epoch: "",
              verification_status: "UNVERIFIED",
              truth_ready: false,
              ecef_x_m: "",
              ecef_y_m: "",
              ecef_z_m: "",
              antenna_type: null,
              receiver_type: null,
            },
          ],
        },
      ],
    }),
    engine: ok("/api/v1/correction/engine/status", {
      timestamp_utc: now,
      decision_policy_version: "v1.0",
      phase6_operational_spatial_default: "ZERO",
      phase6_experimental_interior_candidate: "ipp_idw2_causal_and_offline_research_only",
      phase7_operational_vrs_mode: "VRS_GEOMETRY_ONLY",
      operational_vrs_permitted: false,
      operational_approved: false,
      operational_classification_policy: "FORBIDDEN",
      active_blockers: [
        "VRS_OPERATIONAL_NOT_APPROVED",
        "AUTHENTIC_LIVE_CORS_STREAM_UNAVAILABLE",
        "HARDWARE_RECEIVER_VALIDATION_BLOCKED",
      ],
    }),
    rtcm: ok("/api/v1/correction/rtcm/stats", {
      timestamp_utc: now,
      operational_approved: false,
      counters: {
        requests_total: 3,
        frames_encoded_total: 3,
        admission_blocked_total: 0,
      },
      message_families: [
        {
          family_id: "REFERENCE_STATION_1005",
          message_numbers: [1005],
          description: "ARP ECEF",
          status: "SYNTHETICALLY_VALIDATED",
          definition_provenance: "RTKLIB v2.4.2-p13",
          encoder_key: "rtcm1005",
        },
        {
          family_id: "MSM4_BEIDOU_1124",
          message_numbers: [1124],
          description: "Declared only",
          status: "DECLARED",
          definition_provenance: "Placeholder",
          encoder_key: null,
        },
      ],
    }),
    casterStatus: ok("/api/v1/caster/status", {
      attached: true,
      caster_status: "RUNNING",
      network_boundary: "127.0.0.1_LOOPBACK_ONLY",
      operational_approved: false,
      listen_host: "127.0.0.1",
      listen_port: 21010,
      active_clients: 1,
      authenticated_clients_total: 2,
      failed_auth_attempts: 1,
      bytes_received: 4096,
      bytes_transmitted: 8192,
      rtcm_frames_received: 3,
      rtcm_frames_transmitted: 6,
      message_types_observed: { "1005": 1 },
      crc_failures: 0,
      rejected_frames: 0,
      queue_overflow_drops: 0,
      connection_errors: 0,
      last_stream_activity_utc: "2026-11-29T19:29:45.000Z",
    }),
    mountpoints: ok("/api/v1/caster/mountpoints", {
      attached: true,
      mountpoints: [
        {
          name: "NLGCP_TEST",
          format: "RTCM 3.2",
          format_details: "1005(1),1074(1),1084(1)",
          nav_system: "GPS+GLO",
          synthetic_only: true,
          experimental_vrs_only: false,
          operational_approved: false,
        },
        {
          name: "NLGCP_VRS_EXP",
          format: "RTCM 3.2",
          format_details: "1005(1),1074(1)",
          nav_system: "GPS",
          synthetic_only: false,
          experimental_vrs_only: true,
          operational_approved: false,
        },
      ],
    }),
    clients: ok("/api/v1/caster/clients", {
      active_count: 1,
      sessions: [
        {
          client_id: "client-001",
          mountpoint: "NLGCP_TEST",
          ntrip_version: "2.0",
          connected_utc: "2026-11-29T19:29:00.000Z",
          frames_sent: 6,
        },
      ],
    }),
    diagnostics: ok("/api/v1/diagnostics", {
      timestamp_utc: now,
      control_plane_health: "HEALTHY",
      caster_health: {
        SERVICE_HEALTH: "HEALTHY",
        CONNECTION_HEALTH: "ACTIVE_CLIENTS",
        STREAM_HEALTH: "STREAMING",
        RTCM_FRAME_HEALTH: "VALID_TRANSPORT_FRAMES",
        SCIENTIFIC_READINESS: "NOT_VALID_SYNTHETIC_TEST_ONLY",
      },
      security_findings_summary: { open: 13, total: 14 },
    }),
    errors: ok("/api/v1/diagnostics/errors?limit=50", {
      count: 1,
      limit: 50,
      events: [
        {
          timestamp_utc: "2026-11-29T19:28:10.000Z",
          event_type: "AUTH_REJECTED",
          reason_code: "HTTP_401_UNAUTHORIZED",
          detail: "Rejected unauthenticated client probe on /NLGCP_TEST",
        },
      ],
    }),
    readiness: ok("/api/v1/readiness/scientific", {
      timestamp_utc: now,
      operational_approved: false,
      operational_classification: "FORBIDDEN",
      gates: {
        phase6_operational_spatial_model: "ZERO",
        phase7_operational_vrs_mode: "VRS_GEOMETRY_ONLY",
        phase8_automatic_vrs: "BLOCKED",
        phase10_live_cors_ingestion: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        phase11_rtcm_registry_max_status: "SYNTHETICALLY_VALIDATED",
        phase12_network_boundary: "127.0.0.1_LOOPBACK_ONLY",
        phase16_field_receiver_validation: "BLOCKED_HARDWARE_ACCESS",
        b05_causal_atmosphere: "INDEPENDENTLY_VALIDATED_RESEARCH_ONLY",
        fixed_vrs_synthesis: "AUTHENTIC_DATA_VALIDATED_RESEARCH_ONLY_NOT_OPERATIONAL",
      },
      security_findings: { open: 13, total: 14 },
      notice: "Control-plane availability does NOT imply operational approval.",
    }),
    lastAttemptUtc: now,
    lastSuccessfulApiUpdateUtc: now,
    lastDataReceivedUtc: "2026-11-29T19:29:45.000Z",
    endpointSuccessCount: 11,
    endpointTotalCount: 11,
    medianApiLatencyMs: 2.4,
  };
}

describe("Stage 13C Mission Control Overview Dashboard", () => {
  it("reports all 9 subsystems explicitly and never infers health for unmonitored Redis or Station Monitoring", () => {
    const snap = makeFullOverviewSnapshot();
    const matrix = buildNineSubsystemMatrix(snap);

    expect(matrix).toHaveLength(9);
    const byId = Object.fromEntries(matrix.map((m) => [m.id, m]));
    expect(byId.api.state).toBe("HEALTHY");
    expect(byId.postgres.state).toBe("HEALTHY");
    expect(byId.nats.state).toBe("HEALTHY");
    expect(byId.redis.state).toBe("UNKNOWN");
    expect(byId.redis.rawToken).toBe("NOT MONITORED");
    expect(byId.ingestion.state).toBe("BLOCKED");
    expect(byId.station_monitor.state).toBe("UNAVAILABLE");
    expect(byId.correction.state).toBe("BLOCKED");
    expect(byId.ntrip.state).toBe("HEALTHY");
  });

  it("plots only verified API stations on the offline SVG map, omits unverified stations, and syncs selection with the roster", async () => {
    const user = userEvent.setup();
    const snap = makeFullOverviewSnapshot();

    render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    const mapPanel = screen.getByRole("region", { name: /GNSS Reference Network Map/i });
    expect(within(mapPanel).getByText("2 PLOTTED")).toBeInTheDocument();
    expect(within(mapPanel).getByText(/Omitted from map/i)).toHaveTextContent("UNVR");

    // Default selection focuses OSGF
    const inspector = screen.getByLabelText("Selected station telemetry");
    expect(within(inspector).getByText("OSGF")).toBeInTheDocument();
    expect(within(inspector).getByText(/9\.0277°N, 7\.4863°E/)).toBeInTheDocument();

    // Selecting RUST via the Reference Stations roster updates the map inspector
    const stationsPanel = screen.getByRole("region", { name: "Reference Stations" });
    await user.click(within(stationsPanel).getByRole("button", { name: "RUST" }));

    expect(within(inspector).getByText("RUST")).toBeInTheDocument();
    expect(within(inspector).getByText(/4\.8018°N, 6\.9785°E/)).toBeInTheDocument();
    expect(within(inspector).getByText(/2011_DEC: UNVERIFIED/)).toBeInTheDocument();
  });

  it("renders Correction Service Summary, RTCM Telemetry, NTRIP Activity, and Recent Events with operational restrictions intact", () => {
    const snap = makeFullOverviewSnapshot();
    const { container } = render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    // E2E-14 SSR invariants preserved
    expect(container.innerHTML).toContain("OPERATIONAL APPROVAL: FORBIDDEN");
    expect(container.innerHTML).toContain("Reference Stations");
    expect(container.innerHTML).toMatch(/RTCM &amp; NTRIP|RTCM & NTRIP/);
    expect(container.innerHTML).not.toContain("99%");
    expect(container.innerHTML).not.toContain("OPERATIONAL_APPROVED");

    // Correction Service Summary
    const corrPanel = screen.getByRole("region", { name: "Correction Service Summary" });
    expect(within(corrPanel).getByText("Single-Base RTK")).toBeInTheDocument();
    expect(within(corrPanel).getByText("Network RTK (NRTK)")).toBeInTheDocument();
    expect(within(corrPanel).getByText("Virtual Reference Station (VRS)")).toBeInTheDocument();
    expect(within(corrPanel).getByText("EXP FIXED-VRS: NOT OPERATIONAL")).toBeInTheDocument();

    // RTCM Telemetry distinguishes SYNTHETICALLY VALIDATED vs DECLARED ONLY
    const rtcmPanel = screen.getByRole("region", { name: "RTCM Telemetry" });
    expect(within(rtcmPanel).getByText("SYNTHETICALLY VALIDATED")).toBeInTheDocument();
    expect(within(rtcmPanel).getByText("DECLARED ONLY")).toBeInTheDocument();

    // NTRIP Activity shows loopback mountpoints and source classifications
    const ntripPanel = screen.getByRole("region", { name: "NTRIP Activity" });
    expect(within(ntripPanel).getByText("/NLGCP_TEST")).toBeInTheDocument();
    expect(within(ntripPanel).getByText("/NLGCP_VRS_EXP")).toBeInTheDocument();
    expect(within(ntripPanel).getByText("SYNTHETIC_ONLY")).toBeInTheDocument();
    expect(within(ntripPanel).getByText("EXPERIMENTAL_VRS_ONLY")).toBeInTheDocument();

    // Recent System Events shows real redacted fault event
    const eventsPanel = screen.getByRole("region", { name: "Recent System Events" });
    expect(within(eventsPanel).getByText("AUTH_REJECTED")).toBeInTheDocument();
    expect(within(eventsPanel).getByText("HTTP_401_UNAUTHORIZED")).toBeInTheDocument();
  });
});
