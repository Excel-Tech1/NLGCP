#!/usr/bin/env python3
"""Phase 14F Track A evaluation runner (protocol v1 + multiday preregistration).

Scope executed here (recorded staging decision, 2026-12-23): Direct arm
(Baseline A) only — RTCM-mediated parity was established in Phase 14D/E on
the same baselines; this batch answers RQ-A1 (p13 vs demo5 b34k incl. its
verbatim defaults/PAR) and multiday generalisation across the 16 DEV days.
Both locked strategies, both modes, full 24 h sessions, blind Phase 14D
evaluator/guard (`evaluate_solution_against_truth`). Any guard escape halts
that (engine, strategy, mode) arm — subsequent jobs of the arm are skipped
and the escape is preserved in the summaries, never filtered.

Pairs: unordered pairs among truth-usable stations present that day
(acceptance catalogue), base = lexicographically smaller station ID.
Stage A adds the canonical Phase 14D/E 2024 baselines (DOY 026).

Resumable: a job with an existing summary.json is skipped. Partition by
--days for parallel workers. Outputs under
${NLGCP_DATA_ROOT}/working/phase14f-track-a/ (derived; raw read-only).
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "services/correction-service/src"))
sys.path.insert(0, str(REPO / "research/atmospheric_spatial_model/src"))
sys.path.insert(0, str(REPO / "research/gnss_qc/src"))
sys.path.insert(0, str(REPO / "research/single_base_rtk/src"))

from nlgcp_correction_service.rtcm_positioning_validation import (  # noqa: E402
    PositioningStrategy,
    _execute_rnx2rtkp,
    evaluate_solution_against_truth,
)
from nlgcp_single_base.conversion import convert_observation  # noqa: E402
from nlgcp_single_base.coordinates import EcefCoordinate  # noqa: E402

DEV_DAYS = ["001", "021", "032", "051", "061", "082", "092", "112",
            "122", "142", "153", "171", "183", "199", "214", "221"]
ENGINES = {
    "rtklib_2.4.2_p13": Path("/home/excellence/RTKLIB/app/rnx2rtkp/gcc/rnx2rtkp"),
    "rtklib_demo5_b34k": Path(
        "/home/excellence/rtklib-candidates/demo5-b34k/app/consapp/rnx2rtkp/gcc/rnx2rtkp"
    ),
}
STRATEGIES = [PositioningStrategy.LONG_BASELINE_EST_STEC,
              PositioningStrategy.STANDARD_BRDC_SAAS]
MODES = ["static", "kinematic"]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO,
                              capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return "unknown"


def baseline_km(a, b) -> float:
    return (sum((x - y) ** 2 for x, y in zip(a, b, strict=True))) ** 0.5 / 1000.0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", default=",".join(DEV_DAYS), help="DEV DOYs (stage B)")
    ap.add_argument("--stage-a", action="store_true", help="canonical DOY026 pairs only")
    args = ap.parse_args()

    env_root = os.environ.get("NLGCP_DATA_ROOT")
    data_root = Path(env_root).resolve() if env_root else None
    if data_root is None or not data_root.is_dir():
        print("NLGCP_DATA_ROOT required and must exist", file=sys.stderr)
        return 2
    out_root = data_root / "working" / "phase14f-track-a"
    out_root.mkdir(parents=True, exist_ok=True)
    sess_root = data_root / "working" / "sessions-multiday" / "2024"
    cat_path = data_root / "working/pride-multiday/acceptance_catalogue.json"
    catalogue = json.loads(cat_path.read_text())
    truth = {(s["station"], s["doy"]): (s["x"], s["y"], s["z"])
             for s in catalogue["solutions"] if s["truth_usable"]}
    roti = {}
    roti_path = data_root / "working/pride-multiday/roti_prep_summary.json"
    if roti_path.is_file():
        roti = json.loads(roti_path.read_text())
    igs20 = {}
    with open(REPO / "docs/research/igs20_2024_station_coordinate_catalogue.csv", newline="") as f:
        for row in csv.DictReader(f):
            igs20[row["station_id"]] = (float(row["x_m"]), float(row["y_m"]), float(row["z_m"]))

    jobs: list[dict] = []
    if args.stage_a:
        for rover in ("PHRI00NGA", "ABFC00NGA"):
            jobs.append({"doy": "026", "tier": "STAGE-A-canonical", "base": "EKAK00NGA",
                         "rover": rover, "truth_source": "igs20_2024_catalogue_DOY026"})
    else:
        for doy in [d.strip() for d in args.days.split(",") if d.strip()]:
            stations = sorted({st for (st, d) in truth if d == doy})
            for i, base in enumerate(stations):
                for rover in stations[i + 1:]:
                    jobs.append({"doy": doy, "tier": "DEV", "base": base, "rover": rover,
                                 "truth_source": "pride_acceptance_catalogue_daily"})
    print(f"jobs(pairs)={len(jobs)} engines={list(ENGINES)} runs={len(jobs) * 8}", flush=True)

    nav_cache = out_root / "nav"
    nav_cache.mkdir(exist_ok=True)
    done = skipped = halted = failed = 0
    for job in jobs:
        doy, base, rover = job["doy"], job["base"], job["rover"]
        # staged obs: sessions-multiday for stage B; fresh conversion for stage A
        def staged_obs(st: str, doy: str = doy) -> Path:
            cand = sorted((sess_root / doy / st).glob("*.24O")) if doy != "026" else []
            if cand:
                return cand[0]
            raw = data_root / f"raw/nignet/2024/{st}/{int(doy):03d}/observation"
            src = sorted(raw.glob("*.24D.Z"))[0]
            outdir = out_root / "staged" / doy / st
            return Path(convert_observation(src, outdir, force=True).converted_path)

        try:
            base_obs, rover_obs = staged_obs(base), staged_obs(rover)
        except Exception as exc:  # noqa: BLE001 - record and continue (fail-closed per job)
            print(f"STAGE-FAIL {doy} {base}->{rover}: {exc}", flush=True)
            failed += 1
            continue
        nav_src = data_root / f"external-products/brdc/2024/BRDC00IGS_R_2024{doy}0000_01D_MN.rnx.gz"
        nav = nav_cache / f"BRDC{doy}.rnx"
        if not nav.is_file():
            nav.write_bytes(gzip.decompress(nav_src.read_bytes()))
        if job["truth_source"] == "igs20_2024_catalogue_DOY026":
            base_ecef, rover_truth = igs20[base], igs20[rover]
        else:
            base_ecef, rover_truth = truth[(base, doy)], truth[(rover, doy)]
        dist_km = baseline_km(base_ecef, rover_truth)

        for engine_id, binary in ENGINES.items():
            if not binary.is_file():
                print(f"ENGINE-MISSING {engine_id} {binary}", flush=True)
                failed += 1
                continue
            for strategy in STRATEGIES:
                for mode in MODES:
                    arm = f"{engine_id}|{strategy.value}|{mode}"
                    halt_path = out_root / "HALTED" / arm.replace("|", "__")
                    label = f"{doy} {base}->{rover} {engine_id} {strategy.value} {mode}"
                    if halt_path.is_file():
                        halted += 1
                        continue
                    run_dir = (out_root / "runs" / doy / f"{base}_{rover}" /
                               engine_id / strategy.value / mode)
                    summary_path = run_dir / "track_a_summary.json"
                    if summary_path.is_file():
                        skipped += 1
                        continue
                    t0 = time.time()
                    try:
                        parsed, meta = _execute_rnx2rtkp(
                            rnx2rtkp_bin=binary, run_dir=run_dir, strategy=strategy,
                            pos_mode=mode, rover_obs=rover_obs, base_obs=base_obs,
                            nav_path=nav, base_ecef_m=base_ecef,
                            start_ymd_hms=(_ymd(doy), "00:00:00"),
                            end_ymd_hms=(_ymd(doy), "23:59:59"),
                            elevation_mask_deg=15.0, timeout_s=1800.0,
                        )
                        metrics = evaluate_solution_against_truth(
                            parsed=parsed, truth_ecef=EcefCoordinate(*rover_truth),
                            expected_epoch_count=2880, pos_path=Path(meta["pos_path"]),
                            baseline_km=dist_km,
                            ionosphere_corrected=(
                                strategy == PositioningStrategy.LONG_BASELINE_EST_STEC
                            ),
                        )
                    except Exception as exc:  # noqa: BLE001
                        (run_dir / "track_a_error.json").parent.mkdir(parents=True, exist_ok=True)
                        (run_dir / "track_a_error.json").write_text(
                            json.dumps({"job": label, "error": str(exc)[:500],
                                        "git_sha": git_sha()}, indent=1))
                        print(f"FAIL {label}: {exc}", flush=True)
                        failed += 1
                        continue
                    escapes = metrics.get("solution_breakdown", {}).get("false_fix_escapes", 0)
                    summary = {
                        "job": label, "doy": doy, "tier": job["tier"], "base": base, "rover": rover,
                        "baseline_km": round(dist_km, 3), "engine_id": engine_id,
                        "binary_sha256": sha256_file(binary),
                        "strategy": strategy.value, "mode": mode,
                        "truth_source": job["truth_source"],
                        "roti_pooled_disturbed_share_pct": roti.get(doy, {}).get(
                            "pooled_disturbed_share_pct"
                        ),
                        "inputs": {
                            "base_obs": str(base_obs),
                            "base_obs_sha256": sha256_file(base_obs),
                            "rover_obs": str(rover_obs),
                            "rover_obs_sha256": sha256_file(rover_obs),
                            "nav": str(nav), "nav_sha256": sha256_file(nav),
                        },
                        "config_sha256": meta["config_sha256"], "pos_sha256": meta["pos_sha256"],
                        "duration_s": meta["duration_s"], "wall_s": round(time.time() - t0, 1),
                        "git_sha": git_sha(), "metrics": metrics,
                        "false_fix_escapes": escapes,
                    }
                    summary_path.write_text(json.dumps(summary, indent=1, default=str))
                    done += 1
                    print(f"DONE {label} H_RMS={metrics.get('horizontal', {}).get('rms_m')} "
                          f"esc={escapes} ({round(time.time()-t0)}s)", flush=True)
                    if escapes:
                        halt_path.parent.mkdir(parents=True, exist_ok=True)
                        halt_path.write_text(f"halted {label}: escape preserved\n")
                        print(f"** HALT arm {arm}: guard escape **", flush=True)
    print(f"batch done={done} skipped={skipped} halted={halted} failed={failed}")
    return 0


def _ymd(doy: str) -> str:
    import datetime
    d = datetime.date(2024, 1, 1) + datetime.timedelta(days=int(doy) - 1)
    return d.strftime("%Y/%m/%d")


if __name__ == "__main__":
    raise SystemExit(main())
