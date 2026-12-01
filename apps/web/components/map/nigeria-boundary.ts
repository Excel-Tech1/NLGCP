/**
 * Simplified Natural Earth–derived geographic boundary of Nigeria (lon, lat in GRS80 deg),
 * Niger/Benue hydrographic reference lines, and calibrated equirectangular projection helpers
 * for the offline SVG geospatial instrument renderer.
 *
 * Zero external tile servers or network assets. No synthetic station coordinates.
 */

export type LonLat = readonly [lonDeg: number, latDeg: number];

export const NIGERIA_MAP_BOUNDS = {
  minLon: 1.8,
  maxLon: 15.4,
  minLat: 3.5,
  maxLat: 14.5,
  refLatDeg: 9.0,
} as const;

export const SVG_VIEWBOX = {
  width: 780,
  height: 540,
  padLeft: 44,
  padRight: 42,
  padTop: 26,
  padBottom: 30,
} as const;

/**
 * Simplified international boundary polygon of Nigeria (clockwise from SW Badagry coast).
 * Verified mathematically to contain all 9 B-04 Nigerian NIGNET stations.
 */
export const NIGERIA_BORDER_POLYGON: ReadonlyArray<LonLat> = [
  [2.72, 6.38],
  [2.76, 6.95],
  [2.71, 7.62],
  [2.82, 8.28],
  [3.04, 8.85],
  [3.24, 9.42],
  [3.61, 10.12],
  [3.68, 10.78],
  [3.59, 11.42],
  [3.63, 11.82],
  [4.05, 12.48],
  [4.28, 13.06],
  [4.75, 13.52],
  [5.44, 13.86],
  [6.42, 13.62],
  [7.12, 13.34],
  [7.86, 13.32],
  [8.68, 13.02],
  [9.42, 12.92],
  [10.22, 13.34],
  [11.08, 13.38],
  [11.88, 13.32],
  [12.66, 13.42],
  [13.38, 13.68],
  [13.84, 13.64],
  [14.08, 13.08],
  [14.48, 12.44],
  [14.62, 12.06],
  [14.12, 11.42],
  [13.68, 10.76],
  [13.42, 10.22],
  [13.18, 9.62],
  [12.82, 8.95],
  [12.34, 8.38],
  [11.88, 7.68],
  [11.34, 6.96],
  [10.78, 6.62],
  [10.08, 6.72],
  [9.44, 6.46],
  [8.98, 5.88],
  [8.72, 5.18],
  [8.52, 4.72],
  [8.02, 4.52],
  [7.42, 4.46],
  [6.78, 4.38],
  [6.18, 4.28],
  [5.64, 4.54],
  [5.32, 5.18],
  [5.08, 5.74],
  [4.56, 6.18],
  [3.88, 6.42],
  [3.34, 6.42],
  [2.72, 6.38],
];

/**
 * Simplified Niger and Benue river polylines for understated geographic cartographic orientation.
 */
export const RIVER_NIGER_LINE: ReadonlyArray<LonLat> = [
  [3.62, 11.72],
  [4.12, 11.18],
  [4.55, 10.42],
  [4.62, 9.86],
  [4.88, 9.18],
  [5.55, 8.76],
  [6.42, 8.32],
  [6.74, 7.8],
  [6.68, 7.05],
  [6.78, 6.16],
  [6.54, 5.38],
  [6.16, 4.42],
];

export const RIVER_BENUE_LINE: ReadonlyArray<LonLat> = [
  [12.92, 9.34],
  [12.42, 9.25],
  [11.68, 9.48],
  [10.82, 9.15],
  [9.96, 8.38],
  [9.18, 7.98],
  [8.54, 7.74],
  [7.62, 7.96],
  [6.74, 7.8],
];

export const GRATICULE_MAJOR_LONS: ReadonlyArray<number> = [3, 5, 7, 9, 11, 13, 15];
export const GRATICULE_MINOR_LONS: ReadonlyArray<number> = [2, 4, 6, 8, 10, 12, 14];
export const GRATICULE_MAJOR_LATS: ReadonlyArray<number> = [4, 6, 8, 10, 12, 14];
export const GRATICULE_MINOR_LATS: ReadonlyArray<number> = [5, 7, 9, 11, 13];

/**
 * Cosine-latitude-corrected equirectangular projection into SVG viewBox coordinates.
 */
export function projectLonLatToSvg(lonDeg: number, latDeg: number): { x: number; y: number } {
  const { minLon, maxLon, minLat, maxLat, refLatDeg } = NIGERIA_MAP_BOUNDS;
  const { width, height, padLeft, padRight, padTop, padBottom } = SVG_VIEWBOX;

  const cosRef = Math.cos((refLatDeg * Math.PI) / 180);
  const availW = width - padLeft - padRight;
  const availH = height - padTop - padBottom;

  const geoW = (maxLon - minLon) * cosRef;
  const geoH = maxLat - minLat;

  const scale = Math.min(availW / geoW, availH / geoH);
  const usedW = geoW * scale;
  const usedH = geoH * scale;
  const offsetX = padLeft + (availW - usedW) / 2;
  const offsetY = padTop + (availH - usedH) / 2;

  const x = offsetX + (lonDeg - minLon) * cosRef * scale;
  const y = offsetY + (maxLat - latDeg) * scale;

  return {
    x: Math.round(x * 100) / 100,
    y: Math.round(y * 100) / 100,
  };
}

export function scaleBarWidthPx(distanceKm: number): number {
  const kmPerDegLonAtRef =
    111.3195 * Math.cos((NIGERIA_MAP_BOUNDS.refLatDeg * Math.PI) / 180);
  const deltaLon = distanceKm / kmPerDegLonAtRef;
  const p0 = projectLonLatToSvg(NIGERIA_MAP_BOUNDS.minLon, NIGERIA_MAP_BOUNDS.refLatDeg);
  const p1 = projectLonLatToSvg(
    NIGERIA_MAP_BOUNDS.minLon + deltaLon,
    NIGERIA_MAP_BOUNDS.refLatDeg,
  );
  return Math.round((p1.x - p0.x) * 10) / 10;
}

export function buildPolylinePath(points: ReadonlyArray<LonLat>, close = false): string {
  const path = points
    .map(([lon, lat], index) => {
      const { x, y } = projectLonLatToSvg(lon, lat);
      return `${index === 0 ? "M" : "L"}${x},${y}`;
    })
    .join(" ");
  return close ? `${path} Z` : path;
}

export function buildNigeriaBorderPath(): string {
  return buildPolylinePath(NIGERIA_BORDER_POLYGON, true);
}
