"use client";

/** Architecture Explorer: actual implemented architecture + live infra probes. */

import { useMemo } from "react";
import { API_ENDPOINTS } from "../../lib/api/config";
import type { ArchitectureComponent, ArchitectureResponse, InfrastructureStatusResponse } from "../../lib/api/types";
import { useEndpoint } from "../../lib/api/useEndpoint";
import { classifySubsystemStatus } from "../../lib/api/status";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

const CHAIN = [
  "gnss_constellation", "reference_stations", "gnss_qc", "gnss_processing",
  "atmospheric", "network_rtk", "vrs", "hybrid_decision", "rtcm_generation",
  "rtcm_replay", "ntrip_caster", "software_rover",
] as const;

function maturityState(maturity: string) {
  if (maturity.startsWith("INTEGRATED") || maturity.startsWith("IMPLEMENTED") || maturity.includes("VALIDATED")) return "HEALTHY" as const;
  if (maturity.startsWith("PARTIALLY") || maturity === "EXPERIMENTAL") return "DEGRADED" as const;
  if (maturity === "STUB" || maturity === "NOT_INTEGRATED") return "UNAVAILABLE" as const;
  return "UNKNOWN" as const;
}

export function ArchitectureView() {
  const arch = useEndpoint<ArchitectureResponse>(API_ENDPOINTS.architecture);
  const infra = useEndpoint<InfrastructureStatusResponse>(API_ENDPOINTS.infrastructureStatus);
  const { snapshot } = useTelemetry();
  const data = arch.result?.data;

  const byId = useMemo(() => {
    const map = new Map<string, ArchitectureComponent>();
    for (const c of data?.components ?? []) map.set(c.id, c);
    return map;
  }, [data]);

  const columns: Array<DataTableColumn<ArchitectureComponent>> = [
    { key: "name", header: "Component", sortValue: (r) => r.name, render: (r) => r.name },
    { key: "tech", header: "Technology", render: (r) => r.technology },
    { key: "maturity", header: "Maturity", status: (r) => maturityState(r.maturity), render: (r) => <StatusBadge state={maturityState(r.maturity)} label={r.maturity} /> },
    { key: "validation", header: "Validation", mono: true, render: (r) => r.validation },
    { key: "interface", header: "Interface", mono: true, render: (r) => r.interface },
  ];

  return (
    <>
      <AlertNotice tone="info" title="ACTUAL ARCHITECTURE — AUDITED 2026" message={data?.note ?? "Loading component inventory from the control plane…"} />
      {!arch.loading && !arch.result?.ok ? (
        <AlertNotice tone="critical" title="ARCHITECTURE UNAVAILABLE" message={arch.result?.errorMessage ?? "Request failed"} action={<button type="button" className="mc-btn mc-btn--compact" onClick={arch.refresh}>Retry</button>} />
      ) : null}

      <Panel title="GNSS Data-Flow Chain" subtitle="Satellites → stations → processing → corrections → rover (implemented segments only)" indexTag="A-01">
        <div className="mc-arch-chain" role="img" aria-label="GNSS-to-rover correction chain">
          {CHAIN.map((id, i) => {
            const c = byId.get(id);
            return (
              <span key={id}>
                <span className="mc-arch-node">{c ? c.name : id}</span>
                {i < CHAIN.length - 1 ? <span aria-hidden="true"> → </span> : null}
              </span>
            );
          })}
        </div>
        <p className="mc-panel-subtitle">Control plane (API → Mission Control), PostgreSQL, NATS and Redis support the chain; see the component table for maturity per segment. Security findings: {snapshot.diagnostics.data ? `${snapshot.diagnostics.data.security_findings_summary.open} open / ${snapshot.diagnostics.data.security_findings_summary.total} total` : "UNAVAILABLE"} — full register in Diagnostics.</p>
      </Panel>

      <Panel title="Live Infrastructure Probes" subtitle="Read-only reachability/handshake checks (no credentials returned)" indexTag="A-02" actions={<button type="button" className="mc-btn mc-btn--compact" onClick={infra.refresh}>Refresh</button>}>
        <DataTable
          caption="Infrastructure dependency probes"
          columns={[
            { key: "name", header: "Dependency", mono: true, render: (r) => r.name },
            { key: "status", header: "Status", status: (r) => classifySubsystemStatus(r.status), render: (r) => <StatusBadge state={classifySubsystemStatus(r.status)} label={r.status} /> },
            { key: "detail", header: "Detail", render: (r) => r.detail },
            { key: "latency", header: "Latency (ms)", mono: true, render: (r) => (r.latency_ms === null ? "UNAVAILABLE" : String(r.latency_ms)) },
          ]}
          rows={infra.result?.data?.probes ?? []}
          rowKey={(r) => r.name}
          loading={infra.loading}
          emptyMessage="UNAVAILABLE — infrastructure endpoint not responding"
        />
      </Panel>

      <Panel title="Component Inventory" subtitle="Implemented, partially integrated, experimental and blocked components distinguished" indexTag="A-03">
        <DataTable caption="NLGCP component inventory" columns={columns} rows={data?.components ?? []} rowKey={(r) => r.id} loading={arch.loading} emptyMessage="UNAVAILABLE — architecture endpoint not responding" />
      </Panel>
    </>
  );
}

