"""Phase 14C GNSS Processing & Correction-Generation Integration Pipeline.

Integrates verified raw historical GNSS observation and navigation archives
(2011-12-05 IGS08 and 2024-01-26 IGS20) into the existing NLGCP GNSS
processing, Phase 4 QC, pinned RTKLIB v2.4.2-p13, Phase 7 experimental VRS,
Phase 9 RTCM framing, Phase 11 RTCM 3.2 encoding/decoding, and Phase 12
loopback control-plane architecture without duplicating any existing engine.

Strict scientific and operational distinctions preserved throughout:
- ``HISTORICAL_REPLAY``: replaying previously generated ``.rtcm3`` archives (Phase 14B).
- ``GNSS_PROCESSING``: validating and processing raw RINEX observations + broadcast
  navigation products (Phase 14C).
- ``GENERATED_CORRECTIONS``: independently generating and cross-validating fresh
  RTCM 3.2 (``1005`` + ``1074``) correction frames directly from selected raw
  RINEX observations (Phase 14C; ``OutputClassification.RESEARCH_VALIDATION``).

Never modifies immutable raw GNSS archives. Operational approval remains
strictly ``FORBIDDEN`` (``operational_approved = False``).
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
import shutil
import subprocess
import threading
import time
import uuid
from collections import Counter, defaultdict, deque
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from nlgcp_atmospheric_model.observations import (
    GPS_L1_WAVELENGTH_M,
    GPS_L2_WAVELENGTH_M,
    StationDataset,
    read_rinex2_observations,
)
from nlgcp_atmospheric_model.satellite_geometry import (
    gps_datetime_to_tow,
    parse_gps_nav_auto,
)
from nlgcp_gnss_qc.classify import classify_session
from nlgcp_gnss_qc.dataset import CoordinateEligibility, NavigationProduct
from nlgcp_gnss_qc.models import SessionInput, overall_classification
from nlgcp_gnss_qc.profiles import load_profiles
from nlgcp_gnss_qc.rinex import RinexParseError, analyse_rinex2
from nlgcp_rtcm_generation.handoff import CorrectionStreamArtifact
from nlgcp_rtcm_generation.independent_decoder import (
    decode_with_convbin,
    locate_convbin,
)
from nlgcp_rtcm_generation.messages import (
    FINE_PSEUDORANGE_LIMIT_M,
    Msm4Cell,
    Msm4Message,
    MsmSystem,
    ReferenceStation1005,
)
from nlgcp_rtcm_generation.models import (
    GeneratedCorrectionFrame,
    GenerationStatus,
    OutputClassification,
)
from nlgcp_rtcm_generation.provenance import fingerprint
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_rtcm_replay.framing import encode_payload_frame, parse_stream
from nlgcp_rtcm_replay.models import CRCStatus
from nlgcp_single_base.conversion import convert_observation
from nlgcp_single_base.coordinates import EcefCoordinate
from nlgcp_single_base.models import ProcessingMode as RtklibPosMode
from nlgcp_single_base.models import StationCoordinate
from nlgcp_single_base.rtklib import (
    RECORDED_RTKLIB_COMMIT,
    RECORDED_RTKLIB_TAG,
    assert_recorded_rtklib,
    capture_rtklib_provenance,
    render_rtklib_config,
    rtklib_engine_id,
    run_rnx2rtkp,
)
from nlgcp_single_base.solution import SolutionQuality, parse_solution_pos
from nlgcp_vrs.experimental_vrs import (
    VrsMaturity,
    VrsOutcome,
    generate_experimental_vrs,
)
from nlgcp_vrs.rtcm_bridge import (
    GPS_SIGNAL_1C,
    GPS_SIGNAL_2P,
    MAX_FINE_PHASE_REBASE_M,
    IntegerArcOffset,
    encode_experimental_vrs_to_rtcm,
)

from nlgcp_correction_service import EXPERIMENTAL_VRS_MOUNTPOINT
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.events import (
    BoundedEventBus,
    build_decision_event,
    build_rtcm_generated_event,
    build_security_audit_event,
)
from nlgcp_correction_service.publisher import PublicationError

GNSS_PROCESSING_PIPELINE_VERSION = "phase14c-gnss-processing-v1.0"
GNSS_PROCESSING_CLASSIFICATION = "GNSS_PROCESSING"
GENERATED_CORRECTIONS_CLASSIFICATION = "GENERATED_CORRECTIONS"
GNSS_PROCESSING_SAFETY_NOTICE = (
    "HISTORICAL GNSS PROCESSING — RESEARCH VALIDATION ONLY (NOT LIVE CORS)"
)
MAX_P2_C1_SPREAD_M = FINE_PSEUDORANGE_LIMIT_M - 30.0
_REPO_ROOT = Path(__file__).resolve().parents[4]


class GnssProcessingError(RuntimeError):
    """Raised when a Phase 14C dataset, configuration, or processing gate fails closed."""


class ProcessingState(StrEnum):
    """Explicit lifecycle states exposed to the Operations Centre."""

    IDLE = "IDLE"
    VALIDATING_DATASET = "VALIDATING_DATASET"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CORRECTION_GENERATION_COMPLETED = "CORRECTION_GENERATION_COMPLETED"
    CORRECTION_GENERATION_FAILED = "CORRECTION_GENERATION_FAILED"


class GnssProcessingMode(StrEnum):
    """Supported reproducible Phase 14C processing workflows."""

    SINGLE_BASE_RTCM = "SINGLE_BASE_RTCM"
    EXPERIMENTAL_VRS_RTCM = "EXPERIMENTAL_VRS_RTCM"
    SINGLE_BASE_RTKLIB_ONLY = "SINGLE_BASE_RTKLIB_ONLY"


@dataclass(frozen=True, slots=True)
class RawStationFileSpec:
    """Read-only reference to one station's raw historical RINEX observation file."""

    station_id: str
    relative_obs_path: str
    compression: str  # "plain" | "hatanaka_z"
    rinex_version: str
    constellations: tuple[str, ...]
    truth_ready: bool
    compatibility_note: str


@dataclass(frozen=True, slots=True)
class RawGnssDatasetSpec:
    """Verified raw historical GNSS dataset catalogue entry (read-only)."""

    dataset_id: str
    label: str
    observation_date: str
    year: int
    doy: int
    reference_frame: str
    coordinate_epoch: str
    archive_dataset_id: str
    relative_nav_path: str
    nav_compression: str  # "plain" | "gzip" | "unix_z"
    nav_rinex_version: str
    catalogue_csv_relpath: str
    stations: tuple[RawStationFileSpec, ...]
    constellations_supported: tuple[str, ...]
    frequencies_supported: tuple[str, ...]
    default_reference_station: str
    default_secondary_station: str
    scientific_notice: str
    synthetic_data: bool = False

    def station_map(self) -> dict[str, RawStationFileSpec]:
        return {s.station_id.upper(): s for s in self.stations}

    def public_summary(self) -> dict[str, Any]:
        """Path-free public metadata safe for API/UI disclosure."""
        return {
            "dataset_id": self.dataset_id,
            "label": self.label,
            "observation_date": self.observation_date,
            "year": self.year,
            "doy": self.doy,
            "reference_frame": self.reference_frame,
            "coordinate_epoch": self.coordinate_epoch,
            "archive_dataset_id": self.archive_dataset_id,
            "nav_file_name": Path(self.relative_nav_path).name,
            "nav_rinex_version": self.nav_rinex_version,
            "constellations_supported": list(self.constellations_supported),
            "frequencies_supported": list(self.frequencies_supported),
            "default_reference_station": self.default_reference_station,
            "default_secondary_station": self.default_secondary_station,
            "stations": [
                {
                    "station_id": s.station_id,
                    "obs_file_name": Path(s.relative_obs_path).name,
                    "compression": s.compression,
                    "rinex_version": s.rinex_version,
                    "constellations": list(s.constellations),
                    "truth_ready": s.truth_ready,
                    "compatibility_note": s.compatibility_note,
                }
                for s in self.stations
            ],
            "scientific_notice": self.scientific_notice,
            "synthetic_data": self.synthetic_data,
        }


DEFAULT_RAW_GNSS_DATASETS: tuple[RawGnssDatasetSpec, ...] = (
    RawGnssDatasetSpec(
        dataset_id="2011-12-05_igs08_raw_nignet",
        label="2011-12-05 (IGS08, DOY 339) — Nigerian NIGNET Raw RINEX 2.11",
        observation_date="2011-12-05",
        year=2011,
        doy=339,
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        archive_dataset_id="NLGCP-DATA-2011-001",
        relative_nav_path=(
            "validation/southern-nignet/coordinate-navigation-recovery/"
            "run-20261123T163056Z/navigation-products/validated/brdc3390.11n.Z"
        ),
        nav_compression="unix_z",
        nav_rinex_version="2.10",
        catalogue_csv_relpath="docs/research/b04_station_coordinate_catalogue.csv",
        stations=(
            RawStationFileSpec(
                station_id="CGGT",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/cggt3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G", "R"),
                truth_ready=True,
                compatibility_note=(
                    "VERIFIED_IGS08_PPP_FLOAT; GPS L1/L2 (C1/P2/L1/L2) dual-freq; "
                    "GLONASS FCN absent from RINEX 2.11 header."
                ),
            ),
            RawStationFileSpec(
                station_id="OSGF",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/osgf3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G", "R"),
                truth_ready=True,
                compatibility_note=(
                    "VERIFIED_IGS08_PPP_FLOAT; interior target inside ABUZ-BKFP-CGGT-UNEC quad."
                ),
            ),
            RawStationFileSpec(
                station_id="ABUZ",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/abuz3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G", "R"),
                truth_ready=True,
                compatibility_note="VERIFIED_IGS08_PPP_FLOAT; northern quad reference.",
            ),
            RawStationFileSpec(
                station_id="BKFP",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/bkfp3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G", "R"),
                truth_ready=True,
                compatibility_note="VERIFIED_IGS08_PPP_FLOAT; western quad reference.",
            ),
            RawStationFileSpec(
                station_id="UNEC",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/unec3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G", "R"),
                truth_ready=True,
                compatibility_note="VERIFIED_IGS08_PPP_FLOAT; southern quad reference.",
            ),
            RawStationFileSpec(
                station_id="RUST",
                relative_obs_path="processed/b04-coordinate-verification/rinex_extracted/rust3390.11o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G",),
                truth_ready=False,
                compatibility_note=(
                    "UNVERIFIED: authentic Dec 2011 L2/P2=0% outage; excluded from "
                    "dual-frequency reference processing (fail-closed)."
                ),
            ),
        ),
        constellations_supported=("G",),
        frequencies_supported=("L1", "L2"),
        default_reference_station="CGGT",
        default_secondary_station="OSGF",
        scientific_notice=(
            "Authentic 2011-12-05 Nigerian NIGNET RINEX 2.11 archive (B-04 PRIDE PPP-AR "
            "IGS08 coordinates). GPS L1/L2 supported; GLONASS FCN absent from RINEX 2.11 "
            "headers; RUST excluded due to L2/P2 outage. Research validation only."
        ),
    ),
    RawGnssDatasetSpec(
        dataset_id="2024-01-26_igs20_raw_nignet",
        label="2024-01-26 (IGS20, DOY 026) — Nigerian NIGNET Raw RINEX 2.11 (Hatanaka)",
        observation_date="2024-01-26",
        year=2024,
        doy=26,
        reference_frame="IGS20",
        coordinate_epoch="2024.070",
        archive_dataset_id="NLGCP-DATA-2024-001",
        relative_nav_path="external-products/brdc/2024/BRDC00IGS_R_20240260000_01D_MN.rnx.gz",
        nav_compression="gzip",
        nav_rinex_version="3.04",
        catalogue_csv_relpath="docs/research/igs20_2024_station_coordinate_catalogue.csv",
        stations=(
            RawStationFileSpec(
                station_id="EKAK00NGA",
                relative_obs_path="raw/nignet/2024/EKAK00NGA/026/observation/EKAK0260.24D.Z",
                compression="hatanaka_z",
                rinex_version="2.11",
                constellations=("G", "R", "E"),
                truth_ready=True,
                compatibility_note=(
                    "VERIFIED_IGS20_PPP_AR; raw Hatanaka *.24D.Z staged read-only via CRX2RNX; "
                    "nearest anchor to PHRI00NGA (105.553 km)."
                ),
            ),
            RawStationFileSpec(
                station_id="ABFC00NGA",
                relative_obs_path="raw/nignet/2024/ABFC00NGA/026/observation/ABFC0260.24D.Z",
                compression="hatanaka_z",
                rinex_version="2.11",
                constellations=("G", "R", "E"),
                truth_ready=True,
                compatibility_note=(
                    "VERIFIED_IGS20_PPP_AR; Abuja monument (6.44 mm from 2011 OSGF)."
                ),
            ),
            RawStationFileSpec(
                station_id="MGBO00NGA",
                relative_obs_path="raw/nignet/2024/MGBO00NGA/026/observation/MGBO0260.24D.Z",
                compression="hatanaka_z",
                rinex_version="2.11",
                constellations=("G", "R", "E"),
                truth_ready=True,
                compatibility_note="VERIFIED_IGS20_PPP_AR; northeastern reference station.",
            ),
            RawStationFileSpec(
                station_id="PHRI00NGA",
                relative_obs_path="raw/nignet/2024/PHRI00NGA/026/observation/PHRI0260.24D.Z",
                compression="hatanaka_z",
                rinex_version="2.11",
                constellations=("G", "R", "E"),
                truth_ready=True,
                compatibility_note=(
                    "VERIFIED_IGS20_PPP_AR; lies OUTSIDE 3-station ABFC-EKAK-MGBO hull "
                    "(operational VRS blocked; single-base baseline valid)."
                ),
            ),
        ),
        constellations_supported=("G",),
        frequencies_supported=("L1", "L2"),
        default_reference_station="EKAK00NGA",
        default_secondary_station="PHRI00NGA",
        scientific_notice=(
            "Authentic 2024-01-26 Nigerian NIGNET raw Hatanaka RINEX 2.11 archive "
            "(PRIDE PPP-AR IGS20 coordinates, uniform DELTA H=0.1710 m). PHRI00NGA lies "
            "outside the 3-station hull; operational VRS remains blocked."
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class VerifiedStationMeta:
    """Verified station coordinate and equipment provenance loaded from repo CSVs."""

    station_id: str
    reference_frame: str
    coordinate_epoch: str
    ecef_xyz_m: tuple[float, float, float]
    classification: str
    truth_ready: bool
    antenna_type: str
    receiver_type: str
    antenna_delta_h_m: float | None
    catalogue_sha256: str


@dataclass(frozen=True, slots=True)
class GnssProcessingConfig:
    """Explicit, reproducible processing configuration recorded for every run."""

    dataset_id: str
    processing_mode: GnssProcessingMode = GnssProcessingMode.SINGLE_BASE_RTCM
    reference_station_id: str | None = None
    secondary_station_id: str | None = None
    reference_network_stations: tuple[str, ...] = ()
    rtklib_mode: str = "static"  # "static" | "kinematic"
    constellations: tuple[str, ...] = ("G",)
    frequencies: str = "l1+l2"
    elevation_mask_deg: float = 15.0
    start_utc: str | None = None
    end_utc: str | None = None
    max_epochs: int | None = 60
    epoch_stride: int = 1
    rtcm_station_id: int = 1001
    run_rtklib_baseline: bool = False
    require_interior_hull: bool = True
    publish_to_caster: bool = False
    mountpoint: str = EXPERIMENTAL_VRS_MOUNTPOINT
    output_dir: str = ""

    def validate(self) -> None:
        if not self.dataset_id.strip():
            raise GnssProcessingError("dataset_id is required")
        if self.rtklib_mode not in ("static", "kinematic"):
            raise GnssProcessingError(
                f"rtklib_mode must be 'static' or 'kinematic', got {self.rtklib_mode!r}"
            )
        if not self.constellations or any(c not in ("G", "R", "E") for c in self.constellations):
            raise GnssProcessingError(
                f"unsupported constellation set: {self.constellations!r}"
            )
        if "G" not in self.constellations:
            raise GnssProcessingError(
                "GPS ('G') must be enabled; non-GPS-only RTCM MSM4 generation is unsupported"
            )
        if self.frequencies not in ("l1", "l1+l2"):
            raise GnssProcessingError(f"unsupported frequencies: {self.frequencies!r}")
        if not (0.0 <= self.elevation_mask_deg <= 45.0):
            raise GnssProcessingError(
                f"elevation_mask_deg must lie in [0, 45], got {self.elevation_mask_deg}"
            )
        if self.epoch_stride < 1:
            raise GnssProcessingError(f"epoch_stride must be >= 1, got {self.epoch_stride}")
        if self.max_epochs is not None and self.max_epochs < 1:
            raise GnssProcessingError(f"max_epochs must be >= 1, got {self.max_epochs}")
        if not (0 <= self.rtcm_station_id <= 4095):
            raise GnssProcessingError(
                f"rtcm_station_id must lie in [0, 4095], got {self.rtcm_station_id}"
            )
        if not self.output_dir.strip():
            raise GnssProcessingError("explicit isolated output_dir is required")

    def to_record(self, *, sanitize_paths: bool = False) -> dict[str, Any]:
        return {
            "dataset_id": self.dataset_id,
            "processing_mode": str(self.processing_mode),
            "reference_station_id": self.reference_station_id,
            "secondary_station_id": self.secondary_station_id,
            "reference_network_stations": list(self.reference_network_stations),
            "rtklib_mode": self.rtklib_mode,
            "constellations": list(self.constellations),
            "frequencies": self.frequencies,
            "elevation_mask_deg": self.elevation_mask_deg,
            "start_utc": self.start_utc,
            "end_utc": self.end_utc,
            "max_epochs": self.max_epochs,
            "epoch_stride": self.epoch_stride,
            "rtcm_station_id": self.rtcm_station_id,
            "run_rtklib_baseline": self.run_rtklib_baseline,
            "require_interior_hull": self.require_interior_hull,
            "publish_to_caster": self.publish_to_caster,
            "mountpoint": self.mountpoint,
            "output_dir": Path(self.output_dir).name if sanitize_paths else self.output_dir,
        }

    def config_sha256(self) -> str:
        payload = self.to_record(sanitize_paths=True)
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()


@dataclass(frozen=True, slots=True)
class GeneratedSingleBaseRtcmBundle:
    """Freshly generated RTCM 3.2 (1005 + 1074) stream from a verified physical station."""

    run_id: str
    station_id: str
    rtcm_station_id: int
    classification: OutputClassification
    operational_approved: bool
    frames: tuple[GeneratedCorrectionFrame, ...]
    artifact: CorrectionStreamArtifact
    stream_bytes: bytes
    stream_sha256: str
    first_epoch_utc: str
    last_epoch_utc: str
    integer_arc_offsets: tuple[IntegerArcOffset, ...]
    excluded_cells: dict[str, int] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sanitized_cnr(value: float | None) -> float:
    if value is None or value < 0.0:
        return 0.0
    return min(63.0, value)


def _assert_safe_output_dir(output_dir: Path, data_root: Path) -> Path:
    """Refuse writing outputs inside immutable raw/incoming/external-product directories."""
    resolved = output_dir.resolve()
    forbidden_roots = [
        (data_root / "raw").resolve(),
        (data_root / "incoming").resolve(),
        (data_root / "external-products").resolve(),
        (_REPO_ROOT / "data" / "raw").resolve(),
    ]
    for root in forbidden_roots:
        if resolved == root or root in resolved.parents:
            raise GnssProcessingError(
                f"refusing to write processing outputs inside protected archive boundary: "
                f"{root.name}"
            )
    return resolved


def load_verified_catalogue_station(
    catalogue_path: Path,
    station_id: str,
    *,
    reference_frame: str,
) -> VerifiedStationMeta:
    """Load one verified station coordinate record from a repository CSV catalogue."""
    if not catalogue_path.is_file():
        raise GnssProcessingError(f"coordinate catalogue missing: {catalogue_path.name}")
    cat_sha = _sha256_file(catalogue_path)
    target = station_id.strip().upper()
    with catalogue_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            row_id = (row.get("station_id") or "").strip().upper()
            row_frame = (row.get("native_frame") or "").strip().upper()
            if row_id != target:
                continue
            if reference_frame and row_frame != reference_frame.upper():
                continue
            truth_ready = (row.get("truth_ready") or "").strip().lower() == "true"
            x_s = (row.get("x_m") or "").strip()
            y_s = (row.get("y_m") or "").strip()
            z_s = (row.get("z_m") or "").strip()
            if not (x_s and y_s and z_s):
                raise GnssProcessingError(
                    f"station {target!r} has missing ECEF coordinates in {catalogue_path.name}"
                )
            delta_h_s = (row.get("antenna_delta_h_m") or "").strip()
            return VerifiedStationMeta(
                station_id=target,
                reference_frame=row_frame or reference_frame,
                coordinate_epoch=(row.get("coordinate_epoch") or "").strip(),
                ecef_xyz_m=(float(x_s), float(y_s), float(z_s)),
                classification=(row.get("classification") or "UNVERIFIED").strip(),
                truth_ready=truth_ready,
                antenna_type=(row.get("antenna_type") or "UNKNOWN").strip(),
                receiver_type=(row.get("receiver_type") or "UNKNOWN").strip(),
                antenna_delta_h_m=float(delta_h_s) if delta_h_s else None,
                catalogue_sha256=cat_sha,
            )
    raise GnssProcessingError(
        f"station {target!r} ({reference_frame}) not found in {catalogue_path.name}"
    )


def _stage_observation_file(
    source_path: Path,
    compression: str,
    intermediate_dir: Path,
) -> tuple[Path, str, str]:
    """Stage one raw RINEX observation file read-only into ``intermediate_dir``.

    Returns ``(staged_plain_rinex_path, raw_source_sha256, staged_sha256)``.
    """
    if not source_path.is_file():
        raise GnssProcessingError(f"raw observation file unavailable: {source_path.name}")
    raw_sha = _sha256_file(source_path)
    if compression == "plain":
        return source_path, raw_sha, raw_sha
    if compression == "hatanaka_z":
        conv = convert_observation(source_path, intermediate_dir / "rinex", force=False)
        return conv.converted_path, conv.source_sha256, conv.converted_sha256
    raise GnssProcessingError(f"unsupported observation compression: {compression!r}")


def _stage_navigation_file(
    source_path: Path,
    compression: str,
    intermediate_dir: Path,
) -> tuple[Path, str, str]:
    """Stage one raw broadcast navigation file read-only into ``intermediate_dir``."""
    if not source_path.is_file():
        raise GnssProcessingError(f"raw navigation file unavailable: {source_path.name}")
    raw_sha = _sha256_file(source_path)
    nav_dir = intermediate_dir / "nav"
    nav_dir.mkdir(parents=True, exist_ok=True)
    if compression == "plain":
        return source_path, raw_sha, raw_sha
    if compression == "gzip":
        out_name = (
            source_path.name[:-3] if source_path.name.endswith(".gz") else f"{source_path.name}.rnx"
        )
        out_path = nav_dir / out_name
        with gzip.open(source_path, "rb") as src, out_path.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        return out_path, raw_sha, _sha256_file(out_path)
    if compression == "unix_z":
        out_name = (
            source_path.name[:-2] if source_path.name.endswith(".Z") else f"{source_path.name}.nav"
        )
        out_path = nav_dir / out_name
        uncompress = shutil.which("uncompress")
        if uncompress is None:
            raise GnssProcessingError("uncompress utility unavailable for .Z navigation file")
        proc = subprocess.run(
            [uncompress, "-c", str(source_path)],
            check=False,
            capture_output=True,
            timeout=30,
        )
        if proc.returncode != 0 or not proc.stdout:
            raise GnssProcessingError(
                f"failed to decompress navigation archive {source_path.name} (rc={proc.returncode})"
            )
        out_path.write_bytes(proc.stdout)
        return out_path, raw_sha, _sha256_file(out_path)
    raise GnssProcessingError(f"unsupported navigation compression: {compression!r}")


def _filter_epochs(
    epochs: Sequence[str],
    *,
    start_utc: str | None,
    end_utc: str | None,
    max_epochs: int | None,
) -> list[str]:
    start_dt = (
        datetime.fromisoformat(start_utc.replace("Z", "+00:00"))
        if start_utc
        else None
    )
    end_dt = (
        datetime.fromisoformat(end_utc.replace("Z", "+00:00"))
        if end_utc
        else None
    )
    selected: list[str] = []
    for ep_iso in epochs:
        dt = datetime.fromisoformat(ep_iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        if start_dt is not None and dt < start_dt:
            continue
        if end_dt is not None and dt > end_dt:
            continue
        selected.append(ep_iso)
    if max_epochs is not None and max_epochs > 0:
        selected = selected[:max_epochs]
    return selected


def _wrap_generated_frame(
    *,
    payload: bytes,
    message_family: str,
    message_number: int,
    request_fp: str,
) -> GeneratedCorrectionFrame:
    raw = encode_payload_frame(payload)
    crc_hex = raw[-3:].hex()
    return GeneratedCorrectionFrame(
        message_family=message_family,
        message_number=message_number,
        payload_length=len(payload),
        frame_length=len(raw),
        crc_hex=crc_hex,
        frame_sha256=hashlib.sha256(raw).hexdigest(),
        raw_bytes=raw,
        request_fingerprint=request_fp,
        encoder_version=f"{GNSS_PROCESSING_PIPELINE_VERSION}+phase11-messages",
        input_status="AUTHENTIC_HISTORICAL_RAW_RINEX",
        classification=OutputClassification.RESEARCH_VALIDATION,
        scientific_status="GENERATED_FROM_RAW_HISTORICAL_RINEX_NOT_OPERATIONAL",
    )


def encode_single_base_rinex_to_rtcm(
    *,
    run_id: str,
    station_dataset: StationDataset,
    station_meta: VerifiedStationMeta,
    rtcm_station_id: int = 1001,
    start_utc: str | None = None,
    end_utc: str | None = None,
    max_epochs: int | None = 60,
    effective_interval_s: float = 30.0,
) -> GeneratedSingleBaseRtcmBundle:
    """Independently encode raw dual-frequency GPS RINEX observations into RTCM 3.2.

    Reuses Phase 11 ``ReferenceStation1005``, ``Msm4Message``, ``Msm4Cell`` and
    Phase 9 ``encode_payload_frame``/``crc24q`` (zero duplicate RTCM encoders).
    Sets ``reference_station_indicator=False`` to truthfully mark a physical
    reference station ARP (as opposed to ``True`` for a virtual station).
    """
    if not station_meta.truth_ready:
        raise GnssProcessingError(
            f"refusing RTCM generation from unverified station {station_meta.station_id!r} "
            f"({station_meta.classification})"
        )
    if not 0 <= rtcm_station_id <= 4095:
        raise GnssProcessingError(f"rtcm_station_id {rtcm_station_id} outside [0, 4095]")

    epochs = _filter_epochs(
        station_dataset.epochs,
        start_utc=start_utc,
        end_utc=end_utc,
        max_epochs=max_epochs,
    )
    if not epochs:
        raise GnssProcessingError(
            f"no RINEX observation epochs matched window for station {station_meta.station_id!r}"
        )

    prov_payload: dict[str, Any] = {
        "pipeline_version": GNSS_PROCESSING_PIPELINE_VERSION,
        "run_id": run_id,
        "station_id": station_meta.station_id,
        "rtcm_station_id": rtcm_station_id,
        "reference_frame": station_meta.reference_frame,
        "coordinate_epoch": station_meta.coordinate_epoch,
        "coordinate_classification": station_meta.classification,
        "ecef_xyz_m": list(station_meta.ecef_xyz_m),
        "epochs_requested": len(epochs),
        "generation_mode": "SINGLE_BASE_RESEARCH_GENERATED",
        "operational_approved": False,
    }
    req_fp = fingerprint(prov_payload)

    # RTCM 1005: reference_station_indicator=False accurately flags a physical station ARP.
    msg_1005 = ReferenceStation1005(
        station_id=rtcm_station_id,
        itrf_realization_year=0,
        gps_indicator=True,
        glonass_indicator=False,
        galileo_indicator=False,
        reference_station_indicator=False,
        ecef_x_m=station_meta.ecef_xyz_m[0],
        ecef_y_m=station_meta.ecef_xyz_m[1],
        ecef_z_m=station_meta.ecef_xyz_m[2],
        oscillator_indicator=True,
        quarter_cycle_indicator=0,
    )
    frames: list[GeneratedCorrectionFrame] = [
        _wrap_generated_frame(
            payload=msg_1005.encode(),
            message_family="REFERENCE_STATION_1005",
            message_number=1005,
            request_fp=req_fp,
        )
    ]

    arc_state: dict[tuple[str, str], tuple[int, datetime, float]] = {}
    arc_records: list[IntegerArcOffset] = []
    excluded: dict[str, int] = defaultdict(int)
    encoded_epochs: list[str] = []

    for ep_iso in epochs:
        sat_map = station_dataset.data.get(ep_iso, {})
        moment = datetime.fromisoformat(ep_iso)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        _week, tow_s = gps_datetime_to_tow(moment)
        epoch_ms = int(round(tow_s * 1000.0)) % 604_800_000
        cells: list[Msm4Cell] = []

        for sat_id in sorted(sat_map):
            if not sat_id.startswith("G"):
                excluded["non_gps_skipped"] += 1
                continue
            try:
                prn = int(sat_id[1:])
            except ValueError:
                excluded["invalid_prn_skipped"] += 1
                continue
            obs = sat_map[sat_id]
            c1_m = obs.values.get("C1")
            p2_m = (
                obs.values.get("P2")
                if obs.values.get("P2") is not None
                else obs.values.get("C2")
            )
            l1_cyc = obs.values.get("L1")
            l2_cyc = obs.values.get("L2")
            if c1_m is None or p2_m is None or l1_cyc is None or l2_cyc is None:
                excluded["incomplete_dual_freq_skipped"] += 1
                continue
            if abs(p2_m - c1_m) > MAX_P2_C1_SPREAD_M:
                excluded["p2_c1_fine_range_exceeded"] += 1
                continue

            s1_dbhz = obs.values.get("S1")
            s2_dbhz = obs.values.get("S2")
            l1_lli = obs.lli.get("L1") or 0
            l2_lli = obs.lli.get("L2") or 0

            aligned: list[tuple[int, float, float, float, float]] = []
            for sig_code, sig_id, pr_m, phase_cyc, wl_m, lli, cnr in (
                ("1C", GPS_SIGNAL_1C, c1_m, l1_cyc, GPS_L1_WAVELENGTH_M, l1_lli, s1_dbhz),
                ("2P", GPS_SIGNAL_2P, p2_m, l2_cyc, GPS_L2_WAVELENGTH_M, l2_lli, s2_dbhz),
            ):
                key = (sat_id, sig_code)
                prev = arc_state.get(key)
                slip = bool(lli & 1)
                if prev is not None and not slip:
                    delta_n, prev_dt, prev_lock = prev
                    dt_s = (moment - prev_dt).total_seconds()
                    if 0.0 < dt_s <= max(effective_interval_s * 2.5, 90.0):
                        phase_m = (phase_cyc + delta_n) * wl_m
                        if abs(phase_m - c1_m) <= MAX_FINE_PHASE_REBASE_M:
                            lock_s = prev_lock + dt_s
                            arc_state[key] = (delta_n, moment, lock_s)
                            aligned.append((sig_id, pr_m, phase_m, lock_s, _sanitized_cnr(cnr)))
                            continue
                delta_n = round((pr_m - phase_cyc * wl_m) / wl_m)
                phase_m = (phase_cyc + delta_n) * wl_m
                arc_state[key] = (delta_n, moment, 0.0)
                arc_records.append(
                    IntegerArcOffset(
                        satellite_id=sat_id,
                        signal_code=sig_code,
                        arc_start_epoch=ep_iso,
                        delta_cycles=delta_n,
                    )
                )
                aligned.append((sig_id, pr_m, phase_m, 0.0, _sanitized_cnr(cnr)))

            for sig_id, pr_m, phase_m, lock_s, cnr_val in aligned:
                cells.append(
                    Msm4Cell(
                        satellite_id=prn,
                        signal_id=sig_id,
                        pseudorange_m=pr_m,
                        phase_range_m=phase_m,
                        lock_time_s=lock_s,
                        half_cycle_ambiguity=False,
                        cnr_dbhz=cnr_val,
                    )
                )

        if not cells:
            excluded["empty_epoch_skipped"] += 1
            continue
        msg_1074 = Msm4Message(
            system=MsmSystem.GPS,
            station_id=rtcm_station_id,
            epoch=epoch_ms,
            multiple_message=False,
            iod=0,
            clock_steering=0,
            external_clock=0,
            smoothing=False,
            smoothing_interval=0,
            cells=tuple(cells),
        )
        frames.append(
            _wrap_generated_frame(
                payload=msg_1074.encode(),
                message_family="MSM4_GPS_1074",
                message_number=1074,
                request_fp=req_fp,
            )
        )
        encoded_epochs.append(moment.isoformat().replace("+00:00", "Z"))

    if len(frames) < 2:
        raise GnssProcessingError(
            f"no GPS dual-frequency RINEX epochs survived RTCM 1074 encoding for "
            f"{station_meta.station_id!r}"
        )

    stream_bytes = b"".join(f.raw_bytes for f in frames)
    stream_sha = hashlib.sha256(stream_bytes).hexdigest()
    prov_payload["frame_count"] = len(frames)
    prov_payload["epochs_encoded"] = len(encoded_epochs)
    prov_payload["stream_sha256"] = stream_sha
    prov_payload["integer_arc_offset_count"] = len(arc_records)
    prov_fp = fingerprint(prov_payload)

    artifact = CorrectionStreamArtifact(
        schema_version="nlgcp.correction_stream.v1",
        stream_id=f"gen-sb-{station_meta.station_id.lower()}-{stream_sha[:12]}",
        decision_id=f"phase14c-single-base-{run_id}",
        mode="SINGLE_BASE_RESEARCH_GENERATED",
        station_id=station_meta.station_id,
        virtual_station_id=None,
        message_families=("REFERENCE_STATION_1005", "MSM4_GPS_1074"),
        generation_status=str(GenerationStatus.ENCODED),
        frame_source=f"phase14c:{GNSS_PROCESSING_PIPELINE_VERSION}",
        validity_start=encoded_epochs[0],
        validity_end=encoded_epochs[-1],
        classification=str(OutputClassification.RESEARCH_VALIDATION),
        provenance_fingerprint=prov_fp,
    )
    return GeneratedSingleBaseRtcmBundle(
        run_id=run_id,
        station_id=station_meta.station_id,
        rtcm_station_id=rtcm_station_id,
        classification=OutputClassification.RESEARCH_VALIDATION,
        operational_approved=False,
        frames=tuple(frames),
        artifact=artifact,
        stream_bytes=stream_bytes,
        stream_sha256=stream_sha,
        first_epoch_utc=encoded_epochs[0],
        last_epoch_utc=encoded_epochs[-1],
        integer_arc_offsets=tuple(arc_records),
        excluded_cells=dict(sorted(excluded.items())),
        provenance=prov_payload,
    )


def validate_generated_rtcm_stream(
    stream_bytes: bytes,
    *,
    expected_ecef_m: tuple[float, float, float],
    expected_ref_station_ind: bool,
    run_convbin: bool = True,
) -> dict[str, Any]:
    """Validate generated RTCM 3.2 bytes across independent decoders & framers."""
    # 1. Phase 9 framing & CRC-24Q
    parsed = parse_stream(stream_bytes)
    corrupt_count = sum(1 for f in parsed.frames if f.record.crc_status != CRCStatus.PASS)
    msg_counts: Counter[str] = Counter(
        str(f.record.message_number) for f in parsed.frames if f.record.message_number is not None
    )
    phase9_ok = corrupt_count == 0 and len(parsed.frames) >= 2 and len(parsed.findings) == 0

    # 2. Clean-room independent RTCM 10403.3 specification decoder
    spec = decode_rtcm_stream_independent_spec(stream_bytes)
    spec_summary = spec["summary"]
    arp_frame = next(
        (f for f in spec["frames"] if f.get("message_number") in (1005, 1006)),
        None,
    )
    arp_err_m: float | None = None
    ref_ind_match = False
    if (
        arp_frame is not None
        and arp_frame.get("decoded")
        and isinstance(arp_frame.get("fields"), dict)
    ):
        dec = arp_frame["fields"]
        arp_err_m = round(
            math.dist(
                expected_ecef_m,
                (float(dec["ecef_x_m"]), float(dec["ecef_y_m"]), float(dec["ecef_z_m"])),
            ),
            6,
        )
        ref_ind_match = bool(dec.get("reference_station_indicator")) == expected_ref_station_ind

    spec_ok = (
        int(spec_summary.get("crc_fail_count", 1)) == 0
        and int(spec_summary.get("frame_count", 0)) == len(parsed.frames)
        and int(spec_summary.get("decoded_count", 0)) == len(parsed.frames)
        and arp_err_m is not None
        and arp_err_m < 0.001
        and ref_ind_match
    )

    # 3. Unmodified RTKLIB convbin round-trip decode (if installed)
    convbin_report: dict[str, Any]
    convbin_ok = True
    if run_convbin:
        try:
            conv_bin = locate_convbin()
            conv_res = decode_with_convbin(stream_bytes, binary=conv_bin)
            expected_1074 = int(msg_counts.get("1074", 0))
            convbin_ok = conv_res.returncode == 0 and len(conv_res.epochs) == expected_1074
            convbin_report = {
                "executed": True,
                "passed": convbin_ok,
                "returncode": conv_res.returncode,
                "decoded_epochs": len(conv_res.epochs),
                "expected_1074_frames": expected_1074,
                "sys_obs_types": dict(conv_res.sys_obs_types),
            }
        except FileNotFoundError:
            convbin_report = {
                "executed": False,
                "passed": False,
                "reason": "convbin binary not found on PATH",
            }
    else:
        convbin_report = {"executed": False, "passed": True, "reason": "skipped by caller"}

    all_passed = phase9_ok and spec_ok and (convbin_ok if convbin_report["executed"] else True)
    return {
        "passed": all_passed,
        "stream_sha256": hashlib.sha256(stream_bytes).hexdigest(),
        "stream_bytes_len": len(stream_bytes),
        "total_frames": len(parsed.frames),
        "message_type_counts": dict(sorted(msg_counts.items())),
        "phase9_framing": {
            "passed": phase9_ok,
            "corrupt_frames": corrupt_count,
            "findings_count": len(parsed.findings),
        },
        "spec_decoder": {
            "passed": spec_ok,
            "total_frames": spec_summary.get("frame_count", 0),
            "decoded_count": spec_summary.get("decoded_count", 0),
            "crc_fail": spec_summary.get("crc_fail_count", 0),
            "arp_ecef_error_m": arp_err_m,
            "reference_station_indicator_match": ref_ind_match,
        },
        "rtklib_convbin": convbin_report,
        "commercial_rover_hardware": "BLOCKED_HARDWARE_ACCESS",
    }


def _run_phase4_qc(
    *,
    station_id: str,
    staged_obs_path: Path,
    year: int,
    doy: int,
    observation_date: str,
    staged_nav_path: Path,
    station_meta: VerifiedStationMeta,
) -> dict[str, Any]:
    """Run existing Phase 4 QC (``nlgcp_gnss_qc``) on a staged RINEX observation file."""
    obs_sha = _sha256_file(staged_obs_path)
    nav_sha = _sha256_file(staged_nav_path)
    with staged_obs_path.open("r", encoding="ascii", errors="replace") as fh:
        analysis = analyse_rinex2(fh, year=year, day_of_year=doy)
    profiles = load_profiles()
    qc_profile = profiles["single_base_rtk"]
    sess = SessionInput(
        station_id=station_id,
        year=year,
        day_of_year=doy,
        relative_path=staged_obs_path.name,
        source_relative_path=staged_obs_path.name,
        sha256=obs_sha,
        size_bytes=staged_obs_path.stat().st_size,
    )
    nav_prod = NavigationProduct(
        product_type="BRDC",
        source="IGS/BKG",
        relative_path=staged_nav_path.name,
        coverage_start=f"{observation_date}T00:00:00Z",
        coverage_end=f"{observation_date}T23:59:59Z",
        sha256=nav_sha,
        size_bytes=staged_nav_path.stat().st_size,
        acquisition_provenance="Authentic historical archived BRDC",
    )
    coord_el = CoordinateEligibility(
        station_id=station_id,
        scientifically_valid=station_meta.truth_ready,
        reference_frame=station_meta.reference_frame,
        coordinate_epoch=observation_date,
        source_path="verified_catalogue",
        source_sha256=station_meta.catalogue_sha256,
    )
    findings = classify_session(
        sess,
        analysis,
        qc_profile,
        identity_status="CANONICAL_MATCH",
        source_path=staged_obs_path,
        observed_sha256=obs_sha,
        navigation=nav_prod,
        coordinate=coord_el,
    )
    verdict = str(overall_classification(findings))
    return {
        "station_id": station_id,
        "qc_profile": "single_base_rtk",
        "classification": verdict,
        "rinex_version": analysis.header.rinex_version,
        "marker_name": analysis.header.marker_name,
        "receiver_type": analysis.header.receiver_type,
        "antenna_type": analysis.header.antenna_type,
        "epochs_observed": analysis.epochs_observed,
        "availability_percent": round(float(analysis.availability_percent or 0.0), 2),
        "gaps_count": len(analysis.gaps),
        "cycle_slip_indicators": analysis.potential_cycle_slip_indicators,
        "satellites_median": round(float(analysis.satellites_median or 0.0), 2),
        "observation_types": list(analysis.header.observation_types),
        "finding_codes": [f.finding_code for f in findings],
    }


def _run_rtklib_single_base_diagnostic(
    *,
    run_dir: Path,
    base_obs: Path,
    rover_obs: Path,
    nav_path: Path,
    base_meta: VerifiedStationMeta,
    config: GnssProcessingConfig,
    start_time_utc: str,
    end_time_utc: str,
) -> dict[str, Any]:
    """Run pinned RTKLIB v2.4.2-p13 ``rnx2rtkp`` via existing Phase 3 helpers."""
    prov = capture_rtklib_provenance("rnx2rtkp")
    assert_recorded_rtklib(prov)

    rtk_dir = run_dir / "intermediate" / "rtklib"
    rtk_dir.mkdir(parents=True, exist_ok=True)
    base_coord = StationCoordinate(
        reference_frame=base_meta.reference_frame,
        coordinate_epoch=base_meta.coordinate_epoch,
        ecef=EcefCoordinate(*base_meta.ecef_xyz_m),
        provenance=base_meta.classification,
    )
    pos_mode = (
        RtklibPosMode.STATIC if config.rtklib_mode == "static" else RtklibPosMode.KINEMATIC
    )
    cfg_text = render_rtklib_config(
        pos_mode,
        base_coord,
        navsys="1",
        frequency=config.frequencies,
        elevation_mask_deg=config.elevation_mask_deg,
    )
    cfg_path = rtk_dir / "rtklib.conf"
    cfg_path.write_text(cfg_text, encoding="utf-8")
    pos_path = rtk_dir / "solution.pos"
    stdout_path = rtk_dir / "rnx2rtkp.stdout.log"
    stderr_path = rtk_dir / "rnx2rtkp.stderr.log"

    exec_rec = run_rnx2rtkp(
        prov,
        cfg_path,
        rover_obs,
        base_obs,
        [nav_path],
        pos_path,
        stdout_path,
        stderr_path,
        start_time_utc,
        end_time_utc,
        base_coord,
        timeout_seconds=120.0,
    )
    parsed = parse_solution_pos(pos_path) if pos_path.is_file() else None
    quality_counts: Counter[str] = Counter()
    if parsed is not None:
        for ep in parsed.epochs:
            quality_counts[str(ep.quality)] += 1
    return {
        "executed": True,
        "engine_id": rtklib_engine_id(prov),
        "engine_name": "RTKLIB rnx2rtkp",
        "engine_tag": RECORDED_RTKLIB_TAG,
        "engine_commit": RECORDED_RTKLIB_COMMIT,
        "binary_sha256": prov.binary_sha256,
        "matches_recorded_binary": prov.matches_recorded_phase1_binary,
        "return_code": exec_rec.return_code,
        "duration_s": round(exec_rec.duration_seconds, 3),
        "config_file": cfg_path.name,
        "config_sha256": _sha256_file(cfg_path),
        "solution_file": pos_path.name if pos_path.is_file() else None,
        "solution_sha256": _sha256_file(pos_path) if pos_path.is_file() else None,
        "epochs_solved": len(parsed.epochs) if parsed is not None else 0,
        "quality_counts": dict(sorted(quality_counts.items())),
        "fix_epochs": int(quality_counts.get(str(SolutionQuality.FIX), 0)),
        "float_epochs": int(quality_counts.get(str(SolutionQuality.FLOAT), 0)),
        "single_epochs": int(quality_counts.get(str(SolutionQuality.SINGLE), 0)),
        "scientific_note": (
            "Diagnostic baseline execution only; operational RTK accuracy is NOT claimed."
        ),
    }


class GnssProcessingManager:
    """Thread-safe orchestrator for reproducible Phase 14C GNSS processing runs.

    Integrates cleanly with the existing ``BoundedEventBus``, ``LocalNtripCaster``,
    and ``apps/api`` ``control_plane_state`` without creating duplicate casters,
    publishers, or unauthenticated remote control endpoints.
    """

    def __init__(
        self,
        *,
        data_root: Path,
        repo_root: Path = _REPO_ROOT,
        caster: LocalNtripCaster | None = None,
        event_bus: BoundedEventBus | None = None,
        datasets: tuple[RawGnssDatasetSpec, ...] = DEFAULT_RAW_GNSS_DATASETS,
        max_retained_runs: int = 20,
    ) -> None:
        self._data_root = data_root
        self._repo_root = repo_root
        self._caster = caster
        self._event_bus = event_bus
        self._datasets: dict[str, RawGnssDatasetSpec] = {d.dataset_id: d for d in datasets}
        self._lock = threading.Lock()
        self._state: ProcessingState = ProcessingState.IDLE
        self._active_run_id: str | None = None
        self._runs: deque[dict[str, Any]] = deque(maxlen=max(1, max_retained_runs))
        self._warnings: deque[dict[str, str]] = deque(maxlen=50)
        self._errors: deque[dict[str, str]] = deque(maxlen=50)
        self._events_emitted: int = 0
        self._caster_frames_published: int = 0

    @property
    def state(self) -> ProcessingState:
        with self._lock:
            return self._state

    def list_datasets(self) -> list[dict[str, Any]]:
        return [ds.public_summary() for ds in self._datasets.values()]

    def _record_warning(self, code: str, message: str) -> None:
        with self._lock:
            self._warnings.append(
                {"timestamp_utc": _utc_now_iso(), "code": code, "message": message}
            )

    def _record_error(self, code: str, message: str) -> None:
        with self._lock:
            self._errors.append(
                {"timestamp_utc": _utc_now_iso(), "code": code, "message": message}
            )

    def run_processing(self, config: GnssProcessingConfig) -> dict[str, Any]:
        """Execute a complete, reproducible Phase 14C processing & RTCM generation run."""
        config.validate()
        dataset = self._datasets.get(config.dataset_id)
        if dataset is None:
            raise GnssProcessingError(f"unknown raw GNSS dataset_id: {config.dataset_id!r}")
        if dataset.synthetic_data:
            raise GnssProcessingError(
                f"synthetic dataset {config.dataset_id!r} cannot be processed as historical GNSS"
            )

        out_root = _assert_safe_output_dir(Path(config.output_dir), self._data_root)
        run_id = f"proc-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
        started_utc = _utc_now_iso()
        t0 = time.monotonic()

        with self._lock:
            if self._active_run_id is not None:
                raise GnssProcessingError(
                    f"concurrent processing run rejected; active run={self._active_run_id}"
                )
            self._active_run_id = run_id
            self._state = ProcessingState.QUEUED

        run_dir = out_root / run_id
        intermediate_dir = run_dir / "intermediate"
        corrections_dir = run_dir / "corrections"
        intermediate_dir.mkdir(parents=True, exist_ok=True)
        corrections_dir.mkdir(parents=True, exist_ok=True)

        run_warnings: list[str] = []
        run_errors: list[str] = []
        stage_statuses: dict[str, str] = {
            "dataset_validation": "PENDING",
            "gnss_processing": "PENDING",
            "correction_generation": "NOT_REQUESTED"
            if config.processing_mode == GnssProcessingMode.SINGLE_BASE_RTKLIB_ONLY
            else "PENDING",
            "rtcm_validation": "NOT_REQUESTED"
            if config.processing_mode == GnssProcessingMode.SINGLE_BASE_RTKLIB_ONLY
            else "PENDING",
        }
        input_checksums: dict[str, str] = {}
        qc_reports: dict[str, Any] = {}
        rtklib_report: dict[str, Any] | None = None
        correction_summary: dict[str, Any] | None = None
        rtcm_validation: dict[str, Any] | None = None
        output_files: dict[str, dict[str, Any]] = {}
        ref_meta_dict: dict[str, Any] = {}
        final_state = ProcessingState.FAILED

        try:
            # -----------------------------------------------------------------
            # Stage 1: Dataset Validation & Read-Only Staging
            # -----------------------------------------------------------------
            with self._lock:
                self._state = ProcessingState.VALIDATING_DATASET

            station_map = dataset.station_map()
            ref_id = (config.reference_station_id or dataset.default_reference_station).upper()
            if ref_id not in station_map:
                raise GnssProcessingError(
                    f"reference station {ref_id!r} not in dataset {dataset.dataset_id!r}"
                )
            ref_spec = station_map[ref_id]

            cat_path = self._repo_root / dataset.catalogue_csv_relpath
            ref_meta = load_verified_catalogue_station(
                cat_path, ref_id, reference_frame=dataset.reference_frame
            )
            ref_meta_dict = {
                "station_id": ref_meta.station_id,
                "reference_frame": ref_meta.reference_frame,
                "coordinate_epoch": ref_meta.coordinate_epoch,
                "ecef_xyz_m": list(ref_meta.ecef_xyz_m),
                "classification": ref_meta.classification,
                "truth_ready": ref_meta.truth_ready,
                "receiver_type": ref_meta.receiver_type,
                "antenna_type": ref_meta.antenna_type,
                "antenna_delta_h_m": ref_meta.antenna_delta_h_m,
            }
            input_checksums[cat_path.name] = ref_meta.catalogue_sha256

            if not ref_spec.truth_ready or not ref_meta.truth_ready:
                raise GnssProcessingError(
                    f"reference station {ref_id!r} failed truth/compatibility gate: "
                    f"{ref_spec.compatibility_note}"
                )

            nav_source = self._data_root / dataset.relative_nav_path
            staged_nav, nav_raw_sha, nav_staged_sha = _stage_navigation_file(
                nav_source, dataset.nav_compression, intermediate_dir
            )
            input_checksums[nav_source.name] = nav_raw_sha
            if staged_nav.name != nav_source.name:
                input_checksums[f"staged:{staged_nav.name}"] = nav_staged_sha

            ref_source = self._data_root / ref_spec.relative_obs_path
            staged_ref_obs, ref_raw_sha, ref_staged_sha = _stage_observation_file(
                ref_source, ref_spec.compression, intermediate_dir
            )
            input_checksums[ref_source.name] = ref_raw_sha
            if staged_ref_obs.name != ref_source.name:
                input_checksums[f"staged:{staged_ref_obs.name}"] = ref_staged_sha

            try:
                qc_ref = _run_phase4_qc(
                    station_id=ref_id,
                    staged_obs_path=staged_ref_obs,
                    year=dataset.year,
                    doy=dataset.doy,
                    observation_date=dataset.observation_date,
                    staged_nav_path=staged_nav,
                    station_meta=ref_meta,
                )
            except RinexParseError as exc:
                raise GnssProcessingError(f"RINEX parse failure for {ref_id}: {exc}") from exc

            qc_reports[ref_id] = qc_ref
            if qc_ref["classification"] == "REJECT":
                raise GnssProcessingError(
                    f"Phase 4 QC REJECTED reference station {ref_id}: {qc_ref['finding_codes']}"
                )

            # Parse staged RINEX observations & broadcast navigation
            ref_dataset = read_rinex2_observations(
                staged_ref_obs, ref_id, stride=config.epoch_stride
            )
            nav_records = parse_gps_nav_auto(staged_nav)
            if not nav_records:
                raise GnssProcessingError(
                    f"no valid GPS broadcast ephemerides parsed from {staged_nav.name}"
                )

            # Optional secondary station (for RTKLIB baseline or VRS target)
            sec_id = (
                config.secondary_station_id.upper()
                if config.secondary_station_id
                else (
                    dataset.default_secondary_station
                    if (
                        config.run_rtklib_baseline
                        or config.processing_mode
                        in (
                            GnssProcessingMode.SINGLE_BASE_RTKLIB_ONLY,
                            GnssProcessingMode.EXPERIMENTAL_VRS_RTCM,
                        )
                    )
                    else None
                )
            )
            staged_sec_obs: Path | None = None
            sec_meta: VerifiedStationMeta | None = None
            if sec_id is not None:
                if sec_id not in station_map:
                    raise GnssProcessingError(
                        f"secondary station {sec_id!r} not in dataset {dataset.dataset_id!r}"
                    )
                sec_spec = station_map[sec_id]
                sec_meta = load_verified_catalogue_station(
                    cat_path, sec_id, reference_frame=dataset.reference_frame
                )
                sec_source = self._data_root / sec_spec.relative_obs_path
                staged_sec_obs, sec_raw_sha, sec_staged_sha = _stage_observation_file(
                    sec_source, sec_spec.compression, intermediate_dir
                )
                input_checksums[sec_source.name] = sec_raw_sha
                if staged_sec_obs.name != sec_source.name:
                    input_checksums[f"staged:{staged_sec_obs.name}"] = sec_staged_sha
                qc_sec = _run_phase4_qc(
                    station_id=sec_id,
                    staged_obs_path=staged_sec_obs,
                    year=dataset.year,
                    doy=dataset.doy,
                    observation_date=dataset.observation_date,
                    staged_nav_path=staged_nav,
                    station_meta=sec_meta,
                )
                qc_reports[sec_id] = qc_sec
                if qc_sec["classification"] == "REJECT":
                    raise GnssProcessingError(
                        f"Phase 4 QC REJECTED secondary station {sec_id}: {qc_sec['finding_codes']}"
                    )

            stage_statuses["dataset_validation"] = "COMPLETED"

            # -----------------------------------------------------------------
            # Stage 2: GNSS Processing Engine
            # -----------------------------------------------------------------
            with self._lock:
                self._state = ProcessingState.RUNNING

            selected_epochs = _filter_epochs(
                ref_dataset.epochs,
                start_utc=config.start_utc,
                end_utc=config.end_utc,
                max_epochs=config.max_epochs,
            )
            if not selected_epochs:
                raise GnssProcessingError("no epochs remain after applying observation time window")
            win_start_utc = (
                datetime.fromisoformat(selected_epochs[0])
                .replace(tzinfo=UTC)
                .isoformat()
                .replace("+00:00", "Z")
            )
            win_end_utc = (
                datetime.fromisoformat(selected_epochs[-1])
                .replace(tzinfo=UTC)
                .isoformat()
                .replace("+00:00", "Z")
            )

            if self._event_bus is not None:
                self._event_bus.publish(
                    build_decision_event(
                        event_id=f"{run_id}:proc-start",
                        station_id=ref_id,
                        decision_id=run_id,
                        decision_fingerprint=config.config_sha256()[:16],
                        mode=str(config.processing_mode),
                        status="PROCESSING_STARTED",
                        reason_code="PHASE14C_RAW_GNSS_PROCESSING",
                        data_classification=GNSS_PROCESSING_CLASSIFICATION,
                    )
                )
                with self._lock:
                    self._events_emitted += 1

            if (
                config.run_rtklib_baseline
                or config.processing_mode == GnssProcessingMode.SINGLE_BASE_RTKLIB_ONLY
            ):
                if staged_sec_obs is None:
                    raise GnssProcessingError(
                        "RTKLIB baseline processing requires a verified secondary_station_id"
                    )
                rtklib_report = _run_rtklib_single_base_diagnostic(
                    run_dir=run_dir,
                    base_obs=staged_ref_obs,
                    rover_obs=staged_sec_obs,
                    nav_path=staged_nav,
                    base_meta=ref_meta,
                    config=config,
                    start_time_utc=win_start_utc,
                    end_time_utc=win_end_utc,
                )
                if rtklib_report["return_code"] != 0:
                    raise GnssProcessingError(
                        f"RTKLIB rnx2rtkp exited with code {rtklib_report['return_code']}"
                    )

            stage_statuses["gnss_processing"] = "COMPLETED"

            # -----------------------------------------------------------------
            # Stage 3: Correction Generation & Independent RTCM Validation
            # -----------------------------------------------------------------
            if config.processing_mode == GnssProcessingMode.SINGLE_BASE_RTKLIB_ONLY:
                final_state = ProcessingState.COMPLETED
            else:
                try:
                    if config.processing_mode == GnssProcessingMode.SINGLE_BASE_RTCM:
                        sb_bundle = encode_single_base_rinex_to_rtcm(
                            run_id=run_id,
                            station_dataset=ref_dataset,
                            station_meta=ref_meta,
                            rtcm_station_id=config.rtcm_station_id,
                            start_utc=config.start_utc,
                            end_utc=config.end_utc,
                            max_epochs=config.max_epochs,
                            effective_interval_s=float(ref_dataset.header.interval_s or 30.0)
                            * config.epoch_stride,
                        )
                        gen_bytes = sb_bundle.stream_bytes
                        gen_frames = sb_bundle.frames
                        gen_artifact = sb_bundle.artifact
                        expected_ecef = ref_meta.ecef_xyz_m
                        expected_ref_ind = False
                        first_ep_utc = sb_bundle.first_epoch_utc
                        last_ep_utc = sb_bundle.last_epoch_utc
                        arc_count = len(sb_bundle.integer_arc_offsets)
                        excluded_cells = sb_bundle.excluded_cells
                    else:
                        # EXPERIMENTAL_VRS_RTCM via existing Phase 7 engine + rtcm_bridge
                        if sec_meta is None:
                            raise GnssProcessingError(
                                "EXPERIMENTAL_VRS_RTCM requires secondary_station_id target"
                            )
                        net_ids = (
                            tuple(s.upper() for s in config.reference_network_stations)
                            if config.reference_network_stations
                            else tuple(
                                s.station_id
                                for s in dataset.stations
                                if s.truth_ready and s.station_id != sec_meta.station_id
                            )
                        )
                        ref_coords_map: dict[str, tuple[float, float, float]] = {}
                        ref_ds_map: dict[str, StationDataset] = {}
                        for nid in net_ids:
                            if nid not in station_map:
                                raise GnssProcessingError(
                                    f"network station {nid!r} not in dataset"
                                )
                            n_meta = load_verified_catalogue_station(
                                cat_path, nid, reference_frame=dataset.reference_frame
                            )
                            n_src = self._data_root / station_map[nid].relative_obs_path
                            n_staged, n_raw_sha, _ = _stage_observation_file(
                                n_src, station_map[nid].compression, intermediate_dir
                            )
                            input_checksums[n_src.name] = n_raw_sha
                            ref_coords_map[nid] = n_meta.ecef_xyz_m
                            ref_ds_map[nid] = read_rinex2_observations(
                                n_staged, nid, stride=config.epoch_stride
                            )
                        vrs_res = generate_experimental_vrs(
                            experiment_id=run_id,
                            target_station_id=sec_meta.station_id,
                            target_ecef_m=sec_meta.ecef_xyz_m,
                            reference_coords=ref_coords_map,
                            reference_datasets=ref_ds_map,
                            nav_records=nav_records,
                            doy=dataset.doy,
                            reference_frame=dataset.reference_frame,
                            coordinate_epoch=dataset.coordinate_epoch,
                            coordinate_provenance=sec_meta.classification,
                            spatial_model="zero",
                            tropo_mode="unb3m",
                            requested_maturity=VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
                            require_interior_hull=config.require_interior_hull,
                            min_elevation_deg=config.elevation_mask_deg,
                            max_epochs=config.max_epochs,
                        )
                        if vrs_res.outcome != VrsOutcome.EXPERIMENTAL_VRS_GENERATED:
                            raise GnssProcessingError(
                                f"experimental VRS generation blocked ({vrs_res.outcome}): "
                                f"{list(vrs_res.reason_codes)}"
                            )
                        vrs_bundle = encode_experimental_vrs_to_rtcm(
                            vrs_res,
                            rtcm_station_id=config.rtcm_station_id,
                            effective_interval_s=30.0 * config.epoch_stride,
                            max_epochs=config.max_epochs,
                        )
                        gen_bytes = vrs_bundle.stream_bytes
                        gen_frames = vrs_bundle.frames
                        gen_artifact = vrs_bundle.artifact
                        expected_ecef = sec_meta.ecef_xyz_m
                        expected_ref_ind = True
                        first_ep_utc = gen_artifact.validity_start or win_start_utc
                        last_ep_utc = gen_artifact.validity_end or win_end_utc
                        arc_count = len(vrs_bundle.integer_arc_offsets)
                        excluded_cells = vrs_bundle.excluded_cells

                    rtcm_path = corrections_dir / f"{run_id}.rtcm3"
                    rtcm_path.write_bytes(gen_bytes)
                    art_path = corrections_dir / "correction_stream_artifact.json"
                    art_path.write_text(
                        json.dumps(gen_artifact.as_dict(), indent=2, sort_keys=True),
                        encoding="utf-8",
                    )

                    rtcm_validation = validate_generated_rtcm_stream(
                        gen_bytes,
                        expected_ecef_m=expected_ecef,
                        expected_ref_station_ind=expected_ref_ind,
                        run_convbin=True,
                    )
                    val_path = corrections_dir / "rtcm_validation_report.json"
                    val_path.write_text(
                        json.dumps(rtcm_validation, indent=2, sort_keys=True),
                        encoding="utf-8",
                    )
                    output_files["generated_rtcm"] = {
                        "relative_path": f"corrections/{rtcm_path.name}",
                        "size_bytes": len(gen_bytes),
                        "sha256": hashlib.sha256(gen_bytes).hexdigest(),
                    }
                    output_files["correction_stream_artifact"] = {
                        "relative_path": f"corrections/{art_path.name}",
                        "sha256": _sha256_file(art_path),
                    }
                    output_files["rtcm_validation_report"] = {
                        "relative_path": f"corrections/{val_path.name}",
                        "sha256": _sha256_file(val_path),
                    }

                    if not rtcm_validation["passed"]:
                        stage_statuses["correction_generation"] = "COMPLETED"
                        stage_statuses["rtcm_validation"] = "FAILED"
                        raise GnssProcessingError("generated RTCM stream failed validation checks")

                    stage_statuses["correction_generation"] = "COMPLETED"
                    stage_statuses["rtcm_validation"] = "COMPLETED"

                    # Optional handoff to attached loopback caster (isolated research mountpoint)
                    caster_published = 0
                    if config.publish_to_caster:
                        if self._caster is None:
                            msg = (
                                "publish_to_caster requested but LocalNtripCaster is not attached"
                            )
                            run_warnings.append(msg)
                            self._record_warning("CASTER_NOT_ATTACHED", msg)
                        else:
                            for gf in gen_frames:
                                self._caster.publish_raw_frame(
                                    gf.raw_bytes,
                                    mountpoint=config.mountpoint,
                                    classification=OutputClassification.RESEARCH_VALIDATION,
                                    source_id=f"phase14c-generated:{run_id}",
                                )
                                caster_published += 1
                            with self._lock:
                                self._caster_frames_published += caster_published

                    if self._event_bus is not None:
                        self._event_bus.publish(
                            build_rtcm_generated_event(
                                event_id=f"{run_id}:rtcm-gen",
                                mountpoint=config.mountpoint,
                                request_id=run_id,
                                decision_id=gen_artifact.decision_id,
                                message_families=gen_artifact.message_families,
                                frame_count=len(gen_frames),
                                stream_sha256=hashlib.sha256(gen_bytes).hexdigest(),
                                data_classification=GENERATED_CORRECTIONS_CLASSIFICATION,
                            )
                        )
                        with self._lock:
                            self._events_emitted += 1

                    correction_summary = {
                        "stream_id": gen_artifact.stream_id,
                        "mode": gen_artifact.mode,
                        "data_classification": GENERATED_CORRECTIONS_CLASSIFICATION,
                        "output_classification": str(OutputClassification.RESEARCH_VALIDATION),
                        "operational_approved": False,
                        "rtcm_file_name": rtcm_path.name,
                        "stream_sha256": hashlib.sha256(gen_bytes).hexdigest(),
                        "stream_bytes_len": len(gen_bytes),
                        "frame_count": len(gen_frames),
                        "message_families": list(gen_artifact.message_families),
                        "message_type_counts": rtcm_validation["message_type_counts"],
                        "first_historical_epoch_utc": first_ep_utc,
                        "last_historical_epoch_utc": last_ep_utc,
                        "integer_arc_offset_count": arc_count,
                        "excluded_cells": excluded_cells,
                        "caster_frames_published": caster_published,
                        "validation": rtcm_validation,
                    }
                    final_state = ProcessingState.CORRECTION_GENERATION_COMPLETED
                except (GnssProcessingError, PublicationError, ValueError) as exc:
                    stage_statuses["correction_generation"] = "FAILED"
                    final_state = ProcessingState.CORRECTION_GENERATION_FAILED
                    run_errors.append(str(exc))
                    self._record_error("CORRECTION_GENERATION_FAILED", str(exc))
                    if self._event_bus is not None:
                        self._event_bus.publish(
                            build_security_audit_event(
                                event_id=f"{run_id}:corr-err",
                                service="nlgcp-gnss-processing",
                                severity="ERROR",
                                reason_code="CORRECTION_GENERATION_FAILED",
                                message=f"run={run_id} dataset={dataset.dataset_id}",
                            )
                        )

        except Exception as exc:
            if stage_statuses["dataset_validation"] == "PENDING":
                stage_statuses["dataset_validation"] = "FAILED"
            elif stage_statuses["gnss_processing"] == "PENDING":
                stage_statuses["gnss_processing"] = "FAILED"
            final_state = ProcessingState.FAILED
            run_errors.append(str(exc))
            self._record_error("PROCESSING_FAILED", str(exc))

        completed_utc = _utc_now_iso()
        duration_s = round(time.monotonic() - t0, 3)

        manifest: dict[str, Any] = {
            "schema_version": "nlgcp.gnss_processing_manifest.v1",
            "run_id": run_id,
            "status": str(final_state),
            "pipeline_classification": GNSS_PROCESSING_CLASSIFICATION,
            "correction_classification": (
                GENERATED_CORRECTIONS_CLASSIFICATION if correction_summary is not None else None
            ),
            "safety_notice": GNSS_PROCESSING_SAFETY_NOTICE,
            "live_cors": False,
            "operational_approved": False,
            "engine": {
                "pipeline_version": GNSS_PROCESSING_PIPELINE_VERSION,
                "rtklib_tag": RECORDED_RTKLIB_TAG,
                "rtklib_commit": RECORDED_RTKLIB_COMMIT,
            },
            "dataset_id": dataset.dataset_id,
            "archive_dataset_id": dataset.archive_dataset_id,
            "observation_date": dataset.observation_date,
            "reference_frame": dataset.reference_frame,
            "coordinate_epoch": dataset.coordinate_epoch,
            "started_at_utc": started_utc,
            "completed_at_utc": completed_utc,
            "duration_s": duration_s,
            "processing_config": config.to_record(sanitize_paths=True),
            "config_sha256": config.config_sha256(),
            "reference_station": ref_meta_dict,
            "input_checksums": dict(sorted(input_checksums.items())),
            "stage_statuses": stage_statuses,
            "qc_reports": qc_reports,
            "rtklib_baseline": rtklib_report,
            "generated_corrections": correction_summary,
            "output_files": output_files,
            "warnings": run_warnings,
            "errors": run_errors,
            "scientific_disclaimer": (
                "Generated RTCM artefacts are derived directly from archived raw Nigerian "
                "RINEX observations for laboratory research verification only. This does NOT "
                "constitute live CORS operation or physical rover RTK accuracy validation."
            ),
        }

        manifest_path = run_dir / "processing_manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, sort_keys=True),
            encoding="utf-8",
        )

        # Compact path-free summary retained in memory for API/Operations Centre
        public_run = {
            "run_id": run_id,
            "status": str(final_state),
            "dataset_id": dataset.dataset_id,
            "observation_date": dataset.observation_date,
            "reference_frame": dataset.reference_frame,
            "processing_mode": str(config.processing_mode),
            "reference_station_id": ref_meta_dict.get("station_id"),
            "secondary_station_id": config.secondary_station_id,
            "started_at_utc": started_utc,
            "completed_at_utc": completed_utc,
            "duration_s": duration_s,
            "config_sha256": config.config_sha256(),
            "stage_statuses": dict(stage_statuses),
            "qc_summary": {
                st: {
                    "classification": rep["classification"],
                    "epochs_observed": rep["epochs_observed"],
                    "availability_percent": rep["availability_percent"],
                }
                for st, rep in qc_reports.items()
            },
            "rtklib_baseline": rtklib_report,
            "generated_corrections": correction_summary,
            "warnings": list(run_warnings),
            "errors": list(run_errors),
        }

        with self._lock:
            self._runs.appendleft(public_run)
            self._state = final_state
            self._active_run_id = None

        return manifest

    def status_snapshot(self) -> dict[str, Any]:
        """Return a strictly path-free, secret-free control-plane snapshot."""
        with self._lock:
            runs = list(self._runs)
            latest = runs[0] if runs else None
            return {
                "timestamp_utc": _utc_now_iso(),
                "attached": True,
                "processing_state": str(self._state),
                "active_run_id": self._active_run_id,
                "pipeline_classification": GNSS_PROCESSING_CLASSIFICATION,
                "correction_classification": GENERATED_CORRECTIONS_CLASSIFICATION,
                "safety_notice": GNSS_PROCESSING_SAFETY_NOTICE,
                "live_cors": False,
                "operational_approved": False,
                "engine": {
                    "pipeline_version": GNSS_PROCESSING_PIPELINE_VERSION,
                    "rtklib_tag": RECORDED_RTKLIB_TAG,
                    "rtklib_commit": RECORDED_RTKLIB_COMMIT,
                },
                "available_datasets": self.list_datasets(),
                "latest_run": latest,
                "recent_runs": runs[:10],
                "total_runs_recorded": len(runs),
                "event_bus": {
                    "attached": self._event_bus is not None,
                    "events_emitted": self._events_emitted,
                },
                "caster": {
                    "attached": self._caster is not None,
                    "frames_published": self._caster_frames_published,
                },
                "warnings": list(self._warnings),
                "errors": list(self._errors),
            }
