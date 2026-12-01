"use client";

import Link from "next/link";
import { classifySubsystemStatus } from "../../lib/api/status";
import type {
  CorrectionEngineStatusResponse,
  ScientificReadinessResponse,
} from "../../lib/api/types";
import { formatValue } from "../../lib/format";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

export interface CorrectionSummaryPanelProps {
  engine: CorrectionEngineStatusResponse | null;
  readiness: ScientificReadinessResponse | null;
}

export function CorrectionSummaryPanel({ engine, readiness }: CorrectionSummaryPanelProps) {
  const gates = readiness?.gates ?? {};

  return (
    <Panel
      indexTag="04"
      title="Correction Service Summary"
      subtitle="Operational vs. experimental service matrix — restrictions enforced fail-closed"
      headingId="sec-corrections"
      actions={
        <>
          <StatusBadge state="BLOCKED" label="OPERATIONAL APPROVAL: FORBIDDEN" />
          <Link href="/dashboard/corrections" className="mc-btn mc-btn--compact">
            Engine
          </Link>
        </>
      }
      footer={
        <span>
          Operational Atmos <code>BEST = {formatValue(engine?.phase6_operational_spatial_default, "ZERO")}</code>{" "}
          · Operational VRS <code>{formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY")}</code>{" "}
          · Experimental Fixed-VRS is research-only and never operational.
        </span>
      }
    >
      <div className="mc-table-wrap">
        <table className="mc-table mc-table--dense">
          <caption className="mc-sr-only">
            Single-Base RTK, Network RTK, and VRS operational status and classification
          </caption>
          <thead>
            <tr>
              <th scope="col">Service</th>
              <th scope="col">Status &amp; Classification</th>
              <th scope="col">Policy Mode / Blocking Condition</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="mc-mono">
                <strong>Single-Base RTK</strong>
              </td>
              <td>
                <div className="mc-cell-stack">
                  <StatusBadge
                    state={engine ? "BLOCKED" : "UNKNOWN"}
                    label={engine ? "LIVE BLOCKED" : "UNKNOWN"}
                  />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="ARCHIVE FALLBACK" />
                </div>
              </td>
              <td>
                Policy <code>{formatValue(engine?.decision_policy_version, "v1.0")}</code> fallback;
                live CORS stream unavailable. Activity: <code>NOT AVAILABLE</code>.
              </td>
            </tr>
            <tr>
              <td className="mc-mono">
                <strong>Network RTK (NRTK)</strong>
              </td>
              <td>
                <div className="mc-cell-stack">
                  <StatusBadge
                    state={engine ? "BLOCKED" : "UNKNOWN"}
                    label={engine ? "NON-OPERATIONAL" : "UNKNOWN"}
                  />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="BEST = ZERO" />
                </div>
              </td>
              <td>
                Op spatial default{" "}
                <code>{formatValue(engine?.phase6_operational_spatial_default, "ZERO")}</code>;
                causal B-05:{" "}
                <code>{formatValue(gates.b05_causal_atmosphere, "RESEARCH ONLY")}</code>.
              </td>
            </tr>
            <tr>
              <td className="mc-mono">
                <strong>Virtual Reference Station (VRS)</strong>
              </td>
              <td>
                <div className="mc-cell-stack">
                  <StatusBadge
                    state={classifySubsystemStatus(gates.phase8_automatic_vrs ?? "BLOCKED")}
                    label={formatValue(gates.phase8_automatic_vrs, "BLOCKED")}
                  />
                  <ProvenanceBadge
                    provenance="RESEARCH_ONLY"
                    label="EXP FIXED-VRS: NOT OPERATIONAL"
                  />
                </div>
              </td>
              <td>
                Op mode{" "}
                <code>{formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY")}</code>
                ; op VRS permitted:{" "}
                <code>{engine ? String(engine.operational_vrs_permitted) : "UNKNOWN"}</code>.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <KeyValueGrid
        items={[
          {
            key: "policy",
            label: "Operational Classification Policy",
            value: formatValue(engine?.operational_classification_policy, "FORBIDDEN"),
            mono: true,
          },
          {
            key: "blockers",
            label: "Active Decision Blockers",
            value: engine?.active_blockers?.join(" · ") || "NOT AVAILABLE",
            mono: true,
          },
          {
            key: "hw_gate",
            label: "Commercial Rover Validation (Phase 16)",
            value: (
              <StatusBadge
                state={classifySubsystemStatus(gates.phase16_field_receiver_validation)}
                label={formatValue(gates.phase16_field_receiver_validation, "UNKNOWN")}
              />
            ),
          },
        ]}
      />
    </Panel>
  );
}
