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

  // Infrastructure rows are sourced from the live /infrastructure/status
  // probes. The health-summary database/nats/ingestor fields are never
  // probed by that endpoint and are not used as evidence here.
  const probes = snapshot.infrastructure?.data?.probes ?? [];
  const probeByName = new Map(probes.map((p) => [p.name, p]));
  const probeOf = (name: string) => probeByName.get(name) ?? null;
  const probeState = (name: string): SystemState => {
    const probe = probeOf(name);
    if (!probe) return "UNKNOWN";
    if (probe.status === "CONNECTED") return "HEALTHY";
    if (probe.status === "NOT_CONFIGURED") return "UNKNOWN";
    return classifySubsystemStatus(probe.status);
  };
  const probeDetail = (name: string, fallback: string): string => {
    const probe = probeOf(name);
    if (!probe) return fallback;
    const latency =
      probe.latency_ms === null ? "" : ` · ${formatLatencyMs(probe.latency_ms)}`;
    return `${probe.detail}${latency}`;
  };
  const ingProbe = probeOf("gnss-ingestor");
  const ingRaw = ingProbe?.status ?? "NOT PROBED";
  const liveCorsRaw = stations?.live_cors_ingestion_status;
  const stationsHealth = snapshot.stationsHealth?.data ?? null;
  const stationsHealthLive = stationsHealth
    ? stationsHealth.stations.filter((s) => s.live_stream_connected).length
    : null;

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
      state: probeState("postgresql"),
      rawToken: probeOf("postgresql")?.status ?? "NOT PROBED",
      source: "/infrastructure/status probe",
      detail: probeDetail("postgresql", "Infrastructure probe unavailable; health never inferred"),
    },
    {
      id: "nats",
      name: "NATS JetStream",
      state: probeState("nats"),
      rawToken: probeOf("nats")?.status ?? "NOT PROBED",
      source: "/infrastructure/status probe",
      detail: health?.event_bus_stats
        ? `${probeDetail("nats", "Infrastructure probe unavailable")} · in-process bus: ${health.event_bus_stats.published_total} pub / ${health.event_bus_stats.retained} ret`
        : probeDetail("nats", "Infrastructure probe unavailable; health never inferred"),
    },
    {
      id: "redis",
      name: "Redis Cache",
      state: probeState("redis"),
      rawToken: probeOf("redis")?.status ?? "NOT PROBED",
      source: "/infrastructure/status probe",
      detail: probeDetail("redis", "Infrastructure probe unavailable; health never inferred"),
    },
    {
      id: "ingestion",
      name: "GNSS Ingestion",
      state: ingestionState,
      rawToken: liveCorsRaw ? "STAGE B BLOCKED" : ingRaw,
      source: "/infrastructure/status gnss-ingestor probe · live_cors",
      detail: `Ingestor probe: ${ingRaw} · External CORS unauthorized`,
    },
    {
      id: "station_monitor",
      name: "Station Monitoring",
      state: stationsHealth ? (stationsHealthLive && stationsHealthLive > 0 ? "DEGRADED" : "UNAVAILABLE") : "UNAVAILABLE",
      rawToken: stationsHealth ? "NO LIVE FEED" : "NO LIVE DAEMON",
      source: "/stations/health",
      detail: stationsHealth
        ? `${stationsHealth.count} catalogue stations · ${stationsHealthLive ?? 0} live-connected · last-seen/freshness unavailable`
        : "Archive B-04 provenance only; no live epoch QC daemon",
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
