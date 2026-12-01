/**
 * Renderer-independent GNSS network map types.
 *
 * Phase 13 renders via an offline-safe SVG geographic map with zero external
 * tile dependencies; a future MapLibre GL renderer can drop into this exact
 * component contract without rewriting parent pages or state management.
 */

import type { ProvenanceClass, StationRecord, SystemState } from "../../lib/api/types";
import type { VerifiedStationCoordinate } from "../../lib/geodesy";

export interface MapStationFeature {
  station: StationRecord;
  verified: VerifiedStationCoordinate;
  connectionState: SystemState;
  provenance: ProvenanceClass;
}

export interface UnplottedStationEntry {
  stationId: string;
  reason: string;
}

export interface GnssMapRendererProps {
  features: ReadonlyArray<MapStationFeature>;
  selectedStationId: string | null;
  onSelectStation: (stationId: string) => void;
  ariaLabel?: string;
}

export interface GnssNetworkMapProps {
  stations: ReadonlyArray<StationRecord>;
  liveCorsStatus: string | null | undefined;
  selectedStationId: string | null;
  onSelectStation: (stationId: string) => void;
  loading?: boolean;
  errorMessage?: string | null;
}
