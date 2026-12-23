"use client";

import type { ProcessingStatusResponse, SystemState } from "../../lib/api/types";
import { formatBytes, formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

export interface GnssProcessingPanelProps {
  processing: ProcessingStatusResponse | null;
  loading: boolean;
  errorMessage: string | null;
}

const PROCESSING_STATE_LABELS: Record<string, string> = {
  IDLE: "IDLE",
  VALIDATING_DATASET: "DATASET VALIDATION",
  QUEUED: "PROCESSING QUEUED",
  RUNNING: "PROCESSING RUNNING",
  COMPLETED: "PROCESSING COMPLETED",
  FAILED: "PROCESSING FAILED",
  CORRECTION_GENERATION_COMPLETED: "CORRECTION GENERATION COMPLETED",
  CORRECTION_GENERATION_FAILED: "CORRECTION GENERATION FAILED",
};

export function classifyProcessingState(raw: string | undefined): SystemState {
  const token = (raw ?? "").trim().toUpperCase();
  if (token === "COMPLETED" || token === "CORRECTION_GENERATION_COMPLETED") {
    // Historical terminal state: not current health evidence.
    return "UNKNOWN";
  }
  if (token === "VALIDATING_DATASET" || token === "QUEUED" || token === "RUNNING") {
    return "DEGRADED";
  }
  if (token === "FAILED" || token === "CORRECTION_GENERATION_FAILED") {
    return "UNAVAILABLE";
  }
  return "UNKNOWN";
}

function formatProcessingLabel(raw: string | undefined, loading: boolean): string {
  if (!raw) {
    return loading ? "LOADING" : "UNAVAILABLE";
  }
  const token = raw.trim().toUpperCase();
  return PROCESSING_STATE_LABELS[token] ?? token;
}

export function GnssProcessingPanel({
  processing,
  loading,
  errorMessage,
}: GnssProcessingPanelProps) {
  const stateLabel = formatProcessingLabel(processing?.processing_state, loading);
  const badgeState = processing ? classifyProcessingState(processing.processing_state) : "UNAVAILABLE";
  const latest = processing?.latest_run ?? null;
  const gen = latest?.generated_corrections ?? null;
  const msgTypes = Object.entries(gen?.message_type_counts ?? {}).sort(
    ([a], [b]) => Number(a) - Number(b),
  );
  const qcEntries = Object.entries(latest?.qc_summary ?? {});
  const errors = processing?.errors ?? [];
  const warnings = processing?.warnings ?? [];

  return (
    <Panel
      indexTag="GP-01"
      title="GNSS Processing & Correction Generation"
      subtitle="Raw historical RINEX -> Phase 4 QC -> RTKLIB -> Independent RTCM 3.2 generation (GET /api/v1/processing/status)"
      headingId="gnss-processing-heading"
      actions={
        <div className="mc-panel-actions-group">
          <ProvenanceBadge
            provenance="RESEARCH_ONLY"
            label={processing?.pipeline_classification ?? "GNSS_PROCESSING"}
          />
          <ProvenanceBadge
            provenance="RESEARCH_ONLY"
            label={processing?.correction_classification ?? "GENERATED_CORRECTIONS"}
          />
          <StatusBadge state={badgeState} label={stateLabel} />
        </div>
      }
    >
      <div className="mc-replay-banner" role="note" aria-label="GNSS processing safety notice">
        <span className="mc-replay-banner-flag">
          {processing?.safety_notice ??
            "HISTORICAL GNSS PROCESSING — RESEARCH VALIDATION ONLY (NOT LIVE CORS)"}
        </span>
        <span className="mc-mono mc-text-muted">
          LIVE CORS: {processing?.live_cors ? "YES" : "NO"} · OP APPROVAL:{" "}
          {processing?.operational_approved ? "APPROVED" : "FORBIDDEN"} · DISTINCT FROM HISTORICAL_REPLAY
        </span>
      </div>

      {errorMessage ? (
        <div className="mc-replay-empty" role="status">
          GNSS processing telemetry unavailable ({errorMessage}). Displaying no fabricated runs or
          correction outputs.
        </div>
      ) : !processing ? (
        <div className="mc-replay-empty" role="status">
          {loading
            ? "Polling GET /api/v1/processing/status…"
            : "GNSS processing telemetry unavailable. No processing metrics fabricated."}
        </div>
      ) : !latest ? (
        <div className="mc-replay-empty" role="status">
          {processing.attached
            ? `Processing manager attached (${processing.processing_state}) with 0 runs recorded. Available raw datasets: ${processing.available_datasets.map((d) => d.dataset_id).join(", ") || "none"}.`
            : `No active GNSS processing manager attached to control plane (${processing.processing_state}). Catalogued raw historical datasets: ${processing.available_datasets.map((d) => d.dataset_id).join(", ") || "none"}.`}
        </div>
      ) : (
        <div className="mc-replay-body">
          <div className="mc-replay-grid">
            <div className="mc-replay-cell">
              <div className="mc-replay-label">Latest Run / Mode</div>
              <div className="mc-replay-value mc-mono">{latest.run_id}</div>
              <div className="mc-replay-meta mc-mono">
                {latest.processing_mode} · {latest.dataset_id} ({latest.reference_frame})
              </div>
            </div>

            <div className="mc-replay-cell">
              <div className="mc-replay-label">Reference Station &amp; QC</div>
              <div className="mc-replay-value mc-mono">
                {formatValue(latest.reference_station_id, "UNSET")}
                {latest.secondary_station_id ? ` -> ${latest.secondary_station_id}` : ""}
              </div>
              <div className="mc-replay-meta mc-mono">
                {qcEntries.length > 0
                  ? qcEntries
                      .map(
                        ([st, q]) =>
                          `${st}: ${q.classification} (${q.availability_percent.toFixed(1)}%)`,
                      )
                      .join(" · ")
                  : "QC pending"}
              </div>
            </div>

            <div className="mc-replay-cell">
              <div className="mc-replay-label">Generated RTCM Artefacts</div>
              <div className="mc-replay-value mc-mono">
                {gen
                  ? `${formatCount(gen.frame_count)} frames (${formatBytes(gen.stream_bytes_len)})`
                  : "NONE GENERATED"}
              </div>
              <div className="mc-replay-meta mc-mono">
                {gen
                  ? `${gen.data_classification} · ${msgTypes.map(([m, c]) => `${m}:${c}`).join(" ")} · SHA ${gen.stream_sha256.slice(0, 12)}`
                  : `RTKLIB ${processing.engine.rtklib_tag} (${latest.rtklib_baseline ? `${latest.rtklib_baseline.epochs_solved} ep` : "not run"})`}
              </div>
            </div>

            <div className="mc-replay-cell">
              <div className="mc-replay-label">Independent RTCM Validation</div>
              <div className="mc-replay-value mc-mono">
                {gen
                  ? gen.validation.passed
                    ? "VALIDATED (PASS)"
                    : "VALIDATION FAILED"
                  : formatValue(latest.stage_statuses.rtcm_validation, "NOT_REQUESTED")}
              </div>
              <div className="mc-replay-meta mc-mono">
                {gen?.validation.spec_decoder
                  ? `spec ARP err ${gen.validation.spec_decoder.arp_ecef_error_m ?? "N/A"} m · convbin ${gen.validation.rtklib_convbin?.passed ? "PASS" : "SKIP/FAIL"} · Completed ${formatUtcTimeShort(latest.completed_at_utc)}`
                  : `Completed ${formatUtcTimeShort(latest.completed_at_utc)} · ${latest.duration_s.toFixed(2)} s`}
              </div>
            </div>
          </div>

          <div className="mc-replay-meta mc-mono">
            STAGES: VAL={formatValue(latest.stage_statuses.dataset_validation, "—")} · PROC=
            {formatValue(latest.stage_statuses.gnss_processing, "—")} · CORR=
            {formatValue(latest.stage_statuses.correction_generation, "—")} · RTCM_VAL=
            {formatValue(latest.stage_statuses.rtcm_validation, "—")} · BUS EVENTS:{" "}
            {formatCount(processing.event_bus.events_emitted)} · CASTER PUB:{" "}
            {formatCount(processing.caster.frames_published)}
          </div>

          {latest.errors.length > 0 || errors.length > 0 || latest.warnings.length > 0 || warnings.length > 0 ? (
            <div className="mc-replay-logs">
              {latest.errors.map((e, idx) => (
                <div key={`run-err-${idx}`} className="mc-replay-log mc-replay-log--error">
                  <span className="mc-mono">RUN ERROR</span>
                  <span>{e}</span>
                </div>
              ))}
              {errors.map((e, idx) => (
                <div key={`mgr-err-${idx}`} className="mc-replay-log mc-replay-log--error">
                  <span className="mc-mono">{e.code}</span>
                  <span>{e.message}</span>
                </div>
              ))}
              {latest.warnings.map((w, idx) => (
                <div key={`run-warn-${idx}`} className="mc-replay-log mc-replay-log--warn">
                  <span className="mc-mono">WARNING</span>
                  <span>{w}</span>
                </div>
              ))}
              {warnings.map((w, idx) => (
                <div key={`mgr-warn-${idx}`} className="mc-replay-log mc-replay-log--warn">
                  <span className="mc-mono">{w.code}</span>
                  <span>{w.message}</span>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      )}
    </Panel>
  );
}
