import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MissionControlShell } from "../components/shell/MissionControlShell";
import { TelemetryProvider } from "../components/shell/TelemetryProvider";
import { AdministrationView } from "../components/views/AdministrationView";
import { CorrectionsView } from "../components/views/CorrectionsView";
import { DiagnosticsView } from "../components/views/DiagnosticsView";
import { NetworkView } from "../components/views/NetworkView";
import { NtripManagementView } from "../components/views/NtripManagementView";
import { RtcmMonitorView } from "../components/views/RtcmMonitorView";
import { StationsView } from "../components/views/StationsView";
import { createInitialSnapshot } from "../lib/api/client";
import type { TelemetrySnapshot } from "../lib/api/types";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard/stations",
}));

function makeStage13DSnapshot(): TelemetrySnapshot {
  const base = createInitialSnapshot("http://127.0.0.1:8000");
  const now = "2026-11-29T20:00:00.000Z";
  const ok = <T,>(endpoint: string, data: T, latencyMs = 2.5) => ({
    endpoint,
    ok: true,
    data,
    statusCode: 200,
    errorKind: null,
    errorMessage: null,
    latencyMs,
    fetchedAtUtc: now,
  });

  return {
    ...base,
    liveness: ok("/health", { status: "ok", service: "nlgcp-api" }, 1.2),
    health: ok(
      "/api/v1/health/summary",
      {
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
          retained: 14,
          max_retained: 2048,
          published_total: 120,
          evicted_total: 0,
          handler_errors_total: 0,
        },
        scientific_validity: "NOT_ASSESSED",
        operational_approved: false,
      },
      2.1,
    ),
    stations: ok(
      "/api/v1/stations",
      {
        count: 4,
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
            station_id: "CGGT",
            live_stream_connected: false,
            scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
            epochs: [
              {
                epoch_window: "2011_DEC",
                reference_frame: "IGS08",
                coordinate_epoch: "2011.93149",
                verification_status: "VERIFIED_IGS08_PPP_FLOAT",
                truth_ready: true,
                ecef_x_m: "6201028.72947",
                ecef_y_m: "996003.85483",
                ecef_z_m: "1112405.82268",
                antenna_type: "TRM59800.00 NONE",
                receiver_type: "TRIMBLE NETR8",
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
      },
      3.1,
    ),
    engine: ok(
      "/api/v1/correction/engine/status",
      {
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
      },
      1.9,
    ),
    rtcm: ok(
      "/api/v1/correction/rtcm/stats",
      {
        timestamp_utc: now,
        operational_approved: false,
        counters: {
          requests_total: 12,
          frames_encoded_total: 10,
          admission_blocked_total: 2,
        },
        message_families: [
          {
            family_id: "MT1005_ARP",
            message_numbers: [1005],
            description: "Stationary RTK ARP ECEF",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3 / RTKLIB v2.4.2-p13",
            encoder_key: "rtcm1005",
          },
          {
            family_id: "MT1006_ARP_HEIGHT",
            message_numbers: [1006],
            description: "Stationary RTK ARP + Antenna Height",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1006",
          },
          {
            family_id: "MT1007_ANTENNA",
            message_numbers: [1007],
            description: "Antenna Descriptor",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1007",
          },
          {
            family_id: "MT1008_ANTENNA_SERIAL",
            message_numbers: [1008],
            description: "Antenna Descriptor & Serial",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1008",
          },
          {
            family_id: "MT1020_GLO_EPH",
            message_numbers: [1020],
            description: "GLONASS Ephemeris",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1020",
          },
          {
            family_id: "MT1033_RCV_ANT",
            message_numbers: [1033],
            description: "Receiver & Antenna Descriptors",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1033",
          },
          {
            family_id: "MT1074_GPS_MSM4",
            message_numbers: [1074],
            description: "GPS MSM4 Observations",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1074",
          },
          {
            family_id: "MT1084_GLO_MSM4",
            message_numbers: [1084],
            description: "GLONASS MSM4 Observations",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1084",
          },
          {
            family_id: "MT1094_GAL_MSM4",
            message_numbers: [1094],
            description: "Galileo MSM4 Observations",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1094",
          },
          {
            family_id: "MT1230_GLO_BIAS",
            message_numbers: [1230],
            description: "GLONASS Code-Phase Biases",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "RTCM 10403.3",
            encoder_key: "rtcm1230",
          },
          {
            family_id: "MT1124_BDS_MSM4",
            message_numbers: [1124],
            description: "BeiDou MSM4 (Declared only)",
            status: "DECLARED",
            definition_provenance: "Placeholder registry declaration",
            encoder_key: null,
          },
          {
            family_id: "MT4095_PROPRIETARY",
            message_numbers: [4095],
            description: "Proprietary diagnostic frame",
            status: "SYNTHETICALLY_VALIDATED",
            definition_provenance: "NLGCP loopback diagnostic",
            encoder_key: "rtcm4095",
          },
        ],
      },
      2.6,
    ),
    casterStatus: ok(
      "/api/v1/caster/status",
      {
        attached: true,
        caster_status: "RUNNING",
        network_boundary: "127.0.0.1_LOOPBACK_ONLY",
        operational_approved: false,
        listen_host: "127.0.0.1",
        listen_port: 21010,
        active_clients: 1,
        authenticated_clients_total: 4,
        failed_auth_attempts: 2,
        requested_mountpoints: { NLGCP_SYNTH_TEST: 7, NLGCP_VRS_EXP: 3 },
        bytes_received: 8192,
        bytes_transmitted: 16384,
        rtcm_frames_received: 10,
        rtcm_frames_transmitted: 20,
        message_types_observed: { "1005": 5, "1074": 4, "1084": 1 },
        crc_failures: 0,
        rejected_frames: 1,
        queue_overflow_drops: 0,
        connection_errors: 1,
        last_stream_activity_utc: "2026-11-29T19:59:45.000Z",
        health: {
          SERVICE_HEALTH: "HEALTHY",
          CONNECTION_HEALTH: "ACTIVE_CLIENTS",
          STREAM_HEALTH: "STREAMING",
          RTCM_FRAME_HEALTH: "VALID_TRANSPORT_FRAMES",
          SCIENTIFIC_READINESS: "NOT_VALID_SYNTHETIC_TEST_ONLY",
        },
      },
      2.3,
    ),
    mountpoints: ok(
      "/api/v1/caster/mountpoints",
      {
        attached: true,
        mountpoints: [
          {
            name: "NLGCP_SYNTH_TEST",
            identifier: "Abuja Synthetic Loopback",
            format: "RTCM 3.2",
            format_details: "1005(1),1074(1),1084(1)",
            nav_system: "GPS+GLO",
            synthetic_only: true,
            experimental_vrs_only: false,
            operational_approved: false,
          },
          {
            name: "NLGCP_VRS_EXP",
            identifier: "Experimental VRS Replay",
            format: "RTCM 3.2",
            format_details: "1005(1),1074(1)",
            nav_system: "GPS",
            synthetic_only: false,
            experimental_vrs_only: true,
            operational_approved: false,
          },
        ],
      },
      2.0,
    ),
    clients: ok(
      "/api/v1/caster/clients",
      {
        active_count: 1,
        sessions: [
          {
            client_id: "rover-lab-01",
            mountpoint: "NLGCP_SYNTH_TEST",
            ntrip_version: "2.0",
            connected_utc: "2026-11-29T19:55:00.000Z",
            frames_sent: 20,
          },
        ],
      },
      1.8,
    ),
    diagnostics: ok(
      "/api/v1/diagnostics",
      {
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
      },
      2.2,
    ),
    errors: ok(
      "/api/v1/diagnostics/errors?limit=50",
      {
        count: 2,
        limit: 50,
        events: [
          {
            timestamp_utc: "2026-11-29T19:50:10.000Z",
            event_type: "AUTH_REJECTED",
            reason_code: "HTTP_401_UNAUTHORIZED",
            detail: "Rejected unauthenticated client probe on /NLGCP_SYNTH_TEST",
          },
          {
            timestamp_utc: "2026-11-29T19:54:00.000Z",
            event_type: "MOUNTPOINT_IDLE",
            reason_code: "NO_ACTIVE_PRODUCER",
            detail: "Waiting for loopback publisher on /NLGCP_VRS_EXP",
          },
        ],
      },
      2.9,
    ),
    readiness: ok(
      "/api/v1/readiness/scientific",
      {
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
          stage_b_live_cors: "BLOCKED_EXTERNAL_ACCESS",
        },
        security_findings: { open: 13, total: 14 },
        notice: "Control-plane availability does NOT imply operational approval.",
      },
      2.4,
    ),
    infrastructure: ok("/api/v1/infrastructure/status", {
      timestamp_utc: now,
      probes: [
        { name: "postgresql", status: "CONNECTED", detail: "TCP reachable", latency_ms: 1.0, operational_approved: false },
        { name: "nats", status: "CONNECTED", detail: "INFO handshake", latency_ms: 1.0, operational_approved: false },
        { name: "redis", status: "CONNECTED", detail: "PING replied +PONG", latency_ms: 1.0, operational_approved: false },
        { name: "gnss-ingestor", status: "CONNECTED", detail: "GET /health responded", latency_ms: 1.0, operational_approved: false },
      ],
      connected: ["postgresql", "nats", "redis", "gnss-ingestor"],
      configured_count: 4,
      note: "Probes are read-only reachability checks.",
      operational_approved: false,
    }),
    runtime: ok("/api/v1/runtime/status", {
      timestamp_utc: now,
      state: "AVAILABLE",
      reason: "loopback",
      caster: "ATTACHED",
      replay: "ATTACHED",
      processing: "ATTACHED",
      control_enabled: false,
      operational_approved: false,
      operational_classification: "FORBIDDEN",
    }),
    network: ok("/api/v1/network/status", {
      timestamp_utc: now,
      attached: true,
      status: "ATTACHED",
      mode: "GEOMETRY_ONLY",
      spatial_method: "ZERO",
      catalogue_stations: 13,
      observed_stations: 0,
      classification: "RESEARCH_VALIDATION_ONLY",
      operational_approved: false,
    }),
    stationsHealth: ok("/api/v1/stations/health", {
      timestamp_utc: now,
      count: 1,
      live_cors_ingestion_status: "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
      stations: [
        {
          station_id: "OSGF",
          classification: "HISTORICAL_ARCHIVE_OFFLINE",
          health: "UNAVAILABLE_NO_LIVE_FEED",
          live_stream_connected: false,
          last_seen_utc: null,
          data_freshness: "UNAVAILABLE",
          constellation_availability: "UNKNOWN_FROM_CATALOGUE",
          epoch_count: 1,
          reference_frames: ["IGS08"],
          truth_ready_any: true,
          scientific_validity: null,
        },
      ],
      operational_approved: false,
    }),
    lastAttemptUtc: now,
    lastSuccessfulApiUpdateUtc: now,
    lastDataReceivedUtc: "2026-11-29T19:59:45.000Z",
    endpointSuccessCount: 11,
    endpointTotalCount: 11,
    medianApiLatencyMs: 2.3,
  };
}

function renderWithTelemetry(ui: React.ReactNode, snap = makeStage13DSnapshot()) {
  return render(
    <TelemetryProvider autoStart={false} initialSnapshot={snap}>
      <MissionControlShell>{ui}</MissionControlShell>
    </TelemetryProvider>,
  );
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("Stage 13D Dedicated GNSS Operations Centre Monitoring Pages", () => {
  it("Reference Stations separates all 5 lifecycle states, filters catalogue, and fetches on-demand station detail", async () => {
    const user = userEvent.setup();
    const snap = makeStage13DSnapshot();

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      const stationId = url.split("/").pop() ?? "OSGF";
      const match =
        snap.stations.data?.stations.find((s) => s.station_id === stationId) ??
        snap.stations.data!.stations[0];
      return new Response(JSON.stringify(match), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });

    renderWithTelemetry(<StationsView />, snap);

    // 5-state lifecycle strip explicitly separated
    const lifecycleBar = screen.getByLabelText("Station lifecycle state separation");
    expect(within(lifecycleBar).getByText("1. Registered")).toBeInTheDocument();
    expect(within(lifecycleBar).getByText("2. Verified")).toBeInTheDocument();
    expect(within(lifecycleBar).getByText("3. Authorized")).toBeInTheDocument();
    expect(within(lifecycleBar).getByText("4. Connected")).toBeInTheDocument();
    expect(within(lifecycleBar).getByText("5. Receiving Obs")).toBeInTheDocument();

    // Inspector fetches live detail from GET /api/v1/stations/{station_id}
    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledWith(
        "http://127.0.0.1:8000/api/v1/stations/OSGF",
        expect.objectContaining({ method: "GET" }),
      );
    });

    // Search filters the catalogue cleanly
    const searchInput = screen.getByPlaceholderText(/Station ID, receiver/i);
    await user.type(searchInput, "RUST");
    expect(screen.getByText("Showing 1 / 4 catalogued")).toBeInTheDocument();

    // Selecting RUST fetches /api/v1/stations/RUST and displays partial unverified epoch
    await user.click(screen.getByRole("button", { name: "RUST" }));
    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledWith(
        "http://127.0.0.1:8000/api/v1/stations/RUST",
        expect.objectContaining({ method: "GET" }),
      );
    });
    const inspectorPanel = screen.getByRole("region", { name: "Detailed Station Inspector" });
    expect(within(inspectorPanel).getByText("PARTIAL (1/2)")).toBeInTheDocument();
    expect(within(inspectorPanel).getByText("STAGE B BLOCKED")).toBeInTheDocument();
  });

  it("GNSS Network Map renders verified markers, supports keyboard selection, filters epochs, and computes exact ECEF chord distance", async () => {
    const user = userEvent.setup();
    renderWithTelemetry(<NetworkView />);

    const mapPanel = screen.getByRole("region", { name: /Nigeria CORS Geospatial Instrument/i });
    expect(within(mapPanel).getByText("3 / 4 DISPLAYED")).toBeInTheDocument();

    // Unverified station UNVR is explicitly reported as omitted
    const unverifiedPanel = screen.getByRole("region", {
      name: /Topology & Unverified Station Visibility/i,
    });
    expect(within(unverifiedPanel).getByText("UNVR")).toBeInTheDocument();

    // Exact 3D ECEF chord distance CGGT <-> OSGF (216.104 km from verified ECEF coordinates)
    const chordPanel = screen.getByRole("region", { name: /Verified ECEF Baseline Chord Tool/i });
    expect(within(chordPanel).getByText("216.104 km")).toBeInTheDocument();

    // Selecting RUST as Station B warns about IGS08 <-> IGS05 frame mismatch
    const stationBSelect = within(chordPanel).getByLabelText("Station B");
    await user.selectOptions(stationBSelect, "RUST");
    expect(
      within(chordPanel).getByText(/Different native frames \(no silent transform applied\)/i),
    ).toBeInTheDocument();

    // Keyboard activation (Enter) on SVG station marker updates Station Inspector
    const cggtMarker = within(mapPanel).getByRole("button", { name: /Station CGGT/i });
    cggtMarker.focus();
    await user.keyboard("{Enter}");
    const inspector = screen.getByLabelText("Selected station telemetry");
    expect(within(inspector).getByText("CGGT")).toBeInTheDocument();

    // Partial unverified filter narrows map to RUST only
    await user.click(screen.getByRole("button", { name: /Partial Unverified \(1\)/i }));
    expect(within(mapPanel).getByText("1 / 4 DISPLAYED")).toBeInTheDocument();
  });

  it("Correction Engine explicitly distinguishes all 5 pathways and preserves fail-closed operational gates", () => {
    renderWithTelemetry(<CorrectionsView />);

    const opPanel = screen.getByRole("region", {
      name: /Operational Correction Pathways/i,
    });
    expect(within(opPanel).getByText("1. Single-Base RTK")).toBeInTheDocument();
    expect(within(opPanel).getByText("2. Network RTK (NRTK)")).toBeInTheDocument();
    expect(within(opPanel).getByText("3. Operational VRS")).toBeInTheDocument();
    expect(within(opPanel).getAllByText(/BEST = ZERO/).length).toBeGreaterThanOrEqual(1);
    expect(within(opPanel).getAllByText(/VRS_GEOMETRY_ONLY/).length).toBeGreaterThanOrEqual(1);

    const expPanel = screen.getByRole("region", {
      name: /Experimental Research Pathways/i,
    });
    expect(within(expPanel).getByText("4. Experimental Fixed-VRS")).toBeInTheDocument();
    expect(within(expPanel).getByText("5. Causal B-05 VRS")).toBeInTheDocument();
    expect(
      within(expPanel).getByText("ipp_idw2_causal_and_offline_research_only"),
    ).toBeInTheDocument();

    // All 10 scientific readiness gates rendered
    const gatesPanel = screen.getByRole("region", { name: /Scientific Readiness Gates Ledger/i });
    expect(within(gatesPanel).getByText(/10 GATES/)).toBeInTheDocument();
    expect(within(gatesPanel).getByText("BLOCKED_HARDWARE_ACCESS")).toBeInTheDocument();
  });

  it("RTCM Monitor covers all required message types (1005..1230), separates 6 lifecycle dimensions, and filters by category", async () => {
    const user = userEvent.setup();
    renderWithTelemetry(<RtcmMonitorView />);

    const matrixPanel = screen.getByRole("region", { name: /RTCM 3\.x Message Lifecycle Matrix/i });
    for (const msg of ["1005", "1006", "1007", "1008", "1020", "1033", "1074", "1084", "1094", "1230"]) {
      expect(within(matrixPanel).getByRole("button", { name: msg })).toBeInTheDocument();
    }
    expect(within(matrixPanel).getByText("1. Declared")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("2. Implemented")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("3. Validation")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("4. Generated")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("5. Recorded / Decoded")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("6. Streamed (Caster)")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("DECLARED ONLY")).toBeInTheDocument();

    // Category filter isolates MSM4 types (1074, 1084, 1094, 1124)
    await user.click(screen.getByRole("button", { name: "MSM4" }));
    expect(screen.getByText("4 / 12 MT types")).toBeInTheDocument();

    // Selecting MT1124 updates provenance inspector showing NO ENCODER & DECLARED ONLY
    await user.click(within(matrixPanel).getByRole("button", { name: "1124" }));
    const inspector = screen.getByRole("region", { name: /Message Definition & Provenance Inspector/i });
    expect(within(inspector).getByText("NONE (DECLARED ONLY)")).toBeInTheDocument();
  });

  it("NTRIP Management separates stream provenance, shows mountpoints & client sessions, and exposes zero credentials", () => {
    const { container } = renderWithTelemetry(<NtripManagementView />);

    const provenanceBar = screen.getByLabelText("NTRIP stream provenance classification");
    expect(within(provenanceBar).getByText("1. Loopback Caster (Stage A)")).toBeInTheDocument();
    expect(within(provenanceBar).getByText("2. Synthetic Streams")).toBeInTheDocument();
    expect(within(provenanceBar).getByText("3. Recorded Replay / Exp VRS")).toBeInTheDocument();
    expect(within(provenanceBar).getByText("4. Live External (Stage B)")).toBeInTheDocument();

    const mpPanel = screen.getByRole("region", { name: "Mountpoint Catalogue" });
    expect(within(mpPanel).getByText("/NLGCP_SYNTH_TEST")).toBeInTheDocument();
    expect(within(mpPanel).getByText("/NLGCP_VRS_EXP")).toBeInTheDocument();
    expect(within(mpPanel).getByText("SYNTHETIC_ONLY")).toBeInTheDocument();
    expect(within(mpPanel).getByText("EXPERIMENTAL_VRS_ONLY")).toBeInTheDocument();

    const clientsPanel = screen.getByRole("region", { name: "Connected Client Sessions" });
    expect(within(clientsPanel).getByText("rover-lab-01")).toBeInTheDocument();

    // Zero password / credential inputs or secret leaks
    expect(container.querySelectorAll('input[type="password"]')).toHaveLength(0);
    expect(screen.getByText(/Zero-Credential & Read-Only Boundary/i)).toBeInTheDocument();
  });

  it("Diagnostics displays 9 subsystems (Redis probe CONNECTED, Station Monitor UNAVAILABLE), 11 probes, and filterable fault log", async () => {
    const user = userEvent.setup();
    renderWithTelemetry(<DiagnosticsView />);

    // MC-03: Redis sourced from the live /infrastructure/status probe;
    // Station Monitoring still UNAVAILABLE (no live feed).
    const matrixPanel = screen.getByRole("region", { name: /System Health Matrix/i });
    expect(within(matrixPanel).getByText("Redis Cache")).toBeInTheDocument();
    expect(within(matrixPanel).getAllByText("CONNECTED").length).toBeGreaterThan(0);
    expect(within(matrixPanel).getByText("Station Monitoring")).toBeInTheDocument();
    expect(within(matrixPanel).getByText("NO LIVE FEED")).toBeInTheDocument();

    // 11-endpoint probe latency table
    const probePanel = screen.getByRole("region", {
      name: /Observed Control-Plane Endpoint Probes/i,
    });
    expect(within(probePanel).getByText("11/11 OK · MEDIAN 2.3 ms")).toBeInTheDocument();

    // Filterable redacted fault log
    const faultPanel = screen.getByRole("region", { name: /Redacted System & Caster Fault Log/i });
    const faultTable = within(faultPanel).getByRole("table");
    expect(within(faultTable).getByText("AUTH_REJECTED")).toBeInTheDocument();
    expect(within(faultTable).getByText("MOUNTPOINT_IDLE")).toBeInTheDocument();

    await user.click(within(faultPanel).getByRole("button", { name: "FAULT" }));
    expect(within(faultPanel).getByText("Showing 1 / 2 events")).toBeInTheDocument();
    expect(within(faultTable).getByText("AUTH_REJECTED")).toBeInTheDocument();
    expect(within(faultTable).queryByText("MOUNTPOINT_IDLE")).not.toBeInTheDocument();
  });

  it("Administration renders strictly read-only configuration, READ-ONLY NO AUTH (LAB) status, 12-route manifest, and zero mutation inputs", () => {
    renderWithTelemetry(<AdministrationView />);

    expect(
      screen.getByText(/READ-ONLY · NO AUTH \(LAB\) — Zero Mutation Controls Permitted/i),
    ).toBeInTheDocument();
    expect(screen.getByText("0 (STRICTLY READ-ONLY CONTROL PLANE)")).toBeInTheDocument();

    const manifestPanel = screen.getByRole("region", {
      name: /Verified Read-Only Control-Plane Endpoint Manifest/i,
    });
    expect(within(manifestPanel).getByText("/api/v1/stations/{station_id}")).toBeInTheDocument();
    expect(within(manifestPanel).getByText("0 WRITE ENDPOINTS")).toBeInTheDocument();

    // Zero form inputs or mutation controls inside <main>
    const main = screen.getByRole("main");
    expect(main.querySelectorAll("input, select, textarea, form")).toHaveLength(0);
  });
});
