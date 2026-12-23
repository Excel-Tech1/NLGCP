"use client";

import { useMemo } from "react";
import { classifyStationEpochProvenance } from "../../lib/api/status";
import type { StationRecord } from "../../lib/api/types";
import { extractVerifiedStationCoordinate, formatLatLon } from "../../lib/geodesy";
import { formatValue } from "../../lib/format";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

export interface StationInspectorPanelProps {
  stations: ReadonlyArray<StationRecord>;
  selectedStationId: string | null;
}

export function StationInspectorPanel({
  stations,
  selectedStationId,
}: StationInspectorPanelProps) {
  const selectedStation = useMemo(() => {
    // No implicit default selection: an unselected station must not be
    // presented as operator-selected telemetry.
    if (!selectedStationId) {
      return null;
    }
    return stations.find((s) => s.station_id === selectedStationId) ?? null;
  }, [selectedStationId, stations]);

  const verified = useMemo(
    () => (selectedStation ? extractVerifiedStationCoordinate(selectedStation) : null),
    [selectedStation],
  );

  return (
    <Panel
      indexTag="02A"
      title="Selected Station Telemetry"
      headingId="sec-station-inspector"
      actions={
        selectedStation ? (
          <>
            <span className="mc-inspector-id-tag mc-mono">{selectedStation.station_id}</span>
            <StatusBadge
              state={selectedStation.live_stream_connected ? "DEGRADED" : "UNAVAILABLE"}
              label={selectedStation.live_stream_connected ? "LIVE ON · AGE UNVERIFIED" : "LIVE OFF"}
            />
          </>
        ) : (
          <StatusBadge state="UNKNOWN" label="NO SELECTION" />
        )
      }
    >
      {selectedStation ? (
        <div className="mc-inspector-body" aria-label="Selected station telemetry">
          <div className="mc-inspector-readout-grid">
            <div className="mc-readout-row">
              <span className="mc-readout-key">STATION / FRAME</span>
              <span className="mc-readout-val mc-mono">
                <strong>{selectedStation.station_id}</strong>{" "}
                {verified
                  ? `· ${verified.referenceFrame} (${verified.epochWindow})`
                  : "· UNVERIFIED"}
              </span>
            </div>
            <div className="mc-readout-row">
              <span className="mc-readout-key">GRS80 GEODETIC</span>
              <span className="mc-readout-val mc-mono">
                {verified
                  ? `${formatLatLon(verified.geodetic)} · h=${verified.geodetic.ellipsoidalHeightM.toFixed(2)} m`
                  : "NOT AVAILABLE"}
              </span>
            </div>
            <div className="mc-readout-row">
              <span className="mc-readout-key">ECEF X / Y / Z (m)</span>
              <span className="mc-readout-val mc-mono">
                {verified
                  ? `${verified.ecef.xM.toFixed(3)} / ${verified.ecef.yM.toFixed(3)} / ${verified.ecef.zM.toFixed(3)}`
                  : "NOT AVAILABLE"}
              </span>
            </div>
            <div className="mc-readout-row">
              <span className="mc-readout-key">EQUIPMENT</span>
              <span className="mc-readout-val mc-mono">
                {verified
                  ? `${formatValue(verified.receiverType, "UNKNOWN")} · ${formatValue(verified.antennaType, "UNKNOWN")}`
                  : "UNKNOWN"}
              </span>
            </div>
            <div className="mc-readout-row">
              <span className="mc-readout-key">LAST LIVE OBS</span>
              <span className="mc-readout-val mc-mono mc-text-muted">
                {selectedStation.live_stream_connected
                  ? "CONNECTED — epoch age/freshness NOT AVAILABLE"
                  : "NOT AVAILABLE (no live stream)"}
              </span>
            </div>
          </div>

          <div className="mc-epoch-tags">
            {selectedStation.epochs.map((ep, idx) => (
              <ProvenanceBadge
                key={`${ep.epoch_window ?? idx}-${ep.reference_frame ?? idx}`}
                provenance={classifyStationEpochProvenance(ep)}
                label={`${ep.epoch_window ?? "?"}: ${ep.verification_status ?? "UNKNOWN"}`}
              />
            ))}
          </div>
        </div>
      ) : (
        <div className="mc-inspector-empty mc-mono" aria-label="Selected station telemetry">
          {stations.length > 0
            ? "No station selected — click a map marker or roster row to inspect."
            : "Awaiting verified station catalogue from /api/v1/stations."}
        </div>
      )}
    </Panel>
  );
}
