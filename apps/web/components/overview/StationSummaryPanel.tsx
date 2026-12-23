"use client";

import Link from "next/link";
import { useMemo } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import type { StationRecord, StationsResponse } from "../../lib/api/types";
import { extractVerifiedStationCoordinate } from "../../lib/geodesy";
import { formatCount, formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

export interface StationSummaryPanelProps {
  stationsData: StationsResponse | null;
  selectedStationId: string | null;
  onSelectStation: (stationId: string) => void;
  loading?: boolean;
  errorMessage?: string | null;
}

export function StationSummaryPanel({
  stationsData,
  selectedStationId,
  onSelectStation,
  loading = false,
  errorMessage = null,
}: StationSummaryPanelProps) {
  const rows = useMemo(() => stationsData?.stations ?? [], [stationsData]);
  const connectedCount = rows.filter((s) => s.live_stream_connected).length;

  return (
    <Panel
      indexTag="02B"
      title="Reference Stations"
      headingId="sec-stations"
      flush
      actions={
        <>
          <span className="mc-header-meta mc-mono">
            {stationsData ? `${formatCount(stationsData.count)} CAT · ${connectedCount} LIVE` : "N/A"}
          </span>
          <Link href="/dashboard/stations" className="mc-btn mc-btn--compact">
            All
          </Link>
        </>
      }
      footer={
        <div className="mc-roster-footer">
          <span className="mc-mono">
            Stage B:{" "}
            <strong>{formatValue(stationsData?.live_cors_ingestion_status, "UNKNOWN")}</strong>
          </span>
          <StatusBadge
            state={classifySubsystemStatus(stationsData?.live_cors_ingestion_status)}
            label={
              stationsData
                ? classifySubsystemStatus(stationsData.live_cors_ingestion_status)
                : "UNKNOWN"
            }
          />
        </div>
      }
    >
      <div className="mc-station-roster-wrap">
        <table className="mc-table mc-table--dense">
          <caption className="mc-sr-only">
            Reference stations provenance catalogue and live stream state
          </caption>
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Live</th>
              <th scope="col">Verified Frame</th>
              <th scope="col" className="mc-cell-right">
                Epochs
              </th>
            </tr>
          </thead>
          <tbody>
            {loading && rows.length === 0 ? (
              <tr>
                <td colSpan={4} className="mc-table-empty">
                  Loading stations...
                </td>
              </tr>
            ) : errorMessage && rows.length === 0 ? (
              <tr>
                <td colSpan={4} className="mc-table-empty">
                  {errorMessage}
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td colSpan={4} className="mc-table-empty">
                  NOT AVAILABLE
                </td>
              </tr>
            ) : (
              rows.map((st: StationRecord) => {
                const verified = extractVerifiedStationCoordinate(st);
                const isSelected = st.station_id === selectedStationId;
                return (
                  <tr
                    key={st.station_id}
                    className={`mc-roster-row${isSelected ? " mc-roster-row--selected" : ""}`}
                    onClick={() => onSelectStation(st.station_id)}
                  >
                    <td className="mc-mono">
                      <button
                        type="button"
                        className="mc-roster-btn"
                        aria-pressed={isSelected}
                        onClick={(ev) => {
                          ev.stopPropagation();
                          onSelectStation(st.station_id);
                        }}
                      >
                        {st.station_id}
                      </button>
                    </td>
                    <td>
                      <span
                        className={`mc-inline-led ${
                          st.live_stream_connected ? "mc-inline-led--healthy" : "mc-inline-led--off"
                        }`}
                      >
                        <span className="mc-badge-dot" aria-hidden="true" />
                        <span className="mc-mono">
                          {st.live_stream_connected ? "LIVE" : "OFF"}
                        </span>
                      </span>
                    </td>
                    <td className="mc-mono">
                      {verified
                        ? `${verified.referenceFrame} · ${verified.epochWindow}`
                        : "UNVERIFIED"}
                    </td>
                    <td className="mc-mono mc-cell-right">
                      {verified ? (
                        <span className={verified.hasUnverifiedEpochs ? "mc-text-warn" : undefined}>
                          {verified.verifiedEpochCount}/{verified.totalEpochCount}
                          {verified.hasUnverifiedEpochs ? " !" : ""}
                        </span>
                      ) : (
                        `0/${st.epochs.length}`
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}
