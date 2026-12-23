#!/usr/bin/env python3
"""WS7 field-validation scorer CLI (sprint S3, 2026-12).

Scores one RTKLIB ``.pos`` file (software-rover dry-run files from
Phase 14D/E, or future physical-rover occupations) against independent
truth, reusing the Phase 14D evaluator + blind FalseFixGuard.

Truth sources (exactly one required):
  --truth-catalogue CSV --station CODE --reference-frame FRAME
      Verified PRIDE PPP-AR catalogue shipped in the repo
      (docs/research/*station_coordinate_catalogue.csv).
  --truth-xyz X Y Z --truth-source LABEL
      Operator-surveyed control ECEF in metres with a provenance label.

Examples:
  .venv/bin/python scripts/run_field_scoring.py \
      --pos /path/to/solution.pos \
      --truth-catalogue docs/research/igs20_2024_station_coordinate_catalogue.csv \
      --station PHRI00NGA --reference-frame IGS20 \
      --expected-epochs 2880 --baseline-km 105.553 \
      --ionosphere-corrected --out /tmp/field_score.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "research/rover_benchmark/src",
    "research/single_base_rtk/src",
    "research/vrs_generator/src",
    "research/atmospheric_model/src",
    "research/rtcm_generation/src",
    "research/rtcm_replay/src",
    "research/ntrip_ingestion/src",
    "services/correction-service/src",
):
    _p = str(_REPO_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nlgcp_correction_service.field_scoring import score_pos_against_truth  # noqa: E402
from nlgcp_correction_service.gnss_processing import (  # noqa: E402
    load_verified_catalogue_station,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pos", required=True, help="RTKLIB .pos file to score")
    parser.add_argument("--expected-epochs", type=int, default=None)
    parser.add_argument("--baseline-km", type=float, default=0.0)
    parser.add_argument("--ionosphere-corrected", action="store_true")
    parser.add_argument("--out", default=None, help="write JSON result here (default stdout)")
    truth = parser.add_mutually_exclusive_group(required=True)
    truth.add_argument("--truth-catalogue", help="verified station catalogue CSV")
    truth.add_argument("--truth-xyz", nargs=3, type=float, metavar=("X", "Y", "Z"))
    parser.add_argument("--station", default=None, help="catalogue station id")
    parser.add_argument(
        "--reference-frame", default=None, help="catalogue native frame, e.g. IGS20"
    )
    parser.add_argument(
        "--truth-source",
        default=None,
        help="provenance label required with --truth-xyz (surveyed control record id)",
    )
    args = parser.parse_args(argv)

    if args.truth_catalogue:
        if not args.station or not args.reference_frame:
            parser.error("--station and --reference-frame are required with --truth-catalogue")
        meta = load_verified_catalogue_station(
            Path(args.truth_catalogue), args.station, reference_frame=args.reference_frame
        )
        if not meta.truth_ready:
            parser.error(f"station {args.station} is not truth-ready ({meta.classification})")
        xyz = meta.ecef_xyz_m
        source = (
            f"catalogue:{Path(args.truth_catalogue).name}:"
            f"{meta.station_id}:{meta.classification}"
        )
    else:
        if not args.truth_source:
            parser.error("--truth-source provenance label is required with --truth-xyz")
        xyz = (float(args.truth_xyz[0]), float(args.truth_xyz[1]), float(args.truth_xyz[2]))
        if math.dist(xyz, (0.0, 0.0, 0.0)) < 6_000_000.0:
            parser.error(f"truth ECEF is not terrestrial: {xyz}")
        source = args.truth_source

    result = score_pos_against_truth(
        Path(args.pos),
        truth_ecef_xyz_m=xyz,
        truth_source=source,
        expected_epochs=args.expected_epochs,
        baseline_km=args.baseline_km,
        ionosphere_corrected=args.ionosphere_corrected,
    )
    payload = json.dumps(result, indent=2, sort_keys=True)
    if args.out:
        Path(args.out).write_text(payload + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
