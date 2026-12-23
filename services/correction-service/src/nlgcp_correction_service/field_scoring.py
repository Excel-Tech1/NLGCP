"""WS7 field-validation scorer: score a rover ``.pos`` file against independent truth.

Delivered in the 2026-12 sprint (S3) to satisfy WS7 unblock condition 4
("scorer implemented + dry-run verified on archived ``.pos`` evidence")
before any field campaign is travelled to.

This module deliberately *reuses* the Phase 14D scoring machinery
(``parse_solution_pos`` + ``evaluate_solution_against_truth`` with the blind
``FalseFixGuard``) instead of inventing new mathematics: the dry-run on
Phase 14D/E files must reproduce the archived summary metrics, and then
the identical code path scores physical-rover occupations against
independently surveyed control. Extensions over the 14D evaluator are
field-specific only: TTFF, correction-age statistics, satellite-count
statistics, input hashing, and explicit ``UNAVAILABLE_FROM_POS`` markers
for quantities an RTKLIB ``.pos`` file does not carry (PDOP).

Truth must be independent of the platform under test (WS7 runbook §2):
coordinates come from a verified catalogue (PRIDE PPP-AR) or an explicit
surveyed-control ECEF supplied by the operator. Self-truth is refused by
construction: the caller must name the truth source.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from statistics import fmean
from typing import Any

from nlgcp_single_base.coordinates import EcefCoordinate
from nlgcp_single_base.solution import parse_solution_pos, ttff_seconds

from nlgcp_correction_service.rtcm_positioning_validation import (
    evaluate_solution_against_truth,
)

__all__ = ["score_pos_against_truth", "sha256_file"]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _quantile(sorted_vals: list[float], q: float) -> float | None:
    if not sorted_vals:
        return None
    idx = min(len(sorted_vals) - 1, max(0, math.ceil(q * len(sorted_vals)) - 1))
    return round(sorted_vals[idx], 5)


def score_pos_against_truth(
    pos_path: Path,
    *,
    truth_ecef_xyz_m: tuple[float, float, float],
    truth_source: str,
    expected_epochs: int | None = None,
    baseline_km: float = 0.0,
    ionosphere_corrected: bool = False,
) -> dict[str, Any]:
    """Score one RTKLIB ``.pos`` file against independent truth ECEF (metres).

    ``truth_source`` is a human-readable provenance label (e.g.
    ``"PRIDE_PPPAR_IGS20_catalogue:PHRI00NGA"`` or a surveyed-control
    record id); it is recorded verbatim in the output manifest block.
    Fail-closed: an unreadable/empty ``.pos`` or degenerate truth raises
    ``ValueError`` rather than returning empty metrics.
    """
    if not pos_path.is_file():
        raise ValueError(f"pos file not found: {pos_path}")
    if len(truth_ecef_xyz_m) != 3 or any(not math.isfinite(c) for c in truth_ecef_xyz_m):
        raise ValueError(f"truth ECEF must be three finite coordinates: {truth_ecef_xyz_m!r}")
    if math.dist(truth_ecef_xyz_m, (0.0, 0.0, 0.0)) < 6_000_000.0:
        raise ValueError(f"truth ECEF is not a terrestrial coordinate: {truth_ecef_xyz_m!r}")
    if not truth_source.strip():
        raise ValueError("truth_source provenance label is required (no self-truth)")

    parsed = parse_solution_pos(pos_path)
    if not parsed.epochs:
        raise ValueError(f"no valid solution epochs parsed from {pos_path}")

    expected = expected_epochs if expected_epochs is not None else len(parsed.epochs)
    if expected <= 0:
        raise ValueError(f"expected_epochs must be positive, got {expected}")

    truth = EcefCoordinate(*truth_ecef_xyz_m)
    base = evaluate_solution_against_truth(
        parsed=parsed,
        truth_ecef=truth,
        expected_epoch_count=expected,
        pos_path=pos_path,
        baseline_km=baseline_km,
        ionosphere_corrected=ionosphere_corrected,
    )

    ages = sorted(ep.age_s for ep in parsed.epochs if ep.age_s is not None)
    sats = sorted(float(ep.satellites) for ep in parsed.epochs if ep.satellites is not None)
    return {
        "scorer": "nlgcp_field_scoring_v1",
        "pos_path": str(pos_path),
        "pos_sha256": sha256_file(pos_path),
        "truth": {
            "source": truth_source,
            "ecef_xyz_m": [round(float(c), 5) for c in truth_ecef_xyz_m],
        },
        "baseline_km": round(float(baseline_km), 3),
        "ionosphere_corrected": bool(ionosphere_corrected),
        "ttff_s": ttff_seconds(parsed.epochs),
        "ttff_definition": (
            "first raw Q=1 epoch minus first epoch; guard-validated FIX "
            "count/availability is reported under metrics (raw TTFF can "
            "precede guard validation on false-fix streams)"
        ),
        "correction_age_s": {
            "count": len(ages),
            "mean": round(fmean(ages), 5) if ages else None,
            "p95": _quantile(ages, 0.95),
            "max": round(ages[-1], 5) if ages else None,
        },
        "satellites": {
            "count": len(sats),
            "mean": round(fmean(sats), 3) if sats else None,
            "min": sats[0] if sats else None,
        },
        # RTKLIB .pos (LLH solution format) carries no PDOP column; claiming
        # one here would be fabrication. Receiver-native logs may supply it
        # in a future scorer version.
        "pdop": "UNAVAILABLE_FROM_POS",
        "metrics": base,
    }
