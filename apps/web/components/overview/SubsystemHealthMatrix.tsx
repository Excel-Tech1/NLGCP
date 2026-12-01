"use client";

import { useMemo } from "react";
import { classifyApiConnectivity, classifySubsystemStatus } from "../../lib/api/status";
import type { SystemState, TelemetrySnapshot } from "../../lib/api/types";
import { formatLatencyMs, formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

export interface SubsystemHealthItem {
  id: string;
  name: string;
  state: SystemState;
  rawToken: string;
  source: string;
  detail: string;
}

export function buildNineSubsystemMatrix(snapshot: TelemetrySnapshot): SubsystemHealthItem[] {
  const apiState = classifyApiConnectivity(snapshot);
  const health = snapshot.health.data;
  const stations = snapshot.stations.data;
  const engine = snapshot.engine.data;
  const rtcm = snapshot.rtcm.data;
  const caster = snapshot.casterStatus.data;
  const diag = snapshot.diagnostics.data;
  const readiness = snapshot.readiness.data;

  const dbRaw = health?.database_status ?? (apiState === "UNAVAILABLE" ? "UNAVAILABLE" : "UNKNOWN");
  const natsRaw = health?.nats_status ?? (apiState === "UNAVAILABLE" ? "UNAVAILABLE" : "UNKNOWN");
  const ingRaw = health?.ingestor_status ?? (apiState === "UNAVAILABLE" ? "UNAVAILABLE" : "UNKNOWN");
  const liveCorsRaw = stations?.live_cors_ingestion_status;

  const ingestionState: SystemState =
    classifySubsystemStatus(liveCorsRaw) === "BLOCKED"
      ? "BLOCKED"
      : classifySubsystemStatus(ingRaw);

  const correctionState: SystemState = !engine
    ? apiState === "UNAVAILABLE"
      ? "UNAVAILABLE"
      : "UNKNOWN"
    : !engine.operational_vrs_permitted || engine.active_blockers.length > 0
      ? "BLOCKED"
      : "DEGRADED";

  const frameHealthRaw = diag?.caster_health?.RTCM_FRAME_HEALTH;
  const rtcmState: SystemState = !rtcm
    ? apiState === "UNAVAILABLE"
      ? "UNAVAILABLE"
      : "UNKNOWN"
    : (caster?.crc_failures ?? 0) > 0
      ? "DEGRADED"
      : frameHealthRaw === "VALID_TRANSPORT_FRAMES"
        ? "HEALTHY"
        : "DEGRADED";

  const casterRaw =
    caster?.caster_status ??
    health?.caster_status ??
    (apiState === "UNAVAILABLE" ? "UNAVAILABLE" : "UNKNOWN");

  return [
    {
      id: "api",
      name: "API Control Plane",
      state: apiState,
      rawToken: health?.process_health
        ? `${health.process_health} · ${snapshot.endpointSuccessCount}/${snapshot.endpointTotalCount}`
        : apiState,
      source: "/health · /api/v1/health/summary",
      detail:
        apiState === "HEALTHY"
          ? `Loopback read-only · median ${formatLatencyMs(snapshot.medianApiLatencyMs)}`
          : apiState === "UNAVAILABLE"
            ? `Unreachable at ${snapshot.apiBaseUrl}`
            : "Control-plane reachability only (not GNSS health)",
    },
    {
      id: "postgres",
      name: "PostgreSQL / PostGIS",
      state: classifySubsystemStatus(dbRaw),
      rawToken: dbRaw,
      source: "health.database_status",
      detail:
        dbRaw === "UNKNOWN"
          ? "Not actively probed in standalone API mode"
          : `Reported state: ${dbRaw}`,
    },
    {
      id: "nats",
      name: "NATS JetStream",
      state: classifySubsystemStatus(natsRaw),
      rawToken: natsRaw,
      source: "health.nats_status",
      detail: health?.event_bus_stats
        ? `In-process bus: ${health.event_bus_stats.published_total} pub / ${health.event_bus_stats.retained} ret`
        : "Not actively probed; in-process event bus detached",
    },
    {
      id: "redis",
      name: "Redis Cache",
      state: "UNKNOWN",
      rawToken: "NOT MONITORED",
      source: "No API endpoint",
      detail: "Not exposed by /api/v1/health/summary; health never inferred",
    },
    {
      id: "ingestion",
      name: "GNSS Ingestion",
      state: ingestionState,
      rawToken: liveCorsRaw ? "STAGE B BLOCKED" : ingRaw,
      source: "ingestor_status · live_cors",
      detail: `Ingestor: ${ingRaw} · External CORS unauthorized`,
    },
    {
      id: "station_monitor",
      name: "Station Monitoring",
      state: "UNAVAILABLE",
      rawToken: "NO LIVE DAEMON",
      source: "services/station-monitor",
      detail: "Archive B-04 provenance only; no live epoch QC daemon",
    },
    {
      id: "correction",
      name: "Correction Processing",
      state: correctionState,
      rawToken: engine
        ? `POLICY ${engine.decision_policy_version} · ${engine.phase6_operational_spatial_default}`
        : "UNKNOWN",
      source: "/correction/engine/status",
      detail: engine
        ? `Op VRS: ${engine.phase7_operational_vrs_mode} · ${engine.active_blockers.length} blockers`
        : "Correction engine policy unavailable",
    },
    {
      id: "rtcm",
      name: "RTCM Services",
      state: rtcmState,
      rawToken: formatValue(
        readiness?.gates?.phase11_rtcm_registry_max_status ?? frameHealthRaw,
        "UNKNOWN",
      ),
      source: "/correction/rtcm/stats",
      detail: rtcm
        ? `${rtcm.message_families.length} families · ${rtcm.counters.frames_encoded_total} enc · ${formatValue(caster?.crc_failures, "0")} CRC fails`
        : "RTCM stats unavailable",
    },
    {
      id: "ntrip",
      name: "NTRIP Caster",
      state: classifySubsystemStatus(casterRaw),
      rawToken: casterRaw,
      source: "/caster/status",
      detail: caster?.attached
        ? `${caster.listen_host ?? "127.0.0.1"}:${caster.listen_port ?? "?"} · ${caster.active_clients ?? 0} clients`
        : "127.0.0.1 loopback only · caster instance detached",
    },
  ];
}

export function SubsystemHealthMatrix({ snapshot }: { snapshot: TelemetrySnapshot }) {
  const items = useMemo(() => buildNineSubsystemMatrix(snapshot), [snapshot]);

  return (
    <Panel
      indexTag="03"
      title="System Health Matrix (9 Subsystems)"
      subtitle="Strict subsystem isolation — API reachability never implies database, ingestion, or GNSS operational health"
      headingId="sec-system-health"
      flush
      actions={
        <span className="mc-header-meta mc-mono">
          SCIENTIFIC VALIDITY: {formatValue(snapshot.health.data?.scientific_validity, "NOT_ASSESSED")}
        </span>
      }
    >
      <div className="mc-scada-matrix" role="list" aria-label="Subsystem health matrix">
        {items.map((item) => (
          <div
            key={item.id}
            className={`mc-scada-cell mc-scada-cell--${item.state.toLowerCase()}`}
            role="listitem"
          >
            <div className="mc-scada-cell-head">
              <span className="mc-scada-name">{item.name}</span>
              <StatusBadge state={item.state} />
            </div>
            <div className="mc-scada-token mc-mono">{item.rawToken}</div>
            <div className="mc-scada-meta">
              <span className="mc-scada-detail">{item.detail}</span>
              <span className="mc-scada-source mc-mono">{item.source}</span>
            </div>
          </div>
        ))}
      </div>
    </Panel>
  );
}
