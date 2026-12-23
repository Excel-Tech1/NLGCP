"""Phase 14E ROTI and Geometric DOP Monitoring Module.

Derives genuine, non-fabricated ionospheric irregularity (ROTI) and satellite
geometry (GDOP, PDOP, HDOP, VDOP, TDOP) metrics strictly from verified RINEX
observations and broadcast navigation ephemerides:

- **ROTI (Rate of TEC Index, TECU/min):** Reuses Phase 6
  ``estimate_station_ionosphere()`` (MW+GF cycle-slip screening, bias-free &
  ambiguity-free 30 s ROT, 5-minute rolling ROTI). Returns ``UNAVAILABLE``
  whenever dual-frequency phase continuity or broadcast orbits are absent.
- **DOP (GDOP/PDOP/HDOP/VDOP/TDOP):** Computes exact topocentric design matrix
  ``H = [[-cos(el)*sin(az), -cos(el)*cos(az), -sin(el), 1]]`` and ``Q = (H^T H)^-1``
  from verified GPS (+ Galileo where RINEX 3 mixed nav is available) broadcast
  orbits above the configured elevation mask. Explicitly distinguishes geometric
  availability (``ns >= 4``, well-conditioned ``H^T H``) from positioning solution
  availability. Never inserts arbitrary placeholder values.
"""

from __future__ import annotations

import gzip
import math
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import Any

from nlgcp_atmospheric_model.ionosphere_estimation import estimate_station_ionosphere
from nlgcp_atmospheric_model.observations import StationDataset
from nlgcp_atmospheric_model.satellite_geometry import (
    BroadcastEphemeris,
    broadcast_position,
    elevation_azimuth_deg,
    geometry_table,
    gps_datetime_to_tow,
    parse_gps_nav_auto,
)


def _invert_4x4(mat: list[list[float]]) -> list[list[float]] | None:
    """Gauss-Jordan inversion of a 4x4 matrix; returns None if singular/ill-conditioned."""
    aug = [row[:] + [1.0 if r == c else 0.0 for c in range(4)] for r, row in enumerate(mat)]
    for col in range(4):
        pivot_row = max(range(col, 4), key=lambda r: abs(aug[r][col]))
        pivot = aug[pivot_row][col]
        if abs(pivot) < 1e-12:
            return None
        if pivot_row != col:
            aug[col], aug[pivot_row] = aug[pivot_row], aug[col]
        inv_p = 1.0 / aug[col][col]
        aug[col] = [v * inv_p for v in aug[col]]
        for r in range(4):
            if r != col:
                factor = aug[r][col]
                if factor != 0.0:
                    aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(8)]
    return [row[4:] for row in aug]


def compute_dop_from_azel(az_el_deg: list[tuple[float, float]]) -> dict[str, float] | None:
    """Compute exact (gdop, pdop, hdop, vdop, tdop) from (azimuth_deg, elevation_deg) pairs.

    Returns ``None`` when fewer than 4 satellites are available or geometry is singular.
    """
    if len(az_el_deg) < 4:
        return None
    hth = [[0.0] * 4 for _ in range(4)]
    for az_deg, el_deg in az_el_deg:
        az = math.radians(az_deg)
        el = math.radians(el_deg)
        ce = math.cos(el)
        row = [-ce * math.sin(az), -ce * math.cos(az), -math.sin(el), 1.0]
        for r in range(4):
            for c in range(4):
                hth[r][c] += row[r] * row[c]
    q = _invert_4x4(hth)
    if q is None:
        return None
    qe, qn, qu, qt = q[0][0], q[1][1], q[2][2], q[3][3]
    if qe < 0.0 or qn < 0.0 or qu < 0.0 or qt < 0.0:
        return None
    hdop = math.sqrt(qe + qn)
    vdop = math.sqrt(qu)
    pdop = math.sqrt(qe + qn + qu)
    tdop = math.sqrt(qt)
    gdop = math.sqrt(qe + qn + qu + qt)
    if not all(math.isfinite(v) and v <= 999.0 for v in (gdop, pdop, hdop, vdop, tdop)):
        return None
    return {
        "gdop": round(gdop, 4),
        "pdop": round(pdop, 4),
        "hdop": round(hdop, 4),
        "vdop": round(vdop, 4),
        "tdop": round(tdop, 4),
    }


def _parse_galileo_rinex3_ephemerides(nav_path: Path) -> list[BroadcastEphemeris]:
    """Parse RINEX 3 Galileo ('E') Keplerian broadcast ephemerides for geometry/DOP."""
    if not nav_path.is_file():
        return []
    if nav_path.suffix == ".gz":
        with gzip.open(nav_path, "rt", encoding="ascii", errors="replace") as gz_fh:
            lines = gz_fh.read().splitlines()
    else:
        lines = nav_path.read_text(encoding="ascii", errors="replace").splitlines()
    hdr_end = 0
    is_r3 = False
    for idx, ln in enumerate(lines):
        lbl = ln[60:].strip()
        if lbl == "RINEX VERSION / TYPE":
            try:
                is_r3 = float(ln[:9].strip()) >= 3.0
            except ValueError:
                is_r3 = False
        elif lbl == "END OF HEADER":
            hdr_end = idx
            break
    if not is_r3:
        return []

    def _f(seg: str) -> float:
        s = seg.strip().replace("D", "E").replace("d", "e")
        return float(s) if s else 0.0

    ephs: list[BroadcastEphemeris] = []
    i = hdr_end + 1
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if not ln.startswith("E"):
            i += 4 if ln[0] in ("R", "S") else 8
            continue
        if i + 7 >= len(lines):
            break
        try:
            sat_id = f"E{int(ln[1:3]):02d}"
            yr, mo, dy = int(ln[4:8]), int(ln[9:11]), int(ln[12:14])
            hh, mm, ss = int(ln[15:17]), int(ln[18:20]), int(float(ln[21:23]))
            toc_dt = datetime(yr, mo, dy, hh, mm, ss, tzinfo=UTC)
            toc_week, toc_tow = gps_datetime_to_tow(toc_dt)
            af0, af1, af2 = _f(ln[23:42]), _f(ln[42:61]), _f(ln[61:80])
            b1, b2, b3, b4, b5 = (lines[i + k] for k in range(1, 6))
            iode, crs, dn, m0 = _f(b1[4:23]), _f(b1[23:42]), _f(b1[42:61]), _f(b1[61:80])
            cuc, ecc, cus, sqa = _f(b2[4:23]), _f(b2[23:42]), _f(b2[42:61]), _f(b2[61:80])
            toe, cic, om0, cis = _f(b3[4:23]), _f(b3[23:42]), _f(b3[42:61]), _f(b3[61:80])
            i0, crc, omg, omdot = _f(b4[4:23]), _f(b4[23:42]), _f(b4[42:61]), _f(b4[61:80])
            idot = _f(b5[4:23])
            gal_week = int(round(_f(b5[42:61])))
            # Galileo week in RINEX 3.04 is aligned to GPS week number
            toe_week = gal_week if gal_week > 1000 else toc_week
            if 0.0 <= ecc < 1.0 and sqa > 1000.0:
                ephs.append(
                    BroadcastEphemeris(
                        satellite_id=sat_id,
                        toc_week=toc_week,
                        toc_tow_s=toc_tow,
                        af0_s=af0,
                        af1_s_s=af1,
                        af2_s_s2=af2,
                        iode=iode,
                        crs_m=crs,
                        delta_n_rad_s=dn,
                        m0_rad=m0,
                        cuc_rad=cuc,
                        e=ecc,
                        cus_rad=cus,
                        sqrt_a_m_sqrt=sqa,
                        toe_tow_s=toe,
                        toe_week=toe_week,
                        cic_rad=cic,
                        omega0_rad=om0,
                        cis_rad=cis,
                        i0_rad=i0,
                        crc_m=crc,
                        omega_rad=omg,
                        omega_dot_rad_s=omdot,
                        idot_rad_s=idot,
                        health=0,
                    )
                )
        except (ValueError, IndexError):
            pass
        i += 8
    return ephs


def _select_nearest_eph(
    ephs: list[BroadcastEphemeris], week: int, tow_s: float
) -> BroadcastEphemeris | None:
    best: BroadcastEphemeris | None = None
    best_dt = 14_400.0
    for e in ephs:
        dt = abs((tow_s - e.toe_tow_s) + (week - e.toe_week) * 604_800.0)
        if dt <= best_dt:
            best_dt = dt
            best = e
    return best


def compute_roti_and_dop_monitoring(
    *,
    station_dataset: StationDataset,
    station_ecef_m: tuple[float, float, float],
    staged_nav_path: Path | None,
    elevation_mask_deg: float = 15.0,
    include_galileo_dop: bool = True,
    max_epochs: int | None = None,
) -> dict[str, Any]:
    """Compute genuine ROTI (GPS dual-freq phase TEC) and geometric DOP series.

    Never fabricates values: returns explicit ``status='UNAVAILABLE'`` with
    reason if navigation data or dual-frequency observations are absent.
    """
    if staged_nav_path is None or not staged_nav_path.is_file():
        return {
            "roti": {"status": "UNAVAILABLE", "reason": "missing_navigation_ephemeris"},
            "dop": {"status": "UNAVAILABLE", "reason": "missing_navigation_ephemeris"},
            "per_epoch_max_roti": {},
            "per_epoch_pdop": {},
        }

    gps_ephs = parse_gps_nav_auto(staged_nav_path)
    if not gps_ephs:
        return {
            "roti": {"status": "UNAVAILABLE", "reason": "no_gps_ephemerides_parsed"},
            "dop": {"status": "UNAVAILABLE", "reason": "no_gps_ephemerides_parsed"},
            "per_epoch_max_roti": {},
            "per_epoch_pdop": {},
        }

    gal_ephs = _parse_galileo_rinex3_ephemerides(staged_nav_path) if include_galileo_dop else []
    gal_by_sat: dict[str, list[BroadcastEphemeris]] = {}
    for e in gal_ephs:
        gal_by_sat.setdefault(e.satellite_id, []).append(e)

    epochs = station_dataset.epochs[:max_epochs] if max_epochs else station_dataset.epochs
    if not epochs:
        return {
            "roti": {"status": "UNAVAILABLE", "reason": "no_observation_epochs"},
            "dop": {"status": "UNAVAILABLE", "reason": "no_observation_epochs"},
            "per_epoch_max_roti": {},
            "per_epoch_pdop": {},
        }

    # Build topocentric table for GPS via existing Phase 6 satellite_geometry
    subset_ds = StationDataset(
        station_id=station_dataset.station_id,
        header=station_dataset.header,
        epochs=list(epochs),
        data={ep: station_dataset.data[ep] for ep in epochs if ep in station_dataset.data},
    )
    gps_sats = sorted(
        {sid for ep_map in subset_ds.data.values() for sid in ep_map if sid.startswith("G")}
    )
    topo_rows, _topo_exclusions = geometry_table(
        epochs=list(epochs),
        satellites=gps_sats,
        station_coords={station_dataset.station_id: station_ecef_m},
        nav_records=gps_ephs,
        nav_hash="phase14e",
    )
    topo_map: dict[tuple[str, str], tuple[float, float]] = {
        (t.epoch_iso, t.satellite_id): (t.elevation_deg, t.azimuth_deg) for t in topo_rows
    }

    # 1. ROTI via Phase 6 estimate_station_ionosphere
    iono_pts, _iono_diag = estimate_station_ionosphere(
        subset_ds,
        station_ecef_m,
        topo_map,
        min_elevation_deg=elevation_mask_deg,
        roti_window_s=300.0,
    )
    roti_by_ep: dict[str, list[float]] = {}
    all_roti: list[float] = []
    for pt in iono_pts:
        if pt.roti_tecu_per_min is not None and math.isfinite(pt.roti_tecu_per_min):
            roti_by_ep.setdefault(pt.epoch_iso, []).append(pt.roti_tecu_per_min)
            all_roti.append(pt.roti_tecu_per_min)

    per_epoch_max_roti: dict[str, float] = {
        ep: round(max(vals), 4) for ep, vals in sorted(roti_by_ep.items())
    }
    if all_roti:
        s_roti = sorted(all_roti)
        p95_idx = min(len(s_roti) - 1, int(round(0.95 * (len(s_roti) - 1))))
        roti_summary: dict[str, Any] = {
            "status": "AVAILABLE",
            "method": "Phase 6 dual-freq GPS L1/L2 phase-derived GF TEC (30 s ROT, 300 s ROTI)",
            "elevation_mask_deg": elevation_mask_deg,
            "epochs_with_roti": len(per_epoch_max_roti),
            "expected_epochs": len(epochs),
            "roti_epoch_coverage_pct": round(100.0 * len(per_epoch_max_roti) / len(epochs), 2),
            "sample_count": len(all_roti),
            "mean_tecu_per_min": round(fmean(all_roti), 4),
            "p95_tecu_per_min": round(s_roti[p95_idx], 4),
            "max_tecu_per_min": round(s_roti[-1], 4),
            "disturbed_samples_gt_0p5": sum(1 for v in all_roti if v > 0.5),
            "disturbed_fraction_pct": round(
                100.0 * sum(1 for v in all_roti if v > 0.5) / len(all_roti), 2
            ),
        }
    else:
        roti_summary = {
            "status": "UNAVAILABLE",
            "reason": "insufficient_continuous_dual_freq_gps_arcs_for_300s_roti",
            "epochs_with_roti": 0,
            "expected_epochs": len(epochs),
        }

    # 2. Geometric DOP (GPS-only and GPS+Galileo where Galileo nav/obs exist)
    per_epoch_pdop: dict[str, float] = {}
    gps_dops: list[dict[str, float]] = []
    mgnss_dops: list[dict[str, float]] = []
    gal_used_epochs = 0

    for ep in epochs:
        sat_map = subset_ds.data.get(ep, {})
        moment = datetime.fromisoformat(ep)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        week, tow_s = gps_datetime_to_tow(moment)

        gps_azel: list[tuple[float, float]] = []
        gal_azel: list[tuple[float, float]] = []
        for sid in sorted(sat_map):
            if sid.startswith("G"):
                el_az = topo_map.get((ep, sid))
                if el_az is not None and el_az[0] >= elevation_mask_deg:
                    gps_azel.append((el_az[1], el_az[0]))
            elif sid.startswith("E") and sid in gal_by_sat:
                eph = _select_nearest_eph(gal_by_sat[sid], week, tow_s)
                if eph is not None:
                    try:
                        sx, sy, sz = broadcast_position(eph, week, tow_s)
                        el_deg, az_deg = elevation_azimuth_deg(station_ecef_m, (sx, sy, sz))
                        if el_deg >= elevation_mask_deg:
                            gal_azel.append((az_deg, el_deg))
                    except ValueError:
                        continue

        gd = compute_dop_from_azel(gps_azel)
        if gd is not None:
            gps_dops.append(gd)
            per_epoch_pdop[ep] = gd["pdop"]
        if gal_azel:
            gal_used_epochs += 1
        md = compute_dop_from_azel(gps_azel + gal_azel)
        if md is not None:
            mgnss_dops.append(md)

    def _agg_dop(series: list[dict[str, float]], label: str) -> dict[str, Any]:
        if not series:
            return {
                "status": "UNAVAILABLE",
                "constellations": label,
                "geometric_available_epochs": 0,
                "expected_epochs": len(epochs),
                "geometric_availability_pct": 0.0,
            }
        out: dict[str, Any] = {
            "status": "AVAILABLE",
            "constellations": label,
            "elevation_mask_deg": elevation_mask_deg,
            "geometric_available_epochs": len(series),
            "expected_epochs": len(epochs),
            "geometric_availability_pct": round(100.0 * len(series) / len(epochs), 2),
        }
        for key in ("gdop", "pdop", "hdop", "vdop", "tdop"):
            vals = sorted(d[key] for d in series)
            p95_i = min(len(vals) - 1, int(round(0.95 * (len(vals) - 1))))
            out[key] = {
                "mean": round(fmean(vals), 3),
                "p95": round(vals[p95_i], 3),
                "max": round(vals[-1], 3),
                "min": round(vals[0], 3),
            }
        return out

    dop_summary: dict[str, Any] = {
        "gps_only": _agg_dop(gps_dops, "G"),
        "gps_plus_galileo": (
            _agg_dop(mgnss_dops, "G+E")
            if gal_used_epochs > 0
            else {
                "status": "UNAVAILABLE",
                "constellations": "G+E",
                "reason": "no_galileo_observations_or_broadcast_ephemerides",
            }
        ),
        "glonass_dop_note": (
            "GLONASS Runge-Kutta orbit propagation for standalone DOP is not implemented "
            "in Phase 14E; GLONASS geometry is evaluated inside RTKLIB rnx2rtkp."
        ),
    }

    return {
        "roti": roti_summary,
        "dop": dop_summary,
        "per_epoch_max_roti": per_epoch_max_roti,
        "per_epoch_pdop": per_epoch_pdop,
    }
