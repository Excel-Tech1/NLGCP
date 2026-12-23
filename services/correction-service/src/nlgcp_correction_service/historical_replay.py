"""Controlled Historical GNSS RTCM Replay Orchestrator (Phase 14B).

Replays pre-validated authentic Nigerian historical RTCM 3.x correction streams
(2011-12-05 IGS08 and 2024-01-26 IGS20) over strictly local loopback
(127.0.0.1) into the existing ``LocalNtripCaster`` and ``BoundedEventBus``
without modifying immutable raw archives, duplicating framing/caster logic, or
weakening operational safety controls.

Scientific & operational boundaries:
- Source classification is explicitly ``HISTORICAL_REPLAY`` (never live CORS);
- Operational approval remains strictly ``False`` (``FORBIDDEN``);
- Replaying pre-generated RTCM streams validates local replay, streaming,
  control-plane integration, and dashboard observability; it does NOT claim
  independent raw-RINEX validation or physical rover positioning accuracy;
- Status snapshots never expose host filesystem paths or credentials.
"""

from __future__ import annotations

import hashlib
import math
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

from nlgcp_rtcm_generation.models import OutputClassification
from nlgcp_rtcm_replay.framing import parse_stream
from nlgcp_rtcm_replay.models import CRCStatus

from nlgcp_correction_service import EXPERIMENTAL_VRS_MOUNTPOINT
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.events import (
    BoundedEventBus,
    build_ingested_frame_event,
    build_security_audit_event,
)
from nlgcp_correction_service.publisher import PublicationError

HISTORICAL_REPLAY_CLASSIFICATION = "HISTORICAL_REPLAY"
HISTORICAL_REPLAY_SAFETY_NOTICE = "HISTORICAL DATA REPLAY — NOT LIVE CORS"
MIN_REPLAY_SPEED = 0.1
MAX_REPLAY_SPEED = 10000.0
_MAX_RECORDED_ERRORS = 50
_MAX_RECORDED_WARNINGS = 50
_DEFAULT_FRAME_STEP_S = 1.0


class ReplayState(StrEnum):
    """Explicit finite-state machine for historical RTCM replay sessions."""

    IDLE = "IDLE"
    LOADING = "LOADING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class ReplayError(ValueError):
    """Base error for historical replay validation or execution failures."""


class ReplayStateError(ReplayError):
    """Raised when an invalid state transition or concurrent start is attempted."""


class ReplayDatasetError(ReplayError):
    """Raised when dataset selection, file loading, or checksum verification fails."""


@dataclass(frozen=True, slots=True)
class HistoricalReplayDataset:
    """Declarative provenance descriptor for one verified historical RTCM stream."""

    dataset_id: str
    label: str
    historical_date: str
    reference_frame: str
    gps_week_start_utc: str
    relative_rtcm_path: str
    expected_sha256: str | None
    mountpoint: str
    target_station: str
    reference_stations: tuple[str, ...]
    anchor_station: str
    archive_dataset_id: str
    scientific_notice: str
    synthetic_data: bool = False

    def resolve_path(self, data_root: Path) -> Path:
        return (data_root / self.relative_rtcm_path).resolve()

    def public_summary(self) -> dict[str, Any]:
        """Return secret-free, path-free provenance summary safe for API responses."""
        return {
            "dataset_id": self.dataset_id,
            "label": self.label,
            "historical_date": self.historical_date,
            "reference_frame": self.reference_frame,
            "source_file_name": Path(self.relative_rtcm_path).name,
            "expected_sha256": self.expected_sha256,
            "mountpoint": self.mountpoint,
            "target_station": self.target_station,
            "reference_stations": list(self.reference_stations),
            "anchor_station": self.anchor_station,
            "archive_dataset_id": self.archive_dataset_id,
            "scientific_notice": self.scientific_notice,
            "synthetic_data": self.synthetic_data,
        }


DEFAULT_HISTORICAL_DATASETS: tuple[HistoricalReplayDataset, ...] = (
    HistoricalReplayDataset(
        dataset_id="2011-12-05_igs08_fixed_vrs",
        label="2011-12-05 (IGS08) — OSGF Quad4 Fixed-VRS 24h RTCM Stream",
        historical_date="2011-12-05",
        reference_frame="IGS08",
        gps_week_start_utc="2011-12-04T00:00:00Z",
        relative_rtcm_path="processed/e2e-validation/rtcm/e2e01_dec2011_fixed_vrs_generated.rtcm3",
        expected_sha256="4184a7f2ea1f19c424da706ad36dbdb890e7445dc8275dea314683c99f2fc3c4",
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        target_station="OSGF",
        reference_stations=("ABUZ", "BKFP", "CGGT", "UNEC"),
        anchor_station="CGGT",
        archive_dataset_id="NLGCP-DATA-2011-001",
        scientific_notice=(
            "Pre-generated authentic 2011-12-05 IGS08 research RTCM stream "
            "(2,641 frames). Replaying this stream validates local transport, "
            "control-plane integration, and observability; not live CORS or "
            "physical rover validation."
        ),
    ),
    HistoricalReplayDataset(
        dataset_id="2024-01-26_igs20_exp_vrs",
        label="2024-01-26 (IGS20) — PHRI00NGA Experimental VRS RTCM Stream",
        historical_date="2024-01-26",
        reference_frame="IGS20",
        gps_week_start_utc="2024-01-21T00:00:00Z",
        relative_rtcm_path="processed/vrs/sprint-phase67/vrs_2024_01_26_phri_exp.rtcm3",
        expected_sha256="d9eb20c31b3e740c5d5abd77e7c500cdb0050b709d23232ec556ed78b90cfba1",
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        target_station="PHRI00NGA",
        reference_stations=("ABFC00NGA", "EKAK00NGA", "MGBO00NGA"),
        anchor_station="EKAK00NGA",
        archive_dataset_id="NLGCP-DATA-2026-001",
        scientific_notice=(
            "Pre-generated authentic 2024-01-26 IGS20 research RTCM stream "
            "(31 frames; PHRI00NGA lies outside the 3-station hull). Replaying "
            "this stream validates local transport and observability; not live "
            "CORS or operational VRS."
        ),
    ),
    HistoricalReplayDataset(
        dataset_id="2011-12-05_igs08_causal_b05",
        label="2011-12-05 (IGS08) — OSGF Quad4 Causal B-05 VRS 24h RTCM Stream",
        historical_date="2011-12-05",
        reference_frame="IGS08",
        gps_week_start_utc="2011-12-04T00:00:00Z",
        relative_rtcm_path="processed/e2e-validation/rtcm/e2e01_dec2011_causal_b05_generated.rtcm3",
        expected_sha256="b5df2b39ec0e39c16c41bfc3ca89709d6c537785e4369e0432e644893fd2c31b",
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        target_station="OSGF",
        reference_stations=("ABUZ", "BKFP", "CGGT", "UNEC"),
        anchor_station="CGGT",
        archive_dataset_id="NLGCP-DATA-2011-001",
        scientific_notice=(
            "Pre-generated authentic 2011-12-05 IGS08 causal B-05 research RTCM "
            "stream (2,879 frames; FLOAT-only / false-fix escapes documented). "
            "Research replay only; not live CORS."
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class PreparedReplayFrame:
    """One CRC-validated historical RTCM frame paired with its original timestamp."""

    index: int
    message_number: int
    raw_bytes: bytes
    sha256: str
    historical_timestamp_utc: str
    epoch_offset_s: float


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _parse_iso_utc(value: str) -> datetime:
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    parsed = datetime.fromisoformat(cleaned)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _format_iso_utc(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def extract_gps_msm_epoch_ms(payload: bytes, message_number: int) -> int | None:
    """Extract 30-bit GPS/Galileo MSM epoch TOW (DF004, ms) from RTCM 3.x payload."""
    # GPS MSM (1071-1077) and Galileo MSM (1091-1097):
    # bits 0..11 = msg_no (12), bits 12..23 = station_id (12), bits 24..53 = epoch_ms (30).
    if not (1071 <= message_number <= 1077 or 1091 <= message_number <= 1097):
        return None
    if len(payload) < 7:
        return None
    bits = int.from_bytes(payload[:7], "big")
    # 7 bytes = 56 bits; bits 24..53 are shifted right by 2 bits and masked to 30 bits.
    return (bits >> 2) & ((1 << 30) - 1)


def load_and_prepare_historical_frames(
    dataset: HistoricalReplayDataset,
    *,
    data_root: Path,
) -> tuple[tuple[PreparedReplayFrame, ...], str, int, list[str]]:
    """Read, checksum-verify, CRC-validate, and timestamp-index a historical RTCM file.

    Opens the source file strictly read-only; never modifies any source archive.
    """
    if dataset.synthetic_data:
        raise ReplayDatasetError(
            f"dataset {dataset.dataset_id!r} is marked synthetic and cannot be "
            "replayed as historical observation data"
        )
    rtcm_path = dataset.resolve_path(data_root)
    if not rtcm_path.is_file():
        raise ReplayDatasetError(
            f"historical RTCM file not available for dataset {dataset.dataset_id!r}"
        )

    raw_bytes = rtcm_path.read_bytes()
    if not raw_bytes:
        raise ReplayDatasetError(f"historical RTCM file for {dataset.dataset_id!r} is empty")

    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if dataset.expected_sha256 and actual_sha256 != dataset.expected_sha256:
        raise ReplayDatasetError(
            f"SHA-256 mismatch for dataset {dataset.dataset_id!r}: "
            f"expected {dataset.expected_sha256[:12]}..., got {actual_sha256[:12]}..."
        )

    parsed = parse_stream(raw_bytes)
    warnings: list[str] = []
    corrupt_frames = [f for f in parsed.frames if f.record.crc_status != CRCStatus.PASS]
    if corrupt_frames:
        raise ReplayDatasetError(
            f"corrupt RTCM CRC-24Q frames detected in {dataset.dataset_id!r}: "
            f"count={len(corrupt_frames)}"
        )
    for finding in parsed.findings:
        warnings.append(str(finding))

    valid_frames = [f for f in parsed.frames if f.record.crc_status == CRCStatus.PASS]
    if not valid_frames:
        raise ReplayDatasetError(
            f"no CRC-24Q valid RTCM frames found in dataset {dataset.dataset_id!r}"
        )

    week_start = _parse_iso_utc(dataset.gps_week_start_utc)
    # First pass: extract exact historical timestamps from MSM frames (1074/1094)
    raw_timestamps: list[datetime | None] = []
    for frame in valid_frames:
        msg_no = frame.record.message_number or 0
        payload = frame.raw[3:-3]
        epoch_ms = extract_gps_msm_epoch_ms(payload, msg_no)
        if epoch_ms is not None:
            raw_timestamps.append(week_start + timedelta(milliseconds=epoch_ms))
        else:
            raw_timestamps.append(None)

    first_known = next((ts for ts in raw_timestamps if ts is not None), None)
    if first_known is None:
        # Fallback to historical date 00:00:00Z if stream has only 1005/non-MSM frames
        first_known = _parse_iso_utc(f"{dataset.historical_date}T00:00:00Z")
        warnings.append(
            "stream contains no GPS/Galileo MSM epoch fields; "
            "using historical date midnight with nominal 1s step"
        )

    prepared: list[PreparedReplayFrame] = []
    last_ts = first_known
    for idx, (frame, decoded_ts) in enumerate(zip(valid_frames, raw_timestamps, strict=True)):
        if decoded_ts is not None:
            ts = decoded_ts
        elif idx == 0:
            ts = first_known
        else:
            ts = last_ts
        last_ts = ts
        offset_s = max(0.0, (ts - first_known).total_seconds())
        prepared.append(
            PreparedReplayFrame(
                index=idx,
                message_number=frame.record.message_number or 0,
                raw_bytes=frame.raw,
                sha256=hashlib.sha256(frame.raw).hexdigest(),
                historical_timestamp_utc=_format_iso_utc(ts),
                epoch_offset_s=offset_s,
            )
        )

    return tuple(prepared), actual_sha256, len(raw_bytes), warnings


def validate_replay_speed(speed: float) -> float:
    """Validate bounded positive replay speed multiplier."""
    if isinstance(speed, bool) or not isinstance(speed, (int, float)):
        raise ReplayError(f"replay speed must be a finite number, got {type(speed).__name__}")
    val = float(speed)
    if not math.isfinite(val) or val < MIN_REPLAY_SPEED or val > MAX_REPLAY_SPEED:
        raise ReplayError(
            f"replay speed must be between {MIN_REPLAY_SPEED} and {MAX_REPLAY_SPEED}, got {speed!r}"
        )
    return val


class HistoricalReplayOrchestrator:
    """Thread-safe single-session orchestrator for verified historical RTCM replay.

    State Machine:
        IDLE ──(select/start)──► LOADING ──► RUNNING ◄──(pause/resume)──► PAUSED
                                   │            │  │                         │
                                (fail)       (done)(stop)                  (stop)
                                   ▼            ▼  ▼                         ▼
                                 ERROR     COMPLETED                     STOPPING ──► STOPPED
        (STOPPED / COMPLETED / ERROR can repeat via select_dataset() or start().)
    """

    def __init__(
        self,
        *,
        data_root: Path,
        caster: LocalNtripCaster | None = None,
        event_bus: BoundedEventBus | None = None,
        datasets: tuple[HistoricalReplayDataset, ...] = DEFAULT_HISTORICAL_DATASETS,
        default_speed: float = 1.0,
        frame_wait_cap_s: float | None = None,
    ) -> None:
        self._data_root = Path(data_root)
        self._caster = caster
        self._event_bus = event_bus
        self._datasets: dict[str, HistoricalReplayDataset] = {}
        for ds in datasets:
            if ds.dataset_id in self._datasets:
                raise ReplayDatasetError(f"duplicate dataset_id: {ds.dataset_id!r}")
            self._datasets[ds.dataset_id] = ds

        self._cond = threading.Condition()
        self._state: ReplayState = ReplayState.IDLE
        self._selected_dataset: HistoricalReplayDataset | None = (
            datasets[0] if datasets else None
        )
        self._speed: float = validate_replay_speed(default_speed)
        self._frame_wait_cap_s = frame_wait_cap_s
        self._loop: bool = False

        # Session runtime state
        self._session_id: str | None = None
        self._run_generation: int = 0
        self._worker: threading.Thread | None = None
        self._stop_requested: bool = False
        self._started_at_utc: str | None = None
        self._completed_or_stopped_at_utc: str | None = None
        self._last_frame_published_utc: str | None = None
        self._source_sha256: str | None = None
        self._source_size_bytes: int = 0
        self._first_historical_ts: str | None = None
        self._last_historical_ts: str | None = None
        self._current_historical_ts: str | None = None
        self._frames_replayed: int = 0
        self._total_frames: int = 0
        self._bytes_replayed: int = 0
        self._event_bus_published: int = 0
        self._caster_published: int = 0
        self._message_type_counts: dict[str, int] = {}
        self._errors: list[dict[str, str]] = []
        self._warnings: list[dict[str, str]] = []

    @property
    def state(self) -> ReplayState:
        with self._cond:
            return self._state

    @property
    def selected_dataset_id(self) -> str | None:
        with self._cond:
            return self._selected_dataset.dataset_id if self._selected_dataset else None

    @property
    def available_datasets(self) -> tuple[HistoricalReplayDataset, ...]:
        return tuple(self._datasets.values())

    def attach_runtime(
        self,
        *,
        caster: LocalNtripCaster | None = None,
        event_bus: BoundedEventBus | None = None,
    ) -> None:
        """Attach or update runtime targets while no replay session is active."""
        with self._cond:
            if self._state in (
                ReplayState.LOADING,
                ReplayState.RUNNING,
                ReplayState.PAUSED,
                ReplayState.STOPPING,
            ):
                raise ReplayStateError(
                    f"cannot rebind runtime targets while replay is in state {self._state}"
                )
            if caster is not None:
                self._caster = caster
            if event_bus is not None:
                self._event_bus = event_bus

    def select_dataset(self, dataset_id: str) -> HistoricalReplayDataset:
        """Select a registered historical dataset when no replay is active."""
        with self._cond:
            if self._state in (
                ReplayState.LOADING,
                ReplayState.RUNNING,
                ReplayState.PAUSED,
                ReplayState.STOPPING,
            ):
                raise ReplayStateError(
                    f"cannot change dataset while replay is {self._state}; stop first"
                )
            ds = self._datasets.get(dataset_id)
            if ds is None:
                raise ReplayDatasetError(f"unknown historical dataset: {dataset_id!r}")
            self._selected_dataset = ds
            if self._state == ReplayState.ERROR:
                self._state = ReplayState.IDLE
            return ds

    def set_speed(self, speed: float) -> float:
        """Update replay pacing speed safely (takes effect immediately)."""
        validated = validate_replay_speed(speed)
        with self._cond:
            self._speed = validated
            self._cond.notify_all()
            return self._speed

    def start(
        self,
        dataset_id: str | None = None,
        *,
        speed: float | None = None,
        loop: bool = False,
    ) -> dict[str, Any]:
        """Load, verify, and start a single historical replay session."""
        with self._cond:
            if self._state in (
                ReplayState.LOADING,
                ReplayState.RUNNING,
                ReplayState.PAUSED,
                ReplayState.STOPPING,
            ):
                raise ReplayStateError(
                    f"concurrent replay forbidden: session already in state {self._state}"
                )
            if self._worker is not None and self._worker.is_alive():
                raise ReplayStateError(
                    "concurrent replay forbidden: previous worker thread still active"
                )

            if dataset_id is not None:
                ds = self._datasets.get(dataset_id)
                if ds is None:
                    raise ReplayDatasetError(f"unknown historical dataset: {dataset_id!r}")
                self._selected_dataset = ds

            if self._selected_dataset is None:
                raise ReplayDatasetError("no historical dataset selected")

            if speed is not None:
                self._speed = validate_replay_speed(speed)

            target_dataset = self._selected_dataset
            self._state = ReplayState.LOADING
            self._stop_requested = False
            self._loop = bool(loop)
            self._run_generation += 1
            generation = self._run_generation
            self._session_id = f"replay-{uuid.uuid4().hex[:12]}"
            self._started_at_utc = _utc_now_iso()
            self._completed_or_stopped_at_utc = None
            self._last_frame_published_utc = None
            self._source_sha256 = None
            self._source_size_bytes = 0
            self._first_historical_ts = None
            self._last_historical_ts = None
            self._current_historical_ts = None
            self._frames_replayed = 0
            self._total_frames = 0
            self._bytes_replayed = 0
            self._event_bus_published = 0
            self._caster_published = 0
            self._message_type_counts = {}
            self._errors = []
            self._warnings = []

        # Read-only load & SHA-256/CRC validation outside condition lock
        try:
            frames, actual_sha, size_bytes, load_warnings = load_and_prepare_historical_frames(
                target_dataset, data_root=self._data_root
            )
        except Exception as exc:
            with self._cond:
                self._record_error_locked("DATASET_LOAD_FAILED", str(exc))
                self._state = ReplayState.ERROR
                self._completed_or_stopped_at_utc = _utc_now_iso()
                self._cond.notify_all()
            raise ReplayDatasetError(str(exc)) from exc

        with self._cond:
            if self._stop_requested or self._run_generation != generation:
                self._state = ReplayState.STOPPED
                self._completed_or_stopped_at_utc = _utc_now_iso()
                self._cond.notify_all()
                return self._snapshot_locked()

            self._source_sha256 = actual_sha
            self._source_size_bytes = size_bytes
            self._total_frames = len(frames)
            self._first_historical_ts = frames[0].historical_timestamp_utc
            self._last_historical_ts = frames[-1].historical_timestamp_utc
            self._current_historical_ts = frames[0].historical_timestamp_utc
            for w in load_warnings:
                self._record_warning_locked("FRAMING_NOTICE", w)
            if self._caster is None:
                self._record_warning_locked(
                    "CASTER_NOT_ATTACHED",
                    "LocalNtripCaster is not attached; frames will not fan out to NTRIP clients",
                )
            if self._event_bus is None:
                self._record_warning_locked(
                    "EVENT_BUS_NOT_ATTACHED",
                    "BoundedEventBus is not attached; replay events will not be emitted",
                )

            self._state = ReplayState.RUNNING
            worker = threading.Thread(
                target=self._run_worker,
                args=(generation, self._session_id, target_dataset, frames),
                name=f"nlgcp-historical-replay-{generation}",
                daemon=True,
            )
            self._worker = worker
            worker.start()
            return self._snapshot_locked()

    def pause(self) -> dict[str, Any]:
        """Pause a RUNNING replay session without losing cursor or timestamps."""
        with self._cond:
            if self._state != ReplayState.RUNNING:
                raise ReplayStateError(f"cannot pause replay from state {self._state}")
            self._state = ReplayState.PAUSED
            self._cond.notify_all()
            return self._snapshot_locked()

    def resume(self) -> dict[str, Any]:
        """Resume a PAUSED replay session from the exact paused frame."""
        with self._cond:
            if self._state != ReplayState.PAUSED:
                raise ReplayStateError(f"cannot resume replay from state {self._state}")
            self._state = ReplayState.RUNNING
            self._cond.notify_all()
            return self._snapshot_locked()

    def stop(self, *, timeout_s: float = 5.0) -> dict[str, Any]:
        """Stop an active replay session cleanly and join the worker thread."""
        with self._cond:
            if self._state not in (
                ReplayState.LOADING,
                ReplayState.RUNNING,
                ReplayState.PAUSED,
                ReplayState.STOPPING,
            ):
                raise ReplayStateError(f"cannot stop replay from state {self._state}")
            self._stop_requested = True
            self._state = ReplayState.STOPPING
            worker = self._worker
            self._cond.notify_all()

        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=max(0.1, timeout_s))

        with self._cond:
            if worker is not None and worker.is_alive():
                self._record_error_locked(
                    "WORKER_JOIN_TIMEOUT",
                    "replay worker thread did not terminate within stop timeout",
                )
                self._state = ReplayState.ERROR
            else:
                self._worker = None
                self._state = ReplayState.STOPPED
            self._completed_or_stopped_at_utc = _utc_now_iso()
            self._cond.notify_all()
            return self._snapshot_locked()

    def wait_until_done(self, timeout_s: float = 30.0) -> dict[str, Any]:
        """Block until the current replay worker reaches a terminal state."""
        with self._cond:
            worker = self._worker
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=max(0.1, timeout_s))
        return self.status_snapshot()

    def has_active_worker(self) -> bool:
        """Return True iff a replay worker thread is currently alive."""
        with self._cond:
            return self._worker is not None and self._worker.is_alive()

    def _run_worker(
        self,
        generation: int,
        session_id: str | None,
        dataset: HistoricalReplayDataset,
        frames: tuple[PreparedReplayFrame, ...],
    ) -> None:
        sid = session_id or f"replay-{generation}"
        try:
            while True:
                prev_offset_s: float | None = None
                for frame in frames:
                    with self._cond:
                        while self._state == ReplayState.PAUSED and not self._stop_requested:
                            self._cond.wait(timeout=0.25)
                        if self._stop_requested or self._run_generation != generation:
                            self._state = ReplayState.STOPPED
                            self._completed_or_stopped_at_utc = _utc_now_iso()
                            self._cond.notify_all()
                            return
                        speed = self._speed

                    # Deterministic timestamp-preserving inter-frame pacing
                    if prev_offset_s is not None:
                        delta_s = max(0.0, frame.epoch_offset_s - prev_offset_s)
                        if delta_s == 0.0 and frame.index > 0:
                            delta_s = 0.0
                        wait_s = delta_s / speed
                        if self._frame_wait_cap_s is not None:
                            wait_s = min(wait_s, self._frame_wait_cap_s)
                        if wait_s > 0.0 and not self._interruptible_sleep(wait_s, generation):
                            with self._cond:
                                self._state = ReplayState.STOPPED
                                self._completed_or_stopped_at_utc = _utc_now_iso()
                                self._cond.notify_all()
                            return
                    prev_offset_s = frame.epoch_offset_s

                    # Publish to attached LocalNtripCaster & BoundedEventBus
                    caster_ok = False
                    bus_ok = False
                    caster = self._caster
                    bus = self._event_bus

                    if caster is not None:
                        try:
                            caster.publish_raw_frame(
                                frame.raw_bytes,
                                mountpoint=dataset.mountpoint,
                                classification=OutputClassification.RESEARCH_VALIDATION,
                                source_id=f"historical-replay:{dataset.dataset_id}",
                            )
                            caster_ok = True
                        except PublicationError as exc:
                            with self._cond:
                                self._record_error_locked("CASTER_PUBLICATION_FAILED", str(exc))
                                self._state = ReplayState.ERROR
                                self._completed_or_stopped_at_utc = _utc_now_iso()
                                self._cond.notify_all()
                            if bus is not None:
                                bus.publish(
                                    build_security_audit_event(
                                        event_id=f"{sid}:err:{frame.index}",
                                        service="nlgcp-historical-replay",
                                        severity="ERROR",
                                        reason_code="CASTER_PUBLICATION_FAILED",
                                        message=f"dataset={dataset.dataset_id} seq={frame.index}",
                                    )
                                )
                            return

                    if bus is not None:
                        ev = build_ingested_frame_event(
                            event_id=f"{sid}:f:{frame.index}",
                            station_id=dataset.target_station,
                            origin="replay",
                            message_number=frame.message_number,
                            frame_sha256=frame.sha256,
                            frame_length=len(frame.raw_bytes),
                            crc_status="PASS",
                            provider="NLGCP_HISTORICAL_REPLAY",
                            data_classification=HISTORICAL_REPLAY_CLASSIFICATION,
                        )
                        bus.publish(ev)
                        bus_ok = True

                    with self._cond:
                        self._frames_replayed += 1
                        self._bytes_replayed += len(frame.raw_bytes)
                        self._current_historical_ts = frame.historical_timestamp_utc
                        self._last_frame_published_utc = _utc_now_iso()
                        msg_key = str(frame.message_number)
                        self._message_type_counts[msg_key] = (
                            self._message_type_counts.get(msg_key, 0) + 1
                        )
                        if caster_ok:
                            self._caster_published += 1
                        if bus_ok:
                            self._event_bus_published += 1

                with self._cond:
                    if self._stop_requested or self._run_generation != generation:
                        self._state = ReplayState.STOPPED
                        self._completed_or_stopped_at_utc = _utc_now_iso()
                        self._cond.notify_all()
                        return
                    if not self._loop:
                        self._state = ReplayState.COMPLETED
                        self._completed_or_stopped_at_utc = _utc_now_iso()
                        self._cond.notify_all()
                        return
                    # Reset per-cycle frame cursor for continuous loopback demo mode
                    self._frames_replayed = 0
                    self._bytes_replayed = 0
                    self._current_historical_ts = frames[0].historical_timestamp_utc
        except Exception as exc:  # pragma: no cover - defensive fail-closed guard
            with self._cond:
                self._record_error_locked("UNEXPECTED_REPLAY_ERROR", type(exc).__name__)
                self._state = ReplayState.ERROR
                self._completed_or_stopped_at_utc = _utc_now_iso()
                self._cond.notify_all()

    def _interruptible_sleep(self, wait_s: float, generation: int) -> bool:
        """Sleep up to ``wait_s`` while remaining responsive to pause/stop/speed."""
        remaining = wait_s
        while remaining > 0.0:
            step = min(remaining, 0.05)
            with self._cond:
                while self._state == ReplayState.PAUSED and not self._stop_requested:
                    self._cond.wait(timeout=0.25)
                if self._stop_requested or self._run_generation != generation:
                    return False
                self._cond.wait(timeout=step)
                if self._stop_requested or self._run_generation != generation:
                    return False
            remaining -= step
        return True

    def _record_error_locked(self, code: str, message: str) -> None:
        self._errors.append(
            {
                "timestamp_utc": _utc_now_iso(),
                "code": code,
                "message": message,
            }
        )
        if len(self._errors) > _MAX_RECORDED_ERRORS:
            del self._errors[: len(self._errors) - _MAX_RECORDED_ERRORS]

    def _record_warning_locked(self, code: str, message: str) -> None:
        self._warnings.append(
            {
                "timestamp_utc": _utc_now_iso(),
                "code": code,
                "message": message,
            }
        )
        if len(self._warnings) > _MAX_RECORDED_WARNINGS:
            del self._warnings[: len(self._warnings) - _MAX_RECORDED_WARNINGS]

    def status_snapshot(self) -> dict[str, Any]:
        """Return a thread-safe, path-free, secret-free replay status snapshot."""
        with self._cond:
            return self._snapshot_locked()

    def _snapshot_locked(self) -> dict[str, Any]:
        pct = (
            round((self._frames_replayed / self._total_frames) * 100.0, 2)
            if self._total_frames > 0
            else 0.0
        )
        caster_snap: dict[str, Any]
        if self._caster is not None:
            raw_snap = self._caster.status_snapshot()
            caster_snap = {
                "attached": True,
                "caster_status": raw_snap.get("caster_status", "STOPPED"),
                "active_clients": raw_snap.get("active_clients", 0),
                "rtcm_frames_received": raw_snap.get("rtcm_frames_received", 0),
                "rtcm_frames_transmitted": raw_snap.get("rtcm_frames_transmitted", 0),
                "crc_failures": raw_snap.get("crc_failures", 0),
                "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
            }
        else:
            caster_snap = {
                "attached": False,
                "caster_status": "NOT_ATTACHED",
                "active_clients": 0,
                "rtcm_frames_received": 0,
                "rtcm_frames_transmitted": 0,
                "crc_failures": 0,
                "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
            }

        ds_summary = self._selected_dataset.public_summary() if self._selected_dataset else None
        if ds_summary is not None:
            ds_summary["verified_sha256"] = self._source_sha256
            ds_summary["source_size_bytes"] = self._source_size_bytes

        stations: list[str] = []
        if self._selected_dataset is not None:
            stations = [
                self._selected_dataset.target_station,
                *self._selected_dataset.reference_stations,
            ]

        return {
            "timestamp_utc": _utc_now_iso(),
            "attached": True,
            "session_id": self._session_id,
            "replay_state": str(self._state),
            "source_classification": HISTORICAL_REPLAY_CLASSIFICATION,
            "safety_notice": HISTORICAL_REPLAY_SAFETY_NOTICE,
            "live_cors": False,
            "operational_approved": False,
            "selected_dataset": ds_summary,
            "available_datasets": [d.public_summary() for d in self._datasets.values()],
            "started_at_utc": self._started_at_utc,
            "completed_or_stopped_at_utc": self._completed_or_stopped_at_utc,
            "last_frame_published_utc": self._last_frame_published_utc,
            "first_historical_timestamp_utc": self._first_historical_ts,
            "last_historical_timestamp_utc": self._last_historical_ts,
            "current_historical_timestamp_utc": self._current_historical_ts,
            "replay_speed": self._speed,
            "loop_enabled": self._loop,
            "progress": {
                "frames_replayed": self._frames_replayed,
                "total_frames": self._total_frames,
                "progress_pct": pct,
                "bytes_replayed": self._bytes_replayed,
            },
            "stations": stations,
            "message_type_counts": dict(self._message_type_counts),
            "caster": caster_snap,
            "event_bus": {
                "attached": self._event_bus is not None,
                "events_published": self._event_bus_published,
            },
            "caster_frames_published": self._caster_published,
            "errors": list(self._errors),
            "warnings": list(self._warnings),
        }
