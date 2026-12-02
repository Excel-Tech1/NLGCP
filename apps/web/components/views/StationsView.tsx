"use client";

import { useEffect, useMemo, useState } from "react";
import { fetchStationDetail } from "../../lib/api/client";
import {
  classifyStationEpochProvenance,
  classifySubsystemStatus,
} from "../../lib/api/status";
import type { EndpointResult, StationEpochRecord, StationRecord } from "../../lib/api/types";
import { extractVerifiedStationCoordinate, formatLatLon } from "../../lib/geodesy";
import { formatCount, formatLatencyMs, formatValue } from "../../lib/format";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

type VerificationFilter = "ALL" | "FULLY_VERIFIED" | "PARTIAL_OR_UNVERIFIED";
type FrameFilter = "ALL" | "IGS20" | "IGS08" | "IGS05";

interface EnrichedStationRow {
  station: StationRecord;
  verified: ReturnType<typeof extractVerifiedStationCoordinate>;
  hasUnverified: boolean;
  frames: string[];
  receiver: string;
  antenna: string;
}

export function StationsView() {
  const { snapshot, apiState, isInitialLoading } = useTelemetry();
  const stationsData = snapshot.stations.data;
  const [search, setSearch] = useState("");
  const [verFilter, setVerFilter] = useState<VerificationFilter>("ALL");
  const [frameFilter, setFrameFilter] = useState<FrameFilter>("ALL");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detailResult, setDetailResult] = useState<EndpointResult<StationRecord> | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const enrichedRows = useMemo<EnrichedStationRow[]>(() => {
    return (stationsData?.stations ?? []).map((st) => {
      const verified = extractVerifiedStationCoordinate(st);
      const hasUnverified = st.epochs.some(
        (e) =>
          !e.truth_ready || (e.verification_status ?? "").trim().toUpperCase() === "UNVERIFIED",
      );
      const frames = Array.from(
        new Set(st.epochs.map((e) => e.reference_frame).filter((f): f is string => Boolean(f))),
      );
      return {
        station: st,
        verified,
        hasUnverified,
        frames,
        receiver: verified?.receiverType ?? "UNKNOWN",
        antenna: verified?.antennaType ?? "UNKNOWN",
      };
    });
  }, [stationsData]);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return enrichedRows.filter((row) => {
      if (verFilter === "FULLY_VERIFIED" && (!row.verified || row.hasUnverified)) {
        return false;
      }
      if (verFilter === "PARTIAL_OR_UNVERIFIED" && row.verified && !row.hasUnverified) {
        return false;
      }
      if (frameFilter !== "ALL" && !row.frames.includes(frameFilter)) {
        return false;
      }
      if (!q) {
        return true;
      }
      return (
        row.station.station_id.toLowerCase().includes(q) ||
        row.receiver.toLowerCase().includes(q) ||
        row.antenna.toLowerCase().includes(q) ||
        row.frames.some((f) => f.toLowerCase().includes(q))
      );
    });
  }, [enrichedRows, frameFilter, search, verFilter]);

  const effectiveSelectedId = useMemo(() => {
    if (selectedId && enrichedRows.some((r) => r.station.station_id === selectedId)) {
      return selectedId;
    }
    const osgf = enrichedRows.find((r) => r.station.station_id === "OSGF");
    return osgf?.station.station_id ?? enrichedRows[0]?.station.station_id ?? null;
  }, [enrichedRows, selectedId]);

  // Fetch per-station detail from GET /api/v1/stations/{station_id} when selection changes.
  useEffect(() => {
    if (!effectiveSelectedId || apiState === "UNAVAILABLE") {
      return;
    }
    const controller = new AbortController();
    let active = true;
    const timer = window.setTimeout(() => {
      setDetailLoading(true);
      void fetchStationDetail(effectiveSelectedId, {
        baseUrl: snapshot.apiBaseUrl,
        signal: controller.signal,
      }).then((res) => {
        if (!active || controller.signal.aborted) {
          return;
        }
        setDetailResult(res);
        setDetailLoading(false);
      });
    }, 0);

    return () => {
      active = false;
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [apiState, effectiveSelectedId, snapshot.apiBaseUrl]);

  const selectedRow = useMemo(
    () => enrichedRows.find((r) => r.station.station_id === effectiveSelectedId) ?? null,
    [effectiveSelectedId, enrichedRows],
  );

  const inspectedStation: StationRecord | null =
    detailResult?.ok && detailResult.data?.station_id === effectiveSelectedId
      ? detailResult.data
      : selectedRow?.station ?? null;

  const inspectedVerified = useMemo(
    () => (inspectedStation ? extractVerifiedStationCoordinate(inspectedStation) : null),
    [inspectedStation],
  );

  const totalRegistered = stationsData?.count ?? null;
  const verifiedCount = enrichedRows.filter((r) => r.verified !== null).length;
  const connectedCount = enrichedRows.filter((r) => r.station.live_stream_connected).length;
  const liveCorsStatus = stationsData?.live_cors_ingestion_status;

  const columns = useMemo<ReadonlyArray<DataTableColumn<EnrichedStationRow>>>(
    () => [
      {
        key: "station_id",
        header: "Station ID",
        mono: true,
        sortValue: (r) => r.station.station_id,
        render: (r) => (
          <button
            type="button"
            className="mc-roster-btn"
            aria-pressed={r.station.station_id === effectiveSelectedId}
            onClick={() => setSelectedId(r.station.station_id)}
          >
            {r.station.station_id}
          </button>
        ),
      },
      {
        key: "name_provider",
        header: "Name / Provider",
        render: () => (
          <div className="mc-cell-stack">
            <span className="mc-text-muted mc-mono">NAME: NOT AVAILABLE</span>
            <span className="mc-panel-subtitle">B-04 Archive Catalogue</span>
          </div>
        ),
      },
      {
        key: "lifecycle",
        header: "Lifecycle States (Reg·Ver·Auth·Conn·Obs)",
        render: (r) => (
          <div className="mc-lifecycle-pips mc-mono" aria-label="Station lifecycle state flags">
            <span className="mc-pip mc-pip--ok" title="REGISTERED in B-04 catalogue">
              REG
            </span>
            <span
              className={`mc-pip ${
                r.verified ? (r.hasUnverified ? "mc-pip--warn" : "mc-pip--ok") : "mc-pip--off"
              }`}
              title={
                r.verified
                  ? r.hasUnverified
                    ? "VERIFIED with unverified epoch present"
                    : "VERIFIED archive coordinates"
                  : "UNVERIFIED coordinates"
              }
            >
              VER
            </span>
            <span className="mc-pip mc-pip--blocked" title="AUTHORIZED live CORS access blocked">
              AUTH
            </span>
            <span
              className={`mc-pip ${r.station.live_stream_connected ? "mc-pip--ok" : "mc-pip--off"}`}
              title={r.station.live_stream_connected ? "CONNECTED" : "DISCONNECTED"}
            >
              CONN
            </span>
            <span className="mc-pip mc-pip--off" title="RECEIVING OBSERVATIONS unavailable">
              OBS
            </span>
          </div>
        ),
      },
      {
        key: "coords",
        header: "Verified GRS80 Coordinates",
        mono: true,
        sortValue: (r) => r.verified?.geodetic.latDeg ?? -999,
        render: (r) =>
          r.verified ? (
            <div>
              <div>{formatLatLon(r.verified.geodetic)}</div>
              <div className="mc-panel-subtitle">
                h={r.verified.geodetic.ellipsoidalHeightM.toFixed(2)} m
              </div>
            </div>
          ) : (
            <span className="mc-text-muted">UNVERIFIED</span>
          ),
      },
      {
        key: "frame",
        header: "Frame / Epochs",
        mono: true,
        sortValue: (r) => r.verified?.referenceFrame ?? "",
        render: (r) =>
          r.verified ? (
            <div>
              <div>
                {r.verified.referenceFrame} ({r.verified.epochWindow})
              </div>
              <div className={r.hasUnverified ? "mc-text-warn" : "mc-panel-subtitle"}>
                {r.verified.verifiedEpochCount}/{r.verified.totalEpochCount} verified
              </div>
            </div>
          ) : (
            "UNVERIFIED"
          ),
      },
      {
        key: "equipment",
        header: "Equipment",
        mono: true,
        sortValue: (r) => r.receiver,
        render: (r) => (
          <div>
            <div>{r.receiver}</div>
            <div className="mc-panel-subtitle">{r.antenna}</div>
          </div>
        ),
      },
      {
        key: "obs",
        header: "Last Obs / QC",
        mono: true,
        render: () => <span className="mc-text-muted">NOT AVAILABLE</span>,
      },
    ],
    [effectiveSelectedId],
  );

  const epochColumns = useMemo<ReadonlyArray<DataTableColumn<StationEpochRecord>>>(
    () => [
      {
        key: "window",
        header: "Window",
        mono: true,
        render: (e) => formatValue(e.epoch_window, "UNKNOWN"),
      },
      {
        key: "frame",
        header: "Frame / Epoch",
        mono: true,
        render: (e) =>
          `${formatValue(e.reference_frame, "UNKNOWN")} (${formatValue(e.coordinate_epoch, "—")})`,
      },
      {
        key: "status",
        header: "Verification",
        render: (e) => (
          <ProvenanceBadge
            provenance={classifyStationEpochProvenance(e)}
            label={formatValue(e.verification_status, "UNKNOWN")}
          />
        ),
      },
      {
        key: "ecef",
        header: "ECEF X / Y / Z (m)",
        mono: true,
        render: (e) =>
          e.ecef_x_m && e.ecef_y_m && e.ecef_z_m
            ? `${e.ecef_x_m}, ${e.ecef_y_m}, ${e.ecef_z_m}`
            : "NOT AVAILABLE",
      },
    ],
    [],
  );

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`Station catalogue unreachable at ${snapshot.apiBaseUrl}/api/v1/stations`}
          message="Displaying explicit NOT AVAILABLE states. No synthetic stations are fabricated."
        />
      ) : null}

      {/* 5-State Station Lifecycle Strip (explicitly separates each operational state) */}
      <section className="mc-telemetry-bar mc-telemetry-bar--5" aria-label="Station lifecycle state separation">
        <div className="mc-telemetry-cell mc-telemetry-cell--healthy">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">1. Registered</span>
            <span className="mc-led mc-led--healthy" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {totalRegistered !== null ? formatCount(totalRegistered) : "N/A"}
          </div>
          <div className="mc-telemetry-meta">In B-04 provenance catalogue</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--healthy">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">2. Verified</span>
            <span className="mc-led mc-led--healthy" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {stationsData ? formatCount(verifiedCount) : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Truth-ready GRS80 ECEF</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">3. Authorized</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">0</div>
          <div className="mc-telemetry-meta">Stage B credentials blocked</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unavailable">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">4. Connected</span>
            <span className="mc-led mc-led--unavailable" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {stationsData ? formatCount(connectedCount) : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Live CORS streams active</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unavailable">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">5. Receiving Obs</span>
            <span className="mc-led mc-led--unavailable" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--na mc-mono">N/A</div>
          <div className="mc-telemetry-meta">No live QC / epoch monitor</div>
        </div>
      </section>

      {/* Filter Toolbar */}
      <div className="mc-toolbar" role="search" aria-label="Filter reference stations">
        <label className="mc-field">
          <span className="mc-field-label">Search</span>
          <input
            type="search"
            className="mc-input"
            placeholder="Station ID, receiver, antenna, frame..."
            value={search}
            onChange={(ev) => setSearch(ev.target.value)}
          />
        </label>

        <label className="mc-field">
          <span className="mc-field-label">Verification</span>
          <select
            className="mc-select"
            value={verFilter}
            onChange={(ev) => setVerFilter(ev.target.value as VerificationFilter)}
          >
            <option value="ALL">All Stations</option>
            <option value="FULLY_VERIFIED">All Epochs Verified</option>
            <option value="PARTIAL_OR_UNVERIFIED">Has Unverified Epoch</option>
          </select>
        </label>

        <label className="mc-field">
          <span className="mc-field-label">Reference Frame</span>
          <select
            className="mc-select"
            value={frameFilter}
            onChange={(ev) => setFrameFilter(ev.target.value as FrameFilter)}
          >
            <option value="ALL">All Frames</option>
            <option value="IGS20">IGS20</option>
            <option value="IGS08">IGS08</option>
            <option value="IGS05">IGS05</option>
          </select>
        </label>

        <div className="mc-toolbar-meta mc-mono">
          Showing {filteredRows.length} / {enrichedRows.length} catalogued
        </div>
      </div>

      {/* Main Split: Catalogue Table + Deep Station Inspector */}
      <div className="mc-split-wide">
        <Panel
          indexTag="ST-01"
          title="Reference Station Provenance Catalogue"
          subtitle="Catalogue registration is strictly decoupled from live CORS authorization, connectivity, and observation reception"
          headingId="stations-catalogue"
          actions={
            <StatusBadge
              state={classifySubsystemStatus(liveCorsStatus)}
              label={formatValue(liveCorsStatus, "UNKNOWN")}
            />
          }
          footer={
            <span>
              Source: <code>GET /api/v1/stations</code> (B-04 2011 NIGNET archive). Station human
              names, provider contracts, satellite counts, continuity, and live QC metrics are not
              exposed by the current API.
            </span>
          }
        >
          <DataTable
            caption="Reference station catalogue with 5-state lifecycle separation"
            columns={columns}
            rows={filteredRows}
            rowKey={(r) => r.station.station_id}
            loading={isInitialLoading}
            errorMessage={snapshot.stations.errorMessage}
            emptyMessage={
              enrichedRows.length > 0
                ? "No stations match current filters"
                : "NOT AVAILABLE"
            }
            defaultSortKey="station_id"
          />
        </Panel>

        <Panel
          indexTag="ST-02"
          title="Detailed Station Inspector"
          subtitle={
            effectiveSelectedId
              ? `Live detail from GET /api/v1/stations/${effectiveSelectedId}`
              : "Select a station from the catalogue"
          }
          headingId="stations-inspector"
          actions={
            effectiveSelectedId ? (
              <>
                <span className="mc-inspector-id-tag mc-mono">{effectiveSelectedId}</span>
                {detailLoading ? (
                  <span className="mc-header-meta mc-mono">FETCHING...</span>
                ) : detailResult?.ok ? (
                  <span className="mc-header-meta mc-mono">
                    HTTP 200 · {formatLatencyMs(detailResult.latencyMs)}
                  </span>
                ) : null}
              </>
            ) : null
          }
        >
          {inspectedStation ? (
            <>
              <div className="mc-state-list" aria-label="Explicit five-state breakdown">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">REGISTERED</span>
                  <StatusBadge state="HEALTHY" label="REGISTERED (B-04 ARCHIVE)" />
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">VERIFIED</span>
                  <StatusBadge
                    state={
                      inspectedVerified
                        ? inspectedVerified.hasUnverifiedEpochs
                          ? "DEGRADED"
                          : "HEALTHY"
                        : "UNAVAILABLE"
                    }
                    label={
                      inspectedVerified
                        ? inspectedVerified.hasUnverifiedEpochs
                          ? `PARTIAL (${inspectedVerified.verifiedEpochCount}/${inspectedVerified.totalEpochCount})`
                          : `VERIFIED (${inspectedVerified.referenceFrame})`
                        : "UNVERIFIED"
                    }
                  />
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">AUTHORIZED</span>
                  <StatusBadge state="BLOCKED" label="STAGE B BLOCKED" />
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">CONNECTED</span>
                  <StatusBadge
                    state={inspectedStation.live_stream_connected ? "HEALTHY" : "UNAVAILABLE"}
                    label={inspectedStation.live_stream_connected ? "CONNECTED" : "DISCONNECTED"}
                  />
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">RECEIVING OBSERVATIONS</span>
                  <StatusBadge state="UNAVAILABLE" label="NOT AVAILABLE" />
                </div>
              </div>

              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">STATION NAME / PROVIDER</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (B-04 NIGNET)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">GRS80 GEODETIC</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedVerified
                      ? `${formatLatLon(inspectedVerified.geodetic)} · h=${inspectedVerified.geodetic.ellipsoidalHeightM.toFixed(3)} m`
                      : "NOT AVAILABLE"}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">RECEIVER / ANTENNA</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedVerified
                      ? `${formatValue(inspectedVerified.receiverType, "UNKNOWN")} · ${formatValue(inspectedVerified.antennaType, "UNKNOWN")}`
                      : "UNKNOWN"}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">LAST OBS / CONTINUITY / QC</span>
                  <span className="mc-readout-val mc-mono mc-text-muted">
                    NOT AVAILABLE (offline archive only)
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">PROVENANCE SCOPE</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedStation.scientific_validity}
                  </span>
                </div>
              </div>

              <DataTable
                caption={`Verification epoch history for station ${inspectedStation.station_id}`}
                columns={epochColumns}
                rows={inspectedStation.epochs}
                rowKey={(e, idx) => `${e.epoch_window ?? idx}-${e.reference_frame ?? idx}`}
                emptyMessage="No epoch records"
              />
            </>
          ) : (
            <div className="mc-inspector-empty mc-mono">
              No station selected or catalogue unavailable.
            </div>
          )}
        </Panel>
      </div>
    </>
  );
}
