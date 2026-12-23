"use client";

import { useMemo } from "react";
import { formatLatLon } from "../../lib/geodesy";
import {
  buildNigeriaBorderPath,
  buildPolylinePath,
  GRATICULE_MAJOR_LATS,
  GRATICULE_MAJOR_LONS,
  GRATICULE_MINOR_LATS,
  GRATICULE_MINOR_LONS,
  NIGERIA_MAP_BOUNDS,
  projectLonLatToSvg,
  RIVER_BENUE_LINE,
  RIVER_NIGER_LINE,
  scaleBarWidthPx,
  SVG_VIEWBOX,
} from "./nigeria-boundary";
import type { GnssMapRendererProps } from "./types";

const LABEL_OFFSETS: Record<string, { dx: number; dy: number; anchor: "start" | "end" }> = {
  ABUZ: { dx: 12, dy: -6, anchor: "start" },
  BKFP: { dx: 12, dy: 4, anchor: "start" },
  CGGT: { dx: 12, dy: 4, anchor: "start" },
  FUTY: { dx: -12, dy: 4, anchor: "end" },
  MDGR: { dx: -12, dy: -6, anchor: "end" },
  OSGF: { dx: 12, dy: 4, anchor: "start" },
  RUST: { dx: 12, dy: 11, anchor: "start" },
  ULAG: { dx: 12, dy: -6, anchor: "start" },
  UNEC: { dx: 12, dy: 4, anchor: "start" },
};

export interface ExtendedSvgMapProps extends GnssMapRendererProps {
  loading?: boolean;
  errorMessage?: string | null;
}

export function SvgNigeriaMapRenderer({
  features,
  selectedStationId,
  onSelectStation,
  loading = false,
  errorMessage = null,
  ariaLabel = "Nigeria GNSS Reference Station Network Map",
}: ExtendedSvgMapProps) {
  const borderPath = useMemo(() => buildNigeriaBorderPath(), []);
  const nigerRiverPath = useMemo(() => buildPolylinePath(RIVER_NIGER_LINE), []);
  const benueRiverPath = useMemo(() => buildPolylinePath(RIVER_BENUE_LINE), []);
  const scale200Px = useMemo(() => scaleBarWidthPx(200), []);

  const topLeft = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.minLon, NIGERIA_MAP_BOUNDS.maxLat);
  const bottomRight = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.maxLon, NIGERIA_MAP_BOUNDS.minLat);
  const plotW = bottomRight.x - topLeft.x;
  const plotH = bottomRight.y - topLeft.y;

  const selectedFeature = useMemo(
    () => features.find((f) => f.station.station_id === selectedStationId) ?? null,
    [features, selectedStationId],
  );

  return (
    <div className="mc-map-canvas-wrap" data-map-renderer="svg-offline-grs80">
      <svg
        className="mc-map-svg"
        viewBox={`0 0 ${SVG_VIEWBOX.width} ${SVG_VIEWBOX.height}`}
        role="img"
        aria-label={ariaLabel}
      >
        <title>{ariaLabel}</title>
        <desc>
          Offline geospatial monitoring map of Nigeria plotting verified API GNSS reference station
          coordinates transformed from ECEF to GRS80 latitude and longitude. No coverage circles or
          fabricated coordinates are displayed.
        </desc>

        {/* Deep cartographic canvas */}
        <rect x={topLeft.x} y={topLeft.y} width={plotW} height={plotH} className="mc-map-ocean" />

        {/* Minor 1° sub-graticule */}
        <g className="mc-map-graticule-minor" aria-hidden="true">
          {GRATICULE_MINOR_LONS.map((lon) => {
            const pT = projectLonLatToSvg(lon, NIGERIA_MAP_BOUNDS.maxLat);
            const pB = projectLonLatToSvg(lon, NIGERIA_MAP_BOUNDS.minLat);
            return <line key={`mlon-${lon}`} x1={pT.x} y1={pT.y} x2={pB.x} y2={pB.y} />;
          })}
          {GRATICULE_MINOR_LATS.map((lat) => {
            const pL = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.minLon, lat);
            const pR = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.maxLon, lat);
            return <line key={`mlat-${lat}`} x1={pL.x} y1={pL.y} x2={pR.x} y2={pR.y} />;
          })}
        </g>

        {/* Major 2° graticule + 4-edge degree bezel ticks */}
        <g className="mc-map-graticule" aria-hidden="true">
          {GRATICULE_MAJOR_LONS.map((lon) => {
            const pT = projectLonLatToSvg(lon, NIGERIA_MAP_BOUNDS.maxLat);
            const pB = projectLonLatToSvg(lon, NIGERIA_MAP_BOUNDS.minLat);
            return (
              <g key={`lon-${lon}`}>
                <line x1={pT.x} y1={pT.y} x2={pB.x} y2={pB.y} />
                <line x1={pT.x} y1={pT.y - 4} x2={pT.x} y2={pT.y} className="mc-map-bezel-tick" />
                <line x1={pB.x} y1={pB.y} x2={pB.x} y2={pB.y + 4} className="mc-map-bezel-tick" />
                <text x={pT.x} y={pT.y - 8} textAnchor="middle" className="mc-map-tick">
                  {lon}°E
                </text>
                <text x={pB.x} y={pB.y + 15} textAnchor="middle" className="mc-map-tick">
                  {lon}°E
                </text>
              </g>
            );
          })}
          {GRATICULE_MAJOR_LATS.map((lat) => {
            const pL = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.minLon, lat);
            const pR = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.maxLon, lat);
            return (
              <g key={`lat-${lat}`}>
                <line x1={pL.x} y1={pL.y} x2={pR.x} y2={pR.y} />
                <line x1={pL.x - 4} y1={pL.y} x2={pL.x} y2={pL.y} className="mc-map-bezel-tick" />
                <line x1={pR.x} y1={pR.y} x2={pR.x + 4} y2={pR.y} className="mc-map-bezel-tick" />
                <text x={pL.x - 7} y={pL.y + 3} textAnchor="end" className="mc-map-tick">
                  {lat}°N
                </text>
                <text x={pR.x + 7} y={pR.y + 3} textAnchor="start" className="mc-map-tick">
                  {lat}°N
                </text>
              </g>
            );
          })}
        </g>

        {/* Nigeria landmass halo + international boundary */}
        <path d={borderPath} className="mc-map-land-halo" />
        <path d={borderPath} className="mc-map-land" />

        {/* Understated Niger / Benue hydrographic context */}
        <g className="mc-map-rivers" aria-hidden="true">
          <path d={nigerRiverPath} />
          <path d={benueRiverPath} />
        </g>

        {/* Geographic region watermark */}
        <text
          x={projectLonLatToSvg(4.1, 4.08).x}
          y={projectLonLatToSvg(4.1, 4.08).y}
          className="mc-map-water-label"
          aria-hidden="true"
        >
          GULF OF GUINEA
        </text>

        {/* Corner HUD overlays */}
        <g className="mc-map-hud" aria-hidden="true">
          <rect x={topLeft.x + 10} y={topLeft.y + 10} width="248" height="20" className="mc-map-hud-box" />
          <text x={topLeft.x + 16} y={topLeft.y + 23} className="mc-map-hud-text">
            NLGCP-NG // GRS80 · VERIFIED ECEF ONLY
          </text>

          <rect
            x={bottomRight.x - 196}
            y={topLeft.y + 10}
            width="156"
            height="20"
            className="mc-map-hud-box"
          />
          <text x={bottomRight.x - 188} y={topLeft.y + 23} className="mc-map-hud-text-muted">
            COVERAGE RINGS: DISABLED
          </text>
        </g>

        {/* North arrow */}
        <g
          transform={`translate(${bottomRight.x - 20}, ${topLeft.y + 22})`}
          className="mc-map-compass"
          aria-hidden="true"
        >
          <path d="M0,-10 L3.5,4 L0,1.5 L-3.5,4 Z" fill="currentColor" />
          <text x="0" y="14" textAnchor="middle" className="mc-map-tick">
            N
          </text>
        </g>

        {/* Verified API Station Markers (zero synthetic coordinates, zero coverage polygons) */}
        <g className="mc-map-stations">
          {features.map((feat) => {
            const { x, y } = projectLonLatToSvg(
              feat.verified.geodetic.lonDeg,
              feat.verified.geodetic.latDeg,
            );
            const isSelected = feat.station.station_id === selectedStationId;
            const isLive = feat.station.live_stream_connected;
            const hasPartialUnverified = feat.verified.hasUnverifiedEpochs;
            const offset = LABEL_OFFSETS[feat.station.station_id] ?? {
              dx: 12,
              dy: 4,
              anchor: "start" as const,
            };

            // Partial/unverified outranks live: a connected station with
            // unverified epochs must not render as cleanly live.
            const markerClass = hasPartialUnverified
              ? "mc-map-marker--partial"
              : isLive
                ? "mc-map-marker--live"
                : "mc-map-marker--archive";

            const labelBoxX = offset.anchor === "start" ? offset.dx - 3 : offset.dx - 39;

            return (
              <g
                key={feat.station.station_id}
                transform={`translate(${x}, ${y})`}
                className={`mc-map-marker ${markerClass}${
                  isSelected ? " mc-map-marker--selected" : ""
                }`}
                role="button"
                tabIndex={0}
                aria-pressed={isSelected}
                aria-label={`Station ${feat.station.station_id}, ${formatLatLon(
                  feat.verified.geodetic,
                )}, ${feat.verified.referenceFrame} verified archive, live stream ${
                  isLive ? "connected" : "disconnected"
                }`}
                onClick={() => onSelectStation(feat.station.station_id)}
                onKeyDown={(ev) => {
                  if (ev.key === "Enter" || ev.key === " ") {
                    ev.preventDefault();
                    onSelectStation(feat.station.station_id);
                  }
                }}
              >
                <circle r="15" className="mc-map-hit" />

                {/* Precision crosshair targeting reticle on selected station */}
                {isSelected ? (
                  <g className="mc-map-reticle" aria-hidden="true">
                    <path d="M-13,-7 L-13,-13 L-7,-13" />
                    <path d="M7,-13 L13,-13 L13,-7" />
                    <path d="M13,7 L13,13 L7,13" />
                    <path d="M-7,13 L-13,13 L-13,7" />
                    <line x1="-18" y1="0" x2="-10" y2="0" />
                    <line x1="10" y1="0" x2="18" y2="0" />
                    <line x1="0" y1="-18" x2="0" y2="-10" />
                    <line x1="0" y1="10" x2="0" y2="18" />
                  </g>
                ) : null}

                {/* Geodetic monument ring + micro axis ticks */}
                <circle
                  r="6.5"
                  className="mc-map-ring"
                  strokeDasharray={hasPartialUnverified ? "3 2" : undefined}
                />
                <circle r="2.6" className="mc-map-core" />

                {/* Station ID plaque */}
                {isSelected ? (
                  <rect
                    x={labelBoxX}
                    y={offset.dy - 10.5}
                    width="44"
                    height="14"
                    rx="1"
                    className="mc-map-label-plaque"
                  />
                ) : null}
                <text
                  x={offset.dx}
                  y={offset.dy}
                  textAnchor={offset.anchor}
                  className="mc-map-station-label"
                >
                  {feat.station.station_id}
                </text>
              </g>
            );
          })}
        </g>

        {/* Bottom-left survey scale bar (calibrated at 9°N) */}
        <g
          transform={`translate(${topLeft.x + 14}, ${bottomRight.y - 14})`}
          className="mc-map-scalebar"
          aria-hidden="true"
        >
          <rect x="0" y="-3" width={scale200Px / 2} height="3" className="mc-map-scale-fill" />
          <rect
            x={scale200Px / 2}
            y="-3"
            width={scale200Px / 2}
            height="3"
            className="mc-map-scale-hollow"
          />
          <line x1="0" y1="-6" x2="0" y2="2" />
          <line x1={scale200Px / 2} y1="-5" x2={scale200Px / 2} y2="2" />
          <line x1={scale200Px} y1="-6" x2={scale200Px} y2="2" />
          <text x="0" y="-9" textAnchor="start" className="mc-map-tick">
            0
          </text>
          <text x={scale200Px / 2} y="-9" textAnchor="middle" className="mc-map-tick">
            100
          </text>
          <text x={scale200Px + 3} y="-9" textAnchor="start" className="mc-map-tick">
            200 km (9°N)
          </text>
        </g>

        {/* Bottom-right live selected-station HUD readout */}
        {selectedFeature ? (
          <g className="mc-map-hud" aria-hidden="true">
            <rect
              x={bottomRight.x - 278}
              y={bottomRight.y - 28}
              width="268"
              height="20"
              className="mc-map-hud-box"
            />
            <text x={bottomRight.x - 270} y={bottomRight.y - 15} className="mc-map-hud-text">
              {selectedFeature.station.station_id} · {formatLatLon(selectedFeature.verified.geodetic)} · h{" "}
              {selectedFeature.verified.geodetic.ellipsoidalHeightM.toFixed(1)}m
            </text>
          </g>
        ) : null}

        {/* Outer plot bezel frame */}
        <rect
          x={topLeft.x}
          y={topLeft.y}
          width={plotW}
          height={plotH}
          className="mc-map-frame"
        />
      </svg>

      {loading && features.length === 0 ? (
        <div className="mc-map-status-overlay" role="status">
          SYNCING VERIFIED STATION COORDINATES...
        </div>
      ) : errorMessage && features.length === 0 ? (
        <div className="mc-map-status-overlay mc-map-status-overlay--error" role="alert">
          Unable to load verified station coordinates ({errorMessage}). Zero fallback coordinates
          rendered.
        </div>
      ) : features.length === 0 ? (
        <div className="mc-map-status-overlay" role="status">
          No verified station coordinates returned by control-plane API.
        </div>
      ) : null}
    </div>
  );
}
