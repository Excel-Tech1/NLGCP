"use client";

/** Historical Replay: dataset explorer + replay/processing status (read-only). */

import { useMemo, useState } from "react";
import { postControlAction } from "../../lib/api/client";
import { API_ENDPOINTS, getApiBaseUrl } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import type {
  ProcessingRunsResponse,
  RuntimeStatusResponse,
} from "../../lib/api/types";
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
  const { snapshot, apiState, refreshNow } = useTelemetry();
  const replay = snapshot.replay.data;
  const processing = snapshot.processing.data;
  const runtime = useEndpoint<RuntimeStatusResponse>(API_ENDPOINTS.runtimeStatus);
  const persistedRuns = useEndpoint<ProcessingRunsResponse>(API_ENDPOINTS.processingRuns);
  const rt = runtime.result?.data;

  // --- Supervisor experiment controls (server-side token proxy) ----------
  const [replayDatasetId, setReplayDatasetId] = useState("");
  const [replaySpeed, setReplaySpeed] = useState("100");
  const [processingDatasetId, setProcessingDatasetId] = useState("");
  const [referenceStation, setReferenceStation] = useState("");
  const [secondaryStation, setSecondaryStation] = useState("");
  const [maxEpochs, setMaxEpochs] = useState("60");
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  const effectiveReplayDataset =
    replayDatasetId || replay?.available_datasets?.[0]?.dataset_id || "";
  const effectiveProcessingDataset =
    processingDatasetId || processing?.available_datasets?.[0]?.dataset_id || "";

  async function runControlAction(
    label: string,
    path: string,
    body: Record<string, unknown>,
  ): Promise<void> {
    setBusyAction(label);
    setActionError(null);
    setActionNotice(null);
    const result = await postControlAction(path, body);
    setBusyAction(null);
    if (result.ok) {
      setActionNotice(`${label} accepted by the supervised runtime.`);
      await refreshNow();
      await persistedRuns.refresh();
    } else {
      setActionError(
        `${label} rejected (HTTP ${result.statusCode ?? "network"}): ${
          result.detail ?? "unknown error"
        }`,
      );
    }
  }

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
          Control actions are forwarded by the server-side control proxy, which attaches the
          API control token from server environment — the browser never holds a token. If
          control is disabled on the API, actions return 403 honestly.
        </p>
        {actionNotice ? (
          <p className="mc-panel-subtitle" role="status">{actionNotice}</p>
        ) : null}
        {actionError ? (
          <p className="mc-panel-subtitle" role="alert">{actionError}</p>
        ) : null}

        <div className="mc-replay-meta-row">
          <div className="mc-replay-meta-item">
            <span className="mc-replay-label">Historical Replay</span>
            <select
              aria-label="Replay dataset"
              value={effectiveReplayDataset}
              onChange={(e) => setReplayDatasetId(e.target.value)}
            >
              {(replay?.available_datasets ?? []).map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.dataset_id}
                </option>
              ))}
            </select>
            <label>
              Speed{" "}
              <input
                aria-label="Replay speed"
                type="number"
                min="1"
                step="1"
                value={replaySpeed}
                onChange={(e) => setReplaySpeed(e.target.value)}
              />
            </label>
            <div>
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null || !effectiveReplayDataset}
                onClick={() =>
                  runControlAction("Start replay", API_ENDPOINTS.replayStart, {
                    dataset_id: effectiveReplayDataset,
                    speed: Number(replaySpeed) || 100,
                  })
                }
              >
                Start replay
              </button>{" "}
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null}
                onClick={() => runControlAction("Pause replay", API_ENDPOINTS.replayPause, {})}
              >
                Pause
              </button>{" "}
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null}
                onClick={() => runControlAction("Resume replay", API_ENDPOINTS.replayResume, {})}
              >
                Resume
              </button>{" "}
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null}
                onClick={() => runControlAction("Stop replay", API_ENDPOINTS.replayStop, {})}
              >
                Stop
              </button>
            </div>
          </div>

          <div className="mc-replay-meta-item">
            <span className="mc-replay-label">Processing &amp; Software Rover (archived data)</span>
            <select
              aria-label="Processing dataset"
              value={effectiveProcessingDataset}
              onChange={(e) => {
                setProcessingDatasetId(e.target.value);
                const ds = (processing?.available_datasets ?? []).find(
                  (d) => d.dataset_id === e.target.value,
                );
                if (ds) {
                  setReferenceStation(ds.default_reference_station);
                  setSecondaryStation(ds.default_secondary_station);
                }
              }}
            >
              {(processing?.available_datasets ?? []).map((d) => (
                <option key={d.dataset_id} value={d.dataset_id}>
                  {d.dataset_id}
                </option>
              ))}
            </select>
            <label>
              Reference station{" "}
              <input
                aria-label="Reference station"
                value={referenceStation}
                placeholder={processing?.available_datasets?.[0]?.default_reference_station ?? ""}
                onChange={(e) => setReferenceStation(e.target.value)}
              />
            </label>
            <label>
              Rover (secondary) station{" "}
              <input
                aria-label="Rover station"
                value={secondaryStation}
                placeholder={processing?.available_datasets?.[0]?.default_secondary_station ?? ""}
                onChange={(e) => setSecondaryStation(e.target.value)}
              />
            </label>
            <label>
              Max epochs{" "}
              <input
                aria-label="Max epochs"
                type="number"
                min="1"
                step="1"
                value={maxEpochs}
                onChange={(e) => setMaxEpochs(e.target.value)}
              />
            </label>
            <div>
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null || !effectiveProcessingDataset}
                onClick={() =>
                  runControlAction("Run processing", API_ENDPOINTS.processingRun, {
                    dataset_id: effectiveProcessingDataset,
                    reference_station_id: referenceStation || undefined,
                    secondary_station_id: secondaryStation || undefined,
                    max_epochs: Number(maxEpochs) || 60,
                  })
                }
              >
                Run processing
              </button>{" "}
              <button
                type="button"
                className="mc-btn mc-btn--compact"
                disabled={busyAction !== null || !effectiveProcessingDataset}
                onClick={() =>
                  runControlAction("Run software rover", API_ENDPOINTS.roverRun, {
                    dataset_id: effectiveProcessingDataset,
                    reference_station_id: referenceStation || undefined,
                    secondary_station_id: secondaryStation || undefined,
                    max_epochs: Number(maxEpochs) || 60,
                  })
                }
              >
                Run software rover
              </button>
            </div>
            <p className="mc-panel-subtitle">
              Software-rover positioning uses archived Nigerian RINEX with the pinned RTKLIB
              baseline — it is not physical field validation.
            </p>
          </div>
        </div>
      </Panel>

      <Panel title="Latest Processing Result" subtitle="Most recent completed processing run reported by the API (if any) — ARCHIVED DATA" indexTag="R-05">
        {processing?.latest_run ? (
          <>
          <p className="mc-panel-subtitle">
            ARCHIVED DATA — this result was produced from archived Nigerian RINEX on
            loopback with the pinned RTKLIB baseline. It is not a live correction
            service output and carries no operational accuracy claim.
          </p>
          <KeyValueGrid items={[
            { key: "run", label: "Run ID", value: processing.latest_run.run_id, mono: true },
            { key: "status", label: "Status", value: processing.latest_run.status },
            { key: "dataset", label: "Dataset", value: processing.latest_run.dataset_id, mono: true },
            { key: "duration", label: "Duration (s)", value: String(processing.latest_run.duration_s), mono: true },
            { key: "config", label: "Config SHA-256", value: `${processing.latest_run.config_sha256.slice(0, 16)}…`, mono: true },
            { key: "epochs", label: "RTKLIB epochs solved", value: processing.latest_run.rtklib_baseline ? String(processing.latest_run.rtklib_baseline.epochs_solved) : "UNAVAILABLE", mono: true },
            { key: "fix", label: "FIX epochs", value: processing.latest_run.rtklib_baseline ? String(processing.latest_run.rtklib_baseline.fix_epochs) : "UNAVAILABLE", mono: true },
          ]} />
          </>
        ) : (
          <p className="mc-panel-subtitle">No completed processing run is attached to this control plane (UNAVAILABLE). Archived Phase 14D/14E positioning results are presented in Experiments &amp; Research with their original limitations.</p>
        )}
      </Panel>

      <Panel title="Persisted Experiment Runs & Downloads" subtitle="On-disk run manifests from this control plane (survive API restarts) — ARCHIVED DATA products" indexTag="R-05B">
        <p className="mc-panel-subtitle">
          ARCHIVED DATA — every run listed here was produced from archived Nigerian
          RINEX datasets on loopback. Downloads (manifests, RTKLIB solutions,
          generated RTCM) are archived-data research products: not live CORS
          corrections and not physical field validation.
        </p>
        {(persistedRuns.result?.data?.runs ?? []).length > 0 ? (
          <DataTable
            caption="Persisted experiment runs"
            columns={[
              { key: "run", header: "Run ID", mono: true, render: (r) => r.run_id ?? "—" },
              { key: "status", header: "Status", render: (r) => r.status ?? "—" },
              { key: "dataset", header: "Dataset", mono: true, render: (r) => r.dataset_id ?? "—" },
              { key: "provenance", header: "Data provenance", render: () => "ARCHIVED DATA — NOT LIVE" },
              {
                key: "epochs",
                header: "RTKLIB epochs / FIX",
                mono: true,
                render: (r) =>
                  r.rtklib_epochs_solved !== null && r.rtklib_epochs_solved !== undefined
                    ? `${r.rtklib_epochs_solved} / ${r.rtklib_fix_epochs ?? "—"}`
                    : "NOT RUN (correction only)",
              },
              {
                key: "files",
                header: "Downloads",
                render: (r) =>
                  r.run_id ? (
                    <span>
                      {(r.available_files ?? []).map((name) => (
                        <a
                          key={name}
                          href={`${getApiBaseUrl()}${API_ENDPOINTS.runFile(r.run_id as string, name)}`}
                          download
                        >
                          {name}
                        </a>
                      ))}
                    </span>
                  ) : (
                    "—"
                  ),
              },
            ]}
            rows={persistedRuns.result?.data?.runs ?? []}
            rowKey={(r) => r.run_id ?? ""}
            emptyMessage="No persisted runs yet"
          />
        ) : (
          <p className="mc-panel-subtitle">
            No persisted runs on this control plane yet. Runs started above appear here with
            downloadable manifest, RTKLIB solution, and generated RTCM when present.
          </p>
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
