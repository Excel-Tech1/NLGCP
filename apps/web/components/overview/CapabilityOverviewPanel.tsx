"use client";

/**
 * Capability overview (MC-03/MC-04): governance classifications sourced from
 * the scientific-readiness ledger (GET /api/v1/readiness/scientific), so the
 * table tracks the backend gate ledger rather than hardcoded copy where a
 * gate exists. FKP/MAC have no gate/backend: labelled not implemented.
 */

import { classifyRtcmFamilyState, classifySubsystemStatus } from "../../lib/api/status";
import type {
  CasterStatusResponse,
  ScientificReadinessResponse,
} from "../../lib/api/types";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";
import type { SystemState } from "../../lib/api/types";

export interface CapabilityOverviewPanelProps {
  readiness: ScientificReadinessResponse | null;
  /** Live caster payload; without it the NTRIP row must not claim health. */
  casterStatus?: CasterStatusResponse | null;
  /** Verified replay dataset count when the replay endpoint has responded. */
  archiveDatasetCount?: number | null;
}

interface CapabilityRow {
  capability: string;
  status: string;
  state: SystemState;
  evidence: string;
}

export function CapabilityOverviewPanel({
  readiness,
  casterStatus,
  archiveDatasetCount,
}: CapabilityOverviewPanelProps) {
  const gates = readiness?.gates ?? {};
  const liveCorsGate = gates.phase10_live_cors_ingestion;
  const rows: CapabilityRow[] = [
    {
      capability: "Historical GNSS archives",
      status:
        archiveDatasetCount === null || archiveDatasetCount === undefined
          ? "UNAVAILABLE"
          : archiveDatasetCount > 0
            ? "AVAILABLE"
            : "EMPTY",
      state:
        archiveDatasetCount === null || archiveDatasetCount === undefined
          ? "UNKNOWN"
          : archiveDatasetCount > 0
            ? "HEALTHY"
            : "DEGRADED",
      evidence: "Archive catalogue (B-00 datasets) via replay endpoint",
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
      state: classifyRtcmFamilyState(gates.phase11_rtcm_registry_max_status).state,
      evidence: "RTCM registry + independent decoders",
    },
    {
      capability: "NTRIP loopback",
      status: casterStatus
        ? casterStatus.attached
          ? (gates.phase12_network_boundary ?? casterStatus.caster_status)
          : "CASTER DETACHED"
        : "UNAVAILABLE",
      state: casterStatus
        ? casterStatus.attached
          ? classifySubsystemStatus(casterStatus.caster_status)
          : "UNAVAILABLE"
        : "UNKNOWN",
      evidence: "Loopback only (127.0.0.1); live caster state, not ledger alone",
    },
    {
      capability: "Live CORS ingestion",
      status: liveCorsGate ?? "UNAVAILABLE",
      state: liveCorsGate ? classifySubsystemStatus(liveCorsGate) : "UNKNOWN",
      evidence: liveCorsGate
        ? "No authorised live credentials (readiness ledger)"
        : "Readiness ledger unavailable",
    },
    {
      capability: "Production Network RTK engine",
      status: "IN DEVELOPMENT",
      state: "DEGRADED",
      evidence: "Python network_engine research/lab layer (WS5); C++ services/nrtk-engine is a STUB",
    },
    {
      capability: "Operational VRS",
      status: gates.phase7_operational_vrs_mode ?? "UNAVAILABLE",
      state: gates.phase7_operational_vrs_mode ? "BLOCKED" : "UNKNOWN",
      evidence: "Geometry-only; experimental Fixed-VRS is research-only",
    },
    { capability: "FKP", status: "NOT IMPLEMENTED", state: "UNKNOWN", evidence: "Not implemented" },
    { capability: "MAC", status: "NOT IMPLEMENTED", state: "UNKNOWN", evidence: "No backend component" },
    {
      capability: "Physical rover validation",
      status: gates.phase16_field_receiver_validation ?? "UNAVAILABLE",
      state: gates.phase16_field_receiver_validation
        ? classifySubsystemStatus(gates.phase16_field_receiver_validation)
        : "UNKNOWN",
      evidence: "No completed field validation (hardware blocked)",
    },
    {
      capability: "Public correction service",
      status: readiness ? "RESTRICTED" : "UNAVAILABLE",
      state: readiness ? "BLOCKED" : "UNKNOWN",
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
