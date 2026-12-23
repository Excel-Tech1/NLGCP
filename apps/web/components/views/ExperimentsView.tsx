"use client";

/** Experiment Centre: B-00 research-archive catalogue (read-only). */

import { API_ENDPOINTS } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import type { ExperimentRecord, ExperimentsResponse, Phase14eStatusResponse } from "../../lib/api/types";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";

const columns: Array<DataTableColumn<ExperimentRecord>> = [
  { key: "id", header: "Experiment", mono: true, sortValue: (r) => r.experiment_id ?? "", render: (r) => <code>{r.experiment_id ?? "UNAVAILABLE"}</code> },
  { key: "title", header: "Title", sortValue: (r) => r.title ?? "", render: (r) => r.title ?? "UNAVAILABLE" },
  { key: "milestone", header: "Milestone", mono: true, render: (r) => r.milestone ?? "UNAVAILABLE" },
  { key: "status", header: "Status", mono: true, render: (r) => r.status ?? "UNAVAILABLE" },
  { key: "datasets", header: "Datasets", mono: true, render: (r) => r.datasets.join(", ") || "UNAVAILABLE" },
  { key: "validation", header: "Highest validation", mono: true, render: (r) => r.validation_highest_level ?? "UNAVAILABLE" },
];

export function ExperimentsView() {
  const { result, loading, refresh } = useEndpoint<ExperimentsResponse>(API_ENDPOINTS.experiments);
  const phase14e = useEndpoint<Phase14eStatusResponse>(API_ENDPOINTS.phase14eStatus);
  const experiments = result?.data?.experiments ?? [];

  return (
    <>
      <AlertNotice
        tone="info"
        title="RESEARCH ARCHIVE — READ-ONLY CATALOGUE"
        message="Experiment records are the B-00 provenance archive. Synthetic fixtures are labelled synthetic; protected historical results are never overwritten. Operational approval remains FORBIDDEN."
      />
      {!loading && !result?.ok ? (
        <AlertNotice tone="critical" title="EXPERIMENT CATALOGUE UNAVAILABLE" message={`${result?.errorMessage ?? "Request failed"} (${API_ENDPOINTS.experiments})`} action={<button type="button" className="mc-btn mc-btn--compact" onClick={refresh}>Retry</button>} />
      ) : null}
      <Panel title="Phase 14E Multi-GNSS Validation" subtitle="56 full-24-hour runs on archived Nigerian data — limitations retained" indexTag="E-00">
        <KeyValueGrid items={[
          { key: "status", label: "Status", value: phase14e.result?.data?.status ?? "UNAVAILABLE" },
          { key: "run", label: "Run ID", value: phase14e.result?.data?.run_id ?? "UNAVAILABLE", mono: true },
          { key: "constellations", label: "Constellations", value: phase14e.result?.data?.constellations_active.join(", ") || "UNAVAILABLE" },
          { key: "physical", label: "Physical receiver validation", value: phase14e.result?.data?.physical_receiver_validation ?? "UNAVAILABLE" },
        ]} />
        <p className="mc-panel-subtitle">
          Limitations (unchanged from the closure record): single-day empirical sampling per
          baseline; no generalisable seasonal statistics; no short-baseline (&lt;50 km) control;
          no PAR comparison; no WAN latency/loss measurement (loopback only); no physical rover
          validation; no live CORS. Reported accuracy is descriptive single-day evidence, not an
          operational accuracy claim.
        </p>
      </Panel>

      <Panel title="Experiment Catalogue" subtitle={result?.data ? `${result.data.count} archived experiments` : "Loading from control plane…"} indexTag="E-01" actions={<button type="button" className="mc-btn mc-btn--compact" onClick={refresh}>Refresh</button>}>
        <DataTable caption="Research archive experiments" columns={columns} rows={experiments} rowKey={(r) => r.experiment_id ?? r.title ?? "row"} loading={loading} emptyMessage="UNAVAILABLE — no experiments reported" />
      </Panel>
    </>
  );
}
