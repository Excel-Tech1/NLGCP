import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { HistoricalReplayView } from "../components/views/HistoricalReplayView";
import { SoftwareRoverView } from "../components/views/SoftwareRoverView";
import { TelemetryProvider } from "../components/shell/TelemetryProvider";
import { createInitialSnapshot } from "../lib/api/client";
import type { TelemetrySnapshot } from "../lib/api/types";

vi.mock("next/navigation", () => ({ usePathname: () => "/dashboard/replay" }));

function snapshotWithReplay(): TelemetrySnapshot {
  const snap = createInitialSnapshot("http://127.0.0.1:8000");
  snap.replay = {
    ...snap.replay,
    ok: true,
    data: {
      timestamp_utc: "2026-12-12T00:00:00Z",
      attached: false,
      session_id: null,
      replay_state: "IDLE",
      source_classification: "HISTORICAL_REPLAY",
      safety_notice: "HISTORICAL DATA REPLAY — NOT LIVE CORS",
      live_cors: false,
      operational_approved: false,
      selected_dataset: null,
      available_datasets: [
        {
          dataset_id: "2011-12-05_igs08_fixed_vrs",
          label: "2011-12-05 Fixed-VRS stream",
          historical_date: "2011-12-05",
          reference_frame: "IGS08",
          source_file_name: "fixed.rtcm3",
          expected_sha256: "4184a7f2ea1f19c424da706ad36dbdb890e7445dc8275dea314683c99f2fc3c4",
          mountpoint: "NLGCP_VRS_EXP",
          target_station: "OSGF",
          reference_stations: ["CGGT"],
          anchor_station: "CGGT",
          archive_dataset_id: "NLGCP-DATA-2011-001",
          scientific_notice: "Research replay only.",
          synthetic_data: false,
        },
      ],
      started_at_utc: null,
      completed_or_stopped_at_utc: null,
      last_frame_published_utc: null,
      first_historical_timestamp_utc: null,
      last_historical_timestamp_utc: null,
      current_historical_timestamp_utc: null,
      replay_speed: 1,
      loop_enabled: false,
      progress: { frames_replayed: 0, total_frames: 2641, progress_pct: 0, bytes_replayed: 0 },
      stations: [],
      message_type_counts: {},
      caster: { attached: false, caster_status: "NOT_ATTACHED", active_clients: 0, rtcm_frames_received: 0, rtcm_frames_transmitted: 0, crc_failures: 0, network_boundary: "127.0.0.1_LOOPBACK_ONLY" },
      event_bus: { attached: false, events_published: 0 },
      caster_frames_published: 0,
      errors: [],
      warnings: [],
    },
  };
  return snap;
}

describe("2026 Master Programme views", () => {
  it("Historical Replay view lists authentic datasets with the NOT LIVE CORS notice", () => {
    render(
      <TelemetryProvider initialSnapshot={snapshotWithReplay()} autoStart={false}>
        <HistoricalReplayView />
      </TelemetryProvider>,
    );
    expect(screen.getAllByText(/HISTORICAL DATA REPLAY — NOT LIVE CORS/).length).toBeGreaterThan(0);
    expect(screen.getAllByText("2011-12-05_igs08_fixed_vrs").length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Start replay" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run software rover" })).toBeInTheDocument();
    expect(screen.getByText("AUTHENTIC ARCHIVE")).toBeInTheDocument();
    // Archived-data labelling on the new rover/processing result surfaces.
    expect(screen.getByText(/ARCHIVED DATA — every run listed here/)).toBeInTheDocument();
    expect(screen.getByText(/ARCHIVED DATA products/)).toBeInTheDocument();
  });

  it("Software Rover view shows the physical-rover BLOCKED boundary", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => ({
        ok: true,
        status: 200,
        statusText: "OK",
        json: async () => (String(url).includes("phase14e") ? {
          timestamp_utc: "2026-12-12T00:00:00Z", attached: false, status: "UNAVAILABLE", run_id: null,
          constellations_active: [], roti_status: "UNAVAILABLE", dop_status: "UNAVAILABLE",
          live_cors: false, operational_approved: false, operational_classification: "FORBIDDEN",
          network_boundary: "127.0.0.1_LOOPBACK_ONLY", physical_receiver_validation: "BLOCKED_HARDWARE_ACCESS", experiments: {},
        } : {
          timestamp_utc: "2026-12-12T00:00:00Z",
          software_rover: { status: "VALIDATED_ON_ARCHIVED_DATA", engine: "RTKLIB", evidence_run: "phase14e-x", full_day_runs: 56, guard_accepted_fix_epochs: 24750, false_fix_escapes: 0, phase14d_regression_parity_h_mm: { static: 2.52, kinematic: 5.31 }, classification: "RESEARCH_VALIDATION_ONLY" },
          physical_rover: { status: "BLOCKED_HARDWARE_ACCESS", validation: "NOT_PERFORMED" },
          live_cors: false,
          operational_approved: false,
          operational_classification: "FORBIDDEN",
          notice: "not physical validation",
        }),
      })),
    );
    render(<SoftwareRoverView />);
    await waitFor(() => expect(screen.getByText("BLOCKED_HARDWARE_ACCESS")).toBeInTheDocument());
    expect(screen.getByText(/not physical field validation/i)).toBeInTheDocument();
    vi.unstubAllGlobals();
  });
});
