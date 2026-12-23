import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import OpsDashboard from "../app/ops-dashboard";
import { HistoricalReplayPanel } from "../components/overview/HistoricalReplayPanel";
import { MissionControlShell } from "../components/shell/MissionControlShell";
import { TelemetryProvider } from "../components/shell/TelemetryProvider";
import { createInitialSnapshot } from "../lib/api/client";
import type { ReplayStatusResponse, TelemetrySnapshot } from "../lib/api/types";

vi.mock("next/navigation", () => ({
  usePathname: () => "/dashboard",
}));

function makeRunningReplay(): ReplayStatusResponse {
  return {
    timestamp_utc: "2026-12-02T13:00:00Z",
    attached: true,
    session_id: "replay-abc123456789",
    replay_state: "RUNNING",
    source_classification: "HISTORICAL_REPLAY",
    safety_notice: "HISTORICAL DATA REPLAY — NOT LIVE CORS",
    live_cors: false,
    operational_approved: false,
    selected_dataset: {
      dataset_id: "2011-12-05_igs08_fixed_vrs",
      label: "2011-12-05 (IGS08) — OSGF Quad4 Fixed-VRS 24h RTCM Stream",
      historical_date: "2011-12-05",
      reference_frame: "IGS08",
      source_file_name: "e2e01_dec2011_fixed_vrs_generated.rtcm3",
      expected_sha256: "4184a7f2ea1f19c424da706ad36dbdb890e7445dc8275dea314683c99f2fc3c4",
      verified_sha256: "4184a7f2ea1f19c424da706ad36dbdb890e7445dc8275dea314683c99f2fc3c4",
      source_size_bytes: 300508,
      mountpoint: "NLGCP_VRS_EXP",
      target_station: "OSGF",
      reference_stations: ["ABUZ", "BKFP", "CGGT", "UNEC"],
      anchor_station: "CGGT",
      archive_dataset_id: "NLGCP-DATA-2011-001",
      scientific_notice: "Research replay only.",
      synthetic_data: false,
    },
    available_datasets: [],
    started_at_utc: "2026-12-02T12:59:00Z",
    completed_or_stopped_at_utc: null,
    last_frame_published_utc: "2026-12-02T12:59:59Z",
    first_historical_timestamp_utc: "2011-12-05T00:00:00Z",
    last_historical_timestamp_utc: "2011-12-05T23:59:30Z",
    current_historical_timestamp_utc: "2011-12-05T06:15:00Z",
    replay_speed: 30,
    loop_enabled: false,
    progress: {
      frames_replayed: 660,
      total_frames: 2641,
      progress_pct: 24.99,
      bytes_replayed: 75120,
    },
    stations: ["OSGF", "ABUZ", "BKFP", "CGGT", "UNEC"],
    message_type_counts: { "1005": 1, "1074": 659 },
    caster: {
      attached: true,
      caster_status: "RUNNING",
      active_clients: 1,
      rtcm_frames_received: 660,
      rtcm_frames_transmitted: 660,
      crc_failures: 0,
      network_boundary: "127.0.0.1_LOOPBACK_ONLY",
    },
    event_bus: {
      attached: true,
      events_published: 660,
    },
    caster_frames_published: 660,
    errors: [],
    warnings: [
      {
        timestamp_utc: "2026-12-02T12:59:01Z",
        code: "REPLAY_RESEARCH_NOTICE",
        message: "Historical replay active on loopback only",
      },
    ],
  };
}

describe("Phase 14B Historical Replay Operations Centre Integration", () => {
  it("displays dataset, state, historical timestamp, progress, stations, stream/caster status, and safety notice", () => {
    render(
      <HistoricalReplayPanel
        replay={makeRunningReplay()}
        loading={false}
        errorMessage={null}
      />,
    );

    expect(screen.getByText("HISTORICAL DATA REPLAY — NOT LIVE CORS")).toBeInTheDocument();
    expect(screen.getByText("2011-12-05_igs08_fixed_vrs")).toBeInTheDocument();
    expect(screen.getByText("RUNNING")).toBeInTheDocument();
    expect(screen.getByText("2011-12-05T06:15:00Z")).toBeInTheDocument();
    expect(screen.getByText(/660 \/ 2,641 frames \(25\.0%\)/)).toBeInTheDocument();
    expect(screen.getByText(/Speed: 30x/)).toBeInTheDocument();
    expect(screen.getByText("OSGF")).toBeInTheDocument();
    expect(screen.getByText("ABUZ")).toBeInTheDocument();
    expect(screen.getByText("MT1074: 659")).toBeInTheDocument();
    expect(screen.getByText(/Caster: RUNNING · \/NLGCP_VRS_EXP/)).toBeInTheDocument();
    expect(screen.getByText("REPLAY_RESEARCH_NOTICE")).toBeInTheDocument();
  });

  it("renders honest unavailable and error states without fabricating replay telemetry", () => {
    const { rerender } = render(
      <HistoricalReplayPanel
        replay={null}
        loading={false}
        errorMessage="Connection refused"
      />,
    );

    expect(screen.getByText("HISTORICAL DATA REPLAY — NOT LIVE CORS")).toBeInTheDocument();
    expect(
      screen.getByText(/Historical replay telemetry unavailable \(Connection refused\)/),
    ).toBeInTheDocument();

    const errored: ReplayStatusResponse = {
      ...makeRunningReplay(),
      replay_state: "ERROR",
      errors: [
        {
          timestamp_utc: "2026-12-02T13:01:00Z",
          code: "DATASET_LOAD_FAILED",
          message: "SHA-256 mismatch detected",
        },
      ],
    };
    rerender(<HistoricalReplayPanel replay={errored} loading={false} errorMessage={null} />);
    expect(screen.getByText("ERROR")).toBeInTheDocument();
    expect(screen.getByText("DATASET_LOAD_FAILED")).toBeInTheDocument();
  });

  it("preserves all seven operational safety labels alongside historical replay notice inside MissionControlShell", () => {
    const base = createInitialSnapshot("http://127.0.0.1:8000");
    const snap: TelemetrySnapshot = {
      ...base,
      replay: {
        endpoint: "/api/v1/replay/status",
        ok: true,
        data: makeRunningReplay(),
        statusCode: 200,
        errorKind: null,
        errorMessage: null,
        latencyMs: 2.0,
        fetchedAtUtc: "2026-12-02T13:00:00Z",
      },
    };

    const { container } = render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    const text = container.textContent ?? "";
    expect(text).toContain("HISTORICAL DATA REPLAY — NOT LIVE CORS");
    expect(text).toContain("OPERATIONAL APPROVAL: FORBIDDEN");
    expect(text).toContain("READ-ONLY · NO AUTH (LAB)");
    expect(text).toContain("BEST = ZERO");
    expect(text).toContain("VRS_GEOMETRY_ONLY");
    expect(text).toContain("SYNTHETICALLY_VALIDATED");
    expect(text).toContain("NOT_ASSESSED");
    expect(text).toContain("Observability & Research Control Plane Only");
    expect(text).not.toContain("99%");
    expect(text).not.toContain("OPERATIONAL_APPROVED");
  });
});
