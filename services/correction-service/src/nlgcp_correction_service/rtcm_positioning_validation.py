"""Phase 14D End-to-End Generated RTCM Correction & Positioning Validation Engine.

Establishes a reproducible, independently verifiable scientific validation
pathway for freshly generated Phase 14C RTCM 3.2 corrections:

    Raw base-station RINEX observations
      -> Phase 14C RTCM 3.2 generation (1005 physical ARP + 1074 GPS MSM4)
      -> Loopback LocalNtripCaster (127.0.0.1)
      -> Authenticated LocalNtripClient
      -> Received RTCM capture (byte-exact comparison vs generated stream)
      -> Independent 3-stage RTCM decoding (Phase 9 + spec_decoder + RTKLIB convbin)
      -> Base observation reconstruction (RINEX 3.02 via unmodified convbin)
      -> Pinned RTKLIB v2.4.2-p13 rnx2rtkp positioning against independent rover RINEX
      -> Matched-epoch ENU evaluation against independent PRIDE PPP-AR reference truth
      -> Direct-RINEX (Baseline A) vs RTCM-Mediated (Baseline B) comparison.

Strictly enforces scientific integrity:
- Refuses base == rover (never processes base observations as rover).
- Refuses incompatible reference frames without documented transformations.
- Uses ONLY the RTCM-decoded ARP ECEF (from RTCM 1005) for Baseline B positioning.
- Distinguishes SINGLE/DGPS/FLOAT/raw-FIX/guard-validated-FIX/PPP/PPP-AR explicitly.
- Never modifies immutable raw historical archives or Phase 14A-14C evidence.
- Loopback-only (127.0.0.1); operational approval remains strictly FORBIDDEN.
"""

from __future__ import annotations

import hashlib
import json
import math
import secrets
import subprocess
import time
import uuid
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from statistics import fmean
from typing import Any

from nlgcp_atmospheric_model.observations import read_rinex2_observations
from nlgcp_rover_benchmark.rtklib_pipeline import (
    convert_rtcm_to_rinex,
    locate_rnx2rtkp,
    rtklib_tool_provenance,
)
from nlgcp_rtcm_generation.models import OutputClassification
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_rtcm_replay.framing import parse_stream
from nlgcp_rtcm_replay.models import CRCStatus
from nlgcp_single_base.coordinates import (
    EcefCoordinate,
    ecef_delta_to_enu,
    ecef_to_geodetic,
    geodetic_to_ecef,
)
from nlgcp_single_base.solution import (
    ParsedSolution,
    SolutionEpoch,
    SolutionQuality,
    parse_solution_pos,
)
from nlgcp_vrs.network_iar import (
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
)

from nlgcp_correction_service import (
    DEFAULT_MOUNTPOINT,
    EXPERIMENTAL_VRS_MOUNTPOINT,
    LOOPBACK_HOST,
)
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.gnss_processing import (
    DEFAULT_RAW_GNSS_DATASETS,
    GnssProcessingError,
    RawGnssDatasetSpec,
    VerifiedStationMeta,
    _assert_safe_output_dir,
    _run_phase4_qc,
    _sha256_file,
    _stage_navigation_file,
    _stage_observation_file,
    encode_single_base_rinex_to_rtcm,
    load_verified_catalogue_station,
)
from nlgcp_correction_service.mountpoints import (
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)

PHASE14D_VALIDATOR_VERSION = "phase14d-rtcm-positioning-validation-v1.0"
_REPO_ROOT = Path(__file__).resolve().parents[4]


class ValidationFailureError(RuntimeError):
    """Raised when a Phase 14D scientific, transport, or data integrity gate fails closed."""


class PositioningStrategy(StrEnum):
    """Explicitly documented RTKLIB v2.4.2-p13 relative-positioning strategies."""

    STANDARD_BRDC_SAAS = "standard_brdc_saas"
    LONG_BASELINE_EST_STEC = "long_baseline_est_stec"


@dataclass(frozen=True, slots=True)
class ReferenceTruthUncertainty:
    """Documented uncertainty / repeatability of an independent PRIDE PPP-AR coordinate."""

    source: str
    solution_type: str  # "PPP" | "PPP-AR"
    formal_sigma_xyz_mm: tuple[float, float, float] | None = None
    repeatability_enu_mm: tuple[float, float, float] | None = None
    repeatability_3d_mm: float | None = None
    fixed_ambiguities_gps: int | None = None
    fixed_ambiguities_gal: int | None = None
    observation_count: int | None = None
    pos_file_sha256: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "solution_type": self.solution_type,
            "formal_sigma_xyz_mm": (
                list(self.formal_sigma_xyz_mm) if self.formal_sigma_xyz_mm else None
            ),
            "repeatability_enu_mm": (
                list(self.repeatability_enu_mm) if self.repeatability_enu_mm else None
            ),
            "repeatability_3d_mm": self.repeatability_3d_mm,
            "fixed_ambiguities_gps": self.fixed_ambiguities_gps,
            "fixed_ambiguities_gal": self.fixed_ambiguities_gal,
            "observation_count": self.observation_count,
            "pos_file_sha256": self.pos_file_sha256,
        }


@dataclass(frozen=True, slots=True)
class EvaluationPairSpec:
    """Scientifically verified base-to-rover historical evaluation pair."""

    evaluation_id: str
    label: str
    dataset_id: str
    base_station_id: str
    rover_station_id: str
    reference_frame: str
    observation_date: str
    ref_date_slash: str
    base_truth_uncertainty: ReferenceTruthUncertainty
    rover_truth_uncertainty: ReferenceTruthUncertainty


DEFAULT_EVALUATION_PAIRS: tuple[EvaluationPairSpec, ...] = (
    EvaluationPairSpec(
        evaluation_id="2011_cggt_osgf",
        label="Evaluation A — 2011-12-05 IGS08 (Base: CGGT -> Rover: OSGF, 216.291 km)",
        dataset_id="2011-12-05_igs08_raw_nignet",
        base_station_id="CGGT",
        rover_station_id="OSGF",
        reference_frame="IGS08",
        observation_date="2011-12-05",
        ref_date_slash="2011/12/05",
        base_truth_uncertainty=ReferenceTruthUncertainty(
            source="B-04 PRIDE PPP-AR 3.2.8 4-day mean (DOY 339-342, IGS Final)",
            solution_type="PPP",
            formal_sigma_xyz_mm=(0.263, 0.158, 0.072),
            repeatability_enu_mm=(0.756, 0.634, 2.228),
            repeatability_3d_mm=2.437,
            observation_count=27362,
        ),
        rover_truth_uncertainty=ReferenceTruthUncertainty(
            source="B-04 PRIDE PPP-AR 3.2.8 4-day mean (DOY 339-342, IGS Final)",
            solution_type="PPP",
            formal_sigma_xyz_mm=(0.286, 0.162, 0.075),
            repeatability_enu_mm=(1.083, 0.551, 2.716),
            repeatability_3d_mm=2.976,
            observation_count=25529,
        ),
    ),
    EvaluationPairSpec(
        evaluation_id="2024_ekak_phri",
        label="Evaluation B — 2024-01-26 IGS20 (Base: EKAK00NGA -> Rover: PHRI00NGA, 105.553 km)",
        dataset_id="2024-01-26_igs20_raw_nignet",
        base_station_id="EKAK00NGA",
        rover_station_id="PHRI00NGA",
        reference_frame="IGS20",
        observation_date="2024-01-26",
        ref_date_slash="2024/01/26",
        base_truth_uncertainty=ReferenceTruthUncertainty(
            source="Phase 3 PRIDE PPP-AR 3.2.8 daily static (DOY 026, WUM0MGXRAP)",
            solution_type="PPP-AR",
            formal_sigma_xyz_mm=(0.311, 0.096, 0.074),
            fixed_ambiguities_gps=36,
            fixed_ambiguities_gal=23,
            observation_count=62223,
            pos_file_sha256="6d1380ea135a4198939680110671d195d471b3b516037dd424f1b2ec1216b30e",
        ),
        rover_truth_uncertainty=ReferenceTruthUncertainty(
            source="Phase 3 PRIDE PPP-AR 3.2.8 daily static (DOY 026, WUM0MGXRAP)",
            solution_type="PPP-AR",
            formal_sigma_xyz_mm=(0.548, 0.161, 0.128),
            fixed_ambiguities_gps=45,
            fixed_ambiguities_gal=0,
            observation_count=26065,
            pos_file_sha256="7f62d2466fe9cf2df8acff390a97f4d85a8e456b27ba2b7b3bc9c6dafdc5965f",
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class ValidationConfig:
    """Explicit reproducible configuration for a Phase 14D validation run."""

    evaluation_id: str
    output_dir: str
    strategies: tuple[PositioningStrategy, ...] = (
        PositioningStrategy.STANDARD_BRDC_SAAS,
        PositioningStrategy.LONG_BASELINE_EST_STEC,
    )
    positioning_modes: tuple[str, ...] = ("static", "kinematic")
    max_epochs: int | None = None
    epoch_stride: int = 1
    rtcm_station_id: int = 1001
    elevation_mask_deg: float = 15.0
    min_common_epochs: int = 5
    mountpoint: str = EXPERIMENTAL_VRS_MOUNTPOINT

    def validate(self) -> None:
        if not self.evaluation_id.strip():
            raise ValidationFailureError("evaluation_id is required")
        if not self.output_dir.strip():
            raise ValidationFailureError("explicit isolated output_dir is required")
        if not self.strategies:
            raise ValidationFailureError("at least one positioning strategy is required")
        if not self.positioning_modes or any(
            m not in ("static", "kinematic") for m in self.positioning_modes
        ):
            raise ValidationFailureError(
                f"positioning_modes must contain only 'static'/'kinematic': "
                f"{self.positioning_modes!r}"
            )
        if self.max_epochs is not None and self.max_epochs < 1:
            raise ValidationFailureError("max_epochs must be >= 1")
        if self.epoch_stride < 1:
            raise ValidationFailureError("epoch_stride must be >= 1")
        if self.min_common_epochs < 1:
            raise ValidationFailureError("min_common_epochs must be >= 1")
        if not (0 <= self.rtcm_station_id <= 4095):
            raise ValidationFailureError("rtcm_station_id must lie in [0, 4095]")

    def to_record(self, *, sanitize_paths: bool = False) -> dict[str, Any]:
        return {
            "evaluation_id": self.evaluation_id,
            "strategies": [str(s) for s in self.strategies],
            "positioning_modes": list(self.positioning_modes),
            "max_epochs": self.max_epochs,
            "epoch_stride": self.epoch_stride,
            "rtcm_station_id": self.rtcm_station_id,
            "elevation_mask_deg": self.elevation_mask_deg,
            "min_common_epochs": self.min_common_epochs,
            "mountpoint": self.mountpoint,
            "output_dir": Path(self.output_dir).name if sanitize_paths else self.output_dir,
        }

    def config_sha256(self) -> str:
        raw = json.dumps(
            self.to_record(sanitize_paths=True), sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()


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
    """Compute mean, std (sample-free population), RMS, p95 (abs), and max (abs)."""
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


def _magnitude_stats(values: Sequence[float]) -> dict[str, float | None]:
    """Compute mean, std, RMS, p95, and max for non-negative error magnitudes."""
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


def validate_pair_scientific_compatibility(
    *,
    base_meta: VerifiedStationMeta,
    rover_meta: VerifiedStationMeta,
) -> float:
    """Enforce fail-closed scientific compatibility guards on a base/rover pair.

    Returns exact 3D Euclidean baseline length in metres.
    """
    if base_meta.station_id.upper() == rover_meta.station_id.upper():
        raise ValidationFailureError(
            f"base and rover station cannot be identical ({base_meta.station_id!r}); "
            "do not process base observations as rover"
        )
    if not base_meta.truth_ready:
        raise ValidationFailureError(
            f"base station {base_meta.station_id!r} coordinate is not truth-ready "
            f"({base_meta.classification})"
        )
    if not rover_meta.truth_ready:
        raise ValidationFailureError(
            f"rover station {rover_meta.station_id!r} coordinate is not truth-ready "
            f"({rover_meta.classification})"
        )
    if base_meta.reference_frame.upper() != rover_meta.reference_frame.upper():
        raise ValidationFailureError(
            f"incompatible coordinate reference frames: base={base_meta.reference_frame!r} "
            f"vs rover={rover_meta.reference_frame!r} (no datum transformation supplied)"
        )
    for label, xyz in (("base", base_meta.ecef_xyz_m), ("rover", rover_meta.ecef_xyz_m)):
        if any(not math.isfinite(c) for c in xyz) or math.dist(xyz, (0.0, 0.0, 0.0)) < 6_000_000.0:
            raise ValidationFailureError(
                f"invalid {label} ECEF coordinate (non-finite or non-terrestrial): {xyz}"
            )
    baseline_m = math.dist(base_meta.ecef_xyz_m, rover_meta.ecef_xyz_m)
    if baseline_m < 1.0:
        raise ValidationFailureError(
            f"degenerate zero-length baseline ({baseline_m:.3f} m) between "
            f"{base_meta.station_id} and {rover_meta.station_id}"
        )
    return baseline_m


def epoch_enu_errors(
    epochs: Sequence[SolutionEpoch],
    truth_ecef: EcefCoordinate,
) -> dict[datetime, tuple[float, float, float]]:
    """Compute per-epoch (East, North, Up) errors in metres using WGS84 local ENU rotation."""
    ref_geod = ecef_to_geodetic(truth_ecef)
    out: dict[datetime, tuple[float, float, float]] = {}
    for ep in epochs:
        est_ecef = geodetic_to_ecef(ep.coordinate)
        delta = EcefCoordinate(
            est_ecef.x_m - truth_ecef.x_m,
            est_ecef.y_m - truth_ecef.y_m,
            est_ecef.z_m - truth_ecef.z_m,
        )
        out[ep.epoch] = ecef_delta_to_enu(delta, ref_geod)
    return out


def _parse_pos_sd_3d(pos_path: Path) -> dict[datetime, float]:
    out: dict[datetime, float] = {}
    for ln in pos_path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = ln.strip()
        if not s or s.startswith("%"):
            continue
        t = s.split()
        if len(t) < 15:
            continue
        try:
            dt = datetime.strptime(f"{t[0]} {t[1]}", "%Y/%m/%d %H:%M:%S.%f").replace(tzinfo=UTC)
            out[dt] = math.sqrt(float(t[7]) ** 2 + float(t[8]) ** 2 + float(t[9]) ** 2)
        except ValueError:
            continue
    return out


def evaluate_solution_against_truth(
    *,
    parsed: ParsedSolution,
    truth_ecef: EcefCoordinate,
    expected_epoch_count: int,
    pos_path: Path | None = None,
    baseline_km: float = 0.0,
    ionosphere_corrected: bool = False,
) -> dict[str, Any]:
    """Compute comprehensive Section 6 ENU positioning metrics & ambiguity audit."""
    enu_map = epoch_enu_errors(parsed.epochs, truth_ecef)
    east_vals = [enu_map[ep.epoch][0] for ep in parsed.epochs]
    north_vals = [enu_map[ep.epoch][1] for ep in parsed.epochs]
    up_vals = [enu_map[ep.epoch][2] for ep in parsed.epochs]
    horiz_vals = [math.hypot(e, n) for e, n in zip(east_vals, north_vals, strict=True)]
    vert_vals = [abs(u) for u in up_vals]
    three_d_vals = [
        math.sqrt(e * e + n * n + u * u)
        for e, n, u in zip(east_vals, north_vals, up_vals, strict=True)
    ]

    q_counts: Counter[str] = Counter(str(ep.quality) for ep in parsed.epochs)
    valid_epochs = len(parsed.epochs)
    rejected_or_unavailable = max(0, expected_epoch_count - valid_epochs) + len(
        parsed.diagnostics.malformed_rows
    )
    availability_pct = round(100.0 * valid_epochs / max(1, expected_epoch_count), 2)

    # Blind FalseFixGuard audit for any raw RTKLIB Q=1 (FIX) epochs
    sd_map = _parse_pos_sd_3d(pos_path) if (pos_path is not None and pos_path.is_file()) else {}
    guard_records: list[dict[str, Any]] = []
    for ep in parsed.epochs:
        est_ecef = geodetic_to_ecef(ep.coordinate)
        guard_records.append(
            {
                "quality": ep.quality_code,
                "ratio": ep.ratio or 0.0,
                "ns": ep.satellites or 0,
                "age_s": ep.age_s or 0.0,
                "sd_3d_m": sd_map.get(ep.epoch, 0.05),
                "pos_m": (est_ecef.x_m, est_ecef.y_m, est_ecef.z_m),
            }
        )
    guard = audit_rover_fix_stream(
        guard_records,
        config=FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5),
        baseline_km=baseline_km,
        ionosphere_corrected=ionosphere_corrected,
        expected_epochs=expected_epoch_count,
    )
    guard_fix_h: list[float] = []
    guard_fix_v: list[float] = []
    false_fix_escapes = 0
    for ep, audit in zip(parsed.epochs, guard["audits"], strict=True):
        if audit.validated_status == AmbiguityStatus.FIXED_VALIDATED:
            e, n, u = enu_map[ep.epoch]
            he = math.hypot(e, n)
            ve = abs(u)
            guard_fix_h.append(he)
            guard_fix_v.append(ve)
            if he > 0.25 or math.hypot(he, ve) > 0.40:
                false_fix_escapes += 1

    return {
        "expected_epochs": expected_epoch_count,
        "valid_epochs": valid_epochs,
        "rejected_or_unavailable_epochs": rejected_or_unavailable,
        "malformed_rows": len(parsed.diagnostics.malformed_rows),
        "availability_pct": availability_pct,
        "solution_breakdown": {
            "single_point_positioning": int(q_counts.get(str(SolutionQuality.SINGLE), 0)),
            "differential_dgps": int(q_counts.get(str(SolutionQuality.DGPS), 0)),
            "float_ambiguity": int(q_counts.get(str(SolutionQuality.FLOAT), 0)),
            "fixed_ambiguity_raw_q1": int(q_counts.get(str(SolutionQuality.FIX), 0)),
            "fixed_ambiguity_guard_validated": int(guard["validated_fix_epochs"]),
            "false_fix_escapes": false_fix_escapes,
            "ppp": int(q_counts.get(str(SolutionQuality.PPP), 0)),
            "ppp_ar": 0,
            "no_solution": int(q_counts.get(str(SolutionQuality.NO_SOLUTION), 0)),
        },
        "east": _axis_stats(east_vals),
        "north": _axis_stats(north_vals),
        "up": _axis_stats(up_vals),
        "horizontal": _magnitude_stats(horiz_vals),
        "vertical": _magnitude_stats(vert_vals),
        "three_d": _magnitude_stats(three_d_vals),
        "guard_validated_fix_metrics": {
            "count": len(guard_fix_h),
            "expected_epochs": expected_epoch_count,
            "fix_availability_pct": float(guard["validated_fix_pct"]),
            "horiz_rms_m": (
                round(math.sqrt(fmean(x * x for x in guard_fix_h)), 5) if guard_fix_h else None
            ),
            "vert_rms_m": (
                round(math.sqrt(fmean(x * x for x in guard_fix_v)), 5) if guard_fix_v else None
            ),
            "false_fix_escapes": false_fix_escapes,
        },
    }


def compare_baselines_matched_epochs(
    *,
    direct_parsed: ParsedSolution,
    rtcm_parsed: ParsedSolution,
    truth_ecef: EcefCoordinate,
) -> dict[str, Any]:
    """Compare Baseline A (Direct RINEX) vs Baseline B (RTCM-Mediated) on exact matched epochs."""
    direct_by_ep = {ep.epoch: ep for ep in direct_parsed.epochs}
    rtcm_by_ep = {ep.epoch: ep for ep in rtcm_parsed.epochs}
    common_epochs = sorted(set(direct_by_ep) & set(rtcm_by_ep))
    direct_only = len(direct_by_ep) - len(common_epochs)
    rtcm_only = len(rtcm_by_ep) - len(common_epochs)

    if not common_epochs:
        return {
            "comparable": False,
            "common_epochs": 0,
            "direct_only_epochs": direct_only,
            "rtcm_only_epochs": rtcm_only,
            "reason": "zero overlapping solved epochs between direct and RTCM-mediated runs",
        }

    direct_enu = epoch_enu_errors([direct_by_ep[t] for t in common_epochs], truth_ecef)
    rtcm_enu = epoch_enu_errors([rtcm_by_ep[t] for t in common_epochs], truth_ecef)

    de = [rtcm_enu[t][0] - direct_enu[t][0] for t in common_epochs]
    dn = [rtcm_enu[t][1] - direct_enu[t][1] for t in common_epochs]
    du = [rtcm_enu[t][2] - direct_enu[t][2] for t in common_epochs]
    d3d = [math.sqrt(a * a + b * b + c * c) for a, b, c in zip(de, dn, du, strict=True)]
    dh = [math.hypot(a, b) for a, b in zip(de, dn, strict=True)]

    direct_h_rms = math.sqrt(
        fmean(direct_enu[t][0] ** 2 + direct_enu[t][1] ** 2 for t in common_epochs)
    )
    rtcm_h_rms = math.sqrt(
        fmean(rtcm_enu[t][0] ** 2 + rtcm_enu[t][1] ** 2 for t in common_epochs)
    )
    direct_v_rms = math.sqrt(fmean(direct_enu[t][2] ** 2 for t in common_epochs))
    rtcm_v_rms = math.sqrt(fmean(rtcm_enu[t][2] ** 2 for t in common_epochs))
    direct_3d_rms = math.sqrt(
        fmean(
            direct_enu[t][0] ** 2 + direct_enu[t][1] ** 2 + direct_enu[t][2] ** 2
            for t in common_epochs
        )
    )
    rtcm_3d_rms = math.sqrt(
        fmean(
            rtcm_enu[t][0] ** 2 + rtcm_enu[t][1] ** 2 + rtcm_enu[t][2] ** 2
            for t in common_epochs
        )
    )

    quality_agreement = sum(
        1 for t in common_epochs if direct_by_ep[t].quality == rtcm_by_ep[t].quality
    )
    return {
        "comparable": True,
        "common_epochs": len(common_epochs),
        "direct_only_epochs": direct_only,
        "rtcm_only_epochs": rtcm_only,
        "quality_code_agreement_count": quality_agreement,
        "quality_code_agreement_pct": round(100.0 * quality_agreement / len(common_epochs), 2),
        "matched_direct_horiz_rms_m": round(direct_h_rms, 5),
        "matched_rtcm_horiz_rms_m": round(rtcm_h_rms, 5),
        "horiz_rms_delta_m": round(rtcm_h_rms - direct_h_rms, 5),
        "matched_direct_vert_rms_m": round(direct_v_rms, 5),
        "matched_rtcm_vert_rms_m": round(rtcm_v_rms, 5),
        "vert_rms_delta_m": round(rtcm_v_rms - direct_v_rms, 5),
        "matched_direct_3d_rms_m": round(direct_3d_rms, 5),
        "matched_rtcm_3d_rms_m": round(rtcm_3d_rms, 5),
        "three_d_rms_delta_m": round(rtcm_3d_rms - direct_3d_rms, 5),
        "epoch_diff_rtcm_minus_direct": {
            "east": _axis_stats(de),
            "north": _axis_stats(dn),
            "up": _axis_stats(du),
            "horizontal_diff": _magnitude_stats(dh),
            "three_d_diff": _magnitude_stats(d3d),
        },
    }


def _render_strategy_rtklib_config(
    *,
    strategy: PositioningStrategy,
    pos_mode: str,
    base_ecef_m: tuple[float, float, float],
    elevation_mask_deg: float,
) -> str:
    if strategy == PositioningStrategy.STANDARD_BRDC_SAAS:
        ionoopt = "brdc"
        tropopt = "saas"
        arthres = 3.0
    elif strategy == PositioningStrategy.LONG_BASELINE_EST_STEC:
        ionoopt = "est-stec"
        tropopt = "est-ztd"
        arthres = 5.0
    else:
        raise ValidationFailureError(f"unsupported strategy: {strategy!r}")
    return "\n".join(
        [
            f"# NLGCP Phase 14D RTKLIB v2.4.2-p13 configuration ({strategy})",
            f"pos1-posmode       ={pos_mode}",
            "pos1-frequency     =l1+l2",
            "pos1-soltype       =forward",
            f"pos1-elmask        ={elevation_mask_deg:g}",
            f"pos1-ionoopt       ={ionoopt}",
            f"pos1-tropopt       ={tropopt}",
            "pos1-navsys        =1",
            "pos2-armode        =continuous",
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


def _execute_rnx2rtkp(
    *,
    rnx2rtkp_bin: Path,
    run_dir: Path,
    strategy: PositioningStrategy,
    pos_mode: str,
    rover_obs: Path,
    base_obs: Path,
    nav_path: Path,
    base_ecef_m: tuple[float, float, float],
    start_ymd_hms: tuple[str, str],
    end_ymd_hms: tuple[str, str],
    elevation_mask_deg: float,
    timeout_s: float = 180.0,
) -> tuple[ParsedSolution, dict[str, Any]]:
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = run_dir / "rtklib.conf"
    pos_path = run_dir / "solution.pos"
    stdout_path = run_dir / "rnx2rtkp.stdout.log"
    stderr_path = run_dir / "rnx2rtkp.stderr.log"

    cfg_text = _render_strategy_rtklib_config(
        strategy=strategy,
        pos_mode=pos_mode,
        base_ecef_m=base_ecef_m,
        elevation_mask_deg=elevation_mask_deg,
    )
    cfg_path.write_text(cfg_text, encoding="utf-8")

    cmd = [
        str(rnx2rtkp_bin),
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
        str(nav_path),
    ]
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        check=False,
        text=True,
        capture_output=True,
        timeout=timeout_s,
    )
    dur_s = round(time.perf_counter() - t0, 3)
    stdout_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")
    if proc.returncode != 0 or not pos_path.is_file():
        raise ValidationFailureError(
            f"rnx2rtkp failed (rc={proc.returncode}) in {run_dir.name}: {proc.stderr.strip()[:240]}"
        )
    parsed = parse_solution_pos(pos_path)
    meta = {
        "strategy": str(strategy),
        "pos_mode": pos_mode,
        "return_code": proc.returncode,
        "duration_s": dur_s,
        "base_ecef_used_m": [round(x, 4) for x in base_ecef_m],
        "config_file": cfg_path.name,
        "config_sha256": _sha256_file(cfg_path),
        "pos_path": str(pos_path),
        "pos_file": pos_path.name,
        "pos_sha256": _sha256_file(pos_path),
    }
    return parsed, meta


def deliver_rtcm_over_loopback_ntrip(
    *,
    frames_raw: Sequence[bytes],
    mountpoint: str,
    received_rtcm_path: Path,
    simulate_disconnect_after_frames: int | None = None,
) -> dict[str, Any]:
    """Deliver generated RTCM frames through ``LocalNtripCaster`` -> ``LocalNtripClient``.

    Captures exact transmitted and received bytes, transport timing, connection
    statuses, frame/message counts, CRC failures, and interruption events.
    """
    if not frames_raw:
        raise ValidationFailureError("cannot deliver empty RTCM frame list over NTRIP")
    user = "phase14d_ntrip_client"
    secret = f"Phase14D_Loopback_{secrets.token_hex(8)}!"
    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: secret},
        source_credentials={"phase14d_src": f"Phase14D_Src_{secrets.token_hex(8)}!"},
        max_clients=4,
        max_queue_frames=max(4096, len(frames_raw) + 64),
        socket_timeout_s=3.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=mountpoint),
        )
    )
    caster = LocalNtripCaster(caster_cfg, registry=registry)
    generated_bytes = b"".join(frames_raw)
    t_start = time.perf_counter()

    with caster:
        caster_status_during = caster.status_snapshot().get("caster_status", "UNKNOWN")
        t_pub0 = time.perf_counter()
        published_count = 0
        for raw in frames_raw:
            caster.publish_raw_frame(
                raw,
                mountpoint=mountpoint,
                classification=OutputClassification.RESEARCH_VALIDATION,
                source_id="phase14d-generated-rtcm",
                retain_in_backlog=True,
            )
            published_count += 1
            if (
                simulate_disconnect_after_frames is not None
                and published_count >= simulate_disconnect_after_frames
            ):
                break
        pub_ms = round((time.perf_counter() - t_pub0) * 1000.0, 3)

        client = LocalNtripClient(
            ClientConfig(
                host=LOOPBACK_HOST,
                port=caster.port,
                mountpoint=mountpoint,
                username=user,
                password=secret,
                ntrip_version="2.0",
                connect_timeout_s=3.0,
                read_timeout_s=2.0,
            )
        )
        t_del0 = time.perf_counter()
        recv = client.receive_frames(max_frames=len(frames_raw), allow_reconnect=False)
        del_ms = round((time.perf_counter() - t_del0) * 1000.0, 3)
        caster_snap = caster.status_snapshot()

    total_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
    received_bytes = b"".join(f.raw for f in recv.valid_frames)
    received_rtcm_path.parent.mkdir(parents=True, exist_ok=True)
    received_rtcm_path.write_bytes(received_bytes)

    sent_sha = hashlib.sha256(generated_bytes).hexdigest()
    recv_sha = hashlib.sha256(received_bytes).hexdigest()
    msg_counts: Counter[str] = Counter(
        str(f.message_number) for f in recv.valid_frames if f.message_number is not None
    )

    byte_exact = received_bytes == generated_bytes
    missing_frames = max(0, len(frames_raw) - len(recv.valid_frames))
    return {
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "mountpoint": mountpoint,
        "caster_connection_status": caster_status_during,
        "client_connection_status": "CONNECTED_OK" if recv.ok else f"ERROR:{recv.failure}",
        "client_http_status": recv.status_code,
        "frames_generated": len(frames_raw),
        "frames_transmitted": published_count,
        "frames_received": len(recv.valid_frames),
        "missing_frames": missing_frames,
        "invalid_frames_received": len(recv.invalid_frames),
        "bytes_generated": len(generated_bytes),
        "bytes_transmitted": sum(len(f) for f in frames_raw[:published_count]),
        "bytes_received": len(received_bytes),
        "generated_sha256": sent_sha,
        "received_sha256": recv_sha,
        "byte_exact_match": byte_exact,
        "message_counts_received": dict(sorted(msg_counts.items())),
        "stream_interruptions": 0 if (recv.ok and missing_frames == 0) else 1,
        "reconnection_events": recv.reconnection_attempts,
        "caster_crc_failures": int(caster_snap.get("crc_failures", 0)),
        "client_crc_failures": int(recv.diagnostics.get("crc_failures", 0)),
        "publication_ms": pub_ms,
        "delivery_ms": del_ms,
        "end_to_end_delivery_ms": total_ms,
        "throughput_kb_per_s": round(
            (len(received_bytes) / 1024.0) / max(1e-6, del_ms / 1000.0), 1
        ),
        "received_rtcm_file": received_rtcm_path.name,
        "loopback_disclaimer": (
            "Measured strictly on 127.0.0.1 loopback; NOT indicative of internet or WAN latency."
        ),
    }


def audit_reconstructed_rinex3(
    *,
    rinex3_path: Path,
    expected_epochs: int,
    expected_base_ecef_m: tuple[float, float, float],
) -> dict[str, Any]:
    """Audit convbin-reconstructed RINEX 3.02 base observations for completeness & fidelity."""
    if not rinex3_path.is_file():
        raise ValidationFailureError(f"reconstructed RINEX file missing: {rinex3_path.name}")
    lines = rinex3_path.read_text(encoding="ascii", errors="replace").splitlines()
    approx_xyz: tuple[float, float, float] | None = None
    rinex_version: str | None = None
    obs_types: dict[str, list[str]] = {}
    epoch_timestamps: list[str] = []
    sats_per_epoch: list[int] = []
    dual_freq_sat_obs = 0
    total_sat_obs = 0

    in_header = True
    i = 0
    while i < len(lines):
        ln = lines[i]
        if in_header:
            lbl = ln[60:].strip()
            if lbl == "RINEX VERSION / TYPE":
                rinex_version = ln[:9].strip()
            elif lbl == "APPROX POSITION XYZ":
                parts = ln[:60].split()
                if len(parts) == 3:
                    approx_xyz = (float(parts[0]), float(parts[1]), float(parts[2]))
            elif lbl == "SYS / # / OBS TYPES" and ln[0].strip():
                obs_types[ln[0].strip()] = ln[7:60].split()
            elif lbl == "END OF HEADER":
                in_header = False
            i += 1
            continue

        if ln.startswith(">"):
            parts = ln[1:].split()
            if len(parts) >= 8:
                yr, mo, dy, hh, mm = (int(parts[k]) for k in range(5))
                sec = float(parts[5])
                nsat = int(parts[7])
                epoch_timestamps.append(
                    f"{yr:04d}-{mo:02d}-{dy:02d}T{hh:02d}:{mm:02d}:{int(sec):02d}Z"
                )
                sats_per_epoch.append(nsat)
                for j in range(1, nsat + 1):
                    if i + j < len(lines):
                        sat_ln = lines[i + j]
                        if sat_ln.startswith("G"):
                            total_sat_obs += 1
                            # Check presence of L1 & L2 observables (C1C, L1C, C2P, L2P)
                            vals = sat_ln[3:].split()
                            if len(vals) >= 4:
                                dual_freq_sat_obs += 1
                i += 1 + nsat
                continue
        i += 1

    arp_err_m = (
        round(math.dist(expected_base_ecef_m, approx_xyz), 6) if approx_xyz is not None else None
    )
    gps_types = obs_types.get("G", [])
    has_dual_freq_codes = all(c in gps_types for c in ("C1C", "L1C", "C2P", "L2P"))
    return {
        "reconstructed_rinex_file": rinex3_path.name,
        "reconstructed_rinex_sha256": _sha256_file(rinex3_path),
        "rinex_version": rinex_version,
        "gps_obs_types": gps_types,
        "has_dual_freq_gps_l1_l2": has_dual_freq_codes,
        "reconstructed_epochs": len(epoch_timestamps),
        "expected_epochs": expected_epochs,
        "epoch_completeness_pct": round(
            100.0 * len(epoch_timestamps) / max(1, expected_epochs), 2
        ),
        "first_epoch_utc": epoch_timestamps[0] if epoch_timestamps else None,
        "last_epoch_utc": epoch_timestamps[-1] if epoch_timestamps else None,
        "mean_gps_sats_per_epoch": (
            round(fmean(sats_per_epoch), 2) if sats_per_epoch else 0.0
        ),
        "min_gps_sats_per_epoch": min(sats_per_epoch) if sats_per_epoch else 0,
        "max_gps_sats_per_epoch": max(sats_per_epoch) if sats_per_epoch else 0,
        "total_gps_sat_observations": total_sat_obs,
        "dual_freq_gps_sat_observations": dual_freq_sat_obs,
        "header_approx_xyz_m": list(approx_xyz) if approx_xyz is not None else None,
        "arp_ecef_error_vs_truth_m": arp_err_m,
    }


def _iso_to_ymd_hms(iso_ts: str) -> tuple[str, str]:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    dt = dt.astimezone(UTC)
    return dt.strftime("%Y/%m/%d"), dt.strftime("%H:%M:%S")


def run_phase14d_validation(
    config: ValidationConfig,
    *,
    data_root: Path = Path("/home/excellence/nlgcp-data"),
    repo_root: Path = _REPO_ROOT,
    evaluation_pairs: tuple[EvaluationPairSpec, ...] = DEFAULT_EVALUATION_PAIRS,
    raw_datasets: tuple[RawGnssDatasetSpec, ...] = DEFAULT_RAW_GNSS_DATASETS,
) -> dict[str, Any]:
    """Execute the full Phase 14D end-to-end generated-RTCM positioning validation."""
    config.validate()
    pair_map = {p.evaluation_id: p for p in evaluation_pairs}
    if config.evaluation_id not in pair_map:
        raise ValidationFailureError(f"unknown evaluation_id: {config.evaluation_id!r}")
    pair = pair_map[config.evaluation_id]

    ds_map = {d.dataset_id: d for d in raw_datasets}
    if pair.dataset_id not in ds_map:
        raise ValidationFailureError(f"unknown dataset_id: {pair.dataset_id!r}")
    dataset = ds_map[pair.dataset_id]

    out_root = _assert_safe_output_dir(Path(config.output_dir), data_root)
    run_id = (
        f"val14d-{pair.evaluation_id}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-"
        f"{uuid.uuid4().hex[:6]}"
    )
    run_dir = out_root / run_id
    intermediate_dir = run_dir / "intermediate"
    rtcm_dir = run_dir / "rtcm"
    intermediate_dir.mkdir(parents=True, exist_ok=True)
    rtcm_dir.mkdir(parents=True, exist_ok=True)

    started_utc = _utc_now_iso()
    t_wall0 = time.perf_counter()

    # 1. Tool provenance (pinned RTKLIB v2.4.2-p13 rnx2rtkp + convbin)
    tool_prov = rtklib_tool_provenance()
    rnx2rtkp_bin = locate_rnx2rtkp()

    # 2. Load & verify station coordinates + scientific compatibility
    cat_path = repo_root / dataset.catalogue_csv_relpath
    base_meta = load_verified_catalogue_station(
        cat_path, pair.base_station_id, reference_frame=pair.reference_frame
    )
    rover_meta = load_verified_catalogue_station(
        cat_path, pair.rover_station_id, reference_frame=pair.reference_frame
    )
    baseline_m = validate_pair_scientific_compatibility(
        base_meta=base_meta, rover_meta=rover_meta
    )
    baseline_km = round(baseline_m / 1000.0, 3)

    # 3. Read-only raw staging (never mutating raw archives)
    station_map = dataset.station_map()
    if pair.base_station_id not in station_map or pair.rover_station_id not in station_map:
        raise ValidationFailureError(
            f"base {pair.base_station_id!r} or rover {pair.rover_station_id!r} absent from dataset"
        )
    base_spec = station_map[pair.base_station_id]
    rover_spec = station_map[pair.rover_station_id]

    nav_source = data_root / dataset.relative_nav_path
    staged_nav, nav_raw_sha, nav_staged_sha = _stage_navigation_file(
        nav_source, dataset.nav_compression, intermediate_dir
    )
    base_source = data_root / base_spec.relative_obs_path
    staged_base_obs, base_raw_sha, base_staged_sha = _stage_observation_file(
        base_source, base_spec.compression, intermediate_dir
    )
    rover_source = data_root / rover_spec.relative_obs_path
    staged_rover_obs, rover_raw_sha, rover_staged_sha = _stage_observation_file(
        rover_source, rover_spec.compression, intermediate_dir
    )

    input_checksums = {
        cat_path.name: base_meta.catalogue_sha256,
        nav_source.name: nav_raw_sha,
        base_source.name: base_raw_sha,
        rover_source.name: rover_raw_sha,
        f"staged:{staged_nav.name}": nav_staged_sha,
        f"staged:{staged_base_obs.name}": base_staged_sha,
        f"staged:{staged_rover_obs.name}": rover_staged_sha,
    }

    # 4. Phase 4 QC on BOTH base & rover
    qc_base = _run_phase4_qc(
        station_id=pair.base_station_id,
        staged_obs_path=staged_base_obs,
        year=dataset.year,
        doy=dataset.doy,
        observation_date=pair.observation_date,
        staged_nav_path=staged_nav,
        station_meta=base_meta,
    )
    qc_rover = _run_phase4_qc(
        station_id=pair.rover_station_id,
        staged_obs_path=staged_rover_obs,
        year=dataset.year,
        doy=dataset.doy,
        observation_date=pair.observation_date,
        staged_nav_path=staged_nav,
        station_meta=rover_meta,
    )
    if qc_base["classification"] == "REJECT" or qc_rover["classification"] == "REJECT":
        raise ValidationFailureError(
            f"Phase 4 QC rejected base ({qc_base['classification']}) or rover "
            f"({qc_rover['classification']})"
        )

    # 5. Parse base & rover RINEX epochs and confirm temporal overlap
    base_ds = read_rinex2_observations(
        staged_base_obs, pair.base_station_id, stride=config.epoch_stride
    )
    rover_ds = read_rinex2_observations(
        staged_rover_obs, pair.rover_station_id, stride=config.epoch_stride
    )
    common_rinex_epochs = sorted(set(base_ds.epochs) & set(rover_ds.epochs))
    if len(common_rinex_epochs) < config.min_common_epochs:
        raise ValidationFailureError(
            f"insufficient base/rover epoch overlap: {len(common_rinex_epochs)} < "
            f"{config.min_common_epochs}"
        )

    # 6. Phase 14C Fresh RTCM 3.2 Generation from Raw Base RINEX (1005 physical + 1074 MSM4)
    gen_started_utc = _utc_now_iso()
    t_gen0 = time.perf_counter()
    try:
        rtcm_bundle = encode_single_base_rinex_to_rtcm(
            run_id=run_id,
            station_dataset=base_ds,
            station_meta=base_meta,
            rtcm_station_id=config.rtcm_station_id,
            max_epochs=config.max_epochs,
            effective_interval_s=float(base_ds.header.interval_s or 30.0) * config.epoch_stride,
        )
    except GnssProcessingError as exc:
        raise ValidationFailureError(f"RTCM generation failed: {exc}") from exc
    gen_duration_s = round(time.perf_counter() - t_gen0, 3)
    gen_completed_utc = _utc_now_iso()

    generated_rtcm_path = rtcm_dir / f"{run_id}_generated.rtcm3"
    generated_rtcm_path.write_bytes(rtcm_bundle.stream_bytes)

    # 7. Real Loopback NTRIP Caster -> Client Delivery
    received_rtcm_path = rtcm_dir / f"{run_id}_received_ntrip.rtcm3"
    ntrip_report = deliver_rtcm_over_loopback_ntrip(
        frames_raw=[f.raw_bytes for f in rtcm_bundle.frames],
        mountpoint=config.mountpoint,
        received_rtcm_path=received_rtcm_path,
    )
    if not ntrip_report["byte_exact_match"] or ntrip_report["missing_frames"] != 0:
        raise ValidationFailureError(
            f"NTRIP loopback delivery was incomplete or corrupted: {ntrip_report}"
        )

    # 8. Independent RTCM Decoding of the RECEIVED NTRIP Stream
    recv_bytes = received_rtcm_path.read_bytes()
    parsed_p9 = parse_stream(recv_bytes)
    p9_crc_fails = sum(1 for f in parsed_p9.frames if f.record.crc_status != CRCStatus.PASS)
    spec_res = decode_rtcm_stream_independent_spec(recv_bytes)
    spec_summary = spec_res["summary"]
    arp_frame = next(
        (f for f in spec_res["frames"] if f.get("message_number") in (1005, 1006)),
        None,
    )
    if (
        p9_crc_fails != 0
        or int(spec_summary.get("crc_fail_count", 1)) != 0
        or arp_frame is None
        or not arp_frame.get("decoded")
    ):
        raise ValidationFailureError("received NTRIP RTCM stream failed independent decoding")

    arp_fields = arp_frame["fields"]
    decoded_base_ecef = (
        float(arp_fields["ecef_x_m"]),
        float(arp_fields["ecef_y_m"]),
        float(arp_fields["ecef_z_m"]),
    )
    arp_err_m = round(math.dist(base_meta.ecef_xyz_m, decoded_base_ecef), 6)
    rtcm_decode_report = {
        "phase9_framing": {
            "frames_parsed": len(parsed_p9.frames),
            "crc_failures": p9_crc_fails,
            "findings": list(parsed_p9.findings),
            "passed": p9_crc_fails == 0 and len(parsed_p9.findings) == 0,
        },
        "clean_room_spec_decoder": {
            "total_frames": spec_summary["frame_count"],
            "decoded_count": spec_summary["decoded_count"],
            "crc_fail_count": spec_summary["crc_fail_count"],
            "message_histogram": spec_summary["message_histogram"],
            "decoded_1005_arp_ecef_m": list(decoded_base_ecef),
            "decoded_1005_ref_station_indicator": bool(arp_fields["reference_station_indicator"]),
            "arp_ecef_error_vs_verified_base_m": arp_err_m,
            "passed": (
                spec_summary["crc_fail_count"] == 0
                and spec_summary["decoded_count"] == len(rtcm_bundle.frames)
                and not bool(arp_fields["reference_station_indicator"])
                and arp_err_m < 0.001
            ),
        },
    }
    if not rtcm_decode_report["clean_room_spec_decoder"]["passed"]:
        raise ValidationFailureError("clean-room RTCM 10403.3 semantic decode check failed")

    # 9. Observation Reconstruction (Unmodified RTKLIB convbin on RECEIVED NTRIP bytes)
    reconstructed_obs_path = intermediate_dir / "reconstructed_base" / f"{run_id}_base.obs"
    conv_res = convert_rtcm_to_rinex(
        received_rtcm_path,
        reconstructed_obs_path,
        ref_date_slash=pair.ref_date_slash,
        ref_time_hms="00:00:00",
    )
    if not conv_res.ok or conv_res.rinex_path is None:
        raise ValidationFailureError(
            f"convbin observation reconstruction failed: {conv_res.outcome} ({conv_res.stderr})"
        )
    expected_obs_epochs = int(
        rtcm_decode_report["clean_room_spec_decoder"]["message_histogram"].get("1074", 0)
    )
    reconstruction_report = audit_reconstructed_rinex3(
        rinex3_path=conv_res.rinex_path,
        expected_epochs=expected_obs_epochs,
        expected_base_ecef_m=base_meta.ecef_xyz_m,
    )

    # 10. Baseline A (Direct Raw RINEX) vs Baseline B (RTCM-Mediated Reconstructed RINEX)
    start_ymd_hms = _iso_to_ymd_hms(rtcm_bundle.first_epoch_utc)
    end_ymd_hms = _iso_to_ymd_hms(rtcm_bundle.last_epoch_utc)
    rover_truth_ecef = EcefCoordinate(*rover_meta.ecef_xyz_m)
    experiments: dict[str, Any] = {}

    for strategy in config.strategies:
        iono_corr = strategy == PositioningStrategy.LONG_BASELINE_EST_STEC
        for pos_mode in config.positioning_modes:
            exp_key = f"{strategy}_{pos_mode}"
            # Baseline A: Direct raw staged base RINEX + verified base ECEF
            direct_parsed, direct_meta = _execute_rnx2rtkp(
                rnx2rtkp_bin=rnx2rtkp_bin,
                run_dir=intermediate_dir / "positioning" / exp_key / "baseline_a_direct_rinex",
                strategy=strategy,
                pos_mode=pos_mode,
                rover_obs=staged_rover_obs,
                base_obs=staged_base_obs,
                nav_path=staged_nav,
                base_ecef_m=base_meta.ecef_xyz_m,
                start_ymd_hms=start_ymd_hms,
                end_ymd_hms=end_ymd_hms,
                elevation_mask_deg=config.elevation_mask_deg,
            )
            direct_metrics = evaluate_solution_against_truth(
                parsed=direct_parsed,
                truth_ecef=rover_truth_ecef,
                expected_epoch_count=expected_obs_epochs,
                pos_path=Path(direct_meta["pos_path"]),
                baseline_km=baseline_km,
                ionosphere_corrected=iono_corr,
            )

            # Baseline B: RTCM-mediated reconstructed base RINEX + RTCM-1005-decoded ARP ECEF
            rtcm_parsed, rtcm_meta = _execute_rnx2rtkp(
                rnx2rtkp_bin=rnx2rtkp_bin,
                run_dir=intermediate_dir / "positioning" / exp_key / "baseline_b_rtcm_mediated",
                strategy=strategy,
                pos_mode=pos_mode,
                rover_obs=staged_rover_obs,
                base_obs=conv_res.rinex_path,
                nav_path=staged_nav,
                base_ecef_m=decoded_base_ecef,
                start_ymd_hms=start_ymd_hms,
                end_ymd_hms=end_ymd_hms,
                elevation_mask_deg=config.elevation_mask_deg,
            )
            rtcm_metrics = evaluate_solution_against_truth(
                parsed=rtcm_parsed,
                truth_ecef=rover_truth_ecef,
                expected_epoch_count=expected_obs_epochs,
                pos_path=Path(rtcm_meta["pos_path"]),
                baseline_km=baseline_km,
                ionosphere_corrected=iono_corr,
            )

            comparison = compare_baselines_matched_epochs(
                direct_parsed=direct_parsed,
                rtcm_parsed=rtcm_parsed,
                truth_ecef=rover_truth_ecef,
            )

            # Strip absolute paths from stored execution metadata
            direct_meta_clean = {k: v for k, v in direct_meta.items() if k != "pos_path"}
            rtcm_meta_clean = {k: v for k, v in rtcm_meta.items() if k != "pos_path"}
            experiments[exp_key] = {
                "strategy": str(strategy),
                "positioning_mode": pos_mode,
                "baseline_a_direct_rinex": {
                    "execution": direct_meta_clean,
                    "metrics": direct_metrics,
                },
                "baseline_b_rtcm_mediated": {
                    "execution": rtcm_meta_clean,
                    "metrics": rtcm_metrics,
                },
                "matched_epoch_comparison": comparison,
            }

    completed_utc = _utc_now_iso()
    wall_duration_s = round(time.perf_counter() - t_wall0, 3)

    summary: dict[str, Any] = {
        "schema_version": "nlgcp.phase14d_rtcm_positioning_validation.v1",
        "validator_version": PHASE14D_VALIDATOR_VERSION,
        "run_id": run_id,
        "status": "COMPLETED",
        "operational_approved": False,
        "live_cors": False,
        "started_at_utc": started_utc,
        "completed_at_utc": completed_utc,
        "wall_duration_s": wall_duration_s,
        "config": config.to_record(sanitize_paths=True),
        "config_sha256": config.config_sha256(),
        "tool_provenance": {
            "rtklib_tag": tool_prov["rtklib_tag"],
            "rtklib_commit": tool_prov["rtklib_commit"],
            "rnx2rtkp_sha256": tool_prov["rnx2rtkp_sha256"],
            "rnx2rtkp_matches_pinned": tool_prov["rnx2rtkp_matches_pinned"],
            "convbin_sha256": tool_prov["convbin_sha256"],
        },
        "evaluation_pair": {
            "evaluation_id": pair.evaluation_id,
            "label": pair.label,
            "dataset_id": pair.dataset_id,
            "observation_date": pair.observation_date,
            "reference_frame": pair.reference_frame,
            "baseline_length_km": baseline_km,
            "base_station": {
                "station_id": base_meta.station_id,
                "ecef_xyz_m": list(base_meta.ecef_xyz_m),
                "coordinate_epoch": base_meta.coordinate_epoch,
                "classification": base_meta.classification,
                "receiver_type": base_meta.receiver_type,
                "antenna_type": base_meta.antenna_type,
                "antenna_delta_h_m": base_meta.antenna_delta_h_m,
                "truth_uncertainty": pair.base_truth_uncertainty.as_dict(),
                "qc": qc_base,
            },
            "rover_station": {
                "station_id": rover_meta.station_id,
                "ecef_xyz_m": list(rover_meta.ecef_xyz_m),
                "coordinate_epoch": rover_meta.coordinate_epoch,
                "classification": rover_meta.classification,
                "receiver_type": rover_meta.receiver_type,
                "antenna_type": rover_meta.antenna_type,
                "antenna_delta_h_m": rover_meta.antenna_delta_h_m,
                "truth_uncertainty": pair.rover_truth_uncertainty.as_dict(),
                "qc": qc_rover,
            },
            "raw_common_rinex_epochs": len(common_rinex_epochs),
        },
        "input_checksums": dict(sorted(input_checksums.items())),
        "rtcm_generation": {
            "started_at_utc": gen_started_utc,
            "completed_at_utc": gen_completed_utc,
            "duration_s": gen_duration_s,
            "stream_id": rtcm_bundle.artifact.stream_id,
            "mode": rtcm_bundle.artifact.mode,
            "classification": str(rtcm_bundle.classification),
            "operational_approved": rtcm_bundle.operational_approved,
            "rtcm_station_id": rtcm_bundle.rtcm_station_id,
            "frame_count": len(rtcm_bundle.frames),
            "bytes_generated": len(rtcm_bundle.stream_bytes),
            "stream_sha256": rtcm_bundle.stream_sha256,
            "first_epoch_utc": rtcm_bundle.first_epoch_utc,
            "last_epoch_utc": rtcm_bundle.last_epoch_utc,
            "integer_arc_offset_count": len(rtcm_bundle.integer_arc_offsets),
            "excluded_cells": rtcm_bundle.excluded_cells,
            "generated_rtcm_file": generated_rtcm_path.name,
        },
        "ntrip_delivery": ntrip_report,
        "rtcm_decoding": rtcm_decode_report,
        "observation_reconstruction": reconstruction_report,
        "positioning_experiments": experiments,
        "scientific_disclaimers": [
            "Historical archived Nigerian GNSS validation only; NOT live CORS.",
            "NTRIP transport measured on 127.0.0.1 loopback only; NOT WAN/internet performance.",
            "Commercial GNSS rover hardware remains BLOCKED_HARDWARE_ACCESS.",
            "Operational approval remains strictly FORBIDDEN.",
        ],
    }

    (rtcm_dir / "rtcm_decode_and_transport_report.json").write_text(
        json.dumps(
            {
                "rtcm_generation": summary["rtcm_generation"],
                "ntrip_delivery": ntrip_report,
                "rtcm_decoding": rtcm_decode_report,
                "observation_reconstruction": reconstruction_report,
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    (run_dir / "validation_summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return summary
