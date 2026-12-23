#!/usr/bin/env python3
"""Reproducible Authentic-Data Validation Suite for Integer-Preserving Fixed-VRS Synthesis.

Executes controlled, zero-leakage experiments on preserved Nigerian NIGNET archives:
- Experiment A: 2011-12-05 (IGS08, Harmattan, B-04 verified) — withheld OSGF inside
  7-ref convex hull & 3-ref core triangle (CGGT-ABUZ-UNEC), comparing Physical Anchor,
  existing ANCHOR_RELATIVE_FLOAT VRS, Causal B-05 VRS, and Integer-Preserving Fixed-VRS
  (planar_lcm, idw2, ipp_idw2; static & kinematic; iono-off & est-stec; 5m & 15m outages;
  anchor outage/handover; cycle-slip burst; sparse 2-ref degradation).
- Experiment B: 2011-12-05 (IGS08) — second withheld interior baseline CGGT (197.003 km
  from ABUZ) inside 7-ref hull.
- Experiment C: 2011-03-20 (IGS05, equinox + post-sunset equatorial scintillation, B-04
  verified) — withheld OSGF compared directly against preserved B-02 v2 / B-03 results.
- Experiment D: 2024-01-26 (IGS20, solar maximum, sparse 3-ref extrapolation) — withheld
  PHRI00NGA demonstrating fail-closed BLOCKED_INVALID_GEOMETRY / FLOAT_ONLY_NETWORK_UNFIXED.
- Experiment E: Independent 3-decoder RTCM 3.x validation (RTKLIB convbin + native
  input_rtcm3, ESA/gAGE-UPC gLAB v6.0.0, NLGCP clean-room spec_decoder.py) on authentic
  Fixed-VRS streams (distinguishing protocol correctness from positioning correctness).

All operational safety controls remain strictly enforced (OPERATIONAL_APPROVED = FORBIDDEN).
Derived outputs are written strictly under:
  ``${NLGCP_DATA_ROOT}/processed/rover-benchmark/fixed-vrs-validation/``
leaving immutable raw archives and prior B-02 / B-02 v2 / B-03 outputs completely untouched.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean, median
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
_ROVER_SRC = _REPO_ROOT / "research" / "rover_benchmark" / "src"
if str(_ROVER_SRC) not in sys.path:
    sys.path.insert(0, str(_ROVER_SRC))

from nlgcp_atmospheric_model.causal_iono import (  # noqa: E402
    CausalIonoEstimate,
    CausalIonoFilter,
    CausalNetworkDiffIonoTracker,
    combine_code_p1p2_p1c1_to_c1p2,
    parse_code_monthly_dcb,
    parse_ionex,
)
from nlgcp_atmospheric_model.ionosphere_estimation import (  # noqa: E402
    IonosphericPointEstimate,
    common_arc_sd_l1_iono,
    estimate_station_ionosphere,
    slm_mapping_and_ipp,
)
from nlgcp_atmospheric_model.observations import (  # noqa: E402
    StationDataset,
    read_rinex2_from_zip,
    read_rinex2_observations,
)
from nlgcp_atmospheric_model.satellite_geometry import (  # noqa: E402
    geometry_table,
    parse_gps_nav_auto,
)
from nlgcp_atmospheric_model.spatial import baseline_length_m  # noqa: E402
from nlgcp_rover_benchmark.metrics import (  # noqa: E402
    compute_positioning_metrics,
    paired_comparison,
)
from nlgcp_rover_benchmark.models import RoverTruthRecord, TruthTier  # noqa: E402
from nlgcp_rover_benchmark.rtklib_pipeline import (  # noqa: E402
    convert_rtcm_to_rinex,
    locate_rnx2rtkp,
    rtklib_tool_provenance,
)
from nlgcp_rtcm_generation.independent_decoder import (  # noqa: E402
    GLAB_DEFAULT_SOURCE,
    build_glab_rtcm1005_decoder,
    build_rtklib_decoder,
    decode_rtcm1005_with_glab,
    decode_with_convbin,
    decode_with_rtklib_native,
    locate_convbin,
    sha256_file,
)
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec  # noqa: E402
from nlgcp_single_base.solution import ParsedSolution, parse_solution_pos  # noqa: E402
from nlgcp_vrs.experimental_vrs import (  # noqa: E402
    VrsMaturity,
    generate_experimental_vrs,
)
from nlgcp_vrs.fixed_vrs import (  # noqa: E402
    FixedVrsResult,
    NetworkFixedCorrectionField,
    encode_fixed_vrs_to_rtcm,
    resolve_reference_network_iar,
    synthesize_fixed_vrs_from_network_field,
    verify_integer_preservation,
)
from nlgcp_vrs.network_iar import (  # noqa: E402
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
)
from nlgcp_vrs.rtcm_bridge import encode_experimental_vrs_to_rtcm  # noqa: E402

_RINEX2_EPOCH_RE = re.compile(r"^ \d{2} [ \d]\d [ \d]\d ([ \d]\d) ([ \d]\d) [ \d]\d\.\d{7}  [01]")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _compute_autonomous_epoch0_spp_xyz(
    *,
    rover_obs: Path,
    nav_path: Path,
    start_ymd_hms: tuple[str, str],
    run_dir: Path,
) -> tuple[float, float, float]:
    """Compute rover autonomous epoch-0 SPP ECEF coordinate (strictly zero truth leakage)."""
    exe = locate_rnx2rtkp()
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg = run_dir / "spp_epoch0.conf"
    pos = run_dir / "spp_epoch0.pos"
    cfg.write_text(
        "\n".join(
            [
                "pos1-posmode       =single",
                "pos1-frequency     =l1+l2",
                "pos1-soltype       =forward",
                "pos1-elmask        =15",
                "pos1-ionoopt       =brdc",
                "pos1-tropopt       =saas",
                "pos1-navsys        =1",
                "out-solformat      =xyz",
                "out-timesys        =gpst",
                "out-timeform       =hms",
                "",
            ]
        ),
        encoding="utf-8",
    )
    proc = subprocess.run(
        [
            str(exe),
            "-k",
            str(cfg),
            "-ts",
            start_ymd_hms[0],
            start_ymd_hms[1],
            "-te",
            start_ymd_hms[0],
            "00:05:00",
            "-o",
            str(pos),
            str(rover_obs),
            str(nav_path),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    if proc.returncode != 0 or not pos.is_file():
        raise RuntimeError(f"SPP epoch-0 failed: {proc.stderr[-300:]}")
    for ln in pos.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip() and not ln.startswith("%"):
            toks = ln.split()
            return float(toks[2]), float(toks[3]), float(toks[4])
    raise RuntimeError("SPP epoch-0 produced no valid epoch")


def _parse_pos_sd_3d_by_epoch(pos_path: Path) -> dict[datetime, float]:
    out: dict[datetime, float] = {}
    for ln in pos_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if not s or s.startswith("%"):
            continue
        toks = s.split()
        if len(toks) < 15:
            continue
        try:
            dt = datetime.strptime(f"{toks[0]} {toks[1]}", "%Y/%m/%d %H:%M:%S.%f").replace(
                tzinfo=UTC
            )
            sdn, sde, sdu = float(toks[7]), float(toks[8]), float(toks[9])
            out[dt] = math.sqrt(sdn * sdn + sde * sde + sdu * sdu)
        except ValueError:
            continue
    return out


def _mask_rinex2_outage(src: Path, dst: Path, *, start_hm: str, end_hm: str) -> Path:
    """Create derived RINEX 2 observation file with an explicit UTC outage window."""
    lines = src.read_text(encoding="ascii", errors="replace").splitlines(keepends=True)
    out: list[str] = []
    in_header = True
    skip_epoch = False
    for ln in lines:
        if in_header:
            out.append(ln)
            if "END OF HEADER" in ln:
                in_header = False
            continue
        m = _RINEX2_EPOCH_RE.match(ln)
        if m is not None:
            hm = f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"
            skip_epoch = start_hm <= hm < end_hm
        if not skip_epoch:
            out.append(ln)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("".join(out), encoding="ascii")
    return dst


def _inject_rinex2_cycle_slip_burst(
    src: Path,
    dst: Path,
    *,
    slip_hm: str,
    l1_slip_cycles: float = 17.0,
    l2_slip_cycles: float = 11.0,
) -> Path:
    """Create derived RINEX 2 file injecting an integer cycle slip + LLI=1 at slip_hm."""
    lines = src.read_text(encoding="ascii", errors="replace").splitlines(keepends=True)
    obs_types: list[str] = []
    out: list[str] = []
    in_header = True
    i = 0
    while i < len(lines) and in_header:
        ln = lines[i]
        out.append(ln)
        lbl = ln[60:].strip()
        if lbl == "# / TYPES OF OBSERV":
            obs_types.extend(ln[6:60].split())
        elif lbl == "END OF HEADER":
            in_header = False
        i += 1
    l1_idx = obs_types.index("L1") if "L1" in obs_types else -1
    l2_idx = obs_types.index("L2") if "L2" in obs_types else -1
    lines_per_sat = (len(obs_types) + 4) // 5
    slipped = False
    mark_now = False

    while i < len(lines):
        ln = lines[i]
        m = _RINEX2_EPOCH_RE.match(ln)
        if m is None:
            out.append(ln)
            i += 1
            continue
        hm = f"{int(m.group(1)):02d}:{int(m.group(2)):02d}"
        if not slipped and hm >= slip_hm:
            slipped = True
            mark_now = True
        else:
            mark_now = False
        n_sats = int(ln[29:32])
        n_hdr_lines = 1 + max(0, (n_sats - 1) // 12)
        for _ in range(n_hdr_lines):
            out.append(lines[i])
            i += 1
        for _ in range(n_sats):
            sat_lines = lines[i : i + lines_per_sat]
            i += lines_per_sat
            if not slipped:
                out.extend(sat_lines)
                continue
            buf = "".join(s.rstrip("\r\n").ljust(80) for s in sat_lines)
            for idx_obs, slip_val in ((l1_idx, l1_slip_cycles), (l2_idx, l2_slip_cycles)):
                if idx_obs < 0:
                    continue
                seg = buf[idx_obs * 16 : (idx_obs + 1) * 16]
                vstr = seg[:14].strip()
                if vstr:
                    new_v = float(vstr) + slip_val
                    lli_ch = "1" if mark_now else seg[14]
                    ssi_ch = seg[15]
                    rep = f"{new_v:14.3f}{lli_ch}{ssi_ch}"
                    buf = buf[: idx_obs * 16] + rep + buf[(idx_obs + 1) * 16 :]
            for k in range(lines_per_sat):
                out.append(buf[k * 80 : (k + 1) * 80].rstrip() + "\n")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("".join(out), encoding="ascii")
    return dst


def _mask_dataset_outage(ds: StationDataset, *, start_hm: str, end_hm: str) -> StationDataset:
    """Return a copy of StationDataset with epochs in [start_hm, end_hm) removed."""
    kept_eps = [ep for ep in ds.epochs if not (start_hm <= ep[11:16] < end_hm)]
    kept_data = {ep: ds.data[ep] for ep in kept_eps}
    return StationDataset(
        station_id=ds.station_id,
        header=ds.header,
        epochs=kept_eps,
        data=kept_data,
    )


def _render_rtklib_config(
    *,
    posmode: str,
    ionoopt: str,
    tropopt: str,
    armode: str,
    arthres: float,
    base_ecef_m: tuple[float, float, float],
    elevation_mask_deg: float = 15.0,
) -> str:
    return "\n".join(
        [
            "# NLGCP Fixed-VRS Validation RTKLIB v2.4.2-p13 config",
            f"pos1-posmode       ={posmode}",
            "pos1-frequency     =l1+l2",
            "pos1-soltype       =forward",
            f"pos1-elmask        ={elevation_mask_deg:g}",
            f"pos1-ionoopt       ={ionoopt}",
            f"pos1-tropopt       ={tropopt}",
            "pos1-navsys        =1",
            f"pos2-armode        ={armode}",
            f"pos2-arthres       ={arthres:.1f}",
            "pos2-arlockcnt     =5",
            "pos2-arelmask      =20",
            "pos2-maxage        =30",
            "out-solformat      =llh",
            "out-outhead        =on",
            "out-outopt         =on",
            "out-timesys        =gpst",
            "out-timeform       =hms",
            "out-timendec       =3",
            "out-degform        =deg",
            "out-height         =ellipsoidal",
            "stats-eratio1      =100",
            "ant2-postype       =xyz",
            f"ant2-pos1          ={base_ecef_m[0]:.4f}",
            f"ant2-pos2          ={base_ecef_m[1]:.4f}",
            f"ant2-pos3          ={base_ecef_m[2]:.4f}",
            "",
        ]
    )


def _run_rnx2rtkp_evaluated(
    *,
    run_id: str,
    run_dir: Path,
    rover_obs: Path,
    base_obs: Path,
    nav_paths: list[Path],
    base_ecef_m: tuple[float, float, float],
    truth: RoverTruthRecord,
    start_ymd_hms: tuple[str, str],
    end_ymd_hms: tuple[str, str],
    posmode: str,
    ionoopt: str,
    tropopt: str,
    armode: str,
    arthres: float,
    baseline_km: float,
    ionosphere_corrected: bool,
    network_iar_fixed: bool = True,
    outage_end_utc: datetime | None = None,
    guard_min_ratio: float = 5.0,
) -> tuple[dict[str, Any], list[Any]]:
    """Run pinned rnx2rtkp and compute full positioning + FalseFixGuard + regime metrics."""
    exe = locate_rnx2rtkp()
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = run_dir / "rtklib.conf"
    pos_path = run_dir / "solution.pos"
    cfg_text = _render_rtklib_config(
        posmode=posmode,
        ionoopt=ionoopt,
        tropopt=tropopt,
        armode=armode,
        arthres=arthres,
        base_ecef_m=base_ecef_m,
    )
    cfg_path.write_text(cfg_text, encoding="utf-8")
    cmd = [
        str(exe),
        "-k",
        str(cfg_path),
        "-ts",
        start_ymd_hms[0],
        start_ymd_hms[1],
        "-te",
        end_ymd_hms[0],
        end_ymd_hms[1],
        "-ti",
        "0",
        "-r",
        f"{base_ecef_m[0]:.4f}",
        f"{base_ecef_m[1]:.4f}",
        f"{base_ecef_m[2]:.4f}",
        "-o",
        str(pos_path),
        str(rover_obs),
        str(base_obs),
        *(str(p) for p in nav_paths),
    ]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=900)
    dur_s = round(time.monotonic() - t0, 3)
    if proc.returncode != 0 or not pos_path.is_file():
        return {
            "run_id": run_id,
            "status": "FAILED",
            "returncode": proc.returncode,
            "stderr_tail": proc.stderr[-400:],
        }, []

    parsed: ParsedSolution = parse_solution_pos(pos_path, strict=False)
    start_iso = f"{start_ymd_hms[0].replace('/', '-')}T{start_ymd_hms[1]}Z"
    end_iso = f"{end_ymd_hms[0].replace('/', '-')}T{end_ymd_hms[1]}Z"
    metrics, residuals = compute_positioning_metrics(
        parsed.epochs,
        truth_ecef_m=truth.ecef_xyz_m,
        start_time_utc=start_iso,
        end_time_utc=end_iso,
        sampling_interval_s=30.0,
    )

    enu_by_ep = {r.epoch: (r.east_m, r.north_m, r.up_m) for r in residuals}
    sd_3d_map = _parse_pos_sd_3d_by_epoch(pos_path)
    stream_for_guard: list[dict[str, Any]] = []
    raw_q1_true_false = 0
    raw_q1_true_good = 0
    raw_q1_h_errs: list[float] = []
    raw_q1_v_errs: list[float] = []
    ttff_raw_s: float | None = None
    t_start = datetime.fromisoformat(start_iso)

    for ep in parsed.epochs:
        enu = enu_by_ep.get(ep.epoch)
        sd_3d = sd_3d_map.get(ep.epoch, 999.0)
        stream_for_guard.append(
            {
                "quality": ep.quality_code,
                "ratio": ep.ratio if ep.ratio is not None else 0.0,
                "ns": ep.satellites if ep.satellites is not None else 0,
                "age_s": ep.age_s if ep.age_s is not None else 999.0,
                "sd_3d_m": sd_3d,
                "pos_m": enu,
                "network_iar_fixed": network_iar_fixed,
            }
        )
        if ep.quality_code == 1 and enu is not None:
            if ttff_raw_s is None:
                ttff_raw_s = round((ep.epoch - t_start).total_seconds(), 1)
            h_err = math.hypot(enu[0], enu[1])
            e3d = math.hypot(*enu)
            raw_q1_h_errs.append(h_err)
            raw_q1_v_errs.append(abs(enu[2]))
            if h_err > 0.25 or e3d > 0.40:
                raw_q1_true_false += 1
            else:
                raw_q1_true_good += 1

    guard = audit_rover_fix_stream(
        stream_for_guard,
        config=FalseFixGuardConfig(
            min_ratio=guard_min_ratio,
            min_persistence_epochs=3,
            require_network_iar_fixed=False,
        ),
        baseline_km=baseline_km,
        ionosphere_corrected=ionosphere_corrected,
    )
    guard_val_h_errs: list[float] = []
    guard_val_v_errs: list[float] = []
    guard_escapes = 0
    ttff_guard_s: float | None = None
    post_outage_fix_s: float | None = None
    post_outage_sub50cm_s: float | None = None
    quiet_h: list[float] = []
    dist_h: list[float] = []
    quiet_fix = 0
    dist_fix = 0

    for ep, ga in zip(parsed.epochs, guard["audits"], strict=True):
        enu = enu_by_ep.get(ep.epoch)
        hr = ep.epoch.hour
        is_val = ga.validated_status == AmbiguityStatus.FIXED_VALIDATED
        if enu is not None:
            h_err = math.hypot(enu[0], enu[1])
            e3d = math.hypot(*enu)
            if 6 <= hr < 12:
                quiet_h.append(h_err)
                if is_val:
                    quiet_fix += 1
            elif 18 <= hr < 24:
                dist_h.append(h_err)
                if is_val:
                    dist_fix += 1
            if outage_end_utc is not None and ep.epoch >= outage_end_utc:
                dt_rec = round((ep.epoch - outage_end_utc).total_seconds(), 1)
                if post_outage_sub50cm_s is None and h_err < 0.50:
                    post_outage_sub50cm_s = dt_rec
                if post_outage_fix_s is None and is_val:
                    post_outage_fix_s = dt_rec
            if is_val:
                if ttff_guard_s is None:
                    ttff_guard_s = round((ep.epoch - t_start).total_seconds(), 1)
                guard_val_h_errs.append(h_err)
                guard_val_v_errs.append(abs(enu[2]))
                if h_err > 0.25 or e3d > 0.40:
                    guard_escapes += 1

    n_tot = len(parsed.epochs)
    n_float = sum(1 for ep in parsed.epochs if ep.quality_code == 2)
    n_single = sum(1 for ep in parsed.epochs if ep.quality_code == 5)
    n_raw_q1 = guard["raw_q1_epochs"]
    n_val = guard["validated_fix_epochs"]

    result = {
        "run_id": run_id,
        "status": "COMPLETED",
        "duration_s": dur_s,
        "config": {
            "posmode": posmode,
            "ionoopt": ionoopt,
            "tropopt": tropopt,
            "armode": armode,
            "arthres": arthres,
            "config_sha256": sha256_file(cfg_path),
        },
        "pos_path": str(pos_path),
        "pos_sha256": sha256_file(pos_path),
        "metrics": metrics,
        "counts": {
            "epochs_processed": n_tot,
            "raw_q1_epochs": n_raw_q1,
            "raw_q1_pct": round(100.0 * n_raw_q1 / n_tot, 2) if n_tot else 0.0,
            "guard_validated_fix_epochs": n_val,
            "guard_validated_fix_pct": round(100.0 * n_val / n_tot, 2) if n_tot else 0.0,
            "float_epochs": n_float,
            "float_pct": round(100.0 * n_float / n_tot, 2) if n_tot else 0.0,
            "single_epochs": n_single,
            "single_pct": round(100.0 * n_single / n_tot, 2) if n_tot else 0.0,
        },
        "timing": {
            "ttff_raw_s": ttff_raw_s,
            "ttff_guard_validated_s": ttff_guard_s,
            "post_outage_first_guard_fix_s": post_outage_fix_s,
            "post_outage_sub50cm_s": post_outage_sub50cm_s,
        },
        "regime_breakdown": {
            "quiet_06_12_h_rmse_m": (
                round(math.sqrt(fmean(x * x for x in quiet_h)), 4) if quiet_h else None
            ),
            "quiet_06_12_guard_fix_epochs": quiet_fix,
            "disturbed_18_24_h_rmse_m": (
                round(math.sqrt(fmean(x * x for x in dist_h)), 4) if dist_h else None
            ),
            "disturbed_18_24_guard_fix_epochs": dist_fix,
        },
        "false_fix_audit": {
            "raw_q1_epochs": n_raw_q1,
            "raw_q1_true_good": raw_q1_true_good,
            "raw_q1_true_false": raw_q1_true_false,
            "raw_false_fix_rate_pct": (
                round(100.0 * raw_q1_true_false / n_raw_q1, 2) if n_raw_q1 else 0.0
            ),
            "raw_q1_h_rmse_m": (
                round(math.sqrt(fmean(x * x for x in raw_q1_h_errs)), 4) if raw_q1_h_errs else None
            ),
            "raw_q1_max_h_err_m": round(max(raw_q1_h_errs), 4) if raw_q1_h_errs else None,
            "guard_validated_fix_epochs": n_val,
            "guard_rejected_q1_epochs": guard["rejected_q1_epochs"],
            "guard_false_fix_escapes": guard_escapes,
            "guard_false_fix_rate_pct": (round(100.0 * guard_escapes / n_val, 3) if n_val else 0.0),
            "guard_validated_h_rmse_m": (
                round(math.sqrt(fmean(x * x for x in guard_val_h_errs)), 4)
                if guard_val_h_errs
                else None
            ),
            "guard_validated_v_rmse_m": (
                round(math.sqrt(fmean(x * x for x in guard_val_v_errs)), 4)
                if guard_val_v_errs
                else None
            ),
            "guard_validated_h_median_m": (
                round(median(guard_val_h_errs), 4) if guard_val_h_errs else None
            ),
            "guard_validated_max_h_err_m": (
                round(max(guard_val_h_errs), 4) if guard_val_h_errs else None
            ),
            "guard_rejection_reasons": guard["rejection_reasons_histogram"],
        },
    }
    return result, residuals


def _export_fixed_vrs_rtcm_and_rinex(
    vrs: FixedVrsResult,
    *,
    name: str,
    ref_date_slash: str,
    out_dir: Path,
    rtcm_station_id: int = 2077,
    antenna_height_m: float | None = None,
) -> tuple[Path, Path, dict[str, Any]]:
    """Encode FixedVrsResult to RTCM 3.x and convert via pinned convbin to RINEX."""
    bundle = encode_fixed_vrs_to_rtcm(
        vrs,
        rtcm_station_id=rtcm_station_id,
        antenna_height_m=antenna_height_m,
        effective_interval_s=30.0,
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    rtcm_path = out_dir / f"{name}.rtcm3"
    rnx_path = out_dir / f"{name}.obs"
    rtcm_path.write_bytes(bundle.stream_bytes)
    conv = convert_rtcm_to_rinex(rtcm_path, rnx_path, ref_date_slash=ref_date_slash)
    if not conv.ok or conv.rinex_path is None:
        raise RuntimeError(f"convbin failed for {name}: {conv.stderr}")
    return (
        rtcm_path,
        conv.rinex_path,
        {
            "vrs_summary": vrs.summary_dict(),
            "rtcm_summary": bundle.summary_dict(),
            "rtcm_path": str(rtcm_path),
            "rtcm_sha256": conv.rtcm_sha256,
            "rinex_path": str(conv.rinex_path),
            "rinex_sha256": conv.rinex_sha256,
            "rinex_epochs": conv.summary.get("rinex_epoch_count"),
        },
    )


def _generate_baseline_float_and_causal_vrs(
    *,
    tag: str,
    target_station: str,
    target_ecef_m: tuple[float, float, float],
    ref_coords: dict[str, tuple[float, float, float]],
    ref_datasets: dict[str, StationDataset],
    nav_path: Path,
    sat_dsb_c1_p2_ns: dict[str, float],
    sat_dsb_p1_p2_ns: dict[str, float],
    ionex_path: Path,
    doy: int,
    ref_date_slash: str,
    reference_frame: str,
    coordinate_epoch: str,
    coordinate_provenance: str,
    out_dir: Path,
) -> tuple[Path, Path, dict[str, Any]]:
    """Generate existing ANCHOR_RELATIVE_FLOAT offline VRS & Causal B-05 VRS on same inputs."""
    nav = parse_gps_nav_auto(nav_path)
    nav_hash = sha256_file(nav_path)
    refs_sorted = sorted(ref_coords)
    anchor_id = min(refs_sorted, key=lambda st: baseline_length_m(ref_coords[st], target_ecef_m))
    all_eps = sorted(set.union(*(set(ds.epochs) for ds in ref_datasets.values())))
    all_sats = sorted(
        {
            s
            for ds in ref_datasets.values()
            for ep_map in ds.data.values()
            for s in ep_map
            if s.startswith("G")
        }
    )
    coords_plus = {**ref_coords, target_station: target_ecef_m}
    topo_rows, _ = geometry_table(
        epochs=all_eps,
        satellites=all_sats,
        station_coords=coords_plus,
        nav_records=nav,
        nav_hash=nav_hash,
    )
    topo_pair_by_st: dict[str, dict[tuple[str, str], tuple[float, float]]] = {
        st: {} for st in coords_plus
    }
    topo_ep_by_st: dict[str, dict[str, dict[str, tuple[float, float]]]] = {
        st: {} for st in coords_plus
    }
    for row in topo_rows:
        topo_pair_by_st[row.station_id][(row.epoch_iso, row.satellite_id)] = (
            row.elevation_deg,
            row.azimuth_deg,
        )
        topo_ep_by_st[row.station_id].setdefault(row.epoch_iso, {})[row.satellite_id] = (
            row.elevation_deg,
            row.azimuth_deg,
        )

    iono_by_st: dict[str, list[IonosphericPointEstimate]] = {}
    ipp_by_key: dict[tuple[str, str, str], tuple[float, float]] = {}
    for st in refs_sorted:
        ests, _ = estimate_station_ionosphere(
            ref_datasets[st],
            ref_coords[st],
            topo_pair_by_st[st],
            min_elevation_deg=15.0,
            gf_slip_threshold_m=0.25,
        )
        iono_by_st[st] = ests
        for e in ests:
            ipp_by_key[(e.epoch_iso, e.satellite_id, st)] = (e.ipp_lat_deg, e.ipp_lon_deg)

    tgt_ipps: dict[tuple[str, str], tuple[float, float]] = {}
    for (ep, sat), (el, az) in topo_pair_by_st[target_station].items():
        if el >= 15.0:
            _, ilat, ilon = slm_mapping_and_ipp(target_ecef_m, el, az)
            tgt_ipps[(ep, sat)] = (ilat, ilon)

    # 1. Existing offline ANCHOR_RELATIVE_FLOAT VRS (common_arc + ipp_idw2)
    off_field, _ = common_arc_sd_l1_iono(iono_by_st, anchor_id)
    off_vrs = generate_experimental_vrs(
        experiment_id=f"{tag}_float_off_ipp",
        target_station_id=target_station,
        target_ecef_m=target_ecef_m,
        reference_coords=ref_coords,
        reference_datasets=ref_datasets,
        nav_records=nav,
        doy=doy,
        reference_frame=reference_frame,
        coordinate_epoch=coordinate_epoch,
        coordinate_provenance=coordinate_provenance,
        spatial_model="ipp_idw2",
        iono_field_by_key=off_field,
        ipp_by_key=ipp_by_key,
        target_ipp_by_epoch_sat=tgt_ipps,
        tropo_mode="unb3m",
        requested_maturity=VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
        require_interior_hull=True,
    )
    off_bundle = encode_experimental_vrs_to_rtcm(off_vrs, rtcm_station_id=71)
    out_dir.mkdir(parents=True, exist_ok=True)
    off_rtcm = out_dir / f"{tag}_float_off_ipp.rtcm3"
    off_rnx = out_dir / f"{tag}_float_off_ipp.obs"
    off_rtcm.write_bytes(off_bundle.stream_bytes)
    off_conv = convert_rtcm_to_rinex(off_rtcm, off_rnx, ref_date_slash=ref_date_slash)
    if not off_conv.ok or off_conv.rinex_path is None:
        raise RuntimeError(f"Offline float VRS convbin failed: {off_conv.stderr}")

    # 2. Existing Causal B-05 VRS
    ionex_map = parse_ionex(ionex_path)
    tracker = CausalNetworkDiffIonoTracker(datum_station=anchor_id, min_pair_epochs=3)
    filters = {
        st: CausalIonoFilter(
            station_id=st,
            station_ecef_m=ref_coords[st],
            nominal_step_s=30.0,
            min_elevation_deg=15.0,
            gf_slip_threshold_m=0.25,
            sat_dsb_c1_p2_ns=sat_dsb_c1_p2_ns,
            sat_dsb_p1_p2_ns=sat_dsb_p1_p2_ns,
            ionex_grid=ionex_map,
        )
        for st in refs_sorted
    }
    causal_field: dict[tuple[str, str, str], float] = {}
    for ep in all_eps:
        ep_ests: dict[str, list[CausalIonoEstimate]] = {}
        for st in refs_sorted:
            c_ests = filters[st].process_epoch(
                ep, ref_datasets[st].data.get(ep, {}), topo_ep_by_st[st].get(ep, {})
            )
            ep_ests[st] = c_ests
        _, sd_pair = tracker.process_epoch(ep, ep_ests)
        causal_field.update(sd_pair)

    c_vrs = generate_experimental_vrs(
        experiment_id=f"{tag}_causal_b05_ipp",
        target_station_id=target_station,
        target_ecef_m=target_ecef_m,
        reference_coords=ref_coords,
        reference_datasets=ref_datasets,
        nav_records=nav,
        doy=doy,
        reference_frame=reference_frame,
        coordinate_epoch=coordinate_epoch,
        coordinate_provenance=coordinate_provenance,
        spatial_model="ipp_idw2",
        iono_field_by_key=causal_field,
        ipp_by_key=ipp_by_key,
        target_ipp_by_epoch_sat=tgt_ipps,
        tropo_mode="unb3m",
        requested_maturity=VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
        require_interior_hull=True,
    )
    c_bundle = encode_experimental_vrs_to_rtcm(c_vrs, rtcm_station_id=72)
    c_rtcm = out_dir / f"{tag}_causal_b05_ipp.rtcm3"
    c_rnx = out_dir / f"{tag}_causal_b05_ipp.obs"
    c_rtcm.write_bytes(c_bundle.stream_bytes)
    c_conv = convert_rtcm_to_rinex(c_rtcm, c_rnx, ref_date_slash=ref_date_slash)
    if not c_conv.ok or c_conv.rinex_path is None:
        raise RuntimeError(f"Causal B-05 VRS convbin failed: {c_conv.stderr}")

    return (
        off_conv.rinex_path,
        c_conv.rinex_path,
        {
            "offline_float_rtcm_sha256": off_conv.rtcm_sha256,
            "offline_float_rinex_sha256": off_conv.rinex_sha256,
            "causal_b05_rtcm_sha256": c_conv.rtcm_sha256,
            "causal_b05_rinex_sha256": c_conv.rinex_sha256,
        },
    )


def _three_decoder_rtcm_audit(
    rtcm_path: Path, *, expected_height_m: float | None
) -> dict[str, Any]:
    """Cross-decode an authentic Fixed-VRS RTCM stream across all 3 independent decoders."""
    stream = rtcm_path.read_bytes()
    out: dict[str, Any] = {
        "rtcm_path": str(rtcm_path),
        "rtcm_sha256": sha256_file(rtcm_path),
        "bytes": len(stream),
    }
    # 1. Clean-room B-07 specification decoder
    spec = decode_rtcm_stream_independent_spec(stream)
    out["spec_decoder"] = spec["summary"]

    # 2. Unmodified RTKLIB convbin + native input_rtcm3()
    convbin = locate_convbin()
    cres = decode_with_convbin(stream, binary=convbin)
    out["rtklib_convbin"] = {
        "returncode": cres.returncode,
        "sys_obs_types": cres.sys_obs_types,
        "epoch_count": len(cres.epochs),
    }
    rtklib_src = Path(os.environ.get("RTKLIB_SOURCE", "/home/excellence/RTKLIB"))
    if rtklib_src.is_dir():
        exe, prov = build_rtklib_decoder(_REPO_ROOT, rtklib_src)
        nrep = decode_with_rtklib_native(exe, stream)
        out["rtklib_native_input_rtcm3"] = {
            "summary": nrep["summary"],
            "rtklib_commit": prov["commit"],
        }
    else:
        out["rtklib_native_input_rtcm3"] = {"status": "SKIPPED_SOURCE_UNAVAILABLE"}

    # 3. Unmodified ESA/gAGE-UPC gLAB v6.0.0
    if GLAB_DEFAULT_SOURCE.is_dir():
        gexe, _ = build_glab_rtcm1005_decoder(_REPO_ROOT, GLAB_DEFAULT_SOURCE)
        # gLAB reads 1005/1006 + CRC-24Q over all frames; test first 20 frames for speed
        # plus check full stream CRC-24Q
        gres = decode_rtcm1005_with_glab(gexe, stream)
        first_arp = next((f for f in gres["frames"] if f["message_number"] in (1005, 1006)), None)
        out["esa_glab_v6"] = {
            "summary": gres["summary"],
            "arp_frame": first_arp,
            "expected_height_m": expected_height_m,
            "msm4_status": "NOT_SUPPORTED_BY_GLAB_V6_CRC24Q_VERIFIED",
        }
    else:
        out["esa_glab_v6"] = {"status": "SKIPPED_SOURCE_UNAVAILABLE"}

    out["commercial_rover_hardware"] = "BLOCKED_HARDWARE_ACCESS"
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Integer-Preserving Fixed-VRS Authentic Validation Suite"
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data")),
    )
    args = parser.parse_args()
    data_root = args.data_root
    out_dir = data_root / "processed/rover-benchmark/fixed-vrs-validation"
    out_dir.mkdir(parents=True, exist_ok=True)

    tool_prov = rtklib_tool_provenance()
    b04 = json.loads(
        (data_root / "processed/b04-coordinate-verification/b04_analysis_summary.json").read_text()
    )
    zip_2011 = data_root / "incoming/southern-nignet/NIGNET2011.zip"
    audit_csv = data_root / "validation/southern-nignet/run-20261030T125136Z/rinex_header_audit.csv"
    nav_2011_dir = (
        data_root
        / "validation/southern-nignet/coordinate-navigation-recovery"
        / "run-20261030T132927Z/navigation-products"
    )
    rnx_ext = data_root / "processed/b04-coordinate-verification/rinex_extracted"

    def _load_2011(
        date_iso: str, stations: list[str], stride: int = 1
    ) -> dict[str, StationDataset]:
        members: dict[str, str] = {}
        with audit_csv.open(encoding="utf-8") as h:
            for row in csv.DictReader(h):
                if row["observation_date_from_filename"] == date_iso:
                    st4 = row["canonical_station_id"][:4]
                    if st4 in stations:
                        members[st4] = row["relative_path"]
        return {
            st: read_rinex2_from_zip(zip_2011, members[st], st, stride=stride)
            for st in sorted(stations)
            if st in members
        }

    mar_coords: dict[str, tuple[float, float, float]] = {
        st: (
            float(info["march_2011_igs05"]["ecef_xyz_m"][0]),
            float(info["march_2011_igs05"]["ecef_xyz_m"][1]),
            float(info["march_2011_igs05"]["ecef_xyz_m"][2]),
        )
        for st, info in sorted(b04["stations"].items())
        if info["truth_acceptance_march_igs05"]["truth_ready"]
    }
    dec_coords: dict[str, tuple[float, float, float]] = {
        st: (
            float(info["december_2011_igs08"]["ecef_xyz_m"][0]),
            float(info["december_2011_igs08"]["ecef_xyz_m"][1]),
            float(info["december_2011_igs08"]["ecef_xyz_m"][2]),
        )
        for st, info in sorted(b04["stations"].items())
        if info["truth_acceptance_december_igs08"]["truth_ready"]
    }

    # =========================================================================
    # EXPERIMENT A: 2011-12-05 (IGS08, Harmattan) — WITHHELD OSGF
    # =========================================================================
    print("=== EXPERIMENT A: 2011-12-05 (IGS08, Harmattan) — Withheld OSGF ===")
    nav_339_z = nav_2011_dir / "brdc3390.11n.Z"
    nav_339 = parse_gps_nav_auto(nav_339_z)
    nav_339_plain = rnx_ext / "brdm3390.11p"
    rnx_osgf_339 = rnx_ext / "osgf3390.11o"
    rnx_cggt_339 = rnx_ext / "cggt3390.11o"

    dec_all_ds = _load_2011("2011-12-05", sorted(dec_coords), stride=1)
    osgf_dec_truth = RoverTruthRecord(
        station_id="OSGF",
        truth_tier=TruthTier.VERIFIED_ITRF,
        accuracy_claim_permitted=True,
        ecef_xyz_m=dec_coords["OSGF"],
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        provenance_source=str(
            data_root / "processed/b04-coordinate-verification/b04_analysis_summary.json"
        ),
        provenance_sha256=sha256_file(
            data_root / "processed/b04-coordinate-verification/b04_analysis_summary.json"
        ),
        antenna_model="TRM59800.00     NONE",
        antenna_delta_hen_m=(0.1710, 0.0, 0.0),
        processing_method="B-04 PRIDE PPP-AR 3.2.8 IGS Final (DOY 339-342, rep 2.98 mm)",
    )
    osgf_dec_vrs_arp = _compute_autonomous_epoch0_spp_xyz(
        rover_obs=rnx_osgf_339,
        nav_path=nav_339_plain,
        start_ymd_hms=("2011/12/05", "00:00:00"),
        run_dir=out_dir / "2011_12_05_osgf/spp_epoch0",
    )
    osgf_dec_arp_offset_m = round(baseline_length_m(osgf_dec_vrs_arp, dec_coords["OSGF"]), 4)
    print(f"  OSGF 2011-12-05 autonomous epoch-0 SPP VRS ARP offset: {osgf_dec_arp_offset_m} m")

    ref7_dec = sorted(st for st in dec_coords if st != "OSGF")
    ref7_dec_coords = {st: dec_coords[st] for st in ref7_dec}
    ref7_dec_ds = {st: dec_all_ds[st] for st in ref7_dec}
    quad4_dec = ["ABUZ", "BKFP", "CGGT", "UNEC"]
    quad4_dec_coords = {st: dec_coords[st] for st in quad4_dec}
    quad4_dec_ds = {st: dec_all_ds[st] for st in quad4_dec}
    tri3_uncontained_dec = ["ABUZ", "CGGT", "UNEC"]

    # Resolve reference-only Network IAR (strictly excluding OSGF!)
    field_dec_dense7: NetworkFixedCorrectionField = resolve_reference_network_iar(
        anchor_station="CGGT",
        reference_coords=ref7_dec_coords,
        reference_datasets=ref7_dec_ds,
        nav_records=nav_339,
        doy=339,
        constellation="G",
        nominal_step_s=30.0,
        iar_stride=2,
        verify_triangle_closures=True,
    )
    field_dec_quad4: NetworkFixedCorrectionField = resolve_reference_network_iar(
        anchor_station="CGGT",
        reference_coords=quad4_dec_coords,
        reference_datasets=quad4_dec_ds,
        nav_records=nav_339,
        doy=339,
        constellation="G",
        nominal_step_s=30.0,
        iar_stride=2,
        verify_triangle_closures=True,
    )
    print(
        f"  Network IAR (7-ref CGGT): fixed_wins={field_dec_dense7.total_fixed_baseline_windows}/"
        f"{field_dec_dense7.total_attempted_baseline_windows} "
        f"samples={len(field_dec_dense7.samples)} "
        f"xwin_rej={field_dec_dense7.cross_window_mismatches_rejected} "
        f"loop_rej={field_dec_dense7.loop_closure_sats_rejected}"
    )
    print(f"  4-ref quad closures: {field_dec_quad4.triangle_closures}")

    # Verify fail-closed hull rejection on slightly uncontained 3-ref ABUZ-CGGT-UNEC
    tri3_uncontained_blocked = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_tri3_uncontained_blocked",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords={st: dec_coords[st] for st in tri3_uncontained_dec},
        reference_datasets={st: dec_all_ds[st] for st in tri3_uncontained_dec},
        nav_records=nav_339,
        network_field=field_dec_quad4,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
    )

    # Synthesize Fixed-VRS variants on enclosing 4-ref quad & 7-ref dense hull
    vrs_dec_quad4_planar = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_quad4_planar",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=quad4_dec_coords,
        reference_datasets=quad4_dec_ds,
        nav_records=nav_339,
        network_field=field_dec_quad4,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        require_loop_closure=False,
        uniform_aux_set_per_epoch=True,
    )
    vrs_dec_quad4_idw2 = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_quad4_idw2",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=quad4_dec_coords,
        reference_datasets=quad4_dec_ds,
        nav_records=nav_339,
        network_field=field_dec_quad4,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="idw2",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    vrs_dec_d7_planar = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_dense7_planar",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=ref7_dec_coords,
        reference_datasets=ref7_dec_ds,
        nav_records=nav_339,
        network_field=field_dec_dense7,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    vrs_dec_d7_idw2 = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_dense7_idw2",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=ref7_dec_coords,
        reference_datasets=ref7_dec_ds,
        nav_records=nav_339,
        network_field=field_dec_dense7,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="idw2",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    vrs_dec_d7_ipp = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_dense7_ipp",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=ref7_dec_coords,
        reference_datasets=ref7_dec_ds,
        nav_records=nav_339,
        network_field=field_dec_dense7,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="ipp_idw2",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=False,
    )

    # Stress test 1: Anchor CGGT outage 06:00-07:00 UTC with ABUZ handover on enclosing quad4
    ds_dec_handover = dict(quad4_dec_ds)
    ds_dec_handover["CGGT"] = _mask_dataset_outage(
        quad4_dec_ds["CGGT"], start_hm="06:00", end_hm="07:00"
    )
    field_dec_fallback_abuz = resolve_reference_network_iar(
        anchor_station="ABUZ",
        reference_coords=quad4_dec_coords,
        reference_datasets=quad4_dec_ds,
        nav_records=nav_339,
        doy=339,
        constellation="G",
        nominal_step_s=30.0,
        iar_stride=2,
        verify_triangle_closures=False,
    )
    vrs_dec_handover = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_anchor_handover",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=quad4_dec_coords,
        reference_datasets=ds_dec_handover,
        nav_records=nav_339,
        network_field=field_dec_quad4,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="idw2",
        require_interior_hull=True,
        min_fixed_aux_refs=1,
        fallback_anchor_station="ABUZ",
        fallback_network_field=field_dec_fallback_abuz,
    )

    # Stress test 2: Sparse geometry degradation (only 2-station CGGT+ABUZ, fails planar_lcm)
    sparse2_coords = {"CGGT": dec_coords["CGGT"], "ABUZ": dec_coords["ABUZ"]}
    sparse2_ds = {"CGGT": dec_all_ds["CGGT"], "ABUZ": dec_all_ds["ABUZ"]}
    sparse2_fail_closed = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_sparse2_blocked",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=sparse2_coords,
        reference_datasets=sparse2_ds,
        nav_records=nav_339,
        network_field=field_dec_quad4,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
    )
    # 4-station sparse with only 1 fixed aux (only ABUZ fixed)
    field_sparse_1aux = NetworkFixedCorrectionField(
        anchor_station="CGGT",
        aux_stations=("ABUZ",),
        constellation="G",
        window_solutions=tuple(
            s for s in field_dec_quad4.window_solutions if s.aux_station == "ABUZ"
        ),
        samples={k: v for k, v in field_dec_quad4.samples.items() if k[2] == "ABUZ"},
        triangle_closures={},
        cross_window_mismatches_rejected=0,
        loop_closure_sats_rejected=0,
        total_fixed_baseline_windows=sum(
            1
            for s in field_dec_quad4.window_solutions
            if s.aux_station == "ABUZ"
            and s.status
            in (AmbiguityStatus.FIXED_VALIDATED, AmbiguityStatus.PARTIAL_FIXED_VALIDATED)
        ),
        total_attempted_baseline_windows=12,
    )
    vrs_dec_sparse_1aux = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_osgf_sparse_1aux_idw2",
        target_station_id="OSGF",
        target_ecef_m=osgf_dec_vrs_arp,
        reference_coords=quad4_dec_coords,
        reference_datasets=quad4_dec_ds,
        nav_records=nav_339,
        network_field=field_sparse_1aux,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="idw2",
        require_interior_hull=False,
        min_fixed_aux_refs=1,
    )

    # Independent observable-level integer-preservation check against withheld OSGF!
    obs_checks_dec = {
        "quad4_planar": verify_integer_preservation(
            vrs=vrs_dec_quad4_planar,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "quad4_idw2": verify_integer_preservation(
            vrs=vrs_dec_quad4_idw2,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "dense7_planar": verify_integer_preservation(
            vrs=vrs_dec_d7_planar,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "dense7_idw2": verify_integer_preservation(
            vrs=vrs_dec_d7_idw2,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "dense7_ipp": verify_integer_preservation(
            vrs=vrs_dec_d7_ipp,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "anchor_handover": verify_integer_preservation(
            vrs=vrs_dec_handover,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
        "sparse_1aux_idw2": verify_integer_preservation(
            vrs=vrs_dec_sparse_1aux,
            withheld_rover_dataset=dec_all_ds["OSGF"],
            rover_truth_ecef_m=dec_coords["OSGF"],
            nav_records=nav_339,
            doy=339,
        ),
    }
    for k, chk in obs_checks_dec.items():
        print(
            f"  [Obs Check 2011-12-05 {k:16s}] L1={chk.get('dd_l1_frac_median_cyc')} "
            f"WL={chk.get('dd_wl_frac_median_cyc')} "
            f"IF_N1={chk.get('dd_if_n1_frac_median_cyc')} cyc "
            f"unflagged_slips={chk.get('unflagged_gf_slips_gt_5cm')}"
        )

    # Export all 2011-12-05 Fixed-VRS RTCM + RINEX
    dec_vrs_dir = out_dir / "2011_12_05_osgf/vrs"
    rtcm_quad4, rnx_quad4_planar, meta_quad4_planar = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_quad4_planar,
        name="fixed_vrs_dec2011_quad4_planar",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2077,
        antenna_height_m=None,  # 1005 for exact RTKLIB ARP baseline parity
    )
    # Also export a 1006+0.1710m protocol-validation stream directly for 3-decoder audit
    # (B-02 convert_rtcm_to_rinex requires 1005; Exp E tests 1006 via convbin+native+gLAB)
    bundle_quad4_1006 = encode_fixed_vrs_to_rtcm(
        vrs_dec_quad4_planar,
        rtcm_station_id=2077,
        antenna_height_m=0.1710,
        effective_interval_s=30.0,
    )
    rtcm_quad4_1006 = dec_vrs_dir / "fixed_vrs_dec2011_quad4_planar_1006_hgt0171.rtcm3"
    rtcm_quad4_1006.write_bytes(bundle_quad4_1006.stream_bytes)
    _, rnx_quad4_idw2, meta_quad4_idw2 = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_quad4_idw2,
        name="fixed_vrs_dec2011_quad4_idw2",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2076,
    )
    _, rnx_d7_planar, meta_d7_planar = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_d7_planar,
        name="fixed_vrs_dec2011_dense7_planar",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2078,
    )
    _, rnx_d7_idw2, meta_d7_idw2 = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_d7_idw2,
        name="fixed_vrs_dec2011_dense7_idw2",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2079,
    )
    _, rnx_d7_ipp, meta_d7_ipp = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_d7_ipp,
        name="fixed_vrs_dec2011_dense7_ipp",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2080,
    )
    _, rnx_handover, meta_handover = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_handover,
        name="fixed_vrs_dec2011_handover",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2081,
    )
    _, rnx_sparse1, meta_sparse1 = _export_fixed_vrs_rtcm_and_rinex(
        vrs_dec_sparse_1aux,
        name="fixed_vrs_dec2011_sparse1_idw2",
        ref_date_slash="2011/12/05",
        out_dir=dec_vrs_dir,
        rtcm_station_id=2082,
    )

    # Generate matching existing ANCHOR_RELATIVE_FLOAT VRS & Causal B-05 VRS on 2011-12-05
    p1p2_dec = parse_code_monthly_dcb(
        data_root / "external-products/igs/2011/biases/P1P21112.DCB.Z", "P1P2"
    )
    p1c1_dec = parse_code_monthly_dcb(
        data_root / "external-products/igs/2011/biases/P1C11112.DCB.Z", "P1C1"
    )
    c1p2_dec = combine_code_p1p2_p1c1_to_c1p2(p1p2_dec, p1c1_dec)
    rnx_dec_float_off, rnx_dec_causal_b05, dec_baseline_vrs_meta = (
        _generate_baseline_float_and_causal_vrs(
            tag="dec2011_osgf",
            target_station="OSGF",
            target_ecef_m=osgf_dec_vrs_arp,
            ref_coords=ref7_dec_coords,
            ref_datasets=ref7_dec_ds,
            nav_path=nav_339_z,
            sat_dsb_c1_p2_ns=c1p2_dec,
            sat_dsb_p1_p2_ns=p1p2_dec.sat_bias_ns,
            ionex_path=data_root / "external-products/igs/2011/ionosphere/CODG3390.11I.Z",
            doy=339,
            ref_date_slash="2011/12/05",
            reference_frame="IGS08",
            coordinate_epoch="2011.93149",
            coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
            out_dir=dec_vrs_dir,
        )
    )

    # Derived rover stress files for 2011-12-05 OSGF
    rnx_osgf_out5 = _mask_rinex2_outage(
        rnx_osgf_339,
        out_dir / "inputs/osgf3390_outage_5min_1200_1205.11o",
        start_hm="12:00",
        end_hm="12:05",
    )
    rnx_osgf_out15 = _mask_rinex2_outage(
        rnx_osgf_339,
        out_dir / "inputs/osgf3390_outage_15min_1200_1215.11o",
        start_hm="12:00",
        end_hm="12:15",
    )
    rnx_osgf_slip = _inject_rinex2_cycle_slip_burst(
        rnx_osgf_339,
        out_dir / "inputs/osgf3390_slip_0900.11o",
        slip_hm="09:00",
    )

    specs_dec: list[tuple[Any, ...]] = [
        # Physical anchor CGGT (216.291 km)
        (
            "anchor_kin_brdc_t3",
            rnx_cggt_339,
            dec_coords["CGGT"],
            rnx_osgf_339,
            "kinematic",
            "brdc",
            "saas",
            "continuous",
            3.0,
            False,
            None,
        ),
        (
            "anchor_sta_brdc_t3",
            rnx_cggt_339,
            dec_coords["CGGT"],
            rnx_osgf_339,
            "static",
            "brdc",
            "saas",
            "continuous",
            3.0,
            False,
            None,
        ),
        (
            "anchor_kin_est_stec_t5",
            rnx_cggt_339,
            dec_coords["CGGT"],
            rnx_osgf_339,
            "kinematic",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "anchor_sta_est_stec_t5",
            rnx_cggt_339,
            dec_coords["CGGT"],
            rnx_osgf_339,
            "static",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        # Existing ANCHOR_RELATIVE_FLOAT VRS (offline)
        (
            "float_vrs_off_kin_brdc_t3",
            rnx_dec_float_off,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "brdc",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "float_vrs_off_sta_brdc_t3",
            rnx_dec_float_off,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "static",
            "brdc",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "float_vrs_off_kin_est_stec_t5",
            rnx_dec_float_off,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        # Existing Causal B-05 VRS
        (
            "causal_b05_vrs_kin_brdc_t3",
            rnx_dec_causal_b05,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "brdc",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "causal_b05_vrs_sta_brdc_t3",
            rnx_dec_causal_b05,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "static",
            "brdc",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "causal_b05_vrs_kin_est_stec_t5",
            rnx_dec_causal_b05,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        # Proposed Integer-Preserving Fixed-VRS: 4-ref enclosing quad (ABUZ-BKFP-CGGT-UNEC)
        (
            "fixed_vrs_quad4_planar_kin_off_t3",
            rnx_quad4_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "fixed_vrs_quad4_planar_kin_off_t5",
            rnx_quad4_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_quad4_planar_sta_off_t5",
            rnx_quad4_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "static",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_quad4_planar_kin_est_stec_t5",
            rnx_quad4_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_quad4_idw2_kin_off_t5",
            rnx_quad4_idw2,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_quad4_idw2_sta_off_t5",
            rnx_quad4_idw2,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "static",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        # Proposed Integer-Preserving Fixed-VRS: Dense 7-ref planar_lcm, idw2, ipp_idw2
        (
            "fixed_vrs_dense7_planar_kin_off_t3",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            3.0,
            True,
            None,
        ),
        (
            "fixed_vrs_dense7_planar_kin_off_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_dense7_planar_sta_off_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "static",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_dense7_planar_kin_est_stec_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "est-stec",
            "est-ztd",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_dense7_idw2_kin_off_t5",
            rnx_d7_idw2,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        (
            "fixed_vrs_dense7_ipp_kin_off_t5",
            rnx_d7_ipp,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
        # Stress tests on Fixed-VRS
        (
            "fixed_vrs_outage_5min_kin_off_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_out5,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            datetime(2011, 12, 5, 12, 5, 0, tzinfo=UTC),
        ),
        (
            "fixed_vrs_outage_15min_kin_off_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_out15,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            datetime(2011, 12, 5, 12, 15, 0, tzinfo=UTC),
        ),
        (
            "fixed_vrs_anchor_handover_kin_off_t5",
            rnx_handover,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            datetime(2011, 12, 5, 7, 0, 0, tzinfo=UTC),
        ),
        (
            "fixed_vrs_cycle_slip_kin_off_t5",
            rnx_d7_planar,
            osgf_dec_vrs_arp,
            rnx_osgf_slip,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            datetime(2011, 12, 5, 9, 0, 0, tzinfo=UTC),
        ),
        (
            "fixed_vrs_sparse_1aux_idw2_kin_off_t5",
            rnx_sparse1,
            osgf_dec_vrs_arp,
            rnx_osgf_339,
            "kinematic",
            "off",
            "saas",
            "continuous",
            5.0,
            True,
            None,
        ),
    ]

    def _exec_dec(sp: tuple[Any, ...]) -> tuple[str, dict[str, Any], list[Any]]:
        rid, b_obs, b_xyz, r_obs, pm, io, tr, ar, th, icorr, out_end = sp
        res, resids = _run_rnx2rtkp_evaluated(
            run_id=rid,
            run_dir=out_dir / "2011_12_05_osgf/runs" / rid,
            rover_obs=r_obs,
            base_obs=b_obs,
            nav_paths=[nav_339_plain],
            base_ecef_m=b_xyz,
            truth=osgf_dec_truth,
            start_ymd_hms=("2011/12/05", "00:00:00"),
            end_ymd_hms=("2011/12/05", "23:59:30"),
            posmode=pm,
            ionoopt=io,
            tropopt=tr,
            armode=ar,
            arthres=th,
            baseline_km=216.291,
            ionosphere_corrected=icorr,
            outage_end_utc=out_end,
        )
        return rid, res, resids

    runs_dec: dict[str, Any] = {}
    enus_dec: dict[str, list[Any]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rid, res, resids in pool.map(_exec_dec, specs_dec):
            runs_dec[rid] = res
            enus_dec[rid] = resids
            m = res["metrics"]
            c = res["counts"]
            ff = res["false_fix_audit"]
            print(
                f"  [2011-12-05 OSGF] {rid:40s} H={m['horizontal_rmse_m']:.4f}m "
                f"V={m['vertical_rmse_m']:.4f}m rawQ1={c['raw_q1_epochs']:4d} "
                f"gFix={c['guard_validated_fix_epochs']:4d} ({c['guard_validated_fix_pct']:5.1f}%) "
                f"esc={ff['guard_false_fix_escapes']}"
            )

    # =========================================================================
    # EXPERIMENT B: 2011-12-05 (IGS08) — SECOND BASELINE: WITHHELD CGGT (197 km)
    # =========================================================================
    print("\n=== EXPERIMENT B: 2011-12-05 (IGS08) — Withheld CGGT (197.003 km from ABUZ) ===")
    cggt_dec_truth = RoverTruthRecord(
        station_id="CGGT",
        truth_tier=TruthTier.VERIFIED_ITRF,
        accuracy_claim_permitted=True,
        ecef_xyz_m=dec_coords["CGGT"],
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        provenance_source=osgf_dec_truth.provenance_source,
        provenance_sha256=osgf_dec_truth.provenance_sha256,
        antenna_model="TRM59800.00     NONE",
        antenna_delta_hen_m=(0.1710, 0.0, 0.0),
        processing_method="B-04 PRIDE PPP-AR 3.2.8 IGS Final (DOY 339-342, rep 2.44 mm)",
    )
    cggt_vrs_arp = _compute_autonomous_epoch0_spp_xyz(
        rover_obs=rnx_cggt_339,
        nav_path=nav_339_plain,
        start_ymd_hms=("2011/12/05", "00:00:00"),
        run_dir=out_dir / "2011_12_05_cggt/spp_epoch0",
    )
    ref7_cggt = sorted(st for st in dec_coords if st != "CGGT")
    field_cggt = resolve_reference_network_iar(
        anchor_station="ABUZ",
        reference_coords={st: dec_coords[st] for st in ref7_cggt},
        reference_datasets={st: dec_all_ds[st] for st in ref7_cggt},
        nav_records=nav_339,
        doy=339,
        constellation="G",
        nominal_step_s=30.0,
        iar_stride=2,
        verify_triangle_closures=True,
    )
    vrs_cggt_planar = synthesize_fixed_vrs_from_network_field(
        experiment_id="dec2011_cggt_dense7_planar",
        target_station_id="CGGT",
        target_ecef_m=cggt_vrs_arp,
        reference_coords={st: dec_coords[st] for st in ref7_cggt},
        reference_datasets={st: dec_all_ds[st] for st in ref7_cggt},
        nav_records=nav_339,
        network_field=field_cggt,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    obs_check_cggt = verify_integer_preservation(
        vrs=vrs_cggt_planar,
        withheld_rover_dataset=dec_all_ds["CGGT"],
        rover_truth_ecef_m=dec_coords["CGGT"],
        nav_records=nav_339,
        doy=339,
    )
    _, rnx_cggt_vrs, meta_cggt_vrs = _export_fixed_vrs_rtcm_and_rinex(
        vrs_cggt_planar,
        name="fixed_vrs_dec2011_cggt_planar",
        ref_date_slash="2011/12/05",
        out_dir=out_dir / "2011_12_05_cggt/vrs",
        rtcm_station_id=2085,
    )
    rnx_abuz_339 = rnx_ext / "abuz3390.11o"
    specs_cggt = [
        (
            "cggt_anchor_kin_brdc_t3",
            rnx_abuz_339,
            dec_coords["ABUZ"],
            "kinematic",
            "brdc",
            "saas",
            3.0,
            False,
        ),
        (
            "cggt_anchor_kin_est_stec_t5",
            rnx_abuz_339,
            dec_coords["ABUZ"],
            "kinematic",
            "est-stec",
            "est-ztd",
            5.0,
            True,
        ),
        (
            "cggt_fixed_vrs_planar_kin_off_t3",
            rnx_cggt_vrs,
            cggt_vrs_arp,
            "kinematic",
            "off",
            "saas",
            3.0,
            True,
        ),
        (
            "cggt_fixed_vrs_planar_kin_off_t5",
            rnx_cggt_vrs,
            cggt_vrs_arp,
            "kinematic",
            "off",
            "saas",
            5.0,
            True,
        ),
        (
            "cggt_fixed_vrs_planar_sta_off_t5",
            rnx_cggt_vrs,
            cggt_vrs_arp,
            "static",
            "off",
            "saas",
            5.0,
            True,
        ),
    ]

    def _exec_cggt(sp: tuple[Any, ...]) -> tuple[str, dict[str, Any], list[Any]]:
        rid, b_obs, b_xyz, pm, io, tr, th, icorr = sp
        res, resids = _run_rnx2rtkp_evaluated(
            run_id=rid,
            run_dir=out_dir / "2011_12_05_cggt/runs" / rid,
            rover_obs=rnx_cggt_339,
            base_obs=b_obs,
            nav_paths=[nav_339_plain],
            base_ecef_m=b_xyz,
            truth=cggt_dec_truth,
            start_ymd_hms=("2011/12/05", "00:00:00"),
            end_ymd_hms=("2011/12/05", "23:59:30"),
            posmode=pm,
            ionoopt=io,
            tropopt=tr,
            armode="continuous",
            arthres=th,
            baseline_km=197.003,
            ionosphere_corrected=icorr,
        )
        return rid, res, resids

    runs_cggt: dict[str, Any] = {}
    enus_cggt: dict[str, list[Any]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rid, res, resids in pool.map(_exec_cggt, specs_cggt):
            runs_cggt[rid] = res
            enus_cggt[rid] = resids
            m = res["metrics"]
            c = res["counts"]
            ff = res["false_fix_audit"]
            print(
                f"  [2011-12-05 CGGT] {rid:40s} H={m['horizontal_rmse_m']:.4f}m "
                f"V={m['vertical_rmse_m']:.4f}m rawQ1={c['raw_q1_epochs']:4d} "
                f"gFix={c['guard_validated_fix_epochs']:4d} ({c['guard_validated_fix_pct']:5.1f}%) "
                f"esc={ff['guard_false_fix_escapes']}"
            )

    # =========================================================================
    # EXPERIMENT C: 2011-03-20 (IGS05, Equinox/Scintillation) — WITHHELD OSGF
    # =========================================================================
    print("\n=== EXPERIMENT C: 2011-03-20 (IGS05, Equinox + Scintillation) — Withheld OSGF ===")
    nav_079_z = nav_2011_dir / "brdc0790.11n.Z"
    nav_079 = parse_gps_nav_auto(nav_079_z)
    nav_079_plain = rnx_ext / "brdm0790.11p"
    rnx_osgf_079 = rnx_ext / "osgf0790.11o"
    rnx_cggt_079 = rnx_ext / "cggt0790.11o"

    b02_v2 = json.loads(
        (
            data_root
            / "processed/rover-benchmark/b02-v2-b04-verified-truth/b02_v2_b04_summary.json"
        ).read_text()
    )
    osgf_mar_vrs_arp_list = b02_v2["part_b_full_dataset_result"]["vrs_generation"][
        "vrs_ipp_idw2_unb3m"
    ]["vrs_virtual_ecef_m"]
    osgf_mar_vrs_arp = (
        float(osgf_mar_vrs_arp_list[0]),
        float(osgf_mar_vrs_arp_list[1]),
        float(osgf_mar_vrs_arp_list[2]),
    )
    osgf_mar_truth = RoverTruthRecord(
        station_id="OSGF",
        truth_tier=TruthTier.VERIFIED_ITRF,
        accuracy_claim_permitted=True,
        ecef_xyz_m=mar_coords["OSGF"],
        reference_frame="IGS05",
        coordinate_epoch="2011.21642",
        provenance_source=osgf_dec_truth.provenance_source,
        provenance_sha256=osgf_dec_truth.provenance_sha256,
        antenna_model="TRM59800.00     NONE",
        antenna_delta_hen_m=(0.1710, 0.0, 0.0),
        processing_method="B-04 PRIDE PPP-AR 3.2.8 IGS Final (DOY 079-080, rep 2.85 mm)",
    )
    mar_all_ds = _load_2011("2011-03-20", sorted(mar_coords), stride=1)
    ref8_mar = sorted(st for st in mar_coords if st != "OSGF")
    ref8_mar_coords = {st: mar_coords[st] for st in ref8_mar}
    ref8_mar_ds = {st: mar_all_ds[st] for st in ref8_mar}

    field_mar_dense8 = resolve_reference_network_iar(
        anchor_station="CGGT",
        reference_coords=ref8_mar_coords,
        reference_datasets=ref8_mar_ds,
        nav_records=nav_079,
        doy=79,
        constellation="G",
        nominal_step_s=30.0,
        iar_stride=2,
        verify_triangle_closures=True,
    )
    print(
        "  Network IAR (8-ref Mar CGGT): "
        f"fixed_wins={field_mar_dense8.total_fixed_baseline_windows}/"
        f"{field_mar_dense8.total_attempted_baseline_windows} "
        f"samples={len(field_mar_dense8.samples)}"
    )
    vrs_mar_planar = synthesize_fixed_vrs_from_network_field(
        experiment_id="mar2011_osgf_dense8_planar",
        target_station_id="OSGF",
        target_ecef_m=osgf_mar_vrs_arp,
        reference_coords=ref8_mar_coords,
        reference_datasets=ref8_mar_ds,
        nav_records=nav_079,
        network_field=field_mar_dense8,
        doy=79,
        reference_frame="IGS05",
        coordinate_epoch="2011.21642",
        coordinate_provenance="VERIFIED_IGS05_PPP_FLOAT",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    vrs_mar_idw2 = synthesize_fixed_vrs_from_network_field(
        experiment_id="mar2011_osgf_dense8_idw2",
        target_station_id="OSGF",
        target_ecef_m=osgf_mar_vrs_arp,
        reference_coords=ref8_mar_coords,
        reference_datasets=ref8_mar_ds,
        nav_records=nav_079,
        network_field=field_mar_dense8,
        doy=79,
        reference_frame="IGS05",
        coordinate_epoch="2011.21642",
        coordinate_provenance="VERIFIED_IGS05_PPP_FLOAT",
        spatial_method="idw2",
        require_interior_hull=True,
        uniform_aux_set_per_epoch=True,
    )
    obs_checks_mar = {
        "dense8_planar": verify_integer_preservation(
            vrs=vrs_mar_planar,
            withheld_rover_dataset=mar_all_ds["OSGF"],
            rover_truth_ecef_m=mar_coords["OSGF"],
            nav_records=nav_079,
            doy=79,
        ),
        "dense8_idw2": verify_integer_preservation(
            vrs=vrs_mar_idw2,
            withheld_rover_dataset=mar_all_ds["OSGF"],
            rover_truth_ecef_m=mar_coords["OSGF"],
            nav_records=nav_079,
            doy=79,
        ),
    }
    for k, chk in obs_checks_mar.items():
        print(
            f"  [Obs Check 2011-03-20 {k:16s}] L1={chk.get('dd_l1_frac_median_cyc')} "
            f"WL={chk.get('dd_wl_frac_median_cyc')} "
            f"IF_N1={chk.get('dd_if_n1_frac_median_cyc')} cyc "
            f"unflagged_slips={chk.get('unflagged_gf_slips_gt_5cm')}"
        )

    mar_vrs_dir = out_dir / "2011_03_20_osgf/vrs"
    rtcm_mar_planar, rnx_mar_planar, meta_mar_planar = _export_fixed_vrs_rtcm_and_rinex(
        vrs_mar_planar,
        name="fixed_vrs_mar2011_dense8_planar",
        ref_date_slash="2011/03/20",
        out_dir=mar_vrs_dir,
        rtcm_station_id=2090,
    )
    _, rnx_mar_idw2, meta_mar_idw2 = _export_fixed_vrs_rtcm_and_rinex(
        vrs_mar_idw2,
        name="fixed_vrs_mar2011_dense8_idw2",
        ref_date_slash="2011/03/20",
        out_dir=mar_vrs_dir,
        rtcm_station_id=2091,
    )
    rnx_mar_off_float = (
        data_root
        / "processed/rover-benchmark/b02-v2-b04-verified-truth"
        / "2011_03_20_osgf_b04_verified_igs05/rinex/vrs_ipp_idw2_unb3m.obs"
    )
    rnx_mar_causal_b05 = (
        data_root
        / "processed/rover-benchmark/b03-iar-validation/vrs_causal_2011"
        / "b03_causal_2011_osgf_ipp_idw2_unb3m.rnx"
    )
    specs_mar = [
        (
            "mar_anchor_kin_brdc_t3",
            rnx_cggt_079,
            mar_coords["CGGT"],
            "kinematic",
            "brdc",
            "saas",
            3.0,
            False,
        ),
        (
            "mar_anchor_kin_est_stec_t5",
            rnx_cggt_079,
            mar_coords["CGGT"],
            "kinematic",
            "est-stec",
            "est-ztd",
            5.0,
            True,
        ),
        (
            "mar_float_vrs_off_kin_brdc_t3",
            rnx_mar_off_float,
            osgf_mar_vrs_arp,
            "kinematic",
            "brdc",
            "saas",
            3.0,
            True,
        ),
        (
            "mar_causal_b05_vrs_kin_brdc_t3",
            rnx_mar_causal_b05,
            osgf_mar_vrs_arp,
            "kinematic",
            "brdc",
            "saas",
            3.0,
            True,
        ),
        (
            "mar_fixed_vrs_planar_kin_off_t3",
            rnx_mar_planar,
            osgf_mar_vrs_arp,
            "kinematic",
            "off",
            "saas",
            3.0,
            True,
        ),
        (
            "mar_fixed_vrs_planar_kin_off_t5",
            rnx_mar_planar,
            osgf_mar_vrs_arp,
            "kinematic",
            "off",
            "saas",
            5.0,
            True,
        ),
        (
            "mar_fixed_vrs_planar_sta_off_t5",
            rnx_mar_planar,
            osgf_mar_vrs_arp,
            "static",
            "off",
            "saas",
            5.0,
            True,
        ),
        (
            "mar_fixed_vrs_idw2_kin_off_t5",
            rnx_mar_idw2,
            osgf_mar_vrs_arp,
            "kinematic",
            "off",
            "saas",
            5.0,
            True,
        ),
        (
            "mar_fixed_vrs_planar_kin_est_stec_t5",
            rnx_mar_planar,
            osgf_mar_vrs_arp,
            "kinematic",
            "est-stec",
            "est-ztd",
            5.0,
            True,
        ),
    ]

    def _exec_mar(sp: tuple[Any, ...]) -> tuple[str, dict[str, Any], list[Any]]:
        rid, b_obs, b_xyz, pm, io, tr, th, icorr = sp
        res, resids = _run_rnx2rtkp_evaluated(
            run_id=rid,
            run_dir=out_dir / "2011_03_20_osgf/runs" / rid,
            rover_obs=rnx_osgf_079,
            base_obs=b_obs,
            nav_paths=[nav_079_plain],
            base_ecef_m=b_xyz,
            truth=osgf_mar_truth,
            start_ymd_hms=("2011/03/20", "00:00:00"),
            end_ymd_hms=("2011/03/20", "23:59:30"),
            posmode=pm,
            ionoopt=io,
            tropopt=tr,
            armode="continuous",
            arthres=th,
            baseline_km=216.291,
            ionosphere_corrected=icorr,
        )
        return rid, res, resids

    runs_mar: dict[str, Any] = {}
    enus_mar: dict[str, list[Any]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rid, res, resids in pool.map(_exec_mar, specs_mar):
            runs_mar[rid] = res
            enus_mar[rid] = resids
            m = res["metrics"]
            c = res["counts"]
            ff = res["false_fix_audit"]
            print(
                f"  [2011-03-20 OSGF] {rid:40s} H={m['horizontal_rmse_m']:.4f}m "
                f"V={m['vertical_rmse_m']:.4f}m rawQ1={c['raw_q1_epochs']:4d} "
                f"gFix={c['guard_validated_fix_epochs']:4d} ({c['guard_validated_fix_pct']:5.1f}%) "
                f"esc={ff['guard_false_fix_escapes']}"
            )

    # =========================================================================
    # EXPERIMENT D: 2024-01-26 (IGS20, Solar Max, Sparse 3-Ref) — FAIL-CLOSED
    # =========================================================================
    print(
        "\n=== EXPERIMENT D: 2024-01-26 (IGS20, Solar Max, 3-Ref Extrapolation) — Fail-Closed ==="
    )
    dc24 = json.loads((data_root / "processed/single-base/derived-coordinates.json").read_text())
    p5_adm = json.loads(
        (
            data_root / "processed/network-rtk/experiments/net-2024d026-phri-rover/admission.json"
        ).read_text()
    )
    coords_24: dict[str, tuple[float, float, float]] = {}
    obs_paths_24: dict[str, Path] = {}
    for s in p5_adm["admitted"]:
        sid = s["station_id"]
        if dc24["stations"].get(sid, {}).get("scientifically_valid") is True:
            e = dc24["stations"][sid]["ecef"]
            coords_24[sid] = (float(e["x_m"]), float(e["y_m"]), float(e["z_m"]))
            obs_paths_24[sid] = Path(s["observation_path"])
    ref_24_ids = ("ABFC00NGA", "EKAK00NGA", "MGBO00NGA")
    ref_24_coords = {sid: coords_24[sid] for sid in ref_24_ids}
    ref_24_ds = {
        sid: read_rinex2_observations(obs_paths_24[sid], sid, stride=2) for sid in ref_24_ids
    }
    nav_24 = parse_gps_nav_auto(
        data_root
        / "processed/rover-benchmark/b02/inputs/2024_01_26/BRDC00IGS_R_20240260000_01D_MN.rnx"
    )
    b02_24 = json.loads(
        (
            data_root
            / "processed/rover-benchmark/b02/2024_01_26_phri_verified/benchmark_results.json"
        ).read_text()
    )
    phri_arp_list = b02_24["vrs_generation"]["vrs_idw2_unb3m"]["vrs_virtual_ecef_m"]
    phri_vrs_arp = (float(phri_arp_list[0]), float(phri_arp_list[1]), float(phri_arp_list[2]))

    field_24 = resolve_reference_network_iar(
        anchor_station="EKAK00NGA",
        reference_coords=ref_24_coords,
        reference_datasets=ref_24_ds,
        nav_records=nav_24,
        doy=26,
        constellation="G",
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=True,
    )
    vrs_24_strict = synthesize_fixed_vrs_from_network_field(
        experiment_id="y2024_phri_strict_hull",
        target_station_id="PHRI00NGA",
        target_ecef_m=phri_vrs_arp,
        reference_coords=ref_24_coords,
        reference_datasets=ref_24_ds,
        nav_records=nav_24,
        network_field=field_24,
        doy=26,
        reference_frame="IGS20",
        coordinate_epoch="2024-01-26",
        coordinate_provenance="VERIFIED_IGS20_PPP_AR",
        spatial_method="planar_lcm",
        require_interior_hull=True,
    )
    vrs_24_relaxed_hull = synthesize_fixed_vrs_from_network_field(
        experiment_id="y2024_phri_unfixed_network",
        target_station_id="PHRI00NGA",
        target_ecef_m=phri_vrs_arp,
        reference_coords=ref_24_coords,
        reference_datasets=ref_24_ds,
        nav_records=nav_24,
        network_field=field_24,
        doy=26,
        reference_frame="IGS20",
        coordinate_epoch="2024-01-26",
        coordinate_provenance="VERIFIED_IGS20_PPP_AR",
        spatial_method="idw2",
        require_interior_hull=False,
    )
    print(
        f"  2024 PHRI Network IAR: fixed_wins={field_24.total_fixed_baseline_windows}/"
        f"{field_24.total_attempted_baseline_windows} | "
        f"strict_hull={vrs_24_strict.status} | relaxed_hull={vrs_24_relaxed_hull.status}"
    )

    # =========================================================================
    # EXPERIMENT E: INDEPENDENT 3-DECODER RTCM AUDIT ON AUTHENTIC FIXED-VRS
    # =========================================================================
    print("\n=== EXPERIMENT E: Independent 3-Decoder RTCM Protocol Audit ===")
    rtcm_audits = {
        "dec2011_quad4_1005": _three_decoder_rtcm_audit(rtcm_quad4, expected_height_m=None),
        "dec2011_quad4_1006_hgt0171": _three_decoder_rtcm_audit(
            rtcm_quad4_1006, expected_height_m=0.1710
        ),
        "mar2011_dense8_1005": _three_decoder_rtcm_audit(rtcm_mar_planar, expected_height_m=None),
    }
    for k, a in rtcm_audits.items():
        print(
            f"  [RTCM 3-Decoder {k}] spec={a['spec_decoder']['decoded_count']}/"
            f"{a['spec_decoder']['frame_count']} "
            f"convbin_rc={a['rtklib_convbin']['returncode']} "
            f"native_crc_err={a['rtklib_native_input_rtcm3'].get('summary', {}).get('crc_errors')} "
            f"glab_crc_fail={a['esa_glab_v6'].get('summary', {}).get('crc_fail_count')}"
        )

    # =========================================================================
    # PAIRED BLOCK-BOOTSTRAP 95% CONFIDENCE INTERVALS
    # =========================================================================
    def _pair_ci(emap: dict[str, list[Any]], cand: str, base: str) -> dict[str, Any]:
        res_ci: dict[str, Any] = paired_comparison(
            emap[base], emap[cand], baseline_label=base, candidate_label=cand
        )
        return res_ci

    paired_cis = {
        "dec_fixed_d7_planar_vs_anchor_brdc_kin": _pair_ci(
            enus_dec, "fixed_vrs_dense7_planar_kin_off_t5", "anchor_kin_brdc_t3"
        ),
        "dec_fixed_d7_planar_vs_float_off_kin": _pair_ci(
            enus_dec, "fixed_vrs_dense7_planar_kin_off_t5", "float_vrs_off_kin_brdc_t3"
        ),
        "dec_fixed_d7_planar_vs_causal_b05_kin": _pair_ci(
            enus_dec, "fixed_vrs_dense7_planar_kin_off_t5", "causal_b05_vrs_kin_brdc_t3"
        ),
        "dec_fixed_d7_planar_vs_anchor_est_stec_kin": _pair_ci(
            enus_dec, "fixed_vrs_dense7_planar_kin_off_t5", "anchor_kin_est_stec_t5"
        ),
        "dec_fixed_quad4_planar_vs_anchor_brdc_kin": _pair_ci(
            enus_dec, "fixed_vrs_quad4_planar_kin_off_t5", "anchor_kin_brdc_t3"
        ),
        "dec_fixed_quad4_planar_vs_float_off_kin": _pair_ci(
            enus_dec, "fixed_vrs_quad4_planar_kin_off_t5", "float_vrs_off_kin_brdc_t3"
        ),
        "dec_fixed_quad4_planar_vs_causal_b05_kin": _pair_ci(
            enus_dec, "fixed_vrs_quad4_planar_kin_off_t5", "causal_b05_vrs_kin_brdc_t3"
        ),
        "dec_fixed_d7_planar_sta_vs_anchor_est_stec_sta": _pair_ci(
            enus_dec, "fixed_vrs_dense7_planar_sta_off_t5", "anchor_sta_est_stec_t5"
        ),
        "dec_cggt_fixed_planar_vs_anchor_brdc_kin": _pair_ci(
            enus_cggt, "cggt_fixed_vrs_planar_kin_off_t5", "cggt_anchor_kin_brdc_t3"
        ),
        "mar_fixed_planar_vs_anchor_brdc_kin": _pair_ci(
            enus_mar, "mar_fixed_vrs_planar_kin_off_t5", "mar_anchor_kin_brdc_t3"
        ),
        "mar_fixed_planar_vs_float_off_kin": _pair_ci(
            enus_mar, "mar_fixed_vrs_planar_kin_off_t5", "mar_float_vrs_off_kin_brdc_t3"
        ),
        "mar_fixed_planar_vs_anchor_est_stec_kin": _pair_ci(
            enus_mar, "mar_fixed_vrs_planar_kin_off_t5", "mar_anchor_kin_est_stec_t5"
        ),
    }

    summary: dict[str, Any] = {
        "schema_version": "nlgcp.fixed_vrs.validation.v1",
        "generated_utc": datetime.now(UTC).isoformat(),
        "operational_approved": False,
        "operational_controls": {
            "operational_approved": "FORBIDDEN",
            "phase6_operational_best": "ZERO",
            "phase7_operational_mode": "VRS_GEOMETRY_ONLY",
        },
        "tool_provenance": tool_prov,
        "experiment_a_2011_12_05_osgf_igs08": {
            "vrs_arp_offset_from_truth_m": osgf_dec_arp_offset_m,
            "network_iar_dense7": field_dec_dense7.summary_dict(),
            "network_iar_quad4": field_dec_quad4.summary_dict(),
            "tri3_uncontained_fail_closed": tri3_uncontained_blocked.summary_dict(),
            "observable_integer_checks": obs_checks_dec,
            "sparse2_fail_closed": sparse2_fail_closed.summary_dict(),
            "vrs_artifacts": {
                "quad4_planar": meta_quad4_planar,
                "quad4_idw2": meta_quad4_idw2,
                "dense7_planar": meta_d7_planar,
                "dense7_idw2": meta_d7_idw2,
                "dense7_ipp": meta_d7_ipp,
                "anchor_handover": meta_handover,
                "sparse_1aux_idw2": meta_sparse1,
                "baseline_float_and_causal": dec_baseline_vrs_meta,
            },
            "runs": runs_dec,
        },
        "experiment_b_2011_12_05_cggt_igs08": {
            "vrs_arp_offset_from_truth_m": round(
                baseline_length_m(cggt_vrs_arp, dec_coords["CGGT"]), 4
            ),
            "network_iar_dense7": field_cggt.summary_dict(),
            "observable_integer_check": obs_check_cggt,
            "vrs_artifact": meta_cggt_vrs,
            "runs": runs_cggt,
        },
        "experiment_c_2011_03_20_osgf_igs05": {
            "vrs_arp_offset_from_truth_m": round(
                baseline_length_m(osgf_mar_vrs_arp, mar_coords["OSGF"]), 4
            ),
            "network_iar_dense8": field_mar_dense8.summary_dict(),
            "observable_integer_checks": obs_checks_mar,
            "vrs_artifacts": {
                "dense8_planar": meta_mar_planar,
                "dense8_idw2": meta_mar_idw2,
            },
            "runs": runs_mar,
        },
        "experiment_d_2024_01_26_phri_igs20_fail_closed": {
            "network_iar": field_24.summary_dict(),
            "strict_hull_result": vrs_24_strict.summary_dict(),
            "relaxed_hull_result": vrs_24_relaxed_hull.summary_dict(),
            "preserved_b03_reference_summary": {
                "anchor_sta_est_stec_t5_h_rmse_m": 0.0259,
                "anchor_sta_est_stec_t5_guard_fix": 1062,
                "anchor_kin_est_stec_t5_h_rmse_m": 0.0833,
                "anchor_kin_est_stec_t5_guard_fix": 891,
                "vrs_off_idw2_kin_brdc_t3_h_rmse_m": 1.2329,
                "vrs_causal_idw2_kin_brdc_t3_h_rmse_m": 1.2457,
            },
        },
        "experiment_e_three_decoder_rtcm_audits": rtcm_audits,
        "paired_bootstrap_comparisons": paired_cis,
    }
    summary_path = out_dir / "fixed_vrs_validation_summary.json"
    _write_json(summary_path, summary)
    print(f"\nWrote Fixed-VRS validation summary: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
