#!/usr/bin/env python3
"""NLGCP Phase 14D Scientific Closure Audit & Independent Results Verification.

Performs an independent, reproducible audit of Phase 14D without modifying any
Phase 14C/14D core implementation or overwriting original Phase 14D outputs:

- Part A (Sections 5-8):
  * Bit-for-bit reproduction of the 4 affected 2024 standard_brdc_saas runs.
  * Forensic epoch/observation/bit-level audit of GPS G04 at 2024-01-26T01:06:00Z
    across raw RINEX 2.11, RTCM 3.2 MSM4 (1074), and convbin RINEX 3.02.
  * Full 24h rnx2rtkp -x 3 cycle-slip log comparison (Direct vs RTCM).
  * Controlled synthetic-diagnostic isolation of G04 quantization and RTKLIB
    pos2-slipthres sensitivity sweep (0.045, 0.050, 0.055, 0.080, 0.100 m).
- Part B (Sections 9-11):
  * Independent raw-file inspection and recalculation of positioning availability,
    guard-validated FIX availability, rejection-reason histograms, and true ENU
    error distributions of both guard-accepted and guard-rejected Q=1 epochs.
- Part C (Section 12):
  * Independent from-scratch recalculation of all 16 runs (E/N/U/H/V/3D stats)
    and 8 matched-epoch Direct-vs-RTCM comparisons against the preserved
    phase14d_combined_validation_summary.json.

All outputs are written strictly under an isolated audit directory
(default: /home/excellence/nlgcp-data/processed/phase14d-scientific-closure-audit).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import fmean
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "research/rover_benchmark/src",
    "services/correction-service/src",
):
    _p = str(_REPO_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nlgcp_atmospheric_model.observations import read_rinex2_observations  # noqa: E402
from nlgcp_rover_benchmark.rtklib_pipeline import (  # noqa: E402
    locate_rnx2rtkp,
    rtklib_tool_provenance,
)
from nlgcp_rtcm_generation.messages import (  # noqa: E402
    RANGE_MS,
    _round_half_up,
)
from nlgcp_rtcm_generation.spec_decoder import (  # noqa: E402
    decode_rtcm_stream_independent_spec,
)
from nlgcp_single_base.coordinates import (  # noqa: E402
    EcefCoordinate,
    GeodeticCoordinate,
    ecef_delta_to_enu,
    ecef_to_geodetic,
    geodetic_to_ecef,
)
from nlgcp_vrs.network_iar import (  # noqa: E402
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
)

# Exact RTKLIB v2.4.2-p13 GPS L1/L2 constants (src/rtklib.h)
CLIGHT = 299_792_458.0
FREQ1 = 1.57542e9
FREQ2 = 1.22760e9
LAM1 = CLIGHT / FREQ1
LAM2 = CLIGHT / FREQ2
MSM4_FINE_PR_RES_M = RANGE_MS / (1 << 24)
MSM4_FINE_PH_RES_M = RANGE_MS / (1 << 29)
MSM4_ROUGH_RES_M = RANGE_MS / 1024.0


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _percentile(sorted_vals: Sequence[float], q: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (q / 100.0) * (len(sorted_vals) - 1)
    lo = int(math.floor(pos))
    hi = min(len(sorted_vals) - 1, lo + 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac)


def _axis_stats(values: Sequence[float]) -> dict[str, float | None]:
    if not values:
        return {
            "mean_m": None,
            "std_m": None,
            "rms_m": None,
            "p95_abs_m": None,
            "max_abs_m": None,
        }
    mean_v = fmean(values)
    rms_v = math.sqrt(fmean(v * v for v in values))
    std_v = math.sqrt(fmean((v - mean_v) ** 2 for v in values)) if len(values) >= 2 else 0.0
    abs_sorted = sorted(abs(v) for v in values)
    p95_v = _percentile(abs_sorted, 95.0)
    return {
        "mean_m": round(mean_v, 5),
        "std_m": round(std_v, 5),
        "rms_m": round(rms_v, 5),
        "p95_abs_m": round(p95_v, 5) if p95_v is not None else None,
        "max_abs_m": round(abs_sorted[-1], 5),
    }


def _mag_stats(values: Sequence[float]) -> dict[str, float | None]:
    if not values:
        return {
            "mean_m": None,
            "std_m": None,
            "rms_m": None,
            "p95_m": None,
            "max_m": None,
        }
    mean_v = fmean(values)
    rms_v = math.sqrt(fmean(v * v for v in values))
    std_v = math.sqrt(fmean((v - mean_v) ** 2 for v in values)) if len(values) >= 2 else 0.0
    s_vals = sorted(values)
    p95_v = _percentile(s_vals, 95.0)
    return {
        "mean_m": round(mean_v, 5),
        "std_m": round(std_v, 5),
        "rms_m": round(rms_v, 5),
        "p95_m": round(p95_v, 5) if p95_v is not None else None,
        "max_m": round(s_vals[-1], 5),
    }


def parse_pos_independent(pos_path: Path) -> dict[str, Any]:
    """Independently parse an RTKLIB .pos file from raw text without Phase 14D helpers."""
    lines = pos_path.read_text(encoding="utf-8", errors="replace").splitlines()
    header_lines = 0
    blank_lines = 0
    malformed_lines: list[int] = []
    rows: list[dict[str, Any]] = []
    for lineno, raw in enumerate(lines, start=1):
        s = raw.strip()
        if not s:
            blank_lines += 1
            continue
        if s.startswith("%"):
            header_lines += 1
            continue
        t = s.split()
        if len(t) < 15:
            malformed_lines.append(lineno)
            continue
        try:
            dt = datetime.strptime(f"{t[0]} {t[1]}", "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=UTC)
            lat = float(t[2])
            lon = float(t[3])
            h = float(t[4])
            q = int(t[5])
            ns = int(t[6])
            sdn, sde, sdu = float(t[7]), float(t[8]), float(t[9])
            age = float(t[13])
            ratio = float(t[14])
        except ValueError:
            malformed_lines.append(lineno)
            continue
        rows.append(
            {
                "epoch": dt,
                "lat_deg": lat,
                "lon_deg": lon,
                "height_m": h,
                "quality": q,
                "ns": ns,
                "sd_3d_m": math.sqrt(sdn * sdn + sde * sde + sdu * sdu),
                "age_s": age,
                "ratio": ratio,
            }
        )
    return {
        "total_lines": len(lines),
        "header_lines": header_lines,
        "blank_lines": blank_lines,
        "valid_rows": len(rows),
        "malformed_rows": len(malformed_lines),
        "rows": rows,
    }


def compute_independent_run_audit(
    *,
    pos_path: Path,
    truth_ecef: EcefCoordinate,
    obs_date: str,
    baseline_km: float,
    ionosphere_corrected: bool,
) -> dict[str, Any]:
    """Independently compute ENU metrics, availability, FIX stats, and FalseFixGuard audit."""
    parsed = parse_pos_independent(pos_path)
    rows: list[dict[str, Any]] = parsed["rows"]
    ref_geod = ecef_to_geodetic(truth_ecef)

    y, m, d = (int(x) for x in obs_date.split("-"))
    day_start = datetime(y, m, d, 0, 0, 0, tzinfo=UTC)
    expected_grid = {day_start + timedelta(seconds=30 * k) for k in range(2880)}
    observed_epochs = {r["epoch"] for r in rows}
    missing_from_grid = sorted(expected_grid - observed_epochs)
    extra_outside_grid = sorted(observed_epochs - expected_grid)

    east: list[float] = []
    north: list[float] = []
    up: list[float] = []
    horiz: list[float] = []
    vert: list[float] = []
    three_d: list[float] = []
    enu_by_ep: dict[datetime, tuple[float, float, float]] = {}
    guard_in: list[dict[str, Any]] = []
    q_hist: Counter[int] = Counter()

    for r in rows:
        est = geodetic_to_ecef(
            GeodeticCoordinate(
                latitude_deg=r["lat_deg"],
                longitude_deg=r["lon_deg"],
                height_m=r["height_m"],
            )
        )
        e, n, u = ecef_delta_to_enu(
            EcefCoordinate(
                est.x_m - truth_ecef.x_m,
                est.y_m - truth_ecef.y_m,
                est.z_m - truth_ecef.z_m,
            ),
            ref_geod,
        )
        east.append(e)
        north.append(n)
        up.append(u)
        horiz.append(math.hypot(e, n))
        vert.append(abs(u))
        three_d.append(math.sqrt(e * e + n * n + u * u))
        enu_by_ep[r["epoch"]] = (e, n, u)
        q_hist[r["quality"]] += 1
        guard_in.append(
            {
                "quality": r["quality"],
                "ratio": r["ratio"],
                "ns": r["ns"],
                "age_s": r["age_s"],
                "sd_3d_m": r["sd_3d_m"],
                "pos_m": (est.x_m, est.y_m, est.z_m),
            }
        )

    guard = audit_rover_fix_stream(
        guard_in,
        config=FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5),
        baseline_km=baseline_km,
        ionosphere_corrected=ionosphere_corrected,
    )

    accepted_h: list[float] = []
    accepted_v: list[float] = []
    accepted_3d: list[float] = []
    rejected_q1_h: list[float] = []
    rejected_q1_v: list[float] = []
    rejected_q1_3d: list[float] = []
    rejected_q1_true_false_fixes = 0
    escapes = 0
    for r, audit in zip(rows, guard["audits"], strict=True):
        e, n, u = enu_by_ep[r["epoch"]]
        he = math.hypot(e, n)
        ve = abs(u)
        d3 = math.sqrt(e * e + n * n + u * u)
        if audit.validated_status == AmbiguityStatus.FIXED_VALIDATED:
            accepted_h.append(he)
            accepted_v.append(ve)
            accepted_3d.append(d3)
            if he > 0.25 or d3 > 0.40:
                escapes += 1
        elif r["quality"] == 1:
            rejected_q1_h.append(he)
            rejected_q1_v.append(ve)
            rejected_q1_3d.append(d3)
            if he > 0.25 or d3 > 0.40:
                rejected_q1_true_false_fixes += 1

    expected_n = len(expected_grid)
    valid_n = len(rows)
    raw_q1_n = int(q_hist.get(1, 0))
    guard_acc_n = int(guard["validated_fix_epochs"])
    guard_rej_n = int(guard["rejected_q1_epochs"])

    return {
        "file_integrity": {
            "pos_sha256": _sha256_file(pos_path),
            "total_lines": parsed["total_lines"],
            "header_lines": parsed["header_lines"],
            "valid_rows": valid_n,
            "malformed_rows": parsed["malformed_rows"],
            "unique_timestamps": len(observed_epochs),
            "duplicate_timestamps": valid_n - len(observed_epochs),
            "missing_from_expected_2880_grid": len(missing_from_grid),
            "extra_outside_expected_2880_grid": len(extra_outside_grid),
        },
        "availability": {
            "expected_epochs": expected_n,
            "processed_epochs": valid_n + parsed["malformed_rows"],
            "valid_position_epochs": valid_n,
            "missing_epochs": len(missing_from_grid),
            "rejected_epochs": parsed["malformed_rows"],
            "position_availability_pct_of_expected": round(100.0 * valid_n / expected_n, 4),
        },
        "fix_audit": {
            "float_epochs": int(q_hist.get(2, 0)),
            "single_epochs": int(q_hist.get(5, 0)),
            "dgps_epochs": int(q_hist.get(4, 0)),
            "fix_candidate_raw_q1_epochs": raw_q1_n,
            "guard_accepted_fix_epochs": guard_acc_n,
            "guard_rejected_fix_epochs": guard_rej_n,
            "false_fix_escapes": escapes,
            "raw_q1_availability_pct_of_expected": round(100.0 * raw_q1_n / expected_n, 3),
            "guard_fix_availability_pct_of_expected": round(100.0 * guard_acc_n / expected_n, 3),
            "guard_fix_availability_pct_of_valid": (
                round(100.0 * guard_acc_n / valid_n, 3) if valid_n else 0.0
            ),
            "guard_rejection_reasons": dict(sorted(guard["rejection_reasons_histogram"].items())),
            "accepted_fix_true_error": {
                "horiz": _mag_stats(accepted_h),
                "vert": _mag_stats(accepted_v),
                "three_d": _mag_stats(accepted_3d),
            },
            "rejected_q1_true_error": {
                "count": len(rejected_q1_h),
                "exceeding_escape_threshold_count": rejected_q1_true_false_fixes,
                "horiz": _mag_stats(rejected_q1_h),
                "vert": _mag_stats(rejected_q1_v),
                "three_d": _mag_stats(rejected_q1_3d),
            },
        },
        "metrics": {
            "east": _axis_stats(east),
            "north": _axis_stats(north),
            "up": _axis_stats(up),
            "horizontal": _mag_stats(horiz),
            "vertical": _mag_stats(vert),
            "three_d": _mag_stats(three_d),
        },
        "_enu_by_ep": enu_by_ep,
        "_q_by_ep": {r["epoch"]: r["quality"] for r in rows},
    }


def compare_two_runs_independent(run_a: dict[str, Any], run_b: dict[str, Any]) -> dict[str, Any]:
    ea: dict[datetime, tuple[float, float, float]] = run_a["_enu_by_ep"]
    eb: dict[datetime, tuple[float, float, float]] = run_b["_enu_by_ep"]
    qa: dict[datetime, int] = run_a["_q_by_ep"]
    qb: dict[datetime, int] = run_b["_q_by_ep"]
    common = sorted(set(ea) & set(eb))
    de = [eb[t][0] - ea[t][0] for t in common]
    dn = [eb[t][1] - ea[t][1] for t in common]
    du = [eb[t][2] - ea[t][2] for t in common]
    dh = [math.hypot(x, y) for x, y in zip(de, dn, strict=True)]
    d3 = [math.sqrt(x * x + y * y + z * z) for x, y, z in zip(de, dn, du, strict=True)]

    a_h_rms = math.sqrt(fmean(ea[t][0] ** 2 + ea[t][1] ** 2 for t in common))
    b_h_rms = math.sqrt(fmean(eb[t][0] ** 2 + eb[t][1] ** 2 for t in common))
    a_v_rms = math.sqrt(fmean(ea[t][2] ** 2 for t in common))
    b_v_rms = math.sqrt(fmean(eb[t][2] ** 2 for t in common))
    a_3d_rms = math.sqrt(fmean(ea[t][0] ** 2 + ea[t][1] ** 2 + ea[t][2] ** 2 for t in common))
    b_3d_rms = math.sqrt(fmean(eb[t][0] ** 2 + eb[t][1] ** 2 + eb[t][2] ** 2 for t in common))
    q_agree = sum(1 for t in common if qa[t] == qb[t])
    return {
        "common_epochs": len(common),
        "direct_only_epochs": len(ea) - len(common),
        "rtcm_only_epochs": len(eb) - len(common),
        "unmatched_epochs": (len(ea) - len(common)) + (len(eb) - len(common)),
        "quality_code_agreement_count": q_agree,
        "quality_code_agreement_pct": round(100.0 * q_agree / max(1, len(common)), 2),
        "matched_direct_horiz_rms_m": round(a_h_rms, 5),
        "matched_rtcm_horiz_rms_m": round(b_h_rms, 5),
        "horiz_rms_delta_m": round(b_h_rms - a_h_rms, 5),
        "matched_direct_vert_rms_m": round(a_v_rms, 5),
        "matched_rtcm_vert_rms_m": round(b_v_rms, 5),
        "vert_rms_delta_m": round(b_v_rms - a_v_rms, 5),
        "matched_direct_3d_rms_m": round(a_3d_rms, 5),
        "matched_rtcm_3d_rms_m": round(b_3d_rms, 5),
        "three_d_rms_delta_m": round(b_3d_rms - a_3d_rms, 5),
        "epoch_diff": {
            "east": _axis_stats(de),
            "north": _axis_stats(dn),
            "up": _axis_stats(du),
            "horizontal_diff": _mag_stats(dh),
            "three_d_diff": _mag_stats(d3),
        },
        "divergence_timeline": {
            "epochs_3d_diff_gt_1cm": sum(1 for x in d3 if x > 0.01),
            "epochs_3d_diff_gt_5cm": sum(1 for x in d3 if x > 0.05),
            "epochs_3d_diff_gt_10cm": sum(1 for x in d3 if x > 0.10),
            "epochs_3d_diff_gt_50cm": sum(1 for x in d3 if x > 0.50),
            "first_epoch_3d_diff_gt_5cm": next(
                (
                    t.isoformat().replace("+00:00", "Z")
                    for t, x in zip(common, d3, strict=True)
                    if x > 0.05
                ),
                None,
            ),
            "last_epoch_3d_diff_gt_5cm": next(
                (
                    t.isoformat().replace("+00:00", "Z")
                    for t, x in zip(reversed(common), reversed(d3), strict=True)
                    if x > 0.05
                ),
                None,
            ),
            "final_epoch_3d_diff_m": round(d3[-1], 5) if d3 else None,
            "pre_0106_max_3d_diff_m": round(
                max(
                    (
                        x
                        for t, x in zip(common, d3, strict=True)
                        if t < datetime(2024, 1, 26, 1, 6, 0, tzinfo=UTC)
                    ),
                    default=0.0,
                ),
                5,
            ),
            "pre_0106_rms_3d_diff_m": round(
                math.sqrt(
                    fmean(
                        [
                            x * x
                            for t, x in zip(common, d3, strict=True)
                            if t < datetime(2024, 1, 26, 1, 6, 0, tzinfo=UTC)
                        ]
                        or [0.0]
                    )
                ),
                5,
            ),
        },
    }


def _parse_rinex3_gps_obs(rnx3_path: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """Parse reconstructed RINEX 3.02 C1C, L1C, C2P, L2P and LLI flags."""
    lines = rnx3_path.read_text(encoding="ascii", errors="replace").splitlines()
    out: dict[str, dict[str, dict[str, Any]]] = {}
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(">"):
            p = ln[1:].split()
            yr, mo, dy, hh, mm, ss = (
                int(p[0]),
                int(p[1]),
                int(p[2]),
                int(p[3]),
                int(p[4]),
                int(float(p[5])),
            )
            ns = int(p[7])
            ep_key = f"{yr:04d}-{mo:02d}-{dy:02d}T{hh:02d}:{mm:02d}:{ss:02d}.000000"
            sats: dict[str, dict[str, Any]] = {}
            for j in range(1, ns + 1):
                sln = lines[i + j]
                if not sln.startswith("G"):
                    continue
                sat = f"G{int(sln[1:3]):02d}"

                def _col(col_idx: int, line: str = sln) -> tuple[float | None, int | None]:
                    seg = line[3 + col_idx * 16 : 3 + (col_idx + 1) * 16]
                    val = float(seg[:14]) if seg[:14].strip() else None
                    lli_s = seg[14:15].strip() if len(seg) >= 15 else ""
                    return val, (int(lli_s) if lli_s else None)

                c1, _ = _col(0)
                l1, lli1 = _col(1)
                c2, _ = _col(2)
                l2, lli2 = _col(3)
                sats[sat] = {
                    "C1": c1,
                    "L1": l1,
                    "LLI1": lli1,
                    "P2": c2,
                    "L2": l2,
                    "LLI2": lli2,
                }
            out[ep_key] = sats
            i += 1 + ns
        else:
            i += 1
    return out


def _run_rnx2rtkp(
    *,
    rnx2rtkp_bin: Path,
    cfg_path: Path,
    rover_obs: Path,
    base_obs: Path,
    nav_path: Path,
    base_ecef: tuple[float, float, float],
    pos_path: Path,
    trace_level: int = 0,
) -> dict[str, Any]:
    pos_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(rnx2rtkp_bin),
        "-k",
        str(cfg_path),
        "-ts",
        "2024/01/26",
        "00:00:00",
        "-te",
        "2024/01/26",
        "23:59:30",
        "-ti",
        "0",
        "-r",
        f"{base_ecef[0]:.4f}",
        f"{base_ecef[1]:.4f}",
        f"{base_ecef[2]:.4f}",
        "-o",
        str(pos_path),
    ]
    if trace_level > 0:
        cmd.extend(["-x", str(trace_level)])
    cmd.extend([str(rover_obs), str(base_obs), str(nav_path)])
    t0_iso = _utc_now_iso()
    proc = subprocess.run(cmd, check=False, text=True, capture_output=True, timeout=180.0)
    t1_iso = _utc_now_iso()
    if proc.returncode != 0 or not pos_path.is_file():
        raise RuntimeError(f"rnx2rtkp failed (rc={proc.returncode}): {proc.stderr[:200]}")
    return {
        "command": cmd,
        "started_at_utc": t0_iso,
        "completed_at_utc": t1_iso,
        "return_code": proc.returncode,
        "config_sha256": _sha256_file(cfg_path),
        "pos_sha256": _sha256_file(pos_path),
        "trace_path": str(pos_path) + ".trace" if trace_level > 0 else None,
    }


def _parse_trace_slips(trace_path: Path) -> dict[str, Any]:
    """Extract all GF_L1_L2 and LLI cycle-slip events from an RTKLIB .pos.trace file."""
    gf_slips: list[dict[str, Any]] = []
    lli_slips: list[dict[str, Any]] = []
    gf_re = re.compile(
        r"^2\s+(\d\d:\d\d:\d\d\.\d\d):\s+slip detected "
        r"\(sat=\s*(\d+)\s+GF_L1_L2=([-\d.]+)\s+([-\d.]+)\)"
    )
    lli_re = re.compile(
        r"^2\s+(\d\d:\d\d:\d\d\.\d\d):\s+slip detected \(sat=\s*(\d+)\s+rcv=(\d+)\s+LLI(\d)=(\d)\)"
    )
    with trace_path.open("r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            m_gf = gf_re.match(ln)
            if m_gf:
                g0, g1 = float(m_gf.group(3)), float(m_gf.group(4))
                gf_slips.append(
                    {
                        "time_hms": m_gf.group(1),
                        "sat": f"G{int(m_gf.group(2)):02d}",
                        "g0_m": g0,
                        "g1_m": g1,
                        "delta_gf_m": round(g1 - g0, 6),
                    }
                )
                continue
            m_lli = lli_re.match(ln)
            if m_lli:
                lli_slips.append(
                    {
                        "time_hms": m_lli.group(1),
                        "sat": f"G{int(m_lli.group(2)):02d}",
                        "rcv": int(m_lli.group(3)),
                        "freq": int(m_lli.group(4)),
                        "lli": int(m_lli.group(5)),
                    }
                )
    return {
        "gf_slip_count": len(gf_slips),
        "lli_slip_count": len(lli_slips),
        "gf_slips": gf_slips,
        "lli_slips_by_rcv": dict(Counter(str(x["rcv"]) for x in lli_slips)),
    }


def _extract_rinex2_sat_ssi(
    rinex2_path: Path, sat_id: str, epochs_prefix: set[str]
) -> dict[str, dict[str, int | None]]:
    """Extract raw RINEX 2.11 signal-strength indicator (SSI 1-9) digits for one satellite."""
    lines = rinex2_path.read_text(encoding="ascii", errors="replace").splitlines()
    obs_types: list[str] = []
    hdr_end = 0
    for idx, ln in enumerate(lines):
        lbl = ln[60:].strip()
        if lbl == "# / TYPES OF OBSERV":
            chunk = ln[6:60].split() if not obs_types else ln[10:60].split()
            obs_types.extend(chunk)
        elif lbl == "END OF HEADER":
            hdr_end = idx
            break
    n_obs = len(obs_types)
    lines_per_sat = (n_obs + 4) // 5
    out: dict[str, dict[str, int | None]] = {}
    i = hdr_end + 1
    while i < len(lines):
        ln = lines[i]
        if len(ln) >= 32 and ln[0] == " " and ln[1:3].strip().isdigit() and ln[28:29] in ("0", "1"):
            yy, mo, dy = int(ln[1:3]), int(ln[4:6]), int(ln[7:9])
            hh, mm, ss = int(ln[10:12]), int(ln[13:15]), int(float(ln[15:26]))
            nsat = int(ln[29:32])
            yr = 2000 + yy if yy < 80 else 1900 + yy
            ep_iso = f"{yr:04d}-{mo:02d}-{dy:02d}T{hh:02d}:{mm:02d}:{ss:02d}.000000"
            sat_str = ln[32:68]
            hdr_rows = 1
            while len(sat_str) < nsat * 3:
                sat_str += lines[i + hdr_rows][32:68]
                hdr_rows += 1
            sats = [sat_str[k * 3 : k * 3 + 3].strip() for k in range(nsat)]
            if ep_iso in epochs_prefix and sat_id in sats:
                spos = sats.index(sat_id)
                sat_start = i + hdr_rows + spos * lines_per_sat
                ssi_map: dict[str, int | None] = {}
                for o_idx, o_name in enumerate(obs_types):
                    row_txt = lines[sat_start + o_idx // 5].ljust(80)
                    col_off = (o_idx % 5) * 16
                    ssi_ch = row_txt[col_off + 15 : col_off + 16].strip()
                    ssi_map[o_name] = int(ssi_ch) if ssi_ch.isdigit() else None
                out[ep_iso] = ssi_map
            i += hdr_rows + nsat * lines_per_sat
        else:
            i += 1
    return out


def _patch_rinex2_g04_epochs(
    *,
    src_rinex2: Path,
    dst_rinex2: Path,
    replacements: dict[str, tuple[float, float]],
) -> None:
    """Create a SYNTHETIC DIAGNOSTIC RINEX 2.11 copy modifying ONLY G04 L1/L2 at specified epochs.

    ``replacements`` maps ``'YY MM DD HH MM SS'`` -> ``(new_L1_cyc, new_L2_cyc)``.
    Preserves header, all other satellites, all other epochs, C1/P1/P2/C2, and SSI/LLI digits.
    """
    lines = src_rinex2.read_text(encoding="ascii", errors="replace").splitlines()
    obs_types: list[str] = []
    hdr_end = 0
    for idx, ln in enumerate(lines):
        lbl = ln[60:].strip()
        if lbl == "# / TYPES OF OBSERV":
            chunk = ln[6:60].split() if not obs_types else ln[10:60].split()
            obs_types.extend(chunk)
        elif lbl == "END OF HEADER":
            hdr_end = idx
            break
    n_obs = len(obs_types)
    l1_idx = obs_types.index("L1")
    l2_idx = obs_types.index("L2")
    lines_per_sat = (n_obs + 4) // 5

    out_lines = list(lines)
    i = hdr_end + 1
    while i < len(out_lines):
        ln = out_lines[i]
        # RINEX 2 epoch header: " 24  1 26  1  6  0.0000000  0 34..."
        if len(ln) >= 32 and ln[0] == " " and ln[1:3].strip().isdigit() and ln[28:29] in ("0", "1"):
            yy = int(ln[1:3])
            mo = int(ln[4:6])
            dy = int(ln[7:9])
            hh = int(ln[10:12])
            mm = int(ln[13:15])
            ss = int(float(ln[15:26]))
            nsat = int(ln[29:32])
            ep_tag = f"{yy:02d} {mo:02d} {dy:02d} {hh:02d} {mm:02d} {ss:02d}"
            sat_str = ln[32:68]
            hdr_rows = 1
            while len(sat_str) < nsat * 3:
                sat_str += out_lines[i + hdr_rows][32:68]
                hdr_rows += 1
            sats = [sat_str[k * 3 : k * 3 + 3].strip() for k in range(nsat)]
            if ep_tag in replacements and "G04" in sats:
                new_l1, new_l2 = replacements[ep_tag]
                g04_pos = sats.index("G04")
                sat_start = i + hdr_rows + g04_pos * lines_per_sat
                for obs_i, new_val in ((l1_idx, new_l1), (l2_idx, new_l2)):
                    row_off = obs_i // 5
                    col_off = (obs_i % 5) * 16
                    row_idx = sat_start + row_off
                    row_txt = out_lines[row_idx].ljust(80)
                    lli_ssi = row_txt[col_off + 14 : col_off + 16]
                    field = f"{new_val:14.3f}{lli_ssi}"
                    out_lines[row_idx] = (
                        row_txt[:col_off] + field + row_txt[col_off + 16 :]
                    ).rstrip()
            i += hdr_rows + nsat * lines_per_sat
        else:
            i += 1

    dst_rinex2.parent.mkdir(parents=True, exist_ok=True)
    dst_rinex2.write_text("\n".join(out_lines) + "\n", encoding="ascii")


def run_audit(data_root: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    p14d_root = data_root / "processed" / "phase14d-rtcm-validation"
    combined_path = p14d_root / "phase14d_combined_validation_summary.json"
    orig_combined = json.loads(combined_path.read_text(encoding="utf-8"))

    rnx2rtkp_bin = locate_rnx2rtkp()
    tool_prov = rtklib_tool_provenance()

    # Locate preserved 2011 and 2024 Phase 14D run directories
    run2011_dir = p14d_root / orig_combined["2011_cggt_osgf"]["run_id"]
    run2024_dir = p14d_root / orig_combined["2024_ekak_phri"]["run_id"]
    truth_2011 = EcefCoordinate(
        *orig_combined["2011_cggt_osgf"]["evaluation_pair"]["rover_station"]["ecef_xyz_m"]
    )
    truth_2024 = EcefCoordinate(
        *orig_combined["2024_ekak_phri"]["evaluation_pair"]["rover_station"]["ecef_xyz_m"]
    )
    base_2024_ecef = tuple(
        orig_combined["2024_ekak_phri"]["evaluation_pair"]["base_station"]["ecef_xyz_m"]
    )
    decoded_2024_ecef = tuple(
        orig_combined["2024_ekak_phri"]["rtcm_decoding"]["clean_room_spec_decoder"][
            "decoded_1005_arp_ecef_m"
        ]
    )

    # =========================================================================
    # PART B & C: Independent Raw-File Availability, FIX, FalseFixGuard & Metric Audit
    # =========================================================================
    independent_runs: dict[str, Any] = {}
    summary_discrepancies: list[dict[str, Any]] = []

    for eval_id, rdir, truth_ecef in (
        ("2011_cggt_osgf", run2011_dir, truth_2011),
        ("2024_ekak_phri", run2024_dir, truth_2024),
    ):
        ev_orig = orig_combined[eval_id]
        obs_date = ev_orig["evaluation_pair"]["observation_date"]
        bl_km = float(ev_orig["evaluation_pair"]["baseline_length_km"])
        independent_runs[eval_id] = {}
        for exp_key, exp_orig in ev_orig["positioning_experiments"].items():
            iono_corr = exp_orig["strategy"] == "long_baseline_est_stec"
            pos_a = (
                rdir
                / "intermediate"
                / "positioning"
                / exp_key
                / "baseline_a_direct_rinex"
                / "solution.pos"
            )
            pos_b = (
                rdir
                / "intermediate"
                / "positioning"
                / exp_key
                / "baseline_b_rtcm_mediated"
                / "solution.pos"
            )
            audit_a = compute_independent_run_audit(
                pos_path=pos_a,
                truth_ecef=truth_ecef,
                obs_date=obs_date,
                baseline_km=bl_km,
                ionosphere_corrected=iono_corr,
            )
            audit_b = compute_independent_run_audit(
                pos_path=pos_b,
                truth_ecef=truth_ecef,
                obs_date=obs_date,
                baseline_km=bl_km,
                ionosphere_corrected=iono_corr,
            )
            comp = compare_two_runs_independent(audit_a, audit_b)

            # Programmatic cross-check against phase14d_combined_validation_summary.json
            for btag, indep, orig_m in (
                (
                    "baseline_a_direct_rinex",
                    audit_a,
                    exp_orig["baseline_a_direct_rinex"]["metrics"],
                ),
                (
                    "baseline_b_rtcm_mediated",
                    audit_b,
                    exp_orig["baseline_b_rtcm_mediated"]["metrics"],
                ),
            ):
                for grp in ("east", "north", "up", "horizontal", "vertical", "three_d"):
                    for mk, mv in indep["metrics"][grp].items():
                        ov = orig_m[grp][mk]
                        if mv is not None and ov is not None and abs(float(mv) - float(ov)) > 1e-5:
                            summary_discrepancies.append(
                                {
                                    "eval_id": eval_id,
                                    "exp_key": exp_key,
                                    "baseline": btag,
                                    "field": f"{grp}.{mk}",
                                    "independent": mv,
                                    "original_json": ov,
                                }
                            )
                orig_sb = orig_m["solution_breakdown"]
                if (
                    indep["fix_audit"]["guard_accepted_fix_epochs"]
                    != orig_sb["fixed_ambiguity_guard_validated"]
                ):
                    summary_discrepancies.append(
                        {
                            "eval_id": eval_id,
                            "exp_key": exp_key,
                            "baseline": btag,
                            "field": "guard_accepted_fix_epochs",
                            "independent": indep["fix_audit"]["guard_accepted_fix_epochs"],
                            "original_json": orig_sb["fixed_ambiguity_guard_validated"],
                        }
                    )

            orig_c = exp_orig["matched_epoch_comparison"]
            for ck in (
                "common_epochs",
                "matched_direct_horiz_rms_m",
                "matched_rtcm_horiz_rms_m",
                "matched_direct_vert_rms_m",
                "matched_rtcm_vert_rms_m",
                "matched_direct_3d_rms_m",
                "matched_rtcm_3d_rms_m",
                "quality_code_agreement_count",
            ):
                if abs(float(comp[ck]) - float(orig_c[ck])) > 1e-5:
                    summary_discrepancies.append(
                        {
                            "eval_id": eval_id,
                            "exp_key": exp_key,
                            "baseline": "matched_epoch_comparison",
                            "field": ck,
                            "independent": comp[ck],
                            "original_json": orig_c[ck],
                        }
                    )

            # Strip private lookup maps before serializing
            clean_a = {k: v for k, v in audit_a.items() if not k.startswith("_")}
            clean_b = {k: v for k, v in audit_b.items() if not k.startswith("_")}
            independent_runs[eval_id][exp_key] = {
                "baseline_a_direct_rinex": clean_a,
                "baseline_b_rtcm_mediated": clean_b,
                "matched_epoch_comparison": comp,
            }

    # =========================================================================
    # PART A — Section 5: Reproducibility of the 4 Affected 2024 Runs + Full 24h Traces
    # =========================================================================
    ekak_raw_obs = run2024_dir / "intermediate" / "rinex" / "EKAK0260.24O"
    phri_raw_obs = run2024_dir / "intermediate" / "rinex" / "PHRI0260.24O"
    ekak_rec_obs = (
        run2024_dir
        / "intermediate"
        / "reconstructed_base"
        / f"{orig_combined['2024_ekak_phri']['run_id']}_base.obs"
    )
    nav_2024 = run2024_dir / "intermediate" / "nav" / "BRDC00IGS_R_20240260000_01D_MN.rnx"
    rtcm_recv_2024 = (
        run2024_dir
        / "rtcm"
        / orig_combined["2024_ekak_phri"]["ntrip_delivery"]["received_rtcm_file"]
    )
    rtcm_gen_2024 = (
        run2024_dir
        / "rtcm"
        / orig_combined["2024_ekak_phri"]["rtcm_generation"]["generated_rtcm_file"]
    )

    repro_dir = out_dir / "part_a_reproduction"
    repro_results: dict[str, Any] = {}
    trace_results: dict[str, Any] = {}

    for mode in ("static", "kinematic"):
        exp_key = f"standard_brdc_saas_{mode}"
        for btag, bobs, becef in (
            ("baseline_a_direct_rinex", ekak_raw_obs, base_2024_ecef),
            ("baseline_b_rtcm_mediated", ekak_rec_obs, decoded_2024_ecef),
        ):
            orig_cfg = run2024_dir / "intermediate" / "positioning" / exp_key / btag / "rtklib.conf"
            orig_pos_sha = orig_combined["2024_ekak_phri"]["positioning_experiments"][exp_key][
                btag
            ]["execution"]["pos_sha256"]
            out_pos = repro_dir / exp_key / btag / "solution.pos"
            exec_meta = _run_rnx2rtkp(
                rnx2rtkp_bin=rnx2rtkp_bin,
                cfg_path=orig_cfg,
                rover_obs=phri_raw_obs,
                base_obs=bobs,
                nav_path=nav_2024,
                base_ecef=(float(becef[0]), float(becef[1]), float(becef[2])),
                pos_path=out_pos,
                trace_level=0,
            )
            audit_r = compute_independent_run_audit(
                pos_path=out_pos,
                truth_ecef=truth_2024,
                obs_date="2024-01-26",
                baseline_km=105.553,
                ionosphere_corrected=False,
            )
            repro_results[f"{exp_key}__{btag}"] = {
                "execution": exec_meta,
                "original_pos_sha256": orig_pos_sha,
                "bit_exact_pos_match": exec_meta["pos_sha256"] == orig_pos_sha,
                "horiz_rms_m": audit_r["metrics"]["horizontal"]["rms_m"],
                "vert_rms_m": audit_r["metrics"]["vertical"]["rms_m"],
                "three_d_rms_m": audit_r["metrics"]["three_d"]["rms_m"],
                "valid_epochs": audit_r["availability"]["valid_position_epochs"],
                "raw_q1_epochs": audit_r["fix_audit"]["fix_candidate_raw_q1_epochs"],
                "guard_fix_epochs": audit_r["fix_audit"]["guard_accepted_fix_epochs"],
            }

            # Full 24h trace run (-x 2 records every slip detected line without multi-GB bloat)
            tr_pos = repro_dir / "traces" / exp_key / btag / "solution.pos"
            tr_meta = _run_rnx2rtkp(
                rnx2rtkp_bin=rnx2rtkp_bin,
                cfg_path=orig_cfg,
                rover_obs=phri_raw_obs,
                base_obs=bobs,
                nav_path=nav_2024,
                base_ecef=(float(becef[0]), float(becef[1]), float(becef[2])),
                pos_path=tr_pos,
                trace_level=2,
            )
            assert tr_meta["trace_path"] is not None
            trace_results[f"{exp_key}__{btag}"] = _parse_trace_slips(Path(tr_meta["trace_path"]))

    # Compare full-day GF slip lists between Direct and RTCM (kinematic & static)
    gf_slip_diffs: dict[str, Any] = {}
    for mode in ("static", "kinematic"):
        exp_key = f"standard_brdc_saas_{mode}"
        a_slips = {
            (x["time_hms"], x["sat"]): x
            for x in trace_results[f"{exp_key}__baseline_a_direct_rinex"]["gf_slips"]
        }
        b_slips = {
            (x["time_hms"], x["sat"]): x
            for x in trace_results[f"{exp_key}__baseline_b_rtcm_mediated"]["gf_slips"]
        }
        only_a = [a_slips[k] for k in sorted(set(a_slips) - set(b_slips))]
        only_b = [b_slips[k] for k in sorted(set(b_slips) - set(a_slips))]
        gf_slip_diffs[mode] = {
            "direct_total_gf_slips": len(a_slips),
            "rtcm_total_gf_slips": len(b_slips),
            "common_gf_slips": len(set(a_slips) & set(b_slips)),
            "direct_only_gf_slips": only_a,
            "rtcm_only_gf_slips": only_b,
        }

    # =========================================================================
    # PART A — Section 6 & 7: G04 Observation-Level & Bit-Level MSM4 Quantization Audit
    # =========================================================================
    ds_ekak = read_rinex2_observations(ekak_raw_obs, "EKAK00NGA", stride=1)
    ds_phri = read_rinex2_observations(phri_raw_obs, "PHRI00NGA", stride=1)
    rec_ekak = _parse_rinex3_gps_obs(ekak_rec_obs)

    # Decode actual RTCM 1074 frames for 01:04:00 - 01:08:00 UTC using clean-room spec_decoder
    spec_decoded = decode_rtcm_stream_independent_spec(rtcm_recv_2024.read_bytes())
    # GPS time of week for 2024-01-26 (Friday = DOW 5 -> 5 * 86400 = 432,000 s)
    # 00:00:00 -> 432_000_000 ms; 01:05:30 -> 435_930_000 ms; 01:06:00 -> 435_960_000 ms
    frame_by_epoch_ms: dict[int, dict[str, Any]] = {}
    for fr in spec_decoded["frames"]:
        if fr.get("message_number") == 1074 and fr.get("decoded"):
            ep_ms = int(fr["fields"]["epoch_ms"])
            frame_by_epoch_ms[ep_ms] = fr["fields"]

    # Window 01:00:00 to 01:15:00 UTC for G04
    window_epochs = [
        f"2024-01-26T{hh:02d}:{mm:02d}:{ss:02d}.000000"
        for hh, mm, ss in (
            (1, m, s) for m in range(0, 16) for s in (0, 30) if not (m == 15 and s == 30)
        )
    ]
    ekak_g04_ssi = _extract_rinex2_sat_ssi(ekak_raw_obs, "G04", set(window_epochs))

    g04_timeline: list[dict[str, Any]] = []
    prev_gf_raw: float | None = None
    prev_gf_msm4: float | None = None
    prev_gf_rec: float | None = None
    prev_gf_base_raw: float | None = None
    prev_gf_rover_raw: float | None = None

    # Recompute exact integer arc offset used for G04 on 1C and 2P from epoch 00:00:00
    g04_rec_at_010530_010600: dict[str, tuple[float, float]] = {}

    for ep_iso in window_epochs:
        b_raw = ds_ekak.data.get(ep_iso, {}).get("G04")
        r_raw = ds_phri.data.get(ep_iso, {}).get("G04")
        b_rec = rec_ekak.get(ep_iso, {}).get("G04")
        if b_raw is None or r_raw is None or b_rec is None:
            continue
        dt_ep = datetime.fromisoformat(ep_iso).replace(tzinfo=UTC)
        # GPS TOW ms (Friday 2024-01-26 = DOW 5)
        tow_ms = (5 * 86400 + dt_ep.hour * 3600 + dt_ep.minute * 60 + dt_ep.second) * 1000
        fr_fields = frame_by_epoch_ms.get(tow_ms)

        # Raw phase & code
        v_bl1, v_bl2 = b_raw.values.get("L1"), b_raw.values.get("L2")
        v_bc1, v_bp2 = b_raw.values.get("C1"), b_raw.values.get("P2")
        v_rl1, v_rl2 = r_raw.values.get("L1"), r_raw.values.get("L2")
        if (
            v_bl1 is None
            or v_bl2 is None
            or v_bc1 is None
            or v_bp2 is None
            or v_rl1 is None
            or v_rl2 is None
        ):
            continue
        b_l1_raw, b_l2_raw = float(v_bl1), float(v_bl2)
        b_c1_raw, b_p2_raw = float(v_bc1), float(v_bp2)
        r_l1_raw, r_l2_raw = float(v_rl1), float(v_rl2)

        # Reconstructed convbin RINEX 3.02 phase
        b_l1_rec = float(b_rec["L1"])
        b_l2_rec = float(b_rec["L2"])
        dn_l1 = round(b_l1_rec - b_l1_raw)
        dn_l2 = round(b_l2_rec - b_l2_raw)

        # Exact bit-level MSM4 quantization math reproducing messages.py
        phase_l1_in_m = (b_l1_raw + dn_l1) * LAM1
        phase_l2_in_m = (b_l2_raw + dn_l2) * LAM2
        rough_scaled = _round_half_up(b_c1_raw * 1024.0 / RANGE_MS)
        rough_int = rough_scaled >> 10
        rough_mod = rough_scaled & 0x3FF
        rough_range_m = ((rough_int << 10) + rough_mod) * RANGE_MS / 1024.0
        fine_ph_l1_code = _round_half_up((phase_l1_in_m - rough_range_m) * (1 << 29) / RANGE_MS)
        fine_ph_l2_code = _round_half_up((phase_l2_in_m - rough_range_m) * (1 << 29) / RANGE_MS)
        msm4_ph_l1_m = rough_range_m + fine_ph_l1_code * MSM4_FINE_PH_RES_M
        msm4_ph_l2_m = rough_range_m + fine_ph_l2_code * MSM4_FINE_PH_RES_M
        msm4_l1_cyc = msm4_ph_l1_m / LAM1
        msm4_l2_cyc = msm4_ph_l2_m / LAM2

        # Cross-check with spec_decoder output on actual received RTCM bytes
        spec_g04_cells = (
            [c for c in fr_fields["cells"] if c["satellite_id"] == 4] if fr_fields else []
        )
        spec_1c = next((c for c in spec_g04_cells if c["signal_id"] == 2), None)
        spec_2p = next((c for c in spec_g04_cells if c["signal_id"] == 9), None)

        # Exact RTKLIB single-difference GF_L1_L2 = (L1_r - L1_b)*LAM1 - (L2_r - L2_b)*LAM2
        gf_raw = (r_l1_raw - b_l1_raw) * LAM1 - (r_l2_raw - b_l2_raw) * LAM2
        gf_msm4 = (r_l1_raw - msm4_l1_cyc) * LAM1 - (r_l2_raw - msm4_l2_cyc) * LAM2
        gf_rec = (r_l1_raw - b_l1_rec) * LAM1 - (r_l2_raw - b_l2_rec) * LAM2

        # Separate station-level (un-differenced) GF to test physical smoothness!
        gf_base_raw = b_l1_raw * LAM1 - b_l2_raw * LAM2
        gf_rover_raw = r_l1_raw * LAM1 - r_l2_raw * LAM2

        dgf_raw = (gf_raw - prev_gf_raw) if prev_gf_raw is not None else None
        dgf_msm4 = (gf_msm4 - prev_gf_msm4) if prev_gf_msm4 is not None else None
        dgf_rec = (gf_rec - prev_gf_rec) if prev_gf_rec is not None else None
        dgf_base_raw = (gf_base_raw - prev_gf_base_raw) if prev_gf_base_raw is not None else None
        dgf_rover_raw = (
            (gf_rover_raw - prev_gf_rover_raw) if prev_gf_rover_raw is not None else None
        )

        # Effective reconstructed base L1/L2 shifted back into raw integer datum for Config C1
        if ep_iso in ("2024-01-26T01:05:30.000000", "2024-01-26T01:06:00.000000"):
            tag = dt_ep.strftime("%y %m %d %H %M %S")
            g04_rec_at_010530_010600[tag] = (b_l1_rec - dn_l1, b_l2_rec - dn_l2)

        g04_timeline.append(
            {
                "epoch_utc": dt_ep.isoformat().replace("+00:00", "Z"),
                "base_raw": {
                    "C1_m": b_c1_raw,
                    "P2_m": b_p2_raw,
                    "L1_cyc": b_l1_raw,
                    "L2_cyc": b_l2_raw,
                    "LLI_L1": b_raw.lli.get("L1"),
                    "LLI_L2": b_raw.lli.get("L2"),
                    "SSI_L1": ekak_g04_ssi.get(ep_iso, {}).get("L1"),
                    "SSI_L2": ekak_g04_ssi.get(ep_iso, {}).get("L2"),
                },
                "rover_raw": {
                    "L1_cyc": r_l1_raw,
                    "L2_cyc": r_l2_raw,
                    "LLI_L1": r_raw.lli.get("L1"),
                    "LLI_L2": r_raw.lli.get("L2"),
                    "S1_dbhz": r_raw.values.get("S1"),
                    "S2_dbhz": r_raw.values.get("S2"),
                },
                "msm4_encoding": {
                    "integer_arc_offset_L1_cyc": dn_l1,
                    "integer_arc_offset_L2_cyc": dn_l2,
                    "rough_int_ms": rough_int,
                    "rough_mod_1024": rough_mod,
                    "rough_range_m": round(rough_range_m, 6),
                    "fine_phase_code_1C": fine_ph_l1_code,
                    "fine_phase_code_2P": fine_ph_l2_code,
                    "spec_decoder_lock_ind_1C": (spec_1c["lock_indicator"] if spec_1c else None),
                    "spec_decoder_lock_ind_2P": (spec_2p["lock_indicator"] if spec_2p else None),
                    "spec_decoder_cnr_1C": spec_1c["cnr_dbhz"] if spec_1c else None,
                    "spec_decoder_ph_diff_1C_m": (
                        round(float(spec_1c["phase_range_m"]) - msm4_ph_l1_m, 9)
                        if spec_1c and spec_1c["phase_range_m"] is not None
                        else None
                    ),
                    "spec_decoder_ph_diff_2P_m": (
                        round(float(spec_2p["phase_range_m"]) - msm4_ph_l2_m, 9)
                        if spec_2p and spec_2p["phase_range_m"] is not None
                        else None
                    ),
                    "msm4_err_L1_mm": round((msm4_ph_l1_m - phase_l1_in_m) * 1000.0, 4),
                    "msm4_err_L2_mm": round((msm4_ph_l2_m - phase_l2_in_m) * 1000.0, 4),
                },
                "convbin_reconstructed": {
                    "L1_cyc": b_l1_rec,
                    "L2_cyc": b_l2_rec,
                    "LLI1": b_rec["LLI1"],
                    "LLI2": b_rec["LLI2"],
                    "total_err_L1_mm": round(((b_l1_rec - dn_l1) - b_l1_raw) * LAM1 * 1000.0, 4),
                    "total_err_L2_mm": round(((b_l2_rec - dn_l2) - b_l2_raw) * LAM2 * 1000.0, 4),
                    "convbin_rinex3_rounding_L1_mm": round(
                        (b_l1_rec - msm4_l1_cyc) * LAM1 * 1000.0, 4
                    ),
                    "convbin_rinex3_rounding_L2_mm": round(
                        (b_l2_rec - msm4_l2_cyc) * LAM2 * 1000.0, 4
                    ),
                },
                "geometry_free": {
                    "gf_sd_raw_m": round(gf_raw, 6),
                    "gf_sd_msm4_m": round(gf_msm4, 6),
                    "gf_sd_rec_m": round(gf_rec, 6),
                    "dgf_sd_raw_m": round(dgf_raw, 6) if dgf_raw is not None else None,
                    "dgf_sd_msm4_m": round(dgf_msm4, 6) if dgf_msm4 is not None else None,
                    "dgf_sd_rec_m": round(dgf_rec, 6) if dgf_rec is not None else None,
                    "dgf_base_only_raw_m": round(dgf_base_raw, 6)
                    if dgf_base_raw is not None
                    else None,
                    "dgf_rover_only_raw_m": round(dgf_rover_raw, 6)
                    if dgf_rover_raw is not None
                    else None,
                    "dist_from_0p050_raw_mm": (
                        round((abs(dgf_raw) - 0.050) * 1000.0, 4) if dgf_raw is not None else None
                    ),
                    "dist_from_0p050_msm4_mm": (
                        round((abs(dgf_msm4) - 0.050) * 1000.0, 4) if dgf_msm4 is not None else None
                    ),
                    "dist_from_0p050_rec_mm": (
                        round((abs(dgf_rec) - 0.050) * 1000.0, 4) if dgf_rec is not None else None
                    ),
                },
            }
        )
        prev_gf_raw = gf_raw
        prev_gf_msm4 = gf_msm4
        prev_gf_rec = gf_rec
        prev_gf_base_raw = gf_base_raw
        prev_gf_rover_raw = gf_rover_raw

    # =========================================================================
    # PART A — Section 7: Controlled Sensitivity Experiments (SYNTHETIC DIAGNOSTIC)
    # =========================================================================
    sens_dir = out_dir / "part_a_sensitivity"
    sens_dir.mkdir(parents=True, exist_ok=True)

    # Config C: SYNTHETIC DIAGNOSTIC — Raw EKAK with ONLY G04 L1/L2 at 01:05:30 & 01:06:00
    # replaced by exact MSM4+convbin quantized values (every other sat & epoch untouched!)
    ekak_diag_c = sens_dir / "SYNTHETIC_DIAGNOSTIC_EKAK_only_G04_010530_010600_quantized.24O"
    _patch_rinex2_g04_epochs(
        src_rinex2=ekak_raw_obs,
        dst_rinex2=ekak_diag_c,
        replacements=g04_rec_at_010530_010600,
    )

    # Config D1a / D1b: SYNTHETIC DIAGNOSTIC — Perturb ONLY G04 L1 at 01:06:00 by +/-0.002 cyc
    # (+/-0.38 mm) to bracket the 0.050000 m threshold cleanly.
    raw_0106_g04 = ds_ekak.data["2024-01-26T01:06:00.000000"]["G04"]
    raw_0106_l1 = raw_0106_g04.values["L1"]
    raw_0106_l2 = raw_0106_g04.values["L2"]
    assert raw_0106_l1 is not None and raw_0106_l2 is not None
    ekak_diag_d_below = sens_dir / "SYNTHETIC_DIAGNOSTIC_EKAK_G04_010600_L1_plus_0p002cyc.24O"
    ekak_diag_d_above = sens_dir / "SYNTHETIC_DIAGNOSTIC_EKAK_G04_010600_L1_minus_0p002cyc.24O"
    # GF = (L1_r - L1_b)*LAM1 - (L2_r - L2_b)*LAM2; dGF at 01:06:00 is positive (+0.0501 m).
    # Increasing L1_b by +0.002 cyc DECREASES GF(01:06:00) by -0.38 mm -> drops dGF BELOW 0.050 m!
    # Decreasing L1_b by -0.002 cyc INCREASES GF(01:06:00) by +0.38 mm -> pushes dGF ABOVE 0.050 m!
    _patch_rinex2_g04_epochs(
        src_rinex2=ekak_raw_obs,
        dst_rinex2=ekak_diag_d_below,
        replacements={"24 01 26 01 06 00": (float(raw_0106_l1) + 0.002, float(raw_0106_l2))},
    )
    _patch_rinex2_g04_epochs(
        src_rinex2=ekak_raw_obs,
        dst_rinex2=ekak_diag_d_above,
        replacements={"24 01 26 01 06 00": (float(raw_0106_l1) - 0.002, float(raw_0106_l2))},
    )

    isolated_diag_results: dict[str, Any] = {}
    for mode in ("static", "kinematic"):
        exp_key = f"standard_brdc_saas_{mode}"
        orig_cfg = (
            run2024_dir
            / "intermediate"
            / "positioning"
            / exp_key
            / "baseline_a_direct_rinex"
            / "rtklib.conf"
        )
        orig_a_pos = (
            run2024_dir
            / "intermediate"
            / "positioning"
            / exp_key
            / "baseline_a_direct_rinex"
            / "solution.pos"
        )
        orig_b_pos = (
            run2024_dir
            / "intermediate"
            / "positioning"
            / exp_key
            / "baseline_b_rtcm_mediated"
            / "solution.pos"
        )
        audit_orig_a = compute_independent_run_audit(
            pos_path=orig_a_pos,
            truth_ecef=truth_2024,
            obs_date="2024-01-26",
            baseline_km=105.553,
            ionosphere_corrected=False,
        )
        audit_orig_b = compute_independent_run_audit(
            pos_path=orig_b_pos,
            truth_ecef=truth_2024,
            obs_date="2024-01-26",
            baseline_km=105.553,
            ionosphere_corrected=False,
        )
        isolated_diag_results[mode] = {}
        for dlabel, dobs in (
            ("config_c_isolated_g04_msm4_quantization", ekak_diag_c),
            ("config_d1_synthetic_g04_below_threshold", ekak_diag_d_below),
            ("config_d2_synthetic_g04_above_threshold", ekak_diag_d_above),
        ):
            dpos = sens_dir / "isolated" / mode / dlabel / "solution.pos"
            dmeta = _run_rnx2rtkp(
                rnx2rtkp_bin=rnx2rtkp_bin,
                cfg_path=orig_cfg,
                rover_obs=phri_raw_obs,
                base_obs=dobs,
                nav_path=nav_2024,
                base_ecef=(
                    float(base_2024_ecef[0]),
                    float(base_2024_ecef[1]),
                    float(base_2024_ecef[2]),
                ),
                pos_path=dpos,
                trace_level=2,
            )
            assert dmeta["trace_path"] is not None
            tr_info = _parse_trace_slips(Path(dmeta["trace_path"]))
            g04_0106_slip = any(
                s["time_hms"] == "01:06:00.00" and s["sat"] == "G04" for s in tr_info["gf_slips"]
            )
            daudit = compute_independent_run_audit(
                pos_path=dpos,
                truth_ecef=truth_2024,
                obs_date="2024-01-26",
                baseline_km=105.553,
                ionosphere_corrected=False,
            )
            vs_a = compare_two_runs_independent(audit_orig_a, daudit)
            vs_b = compare_two_runs_independent(audit_orig_b, daudit)
            isolated_diag_results[mode][dlabel] = {
                "synthetic_diagnostic": True,
                "g04_0106_gf_slip_triggered": g04_0106_slip,
                "total_gf_slips": tr_info["gf_slip_count"],
                "horiz_rms_m": daudit["metrics"]["horizontal"]["rms_m"],
                "vert_rms_m": daudit["metrics"]["vertical"]["rms_m"],
                "three_d_rms_m": daudit["metrics"]["three_d"]["rms_m"],
                "valid_epochs": daudit["availability"]["valid_position_epochs"],
                "guard_fix_epochs": daudit["fix_audit"]["guard_accepted_fix_epochs"],
                "diff_vs_direct_a_horiz_rms_m": vs_a["epoch_diff"]["horizontal_diff"]["rms_m"],
                "diff_vs_direct_a_3d_rms_m": vs_a["epoch_diff"]["three_d_diff"]["rms_m"],
                "diff_vs_rtcm_b_horiz_rms_m": vs_b["epoch_diff"]["horizontal_diff"]["rms_m"],
                "diff_vs_rtcm_b_3d_rms_m": vs_b["epoch_diff"]["three_d_diff"]["rms_m"],
                "epochs_gt_5cm_vs_direct_a": vs_a["divergence_timeline"]["epochs_3d_diff_gt_5cm"],
            }

    # Threshold Sensitivity Sweep (pos2-slipthres in {0.045, 0.050, 0.055, 0.080, 0.100} m)
    threshold_sweep: dict[str, Any] = {}
    for mode in ("static", "kinematic"):
        exp_key = f"standard_brdc_saas_{mode}"
        orig_cfg_text = (
            run2024_dir
            / "intermediate"
            / "positioning"
            / exp_key
            / "baseline_a_direct_rinex"
            / "rtklib.conf"
        ).read_text(encoding="utf-8")
        threshold_sweep[mode] = {}
        for thres in (0.045, 0.050, 0.055, 0.080, 0.100):
            tkey = f"{thres:.3f}m"
            tdir = sens_dir / "threshold_sweep" / mode / tkey
            tdir.mkdir(parents=True, exist_ok=True)
            cfg_t = tdir / "rtklib.conf"
            cfg_t.write_text(
                orig_cfg_text + f"pos2-slipthres     ={thres:.3f}\n",
                encoding="utf-8",
            )
            pair_audits: dict[str, Any] = {}
            pair_traces: dict[str, Any] = {}
            for btag, bobs, becef in (
                ("direct", ekak_raw_obs, base_2024_ecef),
                ("rtcm", ekak_rec_obs, decoded_2024_ecef),
            ):
                pout = tdir / f"{btag}.pos"
                rmeta = _run_rnx2rtkp(
                    rnx2rtkp_bin=rnx2rtkp_bin,
                    cfg_path=cfg_t,
                    rover_obs=phri_raw_obs,
                    base_obs=bobs,
                    nav_path=nav_2024,
                    base_ecef=(float(becef[0]), float(becef[1]), float(becef[2])),
                    pos_path=pout,
                    trace_level=2,
                )
                assert rmeta["trace_path"] is not None
                pair_traces[btag] = _parse_trace_slips(Path(rmeta["trace_path"]))
                pair_audits[btag] = compute_independent_run_audit(
                    pos_path=pout,
                    truth_ecef=truth_2024,
                    obs_date="2024-01-26",
                    baseline_km=105.553,
                    ionosphere_corrected=False,
                )
            cmp_t = compare_two_runs_independent(pair_audits["direct"], pair_audits["rtcm"])
            threshold_sweep[mode][tkey] = {
                "is_primary_reference": abs(thres - 0.050) < 1e-9,
                "sensitivity_experiment": abs(thres - 0.050) >= 1e-9,
                "slipthres_m": thres,
                "direct_g04_0106_slip": any(
                    s["time_hms"] == "01:06:00.00" and s["sat"] == "G04"
                    for s in pair_traces["direct"]["gf_slips"]
                ),
                "rtcm_g04_0106_slip": any(
                    s["time_hms"] == "01:06:00.00" and s["sat"] == "G04"
                    for s in pair_traces["rtcm"]["gf_slips"]
                ),
                "direct_total_gf_slips": pair_traces["direct"]["gf_slip_count"],
                "rtcm_total_gf_slips": pair_traces["rtcm"]["gf_slip_count"],
                "direct_horiz_rms_m": pair_audits["direct"]["metrics"]["horizontal"]["rms_m"],
                "rtcm_horiz_rms_m": pair_audits["rtcm"]["metrics"]["horizontal"]["rms_m"],
                "direct_vert_rms_m": pair_audits["direct"]["metrics"]["vertical"]["rms_m"],
                "rtcm_vert_rms_m": pair_audits["rtcm"]["metrics"]["vertical"]["rms_m"],
                "matched_diff_horiz_rms_m": cmp_t["epoch_diff"]["horizontal_diff"]["rms_m"],
                "matched_diff_3d_rms_m": cmp_t["epoch_diff"]["three_d_diff"]["rms_m"],
                "direct_guard_fix": pair_audits["direct"]["fix_audit"]["guard_accepted_fix_epochs"],
                "rtcm_guard_fix": pair_audits["rtcm"]["fix_audit"]["guard_accepted_fix_epochs"],
                "availability_pct": pair_audits["rtcm"]["availability"][
                    "position_availability_pct_of_expected"
                ],
            }

    audit_summary: dict[str, Any] = {
        "schema_version": "nlgcp.phase14d_scientific_closure_audit.v1",
        "generated_at_utc": _utc_now_iso(),
        "tool_provenance": {
            "rtklib_tag": tool_prov["rtklib_tag"],
            "rtklib_commit": tool_prov["rtklib_commit"],
            "rnx2rtkp_sha256": tool_prov["rnx2rtkp_sha256"],
            "convbin_sha256": tool_prov["convbin_sha256"],
        },
        "msm4_exact_resolutions": {
            "range_ms_m": RANGE_MS,
            "rough_range_1_1024_ms_m": MSM4_ROUGH_RES_M,
            "fine_pseudorange_df400_lsb_m": MSM4_FINE_PR_RES_M,
            "fine_pseudorange_df400_max_rounding_m": MSM4_FINE_PR_RES_M / 2.0,
            "fine_phase_df401_lsb_m": MSM4_FINE_PH_RES_M,
            "fine_phase_df401_max_rounding_m": MSM4_FINE_PH_RES_M / 2.0,
            "rinex3_0p001_cyc_L1_m": 0.001 * LAM1,
            "rinex3_0p001_cyc_L2_m": 0.001 * LAM2,
        },
        "verified_input_hashes": {
            "phase14d_combined_summary": _sha256_file(combined_path),
            "ekak_staged_rinex2": _sha256_file(ekak_raw_obs),
            "phri_staged_rinex2": _sha256_file(phri_raw_obs),
            "ekak_reconstructed_rinex3": _sha256_file(ekak_rec_obs),
            "nav_2024_staged": _sha256_file(nav_2024),
            "rtcm_2024_generated": _sha256_file(rtcm_gen_2024),
            "rtcm_2024_received": _sha256_file(rtcm_recv_2024),
        },
        "part_a_reproduction": repro_results,
        "part_a_full_day_gf_slip_comparison": gf_slip_diffs,
        "part_a_g04_forensic_timeline": g04_timeline,
        "part_a_isolated_diagnostics": isolated_diag_results,
        "part_a_threshold_sensitivity_sweep": threshold_sweep,
        "part_b_and_c_independent_verification": independent_runs,
        "part_c_summary_json_discrepancies": summary_discrepancies,
    }

    out_json = out_dir / "phase14d_scientific_closure_audit_summary.json"
    out_json.write_text(json.dumps(audit_summary, indent=2, sort_keys=True), encoding="utf-8")
    return audit_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run NLGCP Phase 14D Scientific Closure Audit.")
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data")),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data"))
        / "processed"
        / "phase14d-scientific-closure-audit",
    )
    args = parser.parse_args(argv)
    res = run_audit(args.data_root, args.output_dir)
    print(
        json.dumps(
            {
                "ok": True,
                "all_4_reproductions_bit_exact": all(
                    v["bit_exact_pos_match"] for v in res["part_a_reproduction"].values()
                ),
                "summary_json_discrepancy_count": len(res["part_c_summary_json_discrepancies"]),
                "output_file": str(
                    args.output_dir / "phase14d_scientific_closure_audit_summary.json"
                ),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
