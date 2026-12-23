"use client";

import type { ReplayStatusResponse, SystemState } from "../../lib/api/types";
import { formatBytes, formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

export interface HistoricalReplayPanelProps {
  replay: ReplayStatusResponse | null;
  loading: boolean;
  errorMessage: string | null;
}

export function classifyReplayState(raw: string | undefined): SystemState {
  const token = (raw ?? "").trim().toUpperCase();
  if (token === "RUNNING") {
    return "HEALTHY";
  }
  if (token === "COMPLETED") {
    // Historical terminal state: not current health evidence.
    return "UNKNOWN";
  }
  if (token === "PAUSED" || token === "LOADING" || token === "STOPPING") {
    return "DEGRADED";
  }
  if (token === "ERROR") {
    return "UNAVAILABLE";
  }
  return "UNKNOWN";
}

export function HistoricalReplayPanel({
  replay,
  loading,
  errorMessage,
}: HistoricalReplayPanelProps) {
  const replayState = replay?.replay_state ?? (loading ? "LOADING" : "UNAVAILABLE");
  const badgeState = replay ? classifyReplayState(replay.replay_state) : "UNAVAILABLE";
  const ds = replay?.selected_dataset ?? null;
  const progress = replay?.progress ?? null;
  const pct = progress ? Math.max(0, Math.min(100, progress.progress_pct)) : 0;
  const msgTypes = Object.entries(replay?.message_type_counts ?? {}).sort(
    ([a], [b]) => Number(a) - Number(b),
  );
  const errors = replay?.errors ?? [];
  const warnings = replay?.warnings ?? [];

  return (
    <Panel
      indexTag="RP-01"
      title="Historical Data Replay Runtime"
      subtitle="Read-only verified Nigerian GNSS RTCM replay telemetry (127.0.0.1 loopback)"
      headingId="historical-replay-heading"
      actions={
        <div className="mc-panel-actions-group">
          <ProvenanceBadge
            provenance="RECORDED_REPLAY"
            label={replay?.source_classification ?? "HISTORICAL_REPLAY"}
          />
          <StatusBadge state={badgeState} label={replayState} />
        </div>
      }
    >
      <div className="mc-replay-banner" role="note" aria-label="Historical replay safety notice">
        <span className="mc-replay-banner-flag">
          {replay?.safety_notice ?? "HISTORICAL DATA REPLAY — NOT LIVE CORS"}
        </span>
        <span className="mc-mono mc-text-muted">
          SOURCE: {replay?.source_classification ?? "HISTORICAL_REPLAY"} · LIVE CORS: FALSE
        </span>
      </div>

      {!replay ? (
        <div className="mc-replay-empty">
          <p className="mc-mono">
            {loading
              ? "Loading historical replay telemetry from /api/v1/replay/status..."
              : errorMessage
                ? `Historical replay telemetry unavailable (${errorMessage}). Zero synthetic replay metrics are fabricated.`
                : "Historical replay telemetry: NOT AVAILABLE."}
          </p>
        </div>
      ) : (
        <>
          <div className="mc-replay-grid">
            <div className="mc-replay-metric">
              <span className="mc-replay-label">Selected Dataset</span>
              <span className="mc-replay-val mc-mono">
                {ds ? ds.dataset_id : "NONE SELECTED (IDLE)"}
              </span>
              <span className="mc-replay-sub">
                {ds
                  ? `${ds.historical_date} · ${ds.reference_frame} · ${ds.source_file_name}`
                  : `${replay.available_datasets.length} verified datasets registered`}
              </span>
            </div>

            <div className="mc-replay-metric">
              <span className="mc-replay-label">Historical Timestamp (GPST/UTC)</span>
              <span className="mc-replay-val mc-mono">
                {replay.current_historical_timestamp_utc ?? "NOT STARTED"}
              </span>
              <span className="mc-replay-sub mc-mono">
                {replay.first_historical_timestamp_utc && replay.last_historical_timestamp_utc
                  ? `${formatUtcTimeShort(replay.first_historical_timestamp_utc)} → ${formatUtcTimeShort(replay.last_historical_timestamp_utc)}`
                  : "Window pending replay start"}
              </span>
            </div>

            <div className="mc-replay-metric">
              <span className="mc-replay-label">Replay Progress &amp; Speed</span>
              <span className="mc-replay-val mc-mono">
                {progress
                  ? `${formatCount(progress.frames_replayed)} / ${formatCount(progress.total_frames)} frames (${pct.toFixed(1)}%)`
                  : "0 / 0 frames"}
              </span>
              <div
                className="mc-replay-bar"
                role="progressbar"
                aria-label="Historical replay progress"
                aria-valuenow={pct}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <div className="mc-replay-bar-fill" style={{ width: `${pct}%` }} />
              </div>
              <span className="mc-replay-sub mc-mono">
                Speed: {replay.replay_speed}x · {formatBytes(progress?.bytes_replayed)} · Loop:{" "}
                {replay.loop_enabled ? "ON" : "OFF"}
              </span>
            </div>

            <div className="mc-replay-metric">
              <span className="mc-replay-label">Stream, Caster &amp; EventBus</span>
              <span className="mc-replay-val mc-mono">
                Caster: {formatValue(replay.caster.caster_status, "NOT_ATTACHED")} ·{" "}
                {ds ? `/${ds.mountpoint}` : "NO MOUNTPOINT"}
              </span>
              <span className="mc-replay-sub mc-mono">
                Clients: {formatCount(replay.caster.active_clients)} · Published:{" "}
                {formatCount(replay.caster_frames_published)} · Bus:{" "}
                {formatCount(replay.event_bus.events_published)} · CRC Err:{" "}
                {formatCount(replay.caster.crc_failures)}
              </span>
            </div>
          </div>

          <div className="mc-replay-meta-row">
            <div className="mc-replay-meta-item">
              <span className="mc-replay-label">Active Reference &amp; Target Stations</span>
              <div className="mc-replay-chips">
                {replay.stations.length > 0 ? (
                  replay.stations.map((sid) => (
                    <span key={sid} className="mc-replay-chip mc-mono">
                      {sid}
                    </span>
                  ))
                ) : (
                  <span className="mc-text-muted mc-mono">NO ACTIVE SESSION STATIONS</span>
                )}
              </div>
            </div>

            <div className="mc-replay-meta-item">
              <span className="mc-replay-label">RTCM Message Types Replayed</span>
              <div className="mc-replay-chips">
                {msgTypes.length > 0 ? (
                  msgTypes.map(([msg, count]) => (
                    <span key={msg} className="mc-replay-chip mc-mono">
                      MT{msg}: {formatCount(count)}
                    </span>
                  ))
                ) : (
                  <span className="mc-text-muted mc-mono">NO FRAMES REPLAYED</span>
                )}
              </div>
            </div>

            <div className="mc-replay-meta-item">
              <span className="mc-replay-label">Dataset Provenance &amp; SHA-256</span>
              <span className="mc-mono mc-replay-sub">
                {ds
                  ? `${ds.archive_dataset_id} · ${(ds.verified_sha256 ?? ds.expected_sha256 ?? "UNVERIFIED").slice(0, 16)}…`
                  : "UNATTACHED — START LOCAL REPLAY ORCHESTRATOR"}
              </span>
            </div>
          </div>

          {errors.length > 0 ? (
            <div className="mc-replay-alerts mc-replay-alerts--err" role="alert">
              <span className="mc-replay-label">Replay Errors ({errors.length})</span>
              {errors.map((err, idx) => (
                <div key={`${err.code}-${idx}`} className="mc-replay-alert-row mc-mono">
                  <span>{formatUtcTimeShort(err.timestamp_utc)}</span>
                  <span>{err.code}</span>
                  <span>{err.message}</span>
                </div>
              ))}
            </div>
          ) : null}

          {warnings.length > 0 ? (
            <div className="mc-replay-alerts mc-replay-alerts--warn" role="status">
              <span className="mc-replay-label">Replay Warnings ({warnings.length})</span>
              {warnings.map((warn, idx) => (
                <div key={`${warn.code}-${idx}`} className="mc-replay-alert-row mc-mono">
                  <span>{formatUtcTimeShort(warn.timestamp_utc)}</span>
                  <span>{warn.code}</span>
                  <span>{warn.message}</span>
                </div>
              ))}
            </div>
          ) : null}
        </>
      )}
    </Panel>
  );
}
