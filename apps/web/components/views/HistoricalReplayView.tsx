"use client";

/** Historical Replay: dataset explorer + replay/processing status (read-only). */

import { useMemo } from "react";
import { API_ENDPOINTS } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import type { RuntimeStatusResponse } from "../../lib/api/types";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";

interface DatasetRow {
  dataset_id: string;
  label: string;
  date: string;
  frame: string;
  detail: string;
  synthetic: boolean;
}

export function HistoricalReplayView() {
  const { snapshot, apiState } = useTelemetry();
  const replay = snapshot.replay.data;
  const processing = snapshot.processing.data;
  const runtime = useEndpoint<RuntimeStatusResponse>(API_ENDPOINTS.runtimeStatus);
  const rt = runtime.result?.data;

  const replayRows = useMemo<DatasetRow[]>(
    () =>
      (replay?.available_datasets ?? []).map((d) => ({
        dataset_id: d.dataset_id,
        label: d.label,
        date: d.historical_date,
        frame: d.reference_frame,
        detail: `${d.mountpoint} · target ${d.target_station} · sha256 ${(d.expected_sha256 ?? "UNAVAILABLE").slice(0, 12)}…`,
        synthetic: d.synthetic_data,
      })),
    [replay],
  );
  const processingRows = useMemo<DatasetRow[]>(
    () =>
      (processing?.available_datasets ?? []).map((d) => ({
        dataset_id: d.dataset_id,
        label: d.label,
        date: d.observation_date,
        frame: d.reference_frame,
        detail: `${d.default_reference_station} → ${d.default_secondary_station} · nav ${d.nav_file_name}`,
        synthetic: d.synthetic_data,
      })),
    [processing],
  );

  const columns: Array<DataTableColumn<DatasetRow>> = [
    { key: "id", header: "Dataset", mono: true, sortValue: (r) => r.dataset_id, render: (r) => <code>{r.dataset_id}</code> },
    { key: "label", header: "Label", sortValue: (r) => r.label, render: (r) => r.label },
    { key: "date", header: "Date", mono: true, sortValue: (r) => r.date, render: (r) => r.date },
    { header: "Detail", key: "detail", render: (r) => r.detail },
    { header: "Synthetic", key: "synthetic", render: (r) => (r.synthetic ? "SYNTHETIC" : "AUTHENTIC ARCHIVE") },
  ];

  return (
    <>
      <AlertNotice
        tone="info"
        title="HISTORICAL DATA REPLAY — NOT LIVE CORS"
        message="Datasets are immutable archived Nigerian GNSS observations. Replay and processing execute on loopback only; originals are never modified and no live CORS claim is made."
      />
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice tone="critical" title="CONTROL PLANE OFFLINE" message="API unavailable — dataset explorer shows no data rather than fabricated entries." />
      ) : null}

      <Panel title="Replay Orchestrator Status" subtitle={replay?.safety_notice ?? "Unavailable"} indexTag="R-01">
        <KeyValueGrid
          items={[
            { key: "state", label: "Replay state", value: replay?.replay_state ?? "UNAVAILABLE" },
            { key: "attached", label: "Orchestrator attached", value: replay ? String(replay.attached) : "UNAVAILABLE" },
            { key: "speed", label: "Replay speed", value: replay ? `${replay.replay_speed}×` : "UNAVAILABLE", mono: true },
            { key: "frames", label: "Frames replayed", value: replay ? String(replay.progress.frames_replayed) : "UNAVAILABLE", mono: true },
            { key: "proc", label: "Processing state", value: processing?.processing_state ?? "UNAVAILABLE" },
            { key: "runs", label: "Processing runs recorded", value: processing ? String(processing.total_runs_recorded) : "UNAVAILABLE", mono: true },
          ]}
        />
      </Panel>

      <Panel title="Replayable RTCM Datasets" subtitle="Pre-generated authentic historical streams (SHA-256 fingerprinted)" indexTag="R-02">
        <DataTable caption="Replayable historical RTCM datasets" columns={columns} rows={replayRows} rowKey={(r) => r.dataset_id} emptyMessage="UNAVAILABLE — no replay datasets reported by the API" />
      </Panel>

      <Panel title="Raw GNSS Processing Datasets" subtitle="Raw RINEX archives for the Phase 14C processing pipeline" indexTag="R-03">
        <DataTable caption="Raw GNSS processing datasets" columns={columns} rows={processingRows} rowKey={(r) => r.dataset_id} emptyMessage="UNAVAILABLE — no processing datasets reported by the API" />
      </Panel>

      <Panel title="Supervised Runtime & Execution" subtitle="WS3: managers attached by the deployed API lifespan; control is token-gated and disabled by default" indexTag="R-04">
        <KeyValueGrid
          items={[
            { key: "rtstate", label: "Runtime state", value: rt?.state ?? (runtime.loading ? "LOADING" : "UNAVAILABLE") },
            { key: "rtcaster", label: "Caster", value: rt?.caster ?? "UNAVAILABLE" },
            { key: "rtreplay", label: "Replay orchestrator", value: rt?.replay ?? "UNAVAILABLE" },
            { key: "rtproc", label: "Processing manager", value: rt?.processing ?? "UNAVAILABLE" },
            { key: "rtcontrol", label: "Control POSTs enabled", value: rt ? String(rt.control_enabled) : "UNAVAILABLE", mono: true },
            { key: "rtreason", label: "Reason", value: rt?.reason ?? "UNAVAILABLE" },
          ]}
        />
        <p className="mc-panel-subtitle">
          Execution is available only through the gated API (POST /api/v1/replay/* with a
          control token, loopback lab only). This console shows live state but holds no token,
          so no execute button is offered here — no fake jobs are fabricated.
        </p>
        <button type="button" className="mc-btn mc-btn--compact" disabled title="Control requires a bearer token held outside the browser">
          Execute via gated API client (token required)
        </button>
      </Panel>

      <Panel title="Latest Processing Result" subtitle="Most recent completed processing run reported by the API (if any)" indexTag="R-05">
        {processing?.latest_run ? (
          <KeyValueGrid items={[
            { key: "run", label: "Run ID", value: processing.latest_run.run_id, mono: true },
            { key: "status", label: "Status", value: processing.latest_run.status },
            { key: "dataset", label: "Dataset", value: processing.latest_run.dataset_id, mono: true },
            { key: "duration", label: "Duration (s)", value: String(processing.latest_run.duration_s), mono: true },
            { key: "config", label: "Config SHA-256", value: `${processing.latest_run.config_sha256.slice(0, 16)}…`, mono: true },
            { key: "epochs", label: "RTKLIB epochs solved", value: processing.latest_run.rtklib_baseline ? String(processing.latest_run.rtklib_baseline.epochs_solved) : "UNAVAILABLE", mono: true },
            { key: "fix", label: "FIX epochs", value: processing.latest_run.rtklib_baseline ? String(processing.latest_run.rtklib_baseline.fix_epochs) : "UNAVAILABLE", mono: true },
          ]} />
        ) : (
          <p className="mc-panel-subtitle">No completed processing run is attached to this control plane (UNAVAILABLE). Archived Phase 14D/14E positioning results are presented in Experiments &amp; Research with their original limitations.</p>
        )}
      </Panel>

      <Panel title="Processing & Replay Logs" subtitle="Recent redacted fault events from the diagnostics ring buffer" indexTag="R-06">
        {snapshot.errors.data && snapshot.errors.data.events.length > 0 ? (
          <DataTable
            caption="Recent diagnostics fault events"
            columns={[
              { key: "time", header: "Time (UTC)", mono: true, render: (r) => r.timestamp_utc },
              { key: "type", header: "Event", mono: true, render: (r) => r.event_type },
              { key: "reason", header: "Reason", mono: true, render: (r) => r.reason_code },
              { key: "detail", header: "Detail", render: (r) => r.detail },
            ]}
            rows={snapshot.errors.data.events}
            rowKey={(r, i) => `${r.timestamp_utc}-${i}`}
          />
        ) : (
          <p className="mc-panel-subtitle">No fault events recorded{apiState === "UNAVAILABLE" ? " (API unavailable)" : ""}.</p>
        )}
      </Panel>
    </>
  );
}
