"use client";

/** Security & Governance (MC-07): register as-recorded + deployment restrictions. */

import { useState } from "react";
import { API_ENDPOINTS } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import { classifySubsystemStatus } from "../../lib/api/status";
import type { SecurityFindingRecord, SecurityFindingsResponse } from "../../lib/api/types";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

const SEVERITIES = ["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"] as const;

export function SecurityView() {
  const findings = useEndpoint<SecurityFindingsResponse>(API_ENDPOINTS.securityFindings);
  const { snapshot } = useTelemetry();
  const [severity, setSeverity] = useState<(typeof SEVERITIES)[number]>("ALL");
  const rows = (findings.result?.data?.findings ?? []).filter(
    (f) => severity === "ALL" || f.severity === severity,
  );

  const columns: Array<DataTableColumn<SecurityFindingRecord>> = [
    { key: "id", header: "Finding", mono: true, sortValue: (r) => r.security_id ?? "", render: (r) => <code>{r.security_id ?? "UNAVAILABLE"}</code> },
    { key: "severity", header: "Severity", mono: true, status: (r) => classifySubsystemStatus(r.severity === "CRITICAL" || r.severity === "HIGH" ? "BLOCKED" : r.severity === "MEDIUM" ? "DEGRADED" : "UNKNOWN"), render: (r) => r.severity ?? "UNAVAILABLE" },
    { key: "status", header: "Status", mono: true, render: (r) => <StatusBadge state={r.status === "OPEN" ? "BLOCKED" : classifySubsystemStatus(r.status)} label={r.status ?? "UNAVAILABLE"} /> },
    { key: "area", header: "Area", render: (r) => r.area ?? "UNAVAILABLE" },
    { key: "summary", header: "Summary", render: (r) => r.summary ?? "UNAVAILABLE" },
    { key: "mitigation", header: "Current lab mitigation", render: (r) => r.current_lab_mitigation ?? "UNAVAILABLE" },
  ];

  return (
    <>
      <AlertNotice
        tone="blocked"
        title="OPERATIONAL APPROVAL: FORBIDDEN"
        message="Operational approval: NOT GRANTED. Findings are reproduced exactly as recorded in the security register; Mission Control never closes, downgrades, or modifies a finding. SEC-14 retains its verified lab-control status."
      />
      {!findings.loading && !findings.result?.ok ? (
        <AlertNotice tone="critical" title="SECURITY REGISTER UNAVAILABLE" message={findings.result?.errorMessage ?? "Request failed"} action={<button type="button" className="mc-btn mc-btn--compact" onClick={findings.refresh}>Retry</button>} />
      ) : null}
      <Panel title="Governance Status" subtitle="Deployment restrictions in force" indexTag="S-01">
        <KeyValueGrid items={[
          { key: "approval", label: "Operational approval", value: "FORBIDDEN — NOT GRANTED" },
          { key: "boundary", label: "Network boundary", value: "127.0.0.1 LOOPBACK ONLY", mono: true },
          { key: "auth", label: "Control-plane auth", value: "READ-ONLY · NO AUTH (LAB)" },
          { key: "open", label: "Open findings", value: findings.result?.data ? `${findings.result.data.open_count} / ${findings.result.data.count}` : "UNAVAILABLE", mono: true },
          { key: "audit", label: "Register audit date", value: findings.result?.data?.audit_date ?? "UNAVAILABLE", mono: true },
          { key: "diag", label: "Diagnostics summary", value: snapshot.diagnostics.data ? `${snapshot.diagnostics.data.security_findings_summary.open} open` : "UNAVAILABLE", mono: true },
        ]} />
      </Panel>
      <Panel title="Security Findings Register" subtitle="As recorded — severity filter is view-only" indexTag="S-02" actions={
        <span className="mc-filter-pills" role="group" aria-label="Severity filter">
          {SEVERITIES.map((s) => (
            <button key={s} type="button" className={`mc-btn mc-btn--compact${severity === s ? " mc-btn--accent" : ""}`} aria-pressed={severity === s} onClick={() => setSeverity(s)}>{s}</button>
          ))}
        </span>
      }>
        <DataTable caption="Security findings register" columns={columns} rows={rows} rowKey={(r) => r.security_id ?? "row"} loading={findings.loading} emptyMessage="UNAVAILABLE — no findings match this filter" />
      </Panel>
    </>
  );
}
