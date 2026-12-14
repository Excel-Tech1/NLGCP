"use client";

/** GNSS Infrastructure (MC-03): station catalogue status, archives, ingestion. */

import Link from "next/link";
import { useMemo } from "react";
import { API_ENDPOINTS } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import type { DatasetRecord, DatasetsResponse, StationsHealthResponse } from "../../lib/api/types";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";

interface StationRow { station_id: string; classification: string; health: string; epochs: number; frames: string }

export function InfrastructureView() {
  const { snapshot, apiState } = useTelemetry();
  const health = useEndpoint<StationsHealthResponse>(API_ENDPOINTS.stationsHealth);
  const datasets = useEndpoint<DatasetsResponse>(API_ENDPOINTS.datasets);
  const stations = snapshot.stations.data;

  const stationRows = useMemo<StationRow[]>(
    () =>
      (health.result?.data?.stations ?? []).map((s) => ({
        station_id: s.station_id,
        classification: s.classification,
        health: s.health,
        epochs: s.epoch_count,
        frames: s.reference_frames.join(", ") || "UNKNOWN",
      })),
    [health.result],
  );

  const datasetColumns: Array<DataTableColumn<DatasetRecord>> = [
    { key: "id", header: "Dataset", mono: true, sortValue: (r) => r.dataset_id ?? "", render: (r) => <code>{r.dataset_id ?? "UNAVAILABLE"}</code> },
    { key: "name", header: "Name", sortValue: (r) => r.name ?? "", render: (r) => r.name ?? "UNAVAILABLE" },
    { key: "type", header: "Type", mono: true, render: (r) => r.dataset_type ?? "UNAVAILABLE" },
    { key: "class", header: "Classification", mono: true, render: (r) => r.source_classification ?? "UNAVAILABLE" },
    { key: "sha", header: "Integrity SHA-256", mono: true, render: (r) => (r.integrity_sha256 ? `${r.integrity_sha256.slice(0, 16)}…` : "UNAVAILABLE") },
  ];

  return (
    <>
      <AlertNotice
        tone="info"
        title="HISTORICAL ARCHIVE — NOT LIVE INGESTION"
        message="Station positions and observation archives below are historical records. Live ingestion is not yet connected: no station is shown online unless a live feed actually exists."
        action={<span><Link href="/dashboard/stations">Station catalogue →</Link>{" "}<Link href="/dashboard/network">Network map →</Link></span>}
      />
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice tone="critical" title="CONTROL PLANE OFFLINE" message="API unavailable — infrastructure status is shown as unavailable, never fabricated." />
      ) : null}

      <Panel title="Ingestion Monitoring" subtitle="Go ingestor + live-feed boundary" indexTag="I-01">
        <KeyValueGrid items={[
          { key: "live", label: "Live CORS ingestion", value: stations?.live_cors_ingestion_status ?? "UNAVAILABLE" },
          { key: "catalogue", label: "Catalogued stations", value: stations ? String(stations.count) : "UNAVAILABLE", mono: true },
          { key: "connected", label: "Live-connected stations", value: stations ? String(stations.stations.filter((s) => s.live_stream_connected).length) : "UNAVAILABLE", mono: true },
          { key: "ingestor", label: "Ingestor status (health summary)", value: snapshot.health.data?.ingestor_status ?? "UNKNOWN (not probed by health summary)" },
          { key: "freshness", label: "Data freshness", value: "UNAVAILABLE — no live stream" },
        ]} />
        <p className="mc-panel-subtitle">Live ingestion not yet connected. Use the Architecture workspace for the live infrastructure probe (Go ingestor /health).</p>
      </Panel>

      <Panel title="Station Catalogue Health" subtitle="Verified-coordinate provenance epochs; last-seen unavailable without a live feed" indexTag="I-02" actions={<button type="button" className="mc-btn mc-btn--compact" onClick={health.refresh}>Refresh</button>}>
        <DataTable
          caption="Station catalogue health"
          columns={[
            { key: "id", header: "Station", mono: true, sortValue: (r) => r.station_id, render: (r) => <code>{r.station_id}</code> },
            { key: "class", header: "Classification", mono: true, render: (r) => r.classification },
            { key: "health", header: "Health", mono: true, render: (r) => r.health },
            { key: "epochs", header: "Epochs", mono: true, sortValue: (r) => r.epochs, render: (r) => String(r.epochs) },
            { key: "frames", header: "Reference frames", mono: true, render: (r) => r.frames },
          ]}
          rows={stationRows}
          rowKey={(r) => r.station_id}
          loading={health.loading}
          emptyMessage="UNAVAILABLE — station health endpoint not responding"
        />
      </Panel>

      <Panel title="Observation Archive Availability" subtitle="B-00 dataset catalogue (immutable archives)" indexTag="I-03" actions={<button type="button" className="mc-btn mc-btn--compact" onClick={datasets.refresh}>Refresh</button>}>
        <DataTable caption="Observation archive datasets" columns={datasetColumns} rows={datasets.result?.data?.datasets ?? []} rowKey={(r) => r.dataset_id ?? r.name ?? "row"} loading={datasets.loading} emptyMessage="UNAVAILABLE — dataset catalogue not responding" />
      </Panel>
    </>
  );
}
