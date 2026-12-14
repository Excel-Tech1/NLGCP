"use client";

/**
 * Capability overview (MC-03/MC-04): governance classifications sourced from
 * the scientific-readiness ledger (GET /api/v1/readiness/scientific), so the
 * table tracks the backend gate ledger rather than hardcoded copy where a
 * gate exists. FKP/MAC have no gate/backend: labelled not implemented.
 */

import type { ScientificReadinessResponse } from "../../lib/api/types";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";
import type { SystemState } from "../../lib/api/types";

export interface CapabilityOverviewPanelProps {
  readiness: ScientificReadinessResponse | null;
}

interface CapabilityRow {
  capability: string;
  status: string;
  state: SystemState;
  evidence: string;
}

export function CapabilityOverviewPanel({ readiness }: CapabilityOverviewPanelProps) {
  const gates = readiness?.gates ?? {};
  const rows: CapabilityRow[] = [
    {
      capability: "Historical GNSS archives",
      status: "AVAILABLE",
      state: "HEALTHY",
      evidence: "Archive catalogue (B-00 datasets)",
    },
    {
      capability: "Multi-GNSS research processing",
      status: gates.fixed_vrs_synthesis ? "VERIFIED RESEARCH" : "UNAVAILABLE",
      state: gates.fixed_vrs_synthesis ? "HEALTHY" : "UNKNOWN",
      evidence: "Phase 14E (56 runs, 0 false-fix escapes)",
    },
    {
      capability: "RTCM generation",
      status: gates.phase11_rtcm_registry_max_status ?? "UNAVAILABLE",
      state: gates.phase11_rtcm_registry_max_status ? "DEGRADED" : "UNKNOWN",
      evidence: "RTCM registry + independent decoders",
    },
    {
      capability: "NTRIP loopback",
      status: gates.phase12_network_boundary ?? "UNAVAILABLE",
      state: gates.phase12_network_boundary ? "HEALTHY" : "UNKNOWN",
      evidence: "Loopback test evidence (127.0.0.1 only)",
    },
    {
      capability: "Live CORS ingestion",
      status: gates.phase10_live_cors_ingestion ?? "UNAVAILABLE",
      state: "BLOCKED",
      evidence: "No authorised live credentials",
    },
    {
      capability: "Production Network RTK engine",
      status: "IN DEVELOPMENT",
      state: "DEGRADED",
      evidence: "services/nrtk-engine is a Phase 1 health shell; research code in Python packages",
    },
    {
      capability: "Operational VRS",
      status: gates.phase7_operational_vrs_mode ?? "UNAVAILABLE",
      state: "BLOCKED",
      evidence: "Geometry-only; experimental Fixed-VRS is research-only",
    },
    { capability: "FKP", status: "COMING SOON", state: "UNKNOWN", evidence: "Not implemented" },
    { capability: "MAC", status: "COMING SOON", state: "UNKNOWN", evidence: "Not implemented" },
    {
      capability: "Physical rover validation",
      status: gates.phase16_field_receiver_validation ?? "UNAVAILABLE",
      state: "BLOCKED",
      evidence: "No completed field validation (hardware blocked)",
    },
    {
      capability: "Public correction service",
      status: "RESTRICTED",
      state: "BLOCKED",
      evidence: "Deployment not approved; operational approval FORBIDDEN",
    },
  ];

  return (
    <Panel
      indexTag="MC-03"
      title="Capability Overview"
      subtitle="Implemented vs. validated vs. operational — sourced from the readiness gate ledger where available"
      headingId="sec-capabilities"
    >
      <div className="mc-table-wrap">
        <table className="mc-table mc-table--dense">
          <caption className="mc-sr-only">NLGCP capability status and evidence</caption>
          <thead>
            <tr>
              <th scope="col">Capability</th>
              <th scope="col">Status</th>
              <th scope="col">Evidence</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.capability}>
                <td>{r.capability}</td>
                <td><StatusBadge state={r.state} label={r.status} /></td>
                <td>{r.evidence}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
