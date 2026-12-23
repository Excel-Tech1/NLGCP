"use client";

import { useMemo } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import { formatUtcTimeShort, formatValue } from "../../lib/format";
import { GnssProcessingPanel } from "../overview/GnssProcessingPanel";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

interface ReadinessGateRow {
  gateKey: string;
  gateLabel: string;
  rawStatus: string;
}

function formatGateLabel(key: string): string {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function CorrectionsView() {
  const { snapshot, apiState, isInitialLoading } = useTelemetry();
  const engine = snapshot.engine.data;
  const readiness = snapshot.readiness.data;
  const stations = snapshot.stations.data;
  const gates = useMemo(() => readiness?.gates ?? {}, [readiness]);

  const gateRows = useMemo<ReadonlyArray<ReadinessGateRow>>(
    () =>
      Object.entries(gates).map(([gateKey, rawStatus]) => ({
        gateKey,
        gateLabel: formatGateLabel(gateKey),
        rawStatus,
      })),
    [gates],
  );

  const gateColumns = useMemo<ReadonlyArray<DataTableColumn<ReadinessGateRow>>>(
    () => [
      {
        key: "gate",
        header: "Scientific Readiness Gate",
        sortValue: (r) => r.gateKey,
        render: (r) => (
          <div>
            <div>{r.gateLabel}</div>
            <div className="mc-panel-subtitle mc-mono">{r.gateKey}</div>
          </div>
        ),
      },
      {
        key: "state",
        header: "Status",
        sortValue: (r) => r.rawStatus,
        render: (r) => (
          <StatusBadge state={classifySubsystemStatus(r.rawStatus)} label={r.rawStatus} />
        ),
      },
      {
        key: "op_effect",
        header: "Operational Effect",
        mono: true,
        render: () => <span className="mc-text-muted">NON-OPERATIONAL</span>,
      },
    ],
    [],
  );

  const blockers = engine?.active_blockers ?? [];
  const liveCorsGate = stations?.live_cors_ingestion_status ?? "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS";
  const fixedVrsGate = gates.fixed_vrs_synthesis ?? "RESEARCH_ONLY";
  const b05CausalGate = gates.b05_causal_atmosphere ?? "RESEARCH_ONLY";
  const autoVrsGate = gates.phase8_automatic_vrs ?? "BLOCKED";

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`Correction engine policy unreachable at ${snapshot.apiBaseUrl}/api/v1/correction/engine/status`}
          message="Displaying fail-closed policy invariants only. No operational correction status is inferred."
        />
      ) : null}

      {/* Top Policy & Fail-Closed Governance Instrument Strip */}
      <section className="mc-telemetry-bar mc-telemetry-bar--5" aria-label="Correction engine policy summary">
        <div className="mc-telemetry-cell mc-telemetry-cell--healthy">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Policy Version</span>
            <span className="mc-led mc-led--healthy" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {formatValue(engine?.decision_policy_version, "v1.0")}
          </div>
          <div className="mc-telemetry-meta">Fail-closed decision contract</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Op Spatial Default</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {formatValue(engine?.phase6_operational_spatial_default, "ZERO")}
          </div>
          <div className="mc-telemetry-meta">BEST = ZERO (atmos disabled)</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Operational VRS</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY")}
          </div>
          <div className="mc-telemetry-meta">
            Permitted: {engine ? String(engine.operational_vrs_permitted).toUpperCase() : "FALSE"}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--degraded">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Active Blockers</span>
            <span className="mc-led mc-led--degraded" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {engine ? String(blockers.length) : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Fail-closed admission gates</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Operational Class</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {formatValue(engine?.operational_classification_policy, "FORBIDDEN")}
          </div>
          <div className="mc-telemetry-meta">OPERATIONAL APPROVAL: FORBIDDEN</div>
        </div>
      </section>

      <AlertNotice
        tone="blocked"
        title="OPERATIONAL APPROVAL: FORBIDDEN — Operational vs. Experimental Separation Enforced"
        message={
          readiness?.notice ??
          "Operational atmospheric interpolation defaults to BEST = ZERO and Operational VRS is locked to VRS_GEOMETRY_ONLY. Experimental Fixed-VRS and Causal B-05 VRS remain offline research-only and are never operational."
        }
      />

      {/* Operational Pathways vs. Experimental Research-Only Pathways */}
      <div className="mc-grid-2">
        <Panel
          indexTag="CE-01"
          title="Operational Correction Pathways (Fail-Closed)"
          subtitle="Single-Base RTK · Network RTK (NRTK) · Operational VRS (VRS_GEOMETRY_ONLY)"
          headingId="corrections-operational"
          actions={<StatusBadge state="BLOCKED" label="OPERATIONAL: BLOCKED" />}
          footer={
            <span>
              Live observation processing loops are not attached. All operational correction
              outputs default fail-closed to <code>ZERO</code> / <code>VRS_GEOMETRY_ONLY</code>.
            </span>
          }
        >
          <div className="mc-pathway-list">
            <article className="mc-pathway-item mc-pathway-item--blocked">
              <div className="mc-pathway-head">
                <h3 className="mc-pathway-title mc-mono">1. Single-Base RTK</h3>
                <div className="mc-pathway-badges">
                  <StatusBadge state="BLOCKED" label="LIVE BLOCKED" />
                  <ProvenanceBadge provenance="VERIFIED_ARCHIVE" label="B-04 ARCHIVE ONLY" />
                </div>
              </div>
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">PROCESSING STATUS</span>
                  <span className="mc-readout-val mc-mono">BLOCKED (no live base stream)</span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">CORRECTION AVAILABILITY</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">NOT AVAILABLE (LIVE)</span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">SUPPORTED OBSERVATIONS</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (offline archive validated only)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">DECISION OUTCOME</span>
                  <span className="mc-readout-val">
                    Policy {formatValue(engine?.decision_policy_version, "v1.0")} fallback baseline;
                    blocked by <code>{liveCorsGate}</code>.
                  </span>
                </div>
              </div>
            </article>

            <article className="mc-pathway-item mc-pathway-item--blocked">
              <div className="mc-pathway-head">
                <h3 className="mc-pathway-title mc-mono">2. Network RTK (NRTK)</h3>
                <div className="mc-pathway-badges">
                  <StatusBadge state="BLOCKED" label="NON-OPERATIONAL" />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="BEST = ZERO" />
                </div>
              </div>
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">PROCESSING STATUS</span>
                  <span className="mc-readout-val mc-mono">
                    OPERATIONAL SPATIAL DEFAULT ={" "}
                    {formatValue(engine?.phase6_operational_spatial_default, "ZERO")}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">CORRECTION AVAILABILITY</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (spatial atmos disabled)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">SUPPORTED OBSERVATIONS</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (multi-station live epoch stream absent)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">FAIL-CLOSED REASON</span>
                  <span className="mc-readout-val">
                    Phase 6 policy locks operational atmospheric interpolation to{" "}
                    <code>BEST = ZERO</code>; no live NRTK network active.
                  </span>
                </div>
              </div>
            </article>

            <article className="mc-pathway-item mc-pathway-item--blocked">
              <div className="mc-pathway-head">
                <h3 className="mc-pathway-title mc-mono">3. Operational VRS</h3>
                <div className="mc-pathway-badges">
                  <StatusBadge
                    state={classifySubsystemStatus(autoVrsGate)}
                    label={autoVrsGate}
                  />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="VRS_GEOMETRY_ONLY" />
                </div>
              </div>
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">POLICY MODE</span>
                  <span className="mc-readout-val mc-mono">
                    {formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY")} ·
                    permitted={engine ? String(engine.operational_vrs_permitted) : "false"}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">CORRECTION AVAILABILITY</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    BLOCKED (automatic operational VRS forbidden)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">SUPPORTED OBSERVATIONS</span>
                  <span className="mc-readout-val mc-mono">
                    GEOMETRY ONLY (no operational atmospheric synthesis)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">FAIL-CLOSED BLOCKERS</span>
                  <span className="mc-readout-val mc-mono">
                    {blockers.length > 0 ? blockers.join(" · ") : "NOT AVAILABLE"}
                  </span>
                </div>
              </div>
            </article>
          </div>
        </Panel>

        <Panel
          indexTag="CE-02"
          title="Experimental Research Pathways (Non-Operational)"
          subtitle="Experimental Fixed-VRS · Causal B-05 VRS — strictly offline/research, never operational"
          headingId="corrections-experimental"
          actions={<ProvenanceBadge provenance="RESEARCH_ONLY" label="RESEARCH ONLY · NOT OPERATIONAL" />}
          footer={
            <span>
              Experimental models are isolated from operational promotion under{" "}
              <code>OPERATIONAL APPROVAL: FORBIDDEN</code> and require Phase 16 field validation.
            </span>
          }
        >
          <div className="mc-pathway-list">
            <article className="mc-pathway-item mc-pathway-item--research">
              <div className="mc-pathway-head">
                <h3 className="mc-pathway-title mc-mono">4. Experimental Fixed-VRS</h3>
                <div className="mc-pathway-badges">
                  <StatusBadge
                    state={classifySubsystemStatus(fixedVrsGate)}
                    label={fixedVrsGate}
                  />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="NOT OPERATIONAL" />
                </div>
              </div>
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">CLASSIFICATION</span>
                  <span className="mc-readout-val mc-mono">
                    EXPERIMENTAL / RESEARCH ONLY (NON-OPERATIONAL)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">DATA PROVENANCE</span>
                  <span className="mc-readout-val">
                    Recorded offline B-04 / B-05 archive replay &amp; loopback lab tests only
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">LIVE AVAILABILITY</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (offline research artifact only)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">EXPERIMENTAL RESTRICTION</span>
                  <span className="mc-readout-val">
                    Must never be promoted to operational service; field commercial receiver
                    validation remains{" "}
                    <code>{formatValue(gates.phase16_field_receiver_validation, "BLOCKED")}</code>.
                  </span>
                </div>
              </div>
            </article>

            <article className="mc-pathway-item mc-pathway-item--research">
              <div className="mc-pathway-head">
                <h3 className="mc-pathway-title mc-mono">5. Causal B-05 VRS</h3>
                <div className="mc-pathway-badges">
                  <StatusBadge
                    state={classifySubsystemStatus(b05CausalGate)}
                    label={b05CausalGate}
                  />
                  <ProvenanceBadge provenance="RESEARCH_ONLY" label="OFFLINE RESEARCH ONLY" />
                </div>
              </div>
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">INTERIOR CANDIDATE</span>
                  <span className="mc-readout-val mc-mono">
                    {formatValue(
                      engine?.phase6_experimental_interior_candidate,
                      "ipp_idw2_causal_and_offline_research_only",
                    )}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">DATA PROVENANCE</span>
                  <span className="mc-readout-val">
                    Causal offline ionospheric/tropospheric archive experiment (B-05)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">OPERATIONAL PROMOTION</span>
                  <span className="mc-readout-val mc-mono">
                    FORBIDDEN (operational spatial default remains BEST = ZERO)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">LIVE OBSERVATION FEED</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (Stage B external CORS blocked)
                  </span>
                </div>
              </div>
            </article>
          </div>
        </Panel>
      </div>

      {/* Bottom Split: Policy Contract & Full Scientific Readiness Gates */}
      <div className="mc-grid-2">
        <Panel
          indexTag="CE-03"
          title="Decision Policy & Fail-Closed Blockers"
          subtitle="Direct readout from GET /api/v1/correction/engine/status"
          headingId="corrections-policy"
          actions={
            <span className="mc-header-meta mc-mono">
              UPDATED: {formatUtcTimeShort(engine?.timestamp_utc)}
            </span>
          }
        >
          <KeyValueGrid
            items={[
              {
                key: "policy_ver",
                label: "Decision Policy Version",
                value: formatValue(engine?.decision_policy_version, "UNKNOWN"),
                mono: true,
              },
              {
                key: "spatial_default",
                label: "Phase 6 Operational Spatial Default",
                value: formatValue(engine?.phase6_operational_spatial_default, "ZERO"),
                mono: true,
              },
              {
                key: "interior_candidate",
                label: "Phase 6 Experimental Interior Candidate",
                value: formatValue(engine?.phase6_experimental_interior_candidate, "NOT EXPOSED"),
                mono: true,
              },
              {
                key: "vrs_mode",
                label: "Phase 7 Operational VRS Mode",
                value: formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY"),
                mono: true,
              },
              {
                key: "vrs_permitted",
                label: "Operational VRS Permitted",
                value: engine ? String(engine.operational_vrs_permitted) : "UNKNOWN",
                mono: true,
              },
              {
                key: "op_policy",
                label: "Operational Classification Policy",
                value: (
                  <StatusBadge
                    state="BLOCKED"
                    label={formatValue(engine?.operational_classification_policy, "FORBIDDEN")}
                  />
                ),
              },
              {
                key: "blockers",
                label: "Active Fail-Closed Blockers",
                value:
                  blockers.length > 0 ? (
                    <div className="mc-epoch-tags">
                      {blockers.map((b) => (
                        <StatusBadge key={b} state="BLOCKED" label={b} />
                      ))}
                    </div>
                  ) : (
                    "NOT AVAILABLE"
                  ),
              },
            ]}
          />
        </Panel>

        <Panel
          indexTag="CE-04"
          title="Scientific Readiness Gates Ledger"
          subtitle="Authoritative non-operational gate inventory from GET /api/v1/readiness/scientific"
          headingId="corrections-readiness-gates"
          actions={
            <span className="mc-header-meta mc-mono">
              {gateRows.length} GATES · CLASS:{" "}
              {formatValue(readiness?.operational_classification, "FORBIDDEN")}
            </span>
          }
        >
          <DataTable
            caption="Scientific readiness gate ledger"
            columns={gateColumns}
            rows={gateRows}
            rowKey={(r) => r.gateKey}
            loading={isInitialLoading}
            errorMessage={snapshot.readiness.errorMessage}
            emptyMessage="NOT AVAILABLE"
            defaultSortKey="gate"
          />
        </Panel>
      </div>

      <GnssProcessingPanel
        processing={snapshot.processing.data}
        loading={isInitialLoading}
        errorMessage={snapshot.processing.errorMessage}
      />

      <Panel
        indexTag="CE-05"
        title="FKP and MAC — Not Implemented"
        subtitle="Network correction formats beyond experimental VRS"
        headingId="corrections-fkp-mac"
      >
        <div className="mc-grid-2">
          <div>
            <StatusBadge state="UNKNOWN" label="COMING SOON — NOT IMPLEMENTED" />
            <p><strong>FKP</strong> (Flächenkorrekturparameter): not implemented in NLGCP. No FKP parameters are generated or broadcast; no performance values are claimed.</p>
          </div>
          <div>
            <StatusBadge state="UNKNOWN" label="COMING SOON — NOT IMPLEMENTED" />
            <p><strong>MAC</strong> (Master–Auxiliary Concept): not implemented in NLGCP. RTCM generation covers the implemented message families shown in the RTCM Monitor; MAC messages are not produced.</p>
          </div>
        </div>
        <p className="mc-panel-subtitle">
          Detailed views: <a href="/dashboard/rtcm">RTCM Monitor</a> (generated families, CRC) ·{" "}
          <a href="/dashboard/ntrip">NTRIP Management</a> (loopback caster only — no public caster).
        </p>
      </Panel>
    </>
  );
}
