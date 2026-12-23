"use client";

import { useMemo, useState } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import {
  ecefBaselineKm,
  extractVerifiedStationCoordinate,
  type VerifiedStationCoordinate,
} from "../../lib/geodesy";
import { formatCount, formatValue } from "../../lib/format";
import { SvgNigeriaMapRenderer } from "../map/SvgNigeriaMapRenderer";
import type { MapStationFeature, UnplottedStationEntry } from "../map/types";
import { StationInspectorPanel } from "../overview/StationInspectorPanel";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

type NetworkFilter = "ALL" | "FULL_VERIFIED" | "PARTIAL_EPOCH";

export function NetworkView() {
  const { snapshot, apiState, isInitialLoading } = useTelemetry();
  const stationsData = snapshot.stations.data;
  const stations = useMemo(() => stationsData?.stations ?? [], [stationsData]);

  const [filter, setFilter] = useState<NetworkFilter>("ALL");
  const [selectedStationId, setSelectedStationId] = useState<string | null>(null);
  const [chordStationA, setChordStationA] = useState<string>("CGGT");
  const [chordStationB, setChordStationB] = useState<string>("OSGF");

  const { allFeatures, unplotted } = useMemo(() => {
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
    return { allFeatures: plotted, unplotted: omitted };
  }, [stations]);

  const visibleFeatures = useMemo(() => {
    if (filter === "FULL_VERIFIED") {
      return allFeatures.filter((f) => !f.verified.hasUnverifiedEpochs);
    }
    if (filter === "PARTIAL_EPOCH") {
      return allFeatures.filter((f) => f.verified.hasUnverifiedEpochs);
    }
    return allFeatures;
  }, [allFeatures, filter]);

  const effectiveSelectedId = useMemo(() => {
    if (
      selectedStationId &&
      visibleFeatures.some((f) => f.station.station_id === selectedStationId)
    ) {
      return selectedStationId;
    }
    const osgf = visibleFeatures.find((f) => f.station.station_id === "OSGF");
    return osgf?.station.station_id ?? visibleFeatures[0]?.station.station_id ?? null;
  }, [selectedStationId, visibleFeatures]);

  const verifiedById = useMemo(() => {
    const map = new Map<string, VerifiedStationCoordinate>();
    for (const f of allFeatures) {
      map.set(f.station.station_id, f.verified);
    }
    return map;
  }, [allFeatures]);

  const chordInfo = useMemo(() => {
    const a = verifiedById.get(chordStationA) ?? allFeatures[0]?.verified ?? null;
    const b = verifiedById.get(chordStationB) ?? allFeatures[1]?.verified ?? null;
    if (!a || !b || a.stationId === b.stationId) {
      return null;
    }
    return {
      a,
      b,
      distanceKm: ecefBaselineKm(a.ecef, b.ecef),
      frameMismatch: a.referenceFrame !== b.referenceFrame,
    };
  }, [allFeatures, chordStationA, chordStationB, verifiedById]);

  const partialStations = allFeatures.filter((f) => f.verified.hasUnverifiedEpochs);
  const liveConnected = allFeatures.filter((f) => f.station.live_stream_connected).length;

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`Unable to reach ${snapshot.apiBaseUrl}/api/v1/stations`}
          message="Map displays empty geographic backdrop only. Zero fabricated coordinates or synthetic network links are plotted."
        />
      ) : null}

      {/* Provenance & Filter Control Strip */}
      <div className="mc-toolbar" aria-label="Network map filters and provenance summary">
        <div className="mc-filter-pills" role="group" aria-label="Station verification filter">
          <button
            type="button"
            className={`mc-btn mc-btn--compact${filter === "ALL" ? " mc-btn--accent" : ""}`}
            onClick={() => setFilter("ALL")}
            aria-pressed={filter === "ALL"}
          >
            All Verified ({allFeatures.length})
          </button>
          <button
            type="button"
            className={`mc-btn mc-btn--compact${filter === "FULL_VERIFIED" ? " mc-btn--accent" : ""}`}
            onClick={() => setFilter("FULL_VERIFIED")}
            aria-pressed={filter === "FULL_VERIFIED"}
          >
            Full Multi-Epoch ({allFeatures.length - partialStations.length})
          </button>
          <button
            type="button"
            className={`mc-btn mc-btn--compact${filter === "PARTIAL_EPOCH" ? " mc-btn--accent" : ""}`}
            onClick={() => setFilter("PARTIAL_EPOCH")}
            aria-pressed={filter === "PARTIAL_EPOCH"}
          >
            Partial Unverified ({partialStations.length})
          </button>
        </div>

        <div className="mc-toolbar-badges">
          <ProvenanceBadge provenance="VERIFIED_ARCHIVE" label={`ARCHIVE: ${allFeatures.length}`} />
          <ProvenanceBadge provenance="SYNTHETIC" label="SYNTHETIC MAP: 0" />
          <ProvenanceBadge provenance="RECORDED_REPLAY" label="REPLAY LIVE: 0" />
          <StatusBadge
            state={classifySubsystemStatus(stationsData?.live_cors_ingestion_status)}
            label={`LIVE EXTERNAL: ${liveConnected} (BLOCKED)`}
          />
        </div>
      </div>

      {/* Prominent Full-Scale Geospatial Workspace */}
      <div className="mc-network-workspace">
        <Panel
          indexTag="NW-01"
          title="Nigeria CORS Geospatial Instrument (Full View)"
          subtitle="Verified API ECEF -> GRS80 projection · Zero coverage circles · Zero fabricated network topology edges"
          headingId="network-full-map"
          flush
          actions={
            <>
              <span className="mc-header-meta mc-mono">
                {visibleFeatures.length} / {stations.length} DISPLAYED
              </span>
              <span className="mc-header-meta mc-mono">RENDERER: OFFLINE SVG (MAPLIBRE-READY)</span>
            </>
          }
          footer={
            <div className="mc-map-legend" aria-label="Geospatial map provenance legend">
              <span className="mc-map-legend-item">
                <span className="mc-legend-swatch mc-legend-swatch--archive" aria-hidden="true" />
                Verified Archive (Live Off)
              </span>
              <span className="mc-map-legend-item">
                <span className="mc-legend-swatch mc-legend-swatch--partial" aria-hidden="true" />
                Partial Unverified Epoch (Fail-Closed)
              </span>
              <span className="mc-map-legend-item">
                <span className="mc-legend-swatch mc-legend-swatch--live" aria-hidden="true" />
                Live Connected ({liveConnected})
              </span>
              <span className="mc-map-legend-note">
                Network triangles &amp; RTK coverage polygons intentionally omitted without live
                stream geometry
              </span>
            </div>
          }
        >
          <div className="mc-map-large">
            <SvgNigeriaMapRenderer
              features={visibleFeatures}
              selectedStationId={effectiveSelectedId}
              onSelectStation={setSelectedStationId}
              loading={isInitialLoading}
              errorMessage={snapshot.stations.errorMessage}
              ariaLabel="Full-view Nigeria GNSS Reference Network Map"
            />
          </div>
        </Panel>

        <div className="mc-primary-rail">
          <StationInspectorPanel stations={stations} selectedStationId={effectiveSelectedId} />

          {/* Exact Pairwise ECEF Baseline Chord Calculator (pure geometry on verified stations) */}
          <Panel
            indexTag="NW-02"
            title="Verified ECEF Baseline Chord Tool"
            subtitle="Pure 3D Euclidean chord distance between two API-verified stations"
            headingId="network-chord-tool"
          >
            {allFeatures.length >= 2 ? (
              <>
                <div className="mc-chord-selectors">
                  <label className="mc-field">
                    <span className="mc-field-label">Station A</span>
                    <select
                      className="mc-select"
                      value={chordStationA}
                      onChange={(ev) => setChordStationA(ev.target.value)}
                    >
                      {allFeatures.map((f) => (
                        <option key={f.station.station_id} value={f.station.station_id}>
                          {f.station.station_id} ({f.verified.referenceFrame})
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="mc-field">
                    <span className="mc-field-label">Station B</span>
                    <select
                      className="mc-select"
                      value={chordStationB}
                      onChange={(ev) => setChordStationB(ev.target.value)}
                    >
                      {allFeatures.map((f) => (
                        <option key={f.station.station_id} value={f.station.station_id}>
                          {f.station.station_id} ({f.verified.referenceFrame})
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                {chordInfo ? (
                  <div className="mc-inspector-readout-grid">
                    <div className="mc-readout-row">
                      <span className="mc-readout-key">3D ECEF CHORD</span>
                      <span className="mc-readout-val mc-mono">
                        <strong>{chordInfo.distanceKm.toFixed(3)} km</strong>
                      </span>
                    </div>
                    <div className="mc-readout-row">
                      <span className="mc-readout-key">FRAMES</span>
                      <span className="mc-readout-val mc-mono">
                        {chordInfo.a.referenceFrame} ↔ {chordInfo.b.referenceFrame}
                      </span>
                    </div>
                    {chordInfo.frameMismatch ? (
                      <div className="mc-readout-row">
                        <span className="mc-readout-key">FRAME NOTE</span>
                        <span className="mc-readout-val mc-text-warn">
                          Different native frames (no silent transform applied)
                        </span>
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <p className="mc-panel-subtitle">Select two distinct verified stations.</p>
                )}
              </>
            ) : (
              <p className="mc-inspector-empty mc-mono">
                Requires at least two API-verified stations.
              </p>
            )}
          </Panel>

          {/* Unverified / Unplotted & Live Topology Boundary Visibility */}
          <Panel
            indexTag="NW-03"
            title="Topology & Unverified Station Visibility"
            headingId="network-unverified"
          >
            <div className="mc-inspector-readout-grid">
              <div className="mc-readout-row">
                <span className="mc-readout-key">PLOTTED (VERIFIED)</span>
                <span className="mc-readout-val mc-mono">
                  {formatCount(allFeatures.length)} stations
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">OMITTED (UNVERIFIED)</span>
                <span className="mc-readout-val mc-mono">
                  {unplotted.length > 0
                    ? unplotted.map((u) => u.stationId).join(", ")
                    : "0 omitted (1 partial: RUST 2011_DEC)"}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">LIVE NRTK TOPOLOGY</span>
                <span className="mc-readout-val mc-mono mc-text-muted">
                  UNAVAILABLE (Stage B live CORS blocked)
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">RTK COVERAGE AREAS</span>
                <span className="mc-readout-val mc-mono mc-text-muted">
                  DISABLED (no field-validated service cell)
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">INGESTION GATE</span>
                <span className="mc-readout-val mc-mono">
                  {formatValue(stationsData?.live_cors_ingestion_status, "UNKNOWN")}
                </span>
              </div>
            </div>
          </Panel>
        </div>
      </div>
    </>
  );
}
