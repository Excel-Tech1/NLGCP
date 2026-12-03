#!/usr/bin/env python3
"""Phase 14D Reproducible CLI for End-to-End Generated-RTCM Positioning Validation.

Runs Evaluation A (2011-12-05 IGS08: CGGT -> OSGF) and/or Evaluation B
(2024-01-26 IGS20: EKAK00NGA -> PHRI00NGA) through:
  Raw Base RINEX -> Phase 14C RTCM 3.2 (1005+1074) -> Loopback LocalNtripCaster
  -> LocalNtripClient -> Independent RTCM Decode -> RTKLIB convbin Reconstruction
  -> Pinned RTKLIB v2.4.2-p13 rnx2rtkp (Baseline A Direct vs Baseline B RTCM)
  -> Independent PRIDE PPP-AR Truth Comparison.

Strictly loopback-only (127.0.0.1). Never modifies raw archives.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "research/rover_benchmark/src",
    "services/correction-service/src",
):
    _p = str(_REPO_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nlgcp_correction_service.rtcm_positioning_validation import (  # noqa: E402
    DEFAULT_EVALUATION_PAIRS,
    PositioningStrategy,
    ValidationConfig,
    run_phase14d_validation,
)


def main(argv: list[str] | None = None) -> int:
    valid_ids = [p.evaluation_id for p in DEFAULT_EVALUATION_PAIRS]
    parser = argparse.ArgumentParser(
        description="Run reproducible Phase 14D generated-RTCM positioning validation."
    )
    parser.add_argument(
        "--evaluation",
        default="all",
        choices=[*valid_ids, "all"],
        help="Evaluation pair to execute ('2011_cggt_osgf', '2024_ekak_phri', or 'all').",
    )
    parser.add_argument(
        "--strategies",
        nargs="+",
        default=[
            str(PositioningStrategy.STANDARD_BRDC_SAAS),
            str(PositioningStrategy.LONG_BASELINE_EST_STEC),
        ],
        choices=[str(s) for s in PositioningStrategy],
    )
    parser.add_argument(
        "--modes",
        nargs="+",
        default=["static", "kinematic"],
        choices=["static", "kinematic"],
    )
    parser.add_argument(
        "--max-epochs",
        type=int,
        default=None,
        help="Optional epoch cap (omit for full 24h 2,880-epoch evaluation).",
    )
    parser.add_argument("--epoch-stride", type=int, default=1)
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data")),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Isolated Phase 14D output directory (must not be inside raw/ or incoming/).",
    )
    args = parser.parse_args(argv)

    targets = valid_ids if args.evaluation == "all" else [args.evaluation]
    results: dict[str, Any] = {}
    for eval_id in targets:
        cfg = ValidationConfig(
            evaluation_id=eval_id,
            output_dir=str(args.output_dir),
            strategies=tuple(PositioningStrategy(s) for s in args.strategies),
            positioning_modes=tuple(args.modes),
            max_epochs=args.max_epochs,
            epoch_stride=args.epoch_stride,
        )
        results[eval_id] = run_phase14d_validation(cfg, data_root=args.data_root)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    combined_path = args.output_dir / "phase14d_combined_validation_summary.json"
    combined_path.write_text(json.dumps(results, indent=2, sort_keys=True), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": all(r.get("status") == "COMPLETED" for r in results.values()),
                "evaluations_completed": list(results.keys()),
                "combined_summary_file": combined_path.name,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
