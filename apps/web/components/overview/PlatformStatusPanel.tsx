"use client";

/** Platform status (MC-03): each row derives from a real snapshot field. */

import { classifySubsystemStatus } from "../../lib/api/status";
import type { EndpointResult, TelemetrySnapshot } from "../../lib/api/types";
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

function fromEndpoint<T>(result: EndpointResult<T>, label: string, okDetail: string): Row {
  return {
    label,
    detail: result.ok ? okDetail : (result.errorMessage ?? "UNAVAILABLE"),
    state: result.ok ? "HEALTHY" : "UNAVAILABLE",
  };
}

export function PlatformStatusPanel({ snapshot }: PlatformStatusPanelProps) {
  const rows: Row[] = [
    fromEndpoint(snapshot.health, "Control-plane API", snapshot.health.data ? `process ${snapshot.health.data.process_health}` : "responding"),
    fromEndpoint(snapshot.stations, "Station catalogue", snapshot.stations.data ? `${snapshot.stations.data.count} archived stations` : "responding"),
    fromEndpoint(snapshot.replay, "Historical archive replay", snapshot.replay.data ? `${snapshot.replay.data.available_datasets.length} replay datasets` : "responding"),
    fromEndpoint(snapshot.processing, "Research processing (RTKLIB)", snapshot.processing.data ? `engine ${snapshot.processing.data.engine.rtklib_tag}` : "responding"),
    {
      label: "RTCM generation registry",
      detail: snapshot.rtcm.data ? `${snapshot.rtcm.data.message_families.length} message families` : "UNAVAILABLE",
      state: snapshot.rtcm.data ? "HEALTHY" : "UNAVAILABLE",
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
