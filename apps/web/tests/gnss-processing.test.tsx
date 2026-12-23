import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { GnssProcessingPanel } from "../components/overview/GnssProcessingPanel";
import type { ProcessingStatusResponse } from "../lib/api/types";

function makeCompletedProcessing(): ProcessingStatusResponse {
  return {
    timestamp_utc: "2026-12-02T15:40:00Z",
    attached: true,
    processing_state: "CORRECTION_GENERATION_COMPLETED",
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
    latest_run: {
      run_id: "proc-20261202T154000Z-1a2b3c4d",
      status: "CORRECTION_GENERATION_COMPLETED",
      dataset_id: "2011-12-05_igs08_raw_nignet",
      observation_date: "2011-12-05",
      reference_frame: "IGS08",
      processing_mode: "SINGLE_BASE_RTCM",
      reference_station_id: "CGGT",
      secondary_station_id: "OSGF",
      started_at_utc: "2026-12-02T15:39:40Z",
      completed_at_utc: "2026-12-02T15:39:58Z",
      duration_s: 18.2,
      config_sha256: "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
      stage_statuses: {
        dataset_validation: "COMPLETED",
        gnss_processing: "COMPLETED",
        correction_generation: "COMPLETED",
        rtcm_validation: "COMPLETED",
      },
      qc_summary: {
        CGGT: { classification: "ACCEPT", epochs_observed: 2880, availability_percent: 100.0 },
      },
      rtklib_baseline: {
        executed: true,
        engine_tag: "v2.4.2-p13",
        return_code: 0,
        epochs_solved: 20,
        fix_epochs: 0,
        float_epochs: 20,
        single_epochs: 0,
      },
      generated_corrections: {
        stream_id: "gen-sb-cggt-001122334455",
        mode: "SINGLE_BASE_RESEARCH_GENERATED",
        data_classification: "GENERATED_CORRECTIONS",
        output_classification: "RESEARCH_VALIDATION",
        operational_approved: false,
        rtcm_file_name: "proc-20261202T154000Z-1a2b3c4d.rtcm3",
        stream_sha256: "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff",
        stream_bytes_len: 2840,
        frame_count: 21,
        message_families: ["REFERENCE_STATION_1005", "MSM4_GPS_1074"],
        message_type_counts: { "1005": 1, "1074": 20 },
        first_historical_epoch_utc: "2011-12-05T00:00:00Z",
        last_historical_epoch_utc: "2011-12-05T00:09:30Z",
        caster_frames_published: 21,
        validation: {
          passed: true,
          total_frames: 21,
          spec_decoder: {
            passed: true,
            arp_ecef_error_m: 0.0001,
            reference_station_indicator_match: true,
          },
          rtklib_convbin: {
            executed: true,
            passed: true,
            decoded_epochs: 20,
          },
        },
      },
      warnings: [],
      errors: [],
    },
    recent_runs: [],
    total_runs_recorded: 1,
    event_bus: { attached: true, events_emitted: 2 },
    caster: { attached: true, frames_published: 21 },
    warnings: [],
    errors: [],
  };
}

describe("Phase 14C GnssProcessingPanel", () => {
  it("renders GNSS_PROCESSING and GENERATED_CORRECTIONS distinctly from HISTORICAL_REPLAY", () => {
    render(
      <GnssProcessingPanel
        processing={makeCompletedProcessing()}
        loading={false}
        errorMessage={null}
      />,
    );

    expect(screen.getByText("GNSS_PROCESSING")).toBeInTheDocument();
    expect(screen.getAllByText(/GENERATED_CORRECTIONS/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("CORRECTION GENERATION COMPLETED")).toBeInTheDocument();
    expect(
      screen.getByText("HISTORICAL GNSS PROCESSING — RESEARCH VALIDATION ONLY (NOT LIVE CORS)"),
    ).toBeInTheDocument();
    expect(screen.getByText("proc-20261202T154000Z-1a2b3c4d")).toBeInTheDocument();
    expect(screen.getByText("VALIDATED (PASS)")).toBeInTheDocument();
  });

  it("distinguishes every required processing lifecycle state accurately", () => {
    const cases: Array<[string, string]> = [
      ["VALIDATING_DATASET", "DATASET VALIDATION"],
      ["QUEUED", "PROCESSING QUEUED"],
      ["RUNNING", "PROCESSING RUNNING"],
      ["COMPLETED", "PROCESSING COMPLETED"],
      ["FAILED", "PROCESSING FAILED"],
      ["CORRECTION_GENERATION_FAILED", "CORRECTION GENERATION FAILED"],
    ];

    const base = makeCompletedProcessing();
    const { rerender } = render(
      <GnssProcessingPanel processing={base} loading={false} errorMessage={null} />,
    );
    for (const [rawState, expectedLabel] of cases) {
      rerender(
        <GnssProcessingPanel
          processing={{ ...base, processing_state: rawState }}
          loading={false}
          errorMessage={null}
        />,
      );
      expect(screen.getByText(expectedLabel)).toBeInTheDocument();
    }
  });

  it("renders honest unavailable and error states without fabricating processing runs", () => {
    render(
      <GnssProcessingPanel
        processing={null}
        loading={false}
        errorMessage="Connection refused"
      />,
    );
    expect(
      screen.getByText(/GNSS processing telemetry unavailable \(Connection refused\)/),
    ).toBeInTheDocument();
  });
});
