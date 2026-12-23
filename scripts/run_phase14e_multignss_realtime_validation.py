#!/usr/bin/env python3
"""Reproducible CLI runner for NLGCP Phase 14E Multi-GNSS & Real-Time NTRIP Validation.

Runs strictly against verified read-only 2011 (IGS08) and 2024 (IGS20) archives,
isolated on 127.0.0.1 loopback, writing derived outputs outside raw archives.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "research/rover_benchmark/src",
    "services/correction-service/src",
):
    _p = str(_REPO_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nlgcp_correction_service.phase14e_validation import (  # noqa: E402
    run_phase14e_validation_suite,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run NLGCP Phase 14E Multi-GNSS and Real-Time NTRIP Validation Suite."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime"),
        help="Isolated output directory outside raw archives.",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path("/home/excellence/nlgcp-data"),
        help="Read-only NLGCP external data root.",
    )
    parser.add_argument(
        "--max-epochs",
        type=int,
        default=None,
        help="Optional epoch limit for smoke runs (omit for full 24h empirical run).",
    )
    parser.add_argument(
        "--resume-run-dir",
        type=Path,
        default=None,
        help="Optional existing run dir to resume completed .pos files with identical configs.",
    )
    args = parser.parse_args(argv)

    summary = run_phase14e_validation_suite(
        output_dir=args.output_dir,
        data_root=args.data_root,
        max_epochs=args.max_epochs,
        resume_run_dir=args.resume_run_dir,
    )
    print(
        json.dumps(
            {
                "run_id": summary["run_id"],
                "total_wall_s": summary["total_wall_s"],
                "operational_classification": summary["operational_classification"],
                "experiments": list(summary["experiments"].keys()),
                "summary_path": str(args.output_dir / "phase14e_validation_summary.json"),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
