"use client";

/**
 * Supervised runtime + network-engine state (MC-03 fix pass): sourced from
 * GET /runtime/status, GET /network/status and GET /stations/health.
 * Display-only: control POSTs are token-gated backend-side and the browser
 * deliberately holds no token. Attachment is lab supervision state, never
 * operational approval.
 */

import { classifySubsystemStatus } from "../../lib/api/status";
import type { SystemState, TelemetrySnapshot } from "../../lib/api/types";
import { formatCount, formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

interface Row {
  label: string;
  detail: string;
  state: SystemState;
  labelText?: string;
}

function attachState(value: string | undefined): SystemState {
  return value === "ATTACHED" ? "HEALTHY" : "UNAVAILABLE";
}

export function RuntimeNetworkPanel({ snapshot }: { snapshot: TelemetrySnapshot }) {
  const runtime = snapshot.runtime.data;
  const network = snapshot.network.data;
  const stationsHealth = snapshot.stationsHealth.data;
  const liveConnected = stationsHealth
    ? stationsHealth.stations.filter((s) => s.live_stream_connected).length
    : null;
  const freshness = stationsHealth?.stations[0]?.data_freshness;

  const rows: Row[] = [
    {
      label: "Runtime supervisor",
      detail: runtime
        ? `${runtime.state} · ${runtime.reason}`
        : (snapshot.runtime.errorMessage ?? "UNAVAILABLE"),
      state: runtime ? classifySubsystemStatus(runtime.state) : "UNAVAILABLE",
      labelText: runtime?.state,
    },
    {
      label: "Replay orchestrator",
      detail: runtime
        ? runtime.replay
        : (snapshot.runtime.errorMessage ?? "UNAVAILABLE"),
      state: runtime ? attachState(runtime.replay) : "UNAVAILABLE",
      labelText: runtime?.replay,
    },
    {
      label: "Loopback caster (supervised)",
      detail: runtime
        ? runtime.caster
        : (snapshot.runtime.errorMessage ?? "UNAVAILABLE"),
      state: runtime ? attachState(runtime.caster) : "UNAVAILABLE",
      labelText: runtime?.caster,
    },
    {
      label: "GNSS processing (RTKLIB)",
      detail: runtime
        ? `${runtime.processing}${runtime.processing_reason ? ` · ${runtime.processing_reason}` : ""}`
        : (snapshot.runtime.errorMessage ?? "UNAVAILABLE"),
      state: runtime ? attachState(runtime.processing) : "UNAVAILABLE",
      labelText: runtime?.processing,
    },
    {
      label: "Control gate (replay/processing POSTs)",
      detail: runtime
        ? runtime.control_enabled
          ? "ENABLED server-side (token-gated; no token in browser)"
          : "DISABLED by default (no token in browser)"
        : (snapshot.runtime.errorMessage ?? "UNAVAILABLE"),
      state: runtime ? (runtime.control_enabled ? "DEGRADED" : "UNKNOWN") : "UNAVAILABLE",
      labelText: runtime ? (runtime.control_enabled ? "ENABLED" : "DISABLED") : undefined,
    },
    {
      label: "Network engine (WS5)",
      detail: network
        ? network.attached
          ? `${network.mode ?? "ATTACHED"} · ${network.spatial_method ?? "method UNKNOWN"} · catalogue ${formatCount(network.catalogue_stations)} · observed ${formatCount(network.observed_stations)}`
          : (network.reason ?? network.status)
        : (snapshot.network.errorMessage ?? "UNAVAILABLE"),
      // Research/lab layer only: attachment never renders operational HEALTHY.
      state: network ? (network.attached ? "DEGRADED" : "UNAVAILABLE") : "UNAVAILABLE",
      labelText: network ? (network.attached ? network.mode : network.status) : undefined,
    },
    {
      label: "Station health (connected vs usable)",
      detail: stationsHealth
        ? `${stationsHealth.count} catalogue · ${liveConnected ?? 0} live-connected · freshness ${formatValue(freshness, "UNAVAILABLE")} · ${stationsHealth.live_cors_ingestion_status}`
        : (snapshot.stationsHealth.errorMessage ?? "UNAVAILABLE"),
      state: stationsHealth
        ? liveConnected && liveConnected > 0
          ? "DEGRADED"
          : "UNAVAILABLE"
        : "UNAVAILABLE",
      labelText: stationsHealth
        ? liveConnected && liveConnected > 0
          ? "LIVE PRESENT"
          : "NO LIVE FEED"
        : undefined,
    },
  ];

  return (
    <Panel
      indexTag="MC-09"
      title="Supervised Runtime & Network Engine"
      subtitle="WS3 supervisor + WS4/WS5 station/network state (read-only; execution stays outside the browser)"
      headingId="sec-runtime-network"
    >
      <div className="mc-table-wrap">
        <table className="mc-table mc-table--dense">
          <caption className="mc-sr-only">
            Supervised runtime attachments and network engine classification from control-plane endpoints
          </caption>
          <thead>
            <tr>
              <th scope="col">Subsystem</th>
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
