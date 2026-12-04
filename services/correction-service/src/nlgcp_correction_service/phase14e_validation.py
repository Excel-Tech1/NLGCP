"""Phase 14E Multi-GNSS Integration and Real-Time NTRIP Streaming Validation Engine.

Orchestrates reproducible historical multi-GNSS RTCM 3.2 generation, independent
decoding & reconstruction auditing, controlled loopback NTRIP streaming (including
RTKLIB ``str2str`` and ``rtkrcv``), genuine ROTI/DOP monitoring, and Direct RINEX
vs RTCM-Mediated multi-GNSS positioning benchmarks with expected-epoch FIX
availability accounting.

Scientific & Operational Boundaries:
- Uses ONLY authentic verified 2011-12-05 (IGS08) and 2024-01-26 (IGS20) archives.
- Preserves raw archives strictly read-only.
- Preserves Phase 14D ``pos2-slipthres = 0.05`` (0.050 m) primary configuration.
- Never fabricates antenna heights, GLONASS code-phase biases (1230), ROTI, or DOP.
- Maintains ``OPERATIONAL_APPROVED = FORBIDDEN`` and ``127.0.0.1`` loopback boundary.
"""

from __future__ import annotations

import json
import math
import subprocess
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from nlgcp_atmospheric_model.observations import read_rinex2_observations
from nlgcp_rover_benchmark.rtklib_pipeline import (
    locate_rnx2rtkp,
    rtklib_tool_provenance,
)
from nlgcp_rtcm_generation.independent_decoder import decode_with_convbin
from nlgcp_rtcm_generation.messages import GlonassEphemeris1020
from nlgcp_single_base.coordinates import EcefCoordinate, geodetic_to_ecef
from nlgcp_single_base.solution import (
    ParsedSolution,
    SolutionQuality,
    parse_solution_pos,
)
from nlgcp_vrs.network_iar import (
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
)

from nlgcp_correction_service import EXPERIMENTAL_VRS_MOUNTPOINT
from nlgcp_correction_service.gnss_processing import (
    DEFAULT_RAW_GNSS_DATASETS,
    RawGnssDatasetSpec,
    VerifiedStationMeta,
    _assert_safe_output_dir,
    _sha256_file,
    _stage_navigation_file,
    _stage_observation_file,
    load_verified_catalogue_station,
)
from nlgcp_correction_service.monitoring_metrics import compute_roti_and_dop_monitoring
from nlgcp_correction_service.multignss_rtcm import (
    audit_multignss_rtcm_and_reconstruction,
    encode_multignss_single_base_rinex_to_rtcm,
    parse_glonass_ephemerides_from_rinex,
)
from nlgcp_correction_service.realtime_streaming import (
    run_controlled_replay_streaming_session,
    run_rtkrcv_loopback_validation,
    run_str2str_loopback_validation,
)
from nlgcp_correction_service.rtcm_positioning_validation import (
    PositioningStrategy,
    _parse_pos_sd_3d,
    compare_baselines_matched_epochs,
    deliver_rtcm_over_loopback_ntrip,
    epoch_enu_errors,
    validate_pair_scientific_compatibility,
)

PHASE14E_VALIDATOR_VERSION = "phase14e-multignss-realtime-v1.0"
_REPO_ROOT = Path(__file__).resolve().parents[4]

# Authentic 2011-12-05 GLONASS broadcast nav (recovered & validated in Phase 14A/B-04)
DEFAULT_2011_GLONASS_NAV_RELPATH = (
    "validation/southern-nignet/coordinate-navigation-recovery/"
    "run-20261123T163056Z/navigation-products/validated/brdc3390.11g.Z"
)


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _stage_rnx211_without_band678(src: Path, dst: Path) -> bool:
    """Write a derived RINEX 2.11 copy dropping band-6/7/8 observables (C6/L6/C7/L7/C8/L8).

    Workaround for an upstream C struct buffer-overflow bug in unmodified
    ``RTKLIB v2.4.2-p13`` (``src/rinex.c:730`` + ``src/rtklib.h:486-487``):
    with ``NFREQ=3, NEXOBS=0``, RINEX 2.11 observables at frequency index >= 4
    (e.g., Galileo ``L6X`` -> ``p[i]=3``) write to ``obs->L[3]``, overwriting
    ``obs->P[0]`` (Galileo E1 pseudorange) in ``struct obsd_t`` and diverging SPP.
    Raw archive files are never modified; this creates a derived staged copy
    retaining exact unaltered bands 1, 2, and 5 (C1/L1/L2/P2/P1/C2/C5/L5).
    Returns True if band-6/7/8 columns were stripped, False if no stripping was needed.
    """
    lines = src.read_text(encoding="ascii", errors="replace").splitlines()
    hdr_end = -1
    obs_types: list[str] = []
    obs_hdr_indices: list[int] = []
    for idx, ln in enumerate(lines):
        lbl = ln[60:].strip()
        if lbl == "# / TYPES OF OBSERV":
            obs_hdr_indices.append(idx)
            seg = ln[6:60] if len(obs_hdr_indices) == 1 else ln[6:60]
            obs_types.extend(seg.split())
        elif lbl == "END OF HEADER":
            hdr_end = idx
            break
    if hdr_end < 0 or not obs_types:
        return False
    band678 = {"C6", "L6", "D6", "S6", "C7", "L7", "D7", "S7", "C8", "L8", "D8", "S8"}
    keep_indices = [i for i, t in enumerate(obs_types) if t not in band678]
    if len(keep_indices) == len(obs_types):
        return False

    kept_types = [obs_types[i] for i in keep_indices]
    out: list[str] = []
    first_obs_hdr = obs_hdr_indices[0]
    obs_hdr_set = set(obs_hdr_indices)
    for idx in range(hdr_end + 1):
        if idx == first_obs_hdr:
            for chunk_i in range(0, len(kept_types), 9):
                chunk = kept_types[chunk_i : chunk_i + 9]
                prefix = f"{len(kept_types):6d}" if chunk_i == 0 else "      "
                body = "".join(f"{t:>6s}" for t in chunk)
                out.append(f"{prefix}{body:<54s}# / TYPES OF OBSERV")
        elif idx in obs_hdr_set:
            continue
        else:
            out.append(lines[idx])

    n_orig = len(obs_types)
    orig_lines_per_sat = (n_orig + 4) // 5
    i = hdr_end + 1
    while i < len(lines):
        ln = lines[i]
        # Epoch header in RINEX 2.11: yy mm dd hh mm ss.sssssss flag nsat
        if (
            len(ln) >= 32
            and ln[0:3].strip().isdigit()
            and ln[28:29] in ("0", "1")
            and ln[29:32].strip().isdigit()
        ):
            nsat = int(ln[29:32])
            hdr_lines = 1 + max(0, (nsat - 1) // 12)
            for k in range(hdr_lines):
                if i + k < len(lines):
                    out.append(lines[i + k])
            i += hdr_lines
            for _ in range(nsat):
                sat_block = lines[i : i + orig_lines_per_sat]
                i += orig_lines_per_sat
                fields: list[str] = []
                for blk in sat_block:
                    padded = blk.ljust(80)
                    for slot in range(5):
                        fields.append(padded[slot * 16 : (slot + 1) * 16])
                kept_fields = [
                    fields[ki] if ki < len(fields) else " " * 16 for ki in keep_indices
                ]
                for row_i in range(0, len(kept_fields), 5):
                    out.append("".join(kept_fields[row_i : row_i + 5]).rstrip())
            continue
        out.append(ln)
        i += 1

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out) + "\n", encoding="ascii")
    return True


def _write_multignss_rtklib_config(
    *,
    conf_path: Path,
    mode: str,
    strategy: PositioningStrategy,
    navsys: int,
    base_ecef_m: tuple[float, float, float],
    elevation_mask_deg: float = 15.0,
    slip_threshold_m: float = 0.05,
    glonass_armode: str = "off",
    frequency_opt: str | None = None,
) -> str:
    """Write explicit reproducible multi-GNSS RTKLIB v2.4.2-p13 rnx2rtkp config.

    Matches Phase 14D primary configuration (``pos2-slipthres = 0.05``,
    ``pos2-arthres = 5.0`` for ``long_baseline_est_stec`` and ``3.0`` for
    ``standard_brdc_saas``) so GPS-only (``navsys = 1``) preserves exact
    Phase 14D regression parity. Uses ``l1+l2+l5`` when Galileo (``navsys & 8``)
    is enabled so Galileo E1 + E5a (``1C/5Q``) observations are used dual-frequency.
    """
    if strategy == PositioningStrategy.LONG_BASELINE_EST_STEC:
        ionoopt = "est-stec"
        tropopt = "est-ztd"
        arthres = 5.0
    else:
        ionoopt = "brdc"
        tropopt = "saas"
        arthres = 3.0
    freq = frequency_opt or ("l1+l2+l5" if (navsys & 8) else "l1+l2")

    lines = [
        f"# NLGCP Phase 14E multi-GNSS rnx2rtkp config ({strategy}, mode={mode}, navsys={navsys})",
        f"pos1-posmode       ={mode}",
        f"pos1-frequency     ={freq}",
        "pos1-soltype       =forward",
        f"pos1-elmask        ={elevation_mask_deg:g}",
        f"pos1-ionoopt       ={ionoopt}",
        f"pos1-tropopt       ={tropopt}",
        f"pos1-navsys        ={navsys}",
        "pos2-armode        =continuous",
        f"pos2-gloarmode     ={glonass_armode}",
        f"pos2-arthres       ={arthres:.1f}",
        "pos2-arlockcnt     =5",
        "pos2-arelmask      =20",
        "pos2-maxage        =30",
        f"pos2-slipthres     ={slip_threshold_m:.4f}",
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
    text = "\n".join(lines)
    conf_path.write_text(text, encoding="utf-8")
    return text


def _run_rnx2rtkp_case(
    *,
    rnx2rtkp_bin: Path,
    rover_obs: Path,
    base_obs: Path,
    nav_files: list[Path],
    base_ecef_m: tuple[float, float, float],
    rover_truth_ecef: EcefCoordinate,
    baseline_km: float,
    expected_epochs: int,
    mode: str,
    strategy: PositioningStrategy,
    navsys: int,
    constellation_label: str,
    work_dir: Path,
    case_tag: str,
    roti_by_epoch: dict[str, float] | None = None,
    pdop_by_epoch: dict[str, float] | None = None,
    rnx211_band678_sanitized: bool = False,
    reuse_existing_pos: bool = False,
) -> tuple[ParsedSolution | None, dict[str, Any]]:
    """Run one rnx2rtkp positioning case and evaluate accuracy + expected-epoch FIX metrics."""
    work_dir.mkdir(parents=True, exist_ok=True)
    conf_path = work_dir / f"{case_tag}.conf"
    pos_path = work_dir / f"{case_tag}.pos"
    freq_opt = "l1+l2+l5" if (navsys & 8) else "l1+l2"
    prev_conf = conf_path.read_text(encoding="utf-8") if conf_path.is_file() else None
    new_conf = _write_multignss_rtklib_config(
        conf_path=conf_path,
        mode=mode,
        strategy=strategy,
        navsys=navsys,
        base_ecef_m=base_ecef_m,
        frequency_opt=freq_opt,
    )
    can_reuse = False
    if reuse_existing_pos and prev_conf == new_conf and pos_path.is_file():
        pos_lines = [
            ln
            for ln in pos_path.read_text(encoding="ascii", errors="replace").splitlines()
            if ln.strip() and not ln.startswith("%")
        ]
        if pos_lines and pos_lines[-1][11:19] == "23:59:30":
            can_reuse = True

    if can_reuse:
        wall_s = 0.0
    else:
        cmd = [
            str(rnx2rtkp_bin),
            "-k",
            str(conf_path),
            "-o",
            str(pos_path),
            str(rover_obs),
            str(base_obs),
            *(str(nf) for nf in nav_files),
        ]
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=2400)
        except subprocess.TimeoutExpired:
            return None, {
                "case_tag": case_tag,
                "status": "TIMEOUT",
                "returncode": -1,
                "stderr_tail": "rnx2rtkp timed out after 2400 s",
                "wall_s": round(time.perf_counter() - t0, 3),
            }
        wall_s = round(time.perf_counter() - t0, 3)

        if proc.returncode != 0 or not pos_path.is_file():
            return None, {
                "case_tag": case_tag,
                "status": "FAILED",
                "returncode": proc.returncode,
                "stderr_tail": proc.stderr[-300:],
                "wall_s": wall_s,
            }

    parsed = parse_solution_pos(pos_path)
    enu_map = epoch_enu_errors(parsed.epochs, rover_truth_ecef)
    e_errs = [enu_map[ep.epoch][0] for ep in parsed.epochs]
    n_errs = [enu_map[ep.epoch][1] for ep in parsed.epochs]
    u_errs = [enu_map[ep.epoch][2] for ep in parsed.epochs]
    h_errs = [math.hypot(e, n) for e, n in zip(e_errs, n_errs, strict=True)]
    d3_errs = [
        math.sqrt(e * e + n * n + u * u)
        for e, n, u in zip(e_errs, n_errs, u_errs, strict=True)
    ]

    n_fix = sum(1 for ep in parsed.epochs if ep.quality == SolutionQuality.FIX)
    n_float = sum(1 for ep in parsed.epochs if ep.quality == SolutionQuality.FLOAT)
    n_single = sum(1 for ep in parsed.epochs if ep.quality == SolutionQuality.SINGLE)
    sats_counts = [ep.satellites for ep in parsed.epochs if ep.satellites is not None]

    n_solved = len(parsed.epochs)
    exp_n = max(1, expected_epochs)

    def _rms(vals: list[float]) -> float | None:
        if not vals:
            return None
        return round(math.sqrt(sum(v * v for v in vals) / len(vals)), 4)

    def _p95(vals: list[float]) -> float | None:
        if not vals:
            return None
        sv = sorted(vals)
        return round(sv[min(len(sv) - 1, int(round(0.95 * (len(sv) - 1))))], 4)

    # Build FalseFixGuard stream with genuine ROTI & PDOP + expected-epoch denominator
    sd_map = _parse_pos_sd_3d(pos_path)
    roti_map = roti_by_epoch or {}
    pdop_map = pdop_by_epoch or {}
    guard_records: list[dict[str, Any]] = []
    for ep in parsed.epochs:
        est_ecef = geodetic_to_ecef(ep.coordinate)
        ep_iso = ep.epoch.isoformat().replace("+00:00", "Z")
        rec: dict[str, Any] = {
            "quality": ep.quality_code,
            "ratio": ep.ratio or 0.0,
            "ns": ep.satellites or 0,
            "age_s": ep.age_s or 0.0,
            "sd_3d_m": sd_map.get(ep.epoch, 0.05),
            "pos_m": (est_ecef.x_m, est_ecef.y_m, est_ecef.z_m),
        }
        if ep_iso in roti_map:
            rec["roti_tecu_per_min"] = roti_map[ep_iso]
        if ep_iso in pdop_map:
            rec["dop"] = pdop_map[ep_iso]
        guard_records.append(rec)

    iono_corrected = strategy == PositioningStrategy.LONG_BASELINE_EST_STEC
    guard = audit_rover_fix_stream(
        guard_records,
        config=FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5),
        baseline_km=baseline_km,
        ionosphere_corrected=iono_corrected,
        expected_epochs=expected_epochs,
    )

    guard_fix_h: list[float] = []
    false_fix_escapes = 0
    for ep, audit in zip(parsed.epochs, guard["audits"], strict=True):
        if audit.validated_status == AmbiguityStatus.FIXED_VALIDATED:
            e, n, u = enu_map[ep.epoch]
            he = math.hypot(e, n)
            guard_fix_h.append(he)
            if he > 0.25 or math.hypot(he, abs(u)) > 0.40:
                false_fix_escapes += 1

    n_val_fix = int(guard["validated_fix_epochs"])
    metrics: dict[str, Any] = {
        "case_tag": case_tag,
        "status": "COMPLETED",
        "mode": mode,
        "strategy": str(strategy),
        "navsys": navsys,
        "constellations": constellation_label,
        "frequency_option": freq_opt,
        "rtklib_v242_rnx211_band678_sanitized": rnx211_band678_sanitized,
        "slip_threshold_m": 0.05,
        "glonass_armode": "off",
        "wall_s": wall_s,
        "expected_epochs": expected_epochs,
        "solved_epochs": n_solved,
        "epoch_availability_pct": round(100.0 * n_solved / exp_n, 2),
        "raw_fix_epochs": n_fix,
        "raw_float_epochs": n_float,
        "raw_single_epochs": n_single,
        "raw_fix_rate_of_solved_pct": round(100.0 * n_fix / n_solved, 2) if n_solved else 0.0,
        "raw_fix_availability_of_expected_pct": round(100.0 * n_fix / exp_n, 2),
        "mean_satellites": (
            round(sum(sats_counts) / len(sats_counts), 2) if sats_counts else 0.0
        ),
        "horizontal_rms_m": _rms(h_errs),
        "vertical_rms_m": _rms(u_errs),
        "rms_3d_m": _rms(d3_errs),
        "horizontal_p95_m": _p95(h_errs),
        "max_3d_error_m": round(max(d3_errs), 4) if d3_errs else None,
        "east_bias_m": round(sum(e_errs) / n_solved, 4) if n_solved else None,
        "north_bias_m": round(sum(n_errs) / n_solved, 4) if n_solved else None,
        "up_bias_m": round(sum(u_errs) / n_solved, 4) if n_solved else None,
        "guard_validated_fix_metrics": {
            "expected_epochs": expected_epochs,
            "observed_epochs": n_solved,
            "guard_accepted_fix_epochs": n_val_fix,
            "guard_rejected_fix_epochs": int(guard["rejected_q1_epochs"]),
            "fix_availability_of_expected_pct": float(guard["validated_fix_pct"]),
            "fix_rate_of_observed_pct": float(guard["validated_fix_pct_of_observed"]),
            "guard_fix_horiz_rms_m": _rms(guard_fix_h),
            "false_fix_escape_count": false_fix_escapes,
            "false_fix_escape_rate_of_validated_pct": (
                round(100.0 * false_fix_escapes / n_val_fix, 2) if n_val_fix else 0.0
            ),
            "rejection_reasons_histogram": guard["rejection_reasons_histogram"],
            "roti_monitoring_attached": bool(roti_map),
            "pdop_monitoring_attached": bool(pdop_map),
        },
        "pos_file_sha256": _sha256_file(pos_path),
    }
    return parsed, metrics


def _run_pair_experiment(
    *,
    exp_id: str,
    dataset: RawGnssDatasetSpec,
    base_station_id: str,
    rover_station_id: str,
    constellations_encode: tuple[str, ...],
    navsys_configs: list[tuple[int, str]],
    strategies: list[PositioningStrategy],
    modes: list[str],
    glonass_nav_path: Path | None,
    data_root: Path,
    repo_root: Path,
    work_dir: Path,
    rnx2rtkp_bin: Path,
    max_epochs: int | None = None,
    include_streaming_suite: bool = False,
    reuse_existing_pos: bool = False,
) -> dict[str, Any]:
    """Execute one full multi-GNSS pair benchmark (encode -> NTRIP -> decode -> position)."""
    exp_dir = work_dir / exp_id
    stage_dir = exp_dir / "staged"
    rtcm_dir = exp_dir / "rtcm"
    pos_dir = exp_dir / "positioning"
    for d in (stage_dir, rtcm_dir, pos_dir):
        d.mkdir(parents=True, exist_ok=True)

    cat_path = repo_root / dataset.catalogue_csv_relpath
    base_meta: VerifiedStationMeta = load_verified_catalogue_station(
        cat_path, base_station_id, reference_frame=dataset.reference_frame
    )
    rover_meta: VerifiedStationMeta = load_verified_catalogue_station(
        cat_path, rover_station_id, reference_frame=dataset.reference_frame
    )
    baseline_m = validate_pair_scientific_compatibility(base_meta=base_meta, rover_meta=rover_meta)
    baseline_km = round(baseline_m / 1000.0, 3)
    rover_truth_ecef = EcefCoordinate(
        x_m=rover_meta.ecef_xyz_m[0],
        y_m=rover_meta.ecef_xyz_m[1],
        z_m=rover_meta.ecef_xyz_m[2],
    )

    st_map = dataset.station_map()
    staged_nav, nav_raw_sha, _ = _stage_navigation_file(
        data_root / dataset.relative_nav_path, dataset.nav_compression, stage_dir
    )
    staged_base, base_raw_sha, _ = _stage_observation_file(
        data_root / st_map[base_station_id].relative_obs_path,
        st_map[base_station_id].compression,
        stage_dir,
    )
    staged_rover, rover_raw_sha, _ = _stage_observation_file(
        data_root / st_map[rover_station_id].relative_obs_path,
        st_map[rover_station_id].compression,
        stage_dir,
    )

    nav_files: list[Path] = [staged_nav]
    glo_ephs: list[GlonassEphemeris1020] = []
    glo_fcns: dict[int, int] = {}
    glo_nav_sha: str | None = None
    if glonass_nav_path is not None and glonass_nav_path.is_file():
        glo_nav_sha = _sha256_file(glonass_nav_path)
        glo_ephs, glo_fcns = parse_glonass_ephemerides_from_rinex(glonass_nav_path)
        if glonass_nav_path != (data_root / dataset.relative_nav_path):
            staged_gnav, _, _ = _stage_navigation_file(
                glonass_nav_path,
                "unix_z" if glonass_nav_path.suffix == ".Z" else "plain",
                stage_dir,
            )
            nav_files.append(staged_gnav)

    ds_base = read_rinex2_observations(staged_base, station_id=base_station_id)
    ds_rover = read_rinex2_observations(staged_rover, station_id=rover_station_id)
    expected_rover_epochs = (
        min(max_epochs, len(ds_rover.epochs)) if max_epochs else len(ds_rover.epochs)
    )

    # 1. Generate multi-GNSS single-base RTCM 3.2 stream
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id=f"p14e-{exp_id}",
        station_dataset=ds_base,
        station_meta=base_meta,
        constellations=constellations_encode,
        glonass_ephemerides=glo_ephs if "R" in constellations_encode else (),
        glonass_fcn_map=glo_fcns if "R" in constellations_encode else None,
        use_1006=True,
        galileo_band2="E5a",
        max_epochs=max_epochs,
    )
    gen_rtcm_path = rtcm_dir / f"{exp_id}_generated.rtcm3"
    gen_rtcm_path.write_bytes(bundle.stream_bytes)

    # 2. Deliver via LocalNtripCaster -> LocalNtripClient (loopback 127.0.0.1)
    recv_rtcm_path = rtcm_dir / f"{exp_id}_received.rtcm3"
    frames_raw = [f.raw_bytes for f in bundle.frames]
    if len(frames_raw) <= 3500:
        ntrip_delivery = deliver_rtcm_over_loopback_ntrip(
            frames_raw=frames_raw,
            mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
            received_rtcm_path=recv_rtcm_path,
        )
    else:
        live_rep = run_controlled_replay_streaming_session(
            session_label=f"{exp_id}_full_session_ntrip_delivery",
            frames_raw=frames_raw,
            expected_epochs=len(ds_base.epochs) if max_epochs is None else max_epochs,
            pace_interval_s=0.0,
            received_rtcm_path=recv_rtcm_path,
        )
        if not live_rep["continuity"]["byte_exact_match"]:
            raise RuntimeError(
                f"NTRIP loopback delivery for {exp_id} was not byte-exact "
                f"(received {live_rep['continuity']['received_frames']}/{len(frames_raw)} frames)"
            )
        ntrip_delivery = live_rep

    # 3. Independent decoding (clean-room spec decoder + RTKLIB convbin RINEX 3.02)
    ref_date = dataset.observation_date.replace("-", "/")
    conv = decode_with_convbin(
        recv_rtcm_path.read_bytes(), ref_date=ref_date, ref_time="00:00:00"
    )
    if conv.rinex_text is None:
        raise RuntimeError(f"convbin failed for {exp_id}: {conv.stderr}")
    rec_base_rnx = rtcm_dir / f"{exp_id}_reconstructed_base.obs"
    rec_base_rnx.write_text(conv.rinex_text, encoding="ascii")

    recon_audit = audit_multignss_rtcm_and_reconstruction(
        stream_bytes=recv_rtcm_path.read_bytes(),
        raw_station_dataset=ds_base,
        reconstructed_rinex3_path=rec_base_rnx,
        expected_base_ecef_m=base_meta.ecef_xyz_m,
        expected_antenna_height_m=bundle.antenna_height_m,
        glonass_fcn_map=glo_fcns,
        galileo_band2="E5a",
    )

    # 4. Genuine ROTI and DOP monitoring on rover and base
    rover_mon = compute_roti_and_dop_monitoring(
        station_dataset=ds_rover,
        station_ecef_m=rover_meta.ecef_xyz_m,
        staged_nav_path=staged_nav,
        include_galileo_dop=("E" in constellations_encode),
        max_epochs=max_epochs,
    )
    base_mon = compute_roti_and_dop_monitoring(
        station_dataset=ds_base,
        station_ecef_m=base_meta.ecef_xyz_m,
        staged_nav_path=staged_nav,
        include_galileo_dop=("E" in constellations_encode),
        max_epochs=max_epochs,
    )

    # Prepare band-1/2/5 derived staged RINEX 2.11 copies when Galileo is tested so unmodified
    # RTKLIB v2.4.2-p13 (src/rinex.c:730) does not overflow obs->L[3] into obs->P[0] on L6/C6.
    has_galileo_case = any(nsys & 8 for nsys, _ in navsys_configs)
    gal_staged_rover = staged_rover
    gal_staged_base = staged_base
    gal_sanitized = False
    if has_galileo_case:
        clean_rover = stage_dir / "rinex" / f"{staged_rover.stem}_noband678{staged_rover.suffix}"
        clean_base = stage_dir / "rinex" / f"{staged_base.stem}_noband678{staged_base.suffix}"
        r_san = _stage_rnx211_without_band678(staged_rover, clean_rover)
        b_san = _stage_rnx211_without_band678(staged_base, clean_base)
        if r_san:
            gal_staged_rover = clean_rover
        if b_san:
            gal_staged_base = clean_base
        gal_sanitized = r_san or b_san

    # 5. Multi-GNSS Direct RINEX vs RTCM-Mediated Positioning Matrix (parallel across CPU cores)
    job_specs: list[tuple[int, str, PositioningStrategy, str, str, Path, Path, bool]] = []
    for navsys, c_label in navsys_configs:
        use_gal_clean = bool(navsys & 8) and gal_sanitized
        rov_for_case = gal_staged_rover if use_gal_clean else staged_rover
        dir_base_for_case = gal_staged_base if use_gal_clean else staged_base
        for strat in strategies:
            for mode in modes:
                tag_base = f"{exp_id}_{c_label.lower().replace('+', '_')}_{strat.value}_{mode}"
                job_specs.append(
                    (
                        navsys,
                        c_label,
                        strat,
                        mode,
                        f"{tag_base}_direct",
                        rov_for_case,
                        dir_base_for_case,
                        use_gal_clean,
                    )
                )
                job_specs.append(
                    (
                        navsys,
                        c_label,
                        strat,
                        mode,
                        f"{tag_base}_rtcm",
                        rov_for_case,
                        rec_base_rnx,
                        use_gal_clean,
                    )
                )

    def _exec_job(
        spec: tuple[int, str, PositioningStrategy, str, str, Path, Path, bool],
    ) -> tuple[str, ParsedSolution | None, dict[str, Any]]:
        nsys, clbl, st, md, ctag, robs, bobs, is_san = spec
        parsed_res, met_res = _run_rnx2rtkp_case(
            rnx2rtkp_bin=rnx2rtkp_bin,
            rover_obs=robs,
            base_obs=bobs,
            nav_files=nav_files,
            base_ecef_m=base_meta.ecef_xyz_m,
            rover_truth_ecef=rover_truth_ecef,
            baseline_km=baseline_km,
            expected_epochs=expected_rover_epochs,
            mode=md,
            strategy=st,
            navsys=nsys,
            constellation_label=clbl,
            work_dir=pos_dir,
            case_tag=ctag,
            roti_by_epoch=rover_mon["per_epoch_max_roti"],
            pdop_by_epoch=rover_mon["per_epoch_pdop"],
            rnx211_band678_sanitized=is_san,
            reuse_existing_pos=reuse_existing_pos,
        )
        print(
            f"[phase14e] {ctag}: status={met_res.get('status')} "
            f"h_rms={met_res.get('horizontal_rms_m')}m wall={met_res.get('wall_s')}s",
            flush=True,
        )
        return ctag, parsed_res, met_res

    results_by_tag: dict[str, tuple[ParsedSolution | None, dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for ctag, p_res, m_res in pool.map(_exec_job, job_specs):
            results_by_tag[ctag] = (p_res, m_res)

    positioning_matrix: list[dict[str, Any]] = []
    for navsys, c_label in navsys_configs:
        for strat in strategies:
            for mode in modes:
                tag_base = f"{exp_id}_{c_label.lower().replace('+', '_')}_{strat.value}_{mode}"
                d_sols, d_met = results_by_tag[f"{tag_base}_direct"]
                r_sols, r_met = results_by_tag[f"{tag_base}_rtcm"]
                delta = (
                    compare_baselines_matched_epochs(
                        direct_parsed=d_sols,
                        rtcm_parsed=r_sols,
                        truth_ecef=rover_truth_ecef,
                    )
                    if (d_sols is not None and r_sols is not None)
                    else {"comparable": False}
                )
                positioning_matrix.append(
                    {
                        "constellations": c_label,
                        "navsys": navsys,
                        "strategy": str(strat),
                        "mode": mode,
                        "direct_rinex": d_met,
                        "rtcm_mediated": r_met,
                        "direct_vs_rtcm_delta": delta,
                    }
                )

    streaming_suite: dict[str, Any] | None = None
    if include_streaming_suite:
        short_bundle = encode_multignss_single_base_rinex_to_rtcm(
            run_id=f"p14e-{exp_id}-short30",
            station_dataset=ds_base,
            station_meta=base_meta,
            constellations=constellations_encode,
            glonass_ephemerides=glo_ephs,
            glonass_fcn_map=glo_fcns,
            use_1006=True,
            galileo_band2="E5a",
            max_epochs=30,
        )
        med_bundle = encode_multignss_single_base_rinex_to_rtcm(
            run_id=f"p14e-{exp_id}-med120",
            station_dataset=ds_base,
            station_meta=base_meta,
            constellations=constellations_encode,
            glonass_ephemerides=glo_ephs,
            glonass_fcn_map=glo_fcns,
            use_1006=True,
            galileo_band2="E5a",
            max_epochs=120,
        )
        rover_short_bundle = encode_multignss_single_base_rinex_to_rtcm(
            run_id=f"p14e-{exp_id}-rover15",
            station_dataset=ds_rover,
            station_meta=rover_meta,
            constellations=constellations_encode,
            glonass_ephemerides=glo_ephs,
            glonass_fcn_map=glo_fcns,
            use_1006=True,
            galileo_band2="E5a",
            max_epochs=15,
        )
        short_rep = run_controlled_replay_streaming_session(
            session_label=f"{exp_id}_short_30ep_paced10ms",
            frames_raw=[f.raw_bytes for f in short_bundle.frames],
            expected_epochs=30,
            pace_interval_s=0.01,
        )
        med_rep = run_controlled_replay_streaming_session(
            session_label=f"{exp_id}_medium_120ep_paced5ms",
            frames_raw=[f.raw_bytes for f in med_bundle.frames],
            expected_epochs=120,
            pace_interval_s=0.005,
        )
        full_rep = (
            ntrip_delivery
            if len(frames_raw) > 3500
            else run_controlled_replay_streaming_session(
                session_label=f"{exp_id}_full_session",
                frames_raw=frames_raw,
                expected_epochs=expected_rover_epochs,
                pace_interval_s=0.0,
            )
        )
        s2s_val = run_str2str_loopback_validation(
            rtcm_stream_bytes=short_bundle.stream_bytes,
            work_dir=exp_dir / "str2str",
        )
        rcv_val = run_rtkrcv_loopback_validation(
            base_rtcm_bytes=short_bundle.stream_bytes,
            rover_rtcm_bytes=rover_short_bundle.stream_bytes,
            base_ecef_m=base_meta.ecef_xyz_m,
            work_dir=exp_dir / "rtkrcv",
        )
        streaming_suite = {
            "short_session": short_rep,
            "medium_session": med_rep,
            "full_session": full_rep,
            "str2str_loopback": s2s_val,
            "rtkrcv_loopback": rcv_val,
        }

    return {
        "experiment_id": exp_id,
        "dataset_id": dataset.dataset_id,
        "observation_date": dataset.observation_date,
        "reference_frame": dataset.reference_frame,
        "base_station_id": base_station_id,
        "rover_station_id": rover_station_id,
        "baseline_km": baseline_km,
        "input_checksums": {
            "catalogue_sha256": base_meta.catalogue_sha256,
            "nav_raw_sha256": nav_raw_sha,
            "glonass_nav_sha256": glo_nav_sha,
            "base_obs_raw_sha256": base_raw_sha,
            "rover_obs_raw_sha256": rover_raw_sha,
        },
        "rtcm_generation": {
            "constellations_requested": list(bundle.constellations_requested),
            "constellations_encoded": list(bundle.constellations_encoded),
            "message_counts": bundle.message_counts,
            "stream_bytes_len": len(bundle.stream_bytes),
            "stream_sha256": bundle.stream_sha256,
            "antenna_height_m_1006": bundle.antenna_height_m,
            "glonass_1230_emitted": "1230" in bundle.message_counts,
            "glonass_1230_status": (
                "OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE"
                if "1230" not in bundle.message_counts
                else "EMITTED_VALIDATED"
            ),
            "constellation_accounting": bundle.constellation_accounting,
            "excluded_cells": bundle.excluded_cells,
        },
        "ntrip_loopback_delivery": ntrip_delivery,
        "independent_reconstruction_audit": recon_audit,
        "monitoring": {
            "rover_station_id": rover_station_id,
            "rover_roti": rover_mon["roti"],
            "rover_dop": rover_mon["dop"],
            "base_station_id": base_station_id,
            "base_roti": base_mon["roti"],
            "base_dop": base_mon["dop"],
        },
        "positioning_matrix": positioning_matrix,
        "streaming_realtime_suite": streaming_suite,
    }


def run_phase14e_validation_suite(
    *,
    output_dir: Path = Path("/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime"),
    data_root: Path = Path("/home/excellence/nlgcp-data"),
    repo_root: Path = _REPO_ROOT,
    max_epochs: int | None = None,
    resume_run_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute the full reproducible Phase 14E validation suite and persist JSON summary."""
    out_root = _assert_safe_output_dir(output_dir, data_root)
    if resume_run_dir is not None:
        run_dir = _assert_safe_output_dir(resume_run_dir, data_root)
        run_id = run_dir.name
        reuse_pos = True
    else:
        run_id = f"phase14e-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
        run_dir = out_root / run_id
        reuse_pos = False
    run_dir.mkdir(parents=True, exist_ok=True)

    started_utc = _utc_now_iso()
    t0 = time.perf_counter()

    ds_map = {d.dataset_id: d for d in DEFAULT_RAW_GNSS_DATASETS}
    d2011 = ds_map["2011-12-05_igs08_raw_nignet"]
    d2024 = ds_map["2024-01-26_igs20_raw_nignet"]
    rnx2rtkp_bin = locate_rnx2rtkp()
    tool_prov = rtklib_tool_provenance()

    # Experiment 1: 2011-12-05 IGS08 ABUZ -> OSGF (235.623 km, GPS vs GPS+GLONASS)
    exp_2011_gr = _run_pair_experiment(
        exp_id="2011_abuz_osgf_gr",
        dataset=d2011,
        base_station_id="ABUZ",
        rover_station_id="OSGF",
        constellations_encode=("G", "R"),
        navsys_configs=[(1, "G"), (5, "G+R")],
        strategies=[
            PositioningStrategy.LONG_BASELINE_EST_STEC,
            PositioningStrategy.STANDARD_BRDC_SAAS,
        ],
        modes=["static", "kinematic"],
        glonass_nav_path=data_root / DEFAULT_2011_GLONASS_NAV_RELPATH,
        data_root=data_root,
        repo_root=repo_root,
        work_dir=run_dir,
        rnx2rtkp_bin=rnx2rtkp_bin,
        max_epochs=max_epochs,
        include_streaming_suite=False,
        reuse_existing_pos=reuse_pos,
    )

    # Experiment 2: 2024-01-26 IGS20 EKAK00NGA -> ABFC00NGA (487.636 km, G vs G+E vs G+R+E)
    exp_2024_gre = _run_pair_experiment(
        exp_id="2024_ekak_abfc_gre",
        dataset=d2024,
        base_station_id="EKAK00NGA",
        rover_station_id="ABFC00NGA",
        constellations_encode=("G", "R", "E"),
        navsys_configs=[(1, "G"), (9, "G+E"), (13, "G+R+E")],
        strategies=[
            PositioningStrategy.LONG_BASELINE_EST_STEC,
            PositioningStrategy.STANDARD_BRDC_SAAS,
        ],
        modes=["static", "kinematic"],
        glonass_nav_path=data_root / d2024.relative_nav_path,
        data_root=data_root,
        repo_root=repo_root,
        work_dir=run_dir,
        rnx2rtkp_bin=rnx2rtkp_bin,
        max_epochs=max_epochs,
        include_streaming_suite=True,
        reuse_existing_pos=reuse_pos,
    )

    # Experiment 3: 2024-01-26 IGS20 EKAK00NGA -> PHRI00NGA (105.553 km, Phase 14D regression)
    exp_2024_reg = _run_pair_experiment(
        exp_id="2024_ekak_phri_regression",
        dataset=d2024,
        base_station_id="EKAK00NGA",
        rover_station_id="PHRI00NGA",
        constellations_encode=("G", "R", "E"),
        navsys_configs=[(1, "G"), (5, "G+R")],
        strategies=[
            PositioningStrategy.LONG_BASELINE_EST_STEC,
            PositioningStrategy.STANDARD_BRDC_SAAS,
        ],
        modes=["static", "kinematic"],
        glonass_nav_path=data_root / d2024.relative_nav_path,
        data_root=data_root,
        repo_root=repo_root,
        work_dir=run_dir,
        rnx2rtkp_bin=rnx2rtkp_bin,
        max_epochs=max_epochs,
        include_streaming_suite=False,
        reuse_existing_pos=reuse_pos,
    )

    summary: dict[str, Any] = {
        "schema_version": "nlgcp.phase14e_validation_summary.v1",
        "validator_version": PHASE14E_VALIDATOR_VERSION,
        "run_id": run_id,
        "started_utc": started_utc,
        "completed_utc": _utc_now_iso(),
        "total_wall_s": round(time.perf_counter() - t0, 3),
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "stream_source_classification": "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS",
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "physical_receiver_validation": "BLOCKED_HARDWARE_ACCESS",
        "rtklib_provenance": tool_prov,
        "experiments": {
            "2011_abuz_osgf_gr": exp_2011_gr,
            "2024_ekak_abfc_gre": exp_2024_gre,
            "2024_ekak_phri_regression": exp_2024_reg,
        },
    }

    summary_path = out_root / "phase14e_validation_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    run_summary_path = run_dir / "phase14e_validation_summary.json"
    run_summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
