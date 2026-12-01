/**
 * Standard GRS80 geodetic coordinate utilities for converting API-verified
 * ECEF (X, Y, Z) station coordinates into geodetic (latitude, longitude, height).
 *
 * Reference ellipsoid: GRS80 (adopted by ITRF / IGS05 / IGS08 / IGS20):
 *   a = 6378137.0 m
 *   1/f = 298.257222101
 *
 * Fail-closed: rejects missing, non-finite, or physically implausible coordinates.
 */

import type { StationEpochRecord, StationRecord } from "./api/types";

export const GRS80_A_M = 6378137.0;
export const GRS80_INV_F = 298.257222101;
export const GRS80_F = 1 / GRS80_INV_F;
export const GRS80_E2 = 2 * GRS80_F - GRS80_F * GRS80_F;

const MIN_EARTH_RADIUS_M = 6_300_000;
const MAX_EARTH_RADIUS_M = 6_450_000;
const RAD_TO_DEG = 180 / Math.PI;

export interface EcefCoords {
  xM: number;
  yM: number;
  zM: number;
}

export interface GeodeticCoords {
  latDeg: number;
  lonDeg: number;
  ellipsoidalHeightM: number;
}

export interface VerifiedStationCoordinate {
  stationId: string;
  epochWindow: string;
  referenceFrame: string;
  coordinateEpoch: string | null;
  verificationStatus: string;
  ecef: EcefCoords;
  geodetic: GeodeticCoords;
  antennaType: string | null;
  receiverType: string | null;
  hasUnverifiedEpochs: boolean;
  verifiedEpochCount: number;
  totalEpochCount: number;
}

/**
 * Parse ECEF string triplet from /api/v1/stations fail-closed.
 */
export function parseEcefStrings(
  xStr: string | null | undefined,
  yStr: string | null | undefined,
  zStr: string | null | undefined,
): EcefCoords | null {
  if (!xStr || !yStr || !zStr) {
    return null;
  }
  const xM = Number(xStr.trim());
  const yM = Number(yStr.trim());
  const zM = Number(zStr.trim());
  if (!Number.isFinite(xM) || !Number.isFinite(yM) || !Number.isFinite(zM)) {
    return null;
  }
  const radius = Math.hypot(xM, yM, zM);
  if (radius < MIN_EARTH_RADIUS_M || radius > MAX_EARTH_RADIUS_M) {
    return null;
  }
  return { xM, yM, zM };
}

/**
 * Convert ECEF (X, Y, Z) in metres to GRS80 geodetic coordinates via Bowring's
 * iterative closed-form normal-section algorithm (converges to < 1e-12 rad).
 */
export function ecefToGeodeticGrs80(ecef: EcefCoords): GeodeticCoords {
  const { xM: x, yM: y, zM: z } = ecef;
  const p = Math.hypot(x, y);
  const lonRad = Math.atan2(y, x);

  if (p < 1e-9) {
    const latRad = z >= 0 ? Math.PI / 2 : -Math.PI / 2;
    const b = GRS80_A_M * (1 - GRS80_F);
    return {
      latDeg: latRad * RAD_TO_DEG,
      lonDeg: 0,
      ellipsoidalHeightM: Math.abs(z) - b,
    };
  }

  let latRad = Math.atan2(z, p * (1 - GRS80_E2));
  let n = GRS80_A_M;

  for (let i = 0; i < 12; i += 1) {
    const sinLat = Math.sin(latRad);
    n = GRS80_A_M / Math.sqrt(1 - GRS80_E2 * sinLat * sinLat);
    const nextLat = Math.atan2(z + GRS80_E2 * n * sinLat, p);
    if (Math.abs(nextLat - latRad) < 1e-13) {
      latRad = nextLat;
      break;
    }
    latRad = nextLat;
  }

  const sinLat = Math.sin(latRad);
  const cosLat = Math.cos(latRad);
  n = GRS80_A_M / Math.sqrt(1 - GRS80_E2 * sinLat * sinLat);
  const heightM =
    Math.abs(cosLat) > 1e-10
      ? p / cosLat - n
      : Math.abs(z) / Math.abs(sinLat) - n * (1 - GRS80_E2);

  return {
    latDeg: latRad * RAD_TO_DEG,
    lonDeg: lonRad * RAD_TO_DEG,
    ellipsoidalHeightM: heightM,
  };
}

function isVerifiedEpoch(epoch: StationEpochRecord): boolean {
  const status = (epoch.verification_status ?? "").trim().toUpperCase();
  return epoch.truth_ready === true && status.startsWith("VERIFIED_");
}

function epochSortOrder(epoch: StationEpochRecord): number {
  const numeric = Number(epoch.coordinate_epoch ?? "");
  if (Number.isFinite(numeric) && numeric > 0) {
    return numeric;
  }
  return 0;
}

/**
 * Extract the latest API-verified station coordinate from a StationRecord.
 * Returns null if the station has zero truth-ready verified ECEF coordinates.
 */
export function extractVerifiedStationCoordinate(
  station: StationRecord,
): VerifiedStationCoordinate | null {
  const verifiedEpochs: Array<{ epoch: StationEpochRecord; ecef: EcefCoords }> = [];
  let hasUnverifiedEpochs = false;

  for (const epoch of station.epochs) {
    if (!isVerifiedEpoch(epoch)) {
      hasUnverifiedEpochs = true;
      continue;
    }
    const ecef = parseEcefStrings(epoch.ecef_x_m, epoch.ecef_y_m, epoch.ecef_z_m);
    if (ecef) {
      verifiedEpochs.push({ epoch, ecef });
    } else {
      hasUnverifiedEpochs = true;
    }
  }

  if (verifiedEpochs.length === 0) {
    return null;
  }

  verifiedEpochs.sort((a, b) => epochSortOrder(b.epoch) - epochSortOrder(a.epoch));
  const best = verifiedEpochs[0];

  return {
    stationId: station.station_id,
    epochWindow: best.epoch.epoch_window ?? "UNKNOWN",
    referenceFrame: best.epoch.reference_frame ?? "UNKNOWN",
    coordinateEpoch: best.epoch.coordinate_epoch ?? null,
    verificationStatus: best.epoch.verification_status ?? "UNKNOWN",
    ecef: best.ecef,
    geodetic: ecefToGeodeticGrs80(best.ecef),
    antennaType: best.epoch.antenna_type ?? null,
    receiverType: best.epoch.receiver_type ?? null,
    hasUnverifiedEpochs,
    verifiedEpochCount: verifiedEpochs.length,
    totalEpochCount: station.epochs.length,
  };
}

/**
 * Compute exact 3D ECEF Euclidean chord distance in kilometres between two verified points.
 */
export function ecefBaselineKm(a: EcefCoords, b: EcefCoords): number {
  return Math.hypot(b.xM - a.xM, b.yM - a.yM, b.zM - a.zM) / 1000;
}

export function formatLatLon(geodetic: GeodeticCoords): string {
  const latHem = geodetic.latDeg >= 0 ? "N" : "S";
  const lonHem = geodetic.lonDeg >= 0 ? "E" : "W";
  return `${Math.abs(geodetic.latDeg).toFixed(4)}°${latHem}, ${Math.abs(geodetic.lonDeg).toFixed(
    4,
  )}°${lonHem}`;
}
