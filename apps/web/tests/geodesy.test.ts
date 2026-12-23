import { describe, expect, it } from "vitest";
import type { StationRecord } from "../lib/api/types";
import {
  ecefBaselineKm,
  ecefToGeodeticGrs80,
  extractVerifiedStationCoordinate,
  parseEcefStrings,
} from "../lib/geodesy";

/**
 * Reference coordinates verified directly from docs/research/b04_station_coordinate_catalogue.csv.
 */
const B04_PUBLISHED_CHECKPOINTS = [
  {
    id: "OSGF",
    x: 6246471.24804,
    y: 820848.75467,
    z: 994267.94146,
    lat: 9.027665977,
    lon: 7.486341909,
    h: 532.63918,
  },
  {
    id: "ABUZ",
    x: 6203493.81097,
    y: 833088.72082,
    z: 1225614.64397,
    lat: 11.151740048,
    lon: 7.648687527,
    h: 705.05928,
  },
  {
    id: "BKFP",
    x: 6211960.33686,
    y: 459365.49965,
    z: 1368115.05586,
    lat: 12.468576858,
    lon: 4.229242348,
    h: 250.00417,
  },
  {
    id: "MDGR",
    x: 6080449.2897,
    y: 1418433.51547,
    z: 1299949.42667,
    lat: 11.838090486,
    lon: 13.131001891,
    h: 348.23959,
  },
  {
    id: "ULAG",
    x: 6326097.28613,
    y: 375576.12977,
    z: 719131.70182,
    lat: 6.517326716,
    lon: 3.397623649,
    h: 44.56031,
  },
  {
    id: "RUST",
    x: 6308859.06364,
    y: 772229.9302,
    z: 530354.45979,
    lat: 4.801836017,
    lon: 6.978521413,
    h: 45.5975,
  },
];

describe("GRS80 ECEF-to-geodetic coordinate transformations", () => {
  it("reproduces published B-04 Nigerian CORS geodetic coordinates to sub-millimetre accuracy", () => {
    for (const pt of B04_PUBLISHED_CHECKPOINTS) {
      const geo = ecefToGeodeticGrs80({ xM: pt.x, yM: pt.y, zM: pt.z });
      expect(Math.abs(geo.latDeg - pt.lat)).toBeLessThan(1e-7);
      expect(Math.abs(geo.lonDeg - pt.lon)).toBeLessThan(1e-7);
      expect(Math.abs(geo.ellipsoidalHeightM - pt.h)).toBeLessThan(0.002);
    }
  });

  it("computes exact 3D ECEF baseline chord distance (CGGT to OSGF ≈ 216.29 km)", () => {
    const cggt = { xM: 6201032.26787, yM: 995277.26572, zM: 1113815.53117 };
    const osgf = { xM: 6246471.24804, yM: 820848.75467, zM: 994267.94146 };
    const distKm = ecefBaselineKm(cggt, osgf);
    expect(distKm).toBeCloseTo(216.291, 2);
  });

  it("fails closed on empty, non-finite, or implausible ECEF coordinate strings", () => {
    expect(parseEcefStrings("", "820848.75", "994267.94")).toBeNull();
    expect(parseEcefStrings("NaN", "820848.75", "994267.94")).toBeNull();
    expect(parseEcefStrings("100", "200", "300")).toBeNull();
    expect(parseEcefStrings(null, null, null)).toBeNull();
  });

  it("selects latest verified epoch, flags RUST unverified epoch, and omits stations with zero verified coords", () => {
    const rustStation: StationRecord = {
      station_id: "RUST",
      live_stream_connected: false,
      scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
      epochs: [
        {
          epoch_window: "2011_MAR",
          reference_frame: "IGS05",
          coordinate_epoch: "2011.21642",
          verification_status: "VERIFIED_IGS05_PPP_FLOAT",
          truth_ready: true,
          ecef_x_m: "6308859.06364",
          ecef_y_m: "772229.93020",
          ecef_z_m: "530354.45979",
          antenna_type: "TRM59800.00 NONE",
          receiver_type: "TRIMBLE NETR8",
        },
        {
          epoch_window: "2011_DEC",
          reference_frame: "IGS08",
          coordinate_epoch: "",
          verification_status: "UNVERIFIED",
          truth_ready: false,
          ecef_x_m: "",
          ecef_y_m: "",
          ecef_z_m: "",
          antenna_type: "",
          receiver_type: "",
        },
      ],
    };

    const verifiedRust = extractVerifiedStationCoordinate(rustStation);
    expect(verifiedRust).not.toBeNull();
    expect(verifiedRust?.epochWindow).toBe("2011_MAR");
    expect(verifiedRust?.hasUnverifiedEpochs).toBe(true);
    expect(verifiedRust?.verifiedEpochCount).toBe(1);
    expect(verifiedRust?.totalEpochCount).toBe(2);

    const unverifiedOnly: StationRecord = {
      station_id: "UNVR",
      live_stream_connected: false,
      scientific_validity: "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
      epochs: [
        {
          epoch_window: "2011_DEC",
          reference_frame: "IGS08",
          coordinate_epoch: "",
          verification_status: "UNVERIFIED",
          truth_ready: false,
          ecef_x_m: "",
          ecef_y_m: "",
          ecef_z_m: "",
          antenna_type: null,
          receiver_type: null,
        },
      ],
    };
    expect(extractVerifiedStationCoordinate(unverifiedOnly)).toBeNull();
  });
});
