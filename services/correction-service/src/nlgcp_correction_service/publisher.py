"""Stream publication and bounded per-client fan-out for Phase 12 mountpoints.

Decouples RTCM frame producers (Phase 11 synthetic generator, NTRIP source
push, or future authentic validated sources) from connected NTRIP client
sockets while enforcing:
- fail-closed mountpoint classification checks;
- fail-closed CRC-24Q and RTCM framing validation;
- FIFO message ordering per client;
- bounded per-client queues (no unbounded memory growth, explicit overflow
  accounting instead of silent drop).
"""

from __future__ import annotations

import queue
import threading
from contextlib import suppress
from dataclasses import dataclass

from nlgcp_rtcm_generation.handoff import CorrectionStreamArtifact
from nlgcp_rtcm_generation.models import (
    CorrectionGenerationResult,
    GeneratedCorrectionFrame,
    GenerationMode,
    GenerationStatus,
    OutputClassification,
)
from nlgcp_rtcm_generation.provenance import fingerprint
from nlgcp_rtcm_generation.registry import MessageFamilyRegistry

from nlgcp_correction_service.diagnostics import CasterDiagnostics
from nlgcp_correction_service.mountpoints import MountpointDefinition, MountpointRegistry
from nlgcp_correction_service.validation import (
    FrameValidationError,
    ValidatedRtcmFrame,
    validate_generated_frame,
    validate_rtcm_bytes,
)


class PublicationError(ValueError):
    """Raised when a mountpoint or frame cannot be published."""


@dataclass(slots=True)
class ClientSubscription:
    """Bounded FIFO frame queue for one authenticated NTRIP client."""

    client_id: str
    mountpoint: str
    username: str
    queue: queue.Queue[ValidatedRtcmFrame | None]
    closed: bool = False
    consecutive_overflows: int = 0


class MountpointBroker:
    """Thread-safe publisher/subscriber hub for local synthetic mountpoints."""

    def __init__(
        self,
        registry: MountpointRegistry,
        diagnostics: CasterDiagnostics,
        *,
        max_queue_frames: int = 256,
        max_consecutive_overflows: int = 16,
    ) -> None:
        if max_consecutive_overflows < 1:
            raise PublicationError("max_consecutive_overflows must be >= 1")
        self._registry = registry
        self._diagnostics = diagnostics
        self._max_queue_frames = max_queue_frames
        self._max_consecutive_overflows = max_consecutive_overflows
        self._lock = threading.Lock()
        self._subscribers: dict[str, dict[str, ClientSubscription]] = {
            name: {} for name in registry.names()
        }
        self._backlog: dict[str, list[ValidatedRtcmFrame]] = {
            name: [] for name in registry.names()
        }

    def _require_mountpoint(self, mountpoint: str) -> MountpointDefinition:
        cleaned = mountpoint.lstrip("/")
        definition = self._registry.get(cleaned)
        if definition is None:
            raise PublicationError(f"unknown mountpoint: {mountpoint!r}")
        return definition

    def subscribe(
        self,
        client_id: str,
        mountpoint: str,
        username: str,
        *,
        replay_backlog: bool = True,
    ) -> ClientSubscription:
        definition = self._require_mountpoint(mountpoint)
        q: queue.Queue[ValidatedRtcmFrame | None] = queue.Queue(
            maxsize=self._max_queue_frames
        )
        sub = ClientSubscription(
            client_id=client_id,
            mountpoint=definition.name,
            username=username,
            queue=q,
        )
        with self._lock:
            if replay_backlog:
                for frame in self._backlog[definition.name]:
                    try:
                        q.put_nowait(frame)
                    except queue.Full:
                        self._diagnostics.record_queue_overflow()
                        break
            self._subscribers[definition.name][client_id] = sub
        return sub

    def unsubscribe(self, sub: ClientSubscription) -> None:
        with self._lock:
            sub.closed = True
            self._subscribers.get(sub.mountpoint, {}).pop(sub.client_id, None)
            self._enqueue_sentinel(sub)

    def close_all(self) -> None:
        """Signal end-of-stream to every active subscriber cleanly."""
        with self._lock:
            for subs in self._subscribers.values():
                for sub in subs.values():
                    sub.closed = True
                    self._enqueue_sentinel(sub)
                subs.clear()

    def close_mountpoint_clients(self, mountpoint: str) -> None:
        """Signal end-of-stream to clients on a specific mountpoint."""
        definition = self._require_mountpoint(mountpoint)
        with self._lock:
            subs = self._subscribers[definition.name]
            for sub in subs.values():
                sub.closed = True
                self._enqueue_sentinel(sub)
            subs.clear()

    def clear_backlog(self, mountpoint: str) -> None:
        definition = self._require_mountpoint(mountpoint)
        with self._lock:
            self._backlog[definition.name].clear()

    def publish_validated(
        self,
        mountpoint: str,
        frame: ValidatedRtcmFrame,
        *,
        retain_in_backlog: bool = True,
    ) -> ValidatedRtcmFrame:
        definition = self._require_mountpoint(mountpoint)
        if not definition.accepts_classification(frame.classification):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"mountpoint {definition.name!r} rejected classification "
                f"{frame.classification}"
            )
        self._diagnostics.record_frame_received(
            frame.message_number, len(frame.raw_bytes)
        )
        with self._lock:
            if retain_in_backlog:
                ring = self._backlog[definition.name]
                ring.append(frame)
                if len(ring) > self._max_queue_frames:
                    del ring[: len(ring) - self._max_queue_frames]
            for sub in list(self._subscribers[definition.name].values()):
                if sub.closed:
                    continue
                try:
                    sub.queue.put_nowait(frame)
                    sub.consecutive_overflows = 0
                except queue.Full:
                    self._diagnostics.record_queue_overflow()
                    sub.consecutive_overflows += 1
                    if sub.consecutive_overflows >= self._max_consecutive_overflows:
                        # SEC-13: chronically stalled subscriber is evicted
                        # (closed + sentinel + unsubscribed) instead of
                        # silently dropping frames forever. Healthy
                        # subscribers on the same mountpoint are unaffected.
                        sub.closed = True
                        self._subscribers[definition.name].pop(sub.client_id, None)
                        self._diagnostics.record_queue_overflow_eviction()
                        self._diagnostics.record_fault_event(
                            event_type="QUEUE_OVERFLOW_EVICTION",
                            reason_code="stalled_subscriber_evicted",
                            detail=(
                                f"mountpoint={definition.name} client_id={sub.client_id} "
                                f"consecutive_overflows={sub.consecutive_overflows}"
                            ),
                        )
                        self._enqueue_sentinel(sub)
        return frame

    def publish_raw_frame(
        self,
        mountpoint: str,
        raw_bytes: bytes,
        *,
        classification: OutputClassification = OutputClassification.SYNTHETIC_TEST_ONLY,
        source_id: str = "raw-source",
        retain_in_backlog: bool = True,
    ) -> ValidatedRtcmFrame:
        definition = self._require_mountpoint(mountpoint)
        try:
            validated = validate_rtcm_bytes(
                raw_bytes,
                classification=classification,
                source_id=source_id,
                allow_research_validation=definition.experimental_vrs_only,
            )
        except FrameValidationError as exc:
            if "CRC-24Q" in str(exc):
                self._diagnostics.record_crc_failure()
            else:
                self._diagnostics.record_rejected_frame()
            raise PublicationError(str(exc)) from exc
        return self.publish_validated(
            definition.name, validated, retain_in_backlog=retain_in_backlog
        )

    def publish_phase11_result(
        self,
        mountpoint: str,
        result: CorrectionGenerationResult,
        *,
        artifact: CorrectionStreamArtifact | None = None,
        registry: MessageFamilyRegistry | None = None,
        retain_in_backlog: bool = True,
    ) -> tuple[ValidatedRtcmFrame, ...]:
        """Publish frames from a Phase 11 ``CorrectionGenerationResult``."""
        definition = self._require_mountpoint(mountpoint)
        if result.mode == GenerationMode.VRS:
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                "operational VRS publication is forbidden under current Phase 7/11 gates"
            )
        if result.status != GenerationStatus.ENCODED or not result.frames or result.reason_codes:
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"cannot publish Phase 11 result with status={result.status}, "
                f"frames={len(result.frames)}, reason_codes={result.reason_codes}"
            )
        if not definition.accepts_classification(result.classification):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"mountpoint {definition.name!r} rejected Phase 11 classification "
                f"{result.classification}"
            )
        if artifact is None:
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                "Phase 12 handoff CorrectionStreamArtifact is required for Phase 11 publication"
            )
        if not isinstance(artifact, CorrectionStreamArtifact):
            self._diagnostics.record_rejected_frame()
            raise PublicationError("Phase 12 handoff artifact must be a CorrectionStreamArtifact")
        if (
            not artifact.schema_version
            or not artifact.stream_id
            or not artifact.provenance_fingerprint
        ):
            self._diagnostics.record_rejected_frame()
            raise PublicationError("Phase 12 handoff artifact provenance is incomplete")
        if result.provenance and artifact.provenance_fingerprint != fingerprint(result.provenance):
            self._diagnostics.record_rejected_frame()
            raise PublicationError("Phase 12 handoff artifact provenance_fingerprint mismatch")
        if artifact.decision_id != result.decision_id:
            self._diagnostics.record_rejected_frame()
            raise PublicationError("Phase 12 handoff artifact decision_id mismatch")
        if artifact.mode == str(GenerationMode.VRS) or artifact.mode != str(result.mode):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"Phase 12 handoff artifact mode {artifact.mode!r} is invalid or mismatched"
            )
        if artifact.generation_status != str(GenerationStatus.ENCODED):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"Phase 12 handoff artifact generation_status={artifact.generation_status!r} "
                "is not ENCODED"
            )
        if not definition.accepts_classification(artifact.classification):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"mountpoint {definition.name!r} rejected artifact classification "
                f"{artifact.classification}"
            )
        for frame in result.frames:
            if frame.message_family not in artifact.message_families:
                self._diagnostics.record_rejected_frame()
                raise PublicationError(
                    f"frame family {frame.message_family!r} is absent from "
                    "Phase 12 handoff artifact message_families"
                )
        # Validate every frame before publishing any frame (atomic fail-closed).
        validated_frames: list[ValidatedRtcmFrame] = []
        for frame in result.frames:
            try:
                validated = validate_generated_frame(
                    frame,
                    source_id=f"phase11:{result.request_id}",
                    registry=registry,
                )
            except FrameValidationError as exc:
                if "CRC-24Q" in str(exc):
                    self._diagnostics.record_crc_failure()
                else:
                    self._diagnostics.record_rejected_frame()
                raise PublicationError(str(exc)) from exc
            validated_frames.append(validated)
        published: list[ValidatedRtcmFrame] = []
        for validated in validated_frames:
            published.append(
                self.publish_validated(
                    definition.name,
                    validated,
                    retain_in_backlog=retain_in_backlog,
                )
            )
        return tuple(published)

    def publish_experimental_vrs_frames(
        self,
        mountpoint: str,
        frames: tuple[GeneratedCorrectionFrame, ...],
        *,
        artifact: CorrectionStreamArtifact | None = None,
        registry: MessageFamilyRegistry | None = None,
        retain_in_backlog: bool = True,
    ) -> tuple[ValidatedRtcmFrame, ...]:
        """Publish RESEARCH_VALIDATION experimental VRS frames to an isolated VRS mountpoint.

        Strictly isolated from synthetic-only mountpoints (e.g. ``NLGCP_TEST``) and
        strictly rejects ``OPERATIONAL_APPROVED`` or ``SYNTHETIC_TEST_ONLY`` frames.
        """
        definition = self._require_mountpoint(mountpoint)
        if not definition.experimental_vrs_only:
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"mountpoint {definition.name!r} is not an isolated experimental_vrs_only "
                "research mountpoint"
            )
        if not frames:
            self._diagnostics.record_rejected_frame()
            raise PublicationError("experimental VRS publication requires at least one frame")
        if artifact is None or not isinstance(artifact, CorrectionStreamArtifact):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                "CorrectionStreamArtifact is required for experimental VRS publication"
            )
        if (
            not artifact.schema_version
            or not artifact.stream_id
            or not artifact.virtual_station_id
            or not artifact.provenance_fingerprint
        ):
            self._diagnostics.record_rejected_frame()
            raise PublicationError("experimental VRS artifact provenance is incomplete")
        if artifact.mode not in ("VRS_EXPERIMENTAL", "VRS_EXPERIMENTAL_FIXED"):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                "experimental VRS artifact mode must be 'VRS_EXPERIMENTAL' or "
                f"'VRS_EXPERIMENTAL_FIXED', got {artifact.mode!r}"
            )
        if artifact.generation_status != str(GenerationStatus.ENCODED):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"experimental VRS artifact generation_status={artifact.generation_status!r} "
                "is not ENCODED"
            )
        if not definition.accepts_classification(artifact.classification):
            self._diagnostics.record_rejected_frame()
            raise PublicationError(
                f"mountpoint {definition.name!r} rejected experimental VRS artifact "
                f"classification {artifact.classification!r}"
            )
        validated_frames: list[ValidatedRtcmFrame] = []
        for frame in frames:
            if frame.message_family not in artifact.message_families:
                self._diagnostics.record_rejected_frame()
                raise PublicationError(
                    f"frame family {frame.message_family!r} is absent from artifact"
                )
            if not definition.accepts_classification(frame.classification):
                self._diagnostics.record_rejected_frame()
                raise PublicationError(
                    f"mountpoint {definition.name!r} rejected frame classification "
                    f"{frame.classification}"
                )
            try:
                validated = validate_generated_frame(
                    frame,
                    source_id=f"phase7-vrs:{artifact.virtual_station_id}",
                    registry=registry,
                    allow_research_validation=True,
                )
            except FrameValidationError as exc:
                if "CRC-24Q" in str(exc):
                    self._diagnostics.record_crc_failure()
                else:
                    self._diagnostics.record_rejected_frame()
                raise PublicationError(str(exc)) from exc
            validated_frames.append(validated)
        published: list[ValidatedRtcmFrame] = []
        for validated in validated_frames:
            published.append(
                self.publish_validated(
                    definition.name,
                    validated,
                    retain_in_backlog=retain_in_backlog,
                )
            )
        return tuple(published)

    @staticmethod
    def _enqueue_sentinel(sub: ClientSubscription) -> None:
        try:
            sub.queue.put_nowait(None)
        except queue.Full:
            with suppress(queue.Empty):
                sub.queue.get_nowait()
            with suppress(queue.Full):
                sub.queue.put_nowait(None)
