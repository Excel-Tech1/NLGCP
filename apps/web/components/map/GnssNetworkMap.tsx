"use client";

import { useMemo } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import { extractVerifiedStationCoordinate } from "../../lib/geodesy";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";
import { SvgNigeriaMapRenderer } from "./SvgNigeriaMapRenderer";
import type { GnssNetworkMapProps, MapStationFeature, UnplottedStationEntry } from "./types";

export function GnssNetworkMap({
  stations,
  liveCorsStatus,
  selectedStationId,
  onSelectStation,
  loading = false,
  errorMessage = null,
}: GnssNetworkMapProps) {
  const { features, unplotted } = useMemo(() => {
    const plotted: MapStationFeature[] = [];
    const omitted: UnplottedStationEntry[] = [];

    for (const station of stations) {
      const verified = extractVerifiedStationCoordinate(station);
      if (!verified) {
        omitted.push({
          stationId: station.station_id,
          reason: "No truth-ready verified ECEF coordinates",
        });
        continue;
      }
      plotted.push({
        station,
        verified,
        connectionState: station.live_stream_connected ? "HEALTHY" : "UNAVAILABLE",
        provenance: "VERIFIED_ARCHIVE",
      });
    }
    return { features: plotted, unplotted: omitted };
  }, [stations]);

  const effectiveSelectedId = useMemo(() => {
    // No implicit default selection (see StationInspectorPanel).
    if (selectedStationId && features.some((f) => f.station.station_id === selectedStationId)) {
      return selectedStationId;
    }
    return null;
  }, [features, selectedStationId]);

  const liveConnectedCount = features.filter((f) => f.station.live_stream_connected).length;
  const livePartialCount = features.filter(
    (f) => f.station.live_stream_connected && f.verified.hasUnverifiedEpochs,
  ).length;

  return (
    <Panel
      indexTag="01"
      title="GNSS Reference Network Map — Nigeria"
      subtitle="Verified B-04 ECEF -> GRS80 geospatial display · Offline SVG instrument (MapLibre-ready interface)"
      headingId="sec-network-map"
      flush
      actions={
        <>
          <span className="mc-header-meta mc-mono">{features.length} PLOTTED</span>
          <StatusBadge
            state={
              liveConnectedCount > 0
                ? livePartialCount > 0
                  ? "DEGRADED"
                  : "HEALTHY"
                : classifySubsystemStatus(liveCorsStatus)
            }
            label={
              liveConnectedCount > 0
                ? livePartialCount > 0
                  ? `${liveConnectedCount} LIVE · ${livePartialCount} PARTIAL`
                  : `${liveConnectedCount} LIVE`
                : "0 LIVE · STAGE B BLOCKED"
            }
          />
        </>
      }
      footer={
        <div className="mc-map-legend" aria-label="Map marker legend">
          <span className="mc-map-legend-item">
            <span className="mc-legend-swatch mc-legend-swatch--archive" aria-hidden="true" />
            Verified Archive (Live Off)
          </span>
          <span className="mc-map-legend-item">
            <span className="mc-legend-swatch mc-legend-swatch--partial" aria-hidden="true" />
            Partial Unverified Epoch
          </span>
          <span className="mc-map-legend-item">
            <span className="mc-legend-swatch mc-legend-swatch--live" aria-hidden="true" />
            Live Stream ({liveConnectedCount})
          </span>
          {unplotted.length > 0 ? (
            <span className="mc-map-legend-omitted mc-mono">
              Omitted from map (unverified): {unplotted.map((u) => u.stationId).join(", ")}
            </span>
          ) : (
            <span className="mc-map-legend-note">
              Zero synthetic coords · Zero coverage circles · Click marker or roster to inspect
            </span>
          )}
        </div>
      }
    >
      <SvgNigeriaMapRenderer
        features={features}
        selectedStationId={effectiveSelectedId}
        onSelectStation={onSelectStation}
        loading={loading}
        errorMessage={errorMessage}
      />
    </Panel>
  );
}
