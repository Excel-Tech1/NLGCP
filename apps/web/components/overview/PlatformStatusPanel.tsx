"use client";

/** Platform status (MC-03): each row derives from a real snapshot field. */

import { classifyRtcmFamilyState, classifySubsystemStatus } from "../../lib/api/status";
import type { EndpointResult, TelemetrySnapshot } from "../../lib/api/types";
import { classifyProcessingState } from "./GnssProcessingPanel";
import { classifyReplayState } from "./HistoricalReplayPanel";
import { formatUtcTimeShort } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

interface PlatformStatusPanelProps {
  snapshot: TelemetrySnapshot;
}

interface Row {
  label: string;
  detail: string;
  state: ReturnType<typeof classifySubsystemStatus>;
  labelText?: string;
}

function unavailableRow<T>(result: EndpointResult<T>, label: string, okDetail: string, okState: Row["state"]): Row {
  // Transport success alone is never HEALTHY: callers pass the state derived
  // from the subsystem's own status field.
  return {
    label,
    detail: result.ok ? okDetail : (result.errorMessage ?? "UNAVAILABLE"),
    state: result.ok ? okState : "UNAVAILABLE",
  };
}

export function PlatformStatusPanel({ snapshot }: PlatformStatusPanelProps) {
  const health = snapshot.health.data;
  const replay = snapshot.replay.data;
  const processing = snapshot.processing.data;
  const rtcmGate = snapshot.readiness.data?.gates?.phase11_rtcm_registry_max_status;
  const rtcmFamilies = snapshot.rtcm.data?.message_families ?? [];
  const rtcmDerived = rtcmGate
    ?? (rtcmFamilies.some((f) => f.status === "REAL_INPUT_VALIDATED")
      ? "REAL_INPUT_VALIDATED"
      : rtcmFamilies.length > 0
        ? "SYNTHETICALLY_VALIDATED"
        : undefined);
  const rows: Row[] = [
    unavailableRow(
      snapshot.health,
      "Control-plane API",
      health ? `process ${health.process_health}` : "responding (no health payload)",
      health ? classifySubsystemStatus(health.process_health) : "UNKNOWN",
    ),
    unavailableRow(
      snapshot.stations,
      "Station catalogue",
      snapshot.stations.data ? `${snapshot.stations.data.count} archived stations` : "responding (no payload)",
      snapshot.stations.data && snapshot.stations.data.count > 0 ? "HEALTHY" : "DEGRADED",
    ),
    unavailableRow(
      snapshot.replay,
      "Historical archive replay",
      replay ? `${replay.replay_state} · ${replay.available_datasets.length} replay datasets` : "responding (no payload)",
      replay ? classifyReplayState(replay.replay_state) : "UNKNOWN",
    ),
    unavailableRow(
      snapshot.processing,
      "Research processing (RTKLIB)",
      processing ? `${processing.processing_state} · engine ${processing.engine.rtklib_tag}` : "responding (no payload)",
      processing ? classifyProcessingState(processing.processing_state) : "UNKNOWN",
    ),
    {
      label: "RTCM generation registry",
      detail: snapshot.rtcm.data
        ? `${snapshot.rtcm.data.message_families.length} message families · max ${rtcmDerived ?? "UNKNOWN"}`
        : "UNAVAILABLE",
      state: snapshot.rtcm.data
        ? classifyRtcmFamilyState(rtcmDerived).state
        : "UNAVAILABLE",
    },
    {
      label: "NTRIP caster (loopback)",
      detail: snapshot.casterStatus.data ? snapshot.casterStatus.data.caster_status : "NOT_ATTACHED",
      state: classifySubsystemStatus(snapshot.casterStatus.data?.caster_status),
    },
    {
      label: "Live CORS ingestion",
      detail: snapshot.stations.data?.live_cors_ingestion_status ?? "UNAVAILABLE",
      state: classifySubsystemStatus(snapshot.stations.data?.live_cors_ingestion_status),
    },
    {
      label: "Operational service approval",
      detail: "FORBIDDEN — deployment not approved",
      state: "BLOCKED",
      labelText: "RESTRICTED",
    },
  ];

  return (
    <Panel
      indexTag="MC-03"
      title="Platform Status — Actual State"
      subtitle={`Last successful API update ${formatUtcTimeShort(snapshot.lastSuccessfulApiUpdateUtc)} · source: control-plane API (no fabricated telemetry)`}
      headingId="sec-platform-status"
    >
      <div className="mc-table-wrap">
        <table className="mc-table mc-table--dense">
          <caption className="mc-sr-only">Platform capability status derived from live control-plane responses</caption>
          <thead>
            <tr>
              <th scope="col">Capability</th>
              <th scope="col">Status</th>
              <th scope="col">Evidence / detail</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.label}>
                <td>{r.label}</td>
                <td><StatusBadge state={r.state} label={r.labelText} /></td>
                <td className="mc-mono">{r.detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
