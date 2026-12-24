"""Supervised runtime attachment for the control-plane API (WS3).

The deployed API previously attached nothing: replay/processing/caster
managers existed only in scripts/tests that mutated ``control_plane_state``
by hand, so the containerised API always reported ``NOT_ATTACHED``.

This module owns the supervised lifecycle instead:

* ``attach_runtime`` — builds one ``BoundedEventBus`` + loopback
  ``LocalNtripCaster`` (ephemeral port, generated ephemeral credentials,
  never exposed) + ``HistoricalReplayOrchestrator``, and attaches a
  ``GnssProcessingManager`` only when its hard prerequisites (RTKLIB
  ``rnx2rtkp`` on PATH) are actually present. Anything missing leaves the
  component detached with an honest ``DEGRADED``/``NOT_ATTACHED`` reason in
  ``runtime_status`` — never a fabricated operational state.
* ``detach_runtime`` — stops any active replay, stops the caster, clears
  state. Idempotent; safe to call when nothing is attached.
* Control-plane writes (replay start/pause/… and processing runs) are gated
  by ``control_gate``: disabled by default (``NLGCP_CONTROL_ENABLED``),
  and when enabled a bearer token (``NLGCP_CONTROL_TOKEN``) is required,
  compared in constant time. This is a lab gate, not production auth
  (see WS6); it exists so no unauthenticated POST surface ever appears.

No filesystem paths or credentials are ever returned in status payloads.
"""

from __future__ import annotations

import logging
import secrets
import shutil
import threading
from contextlib import suppress
from pathlib import Path
from typing import Any

from nlgcp_api.config import (
    preflight_data_root,
    resolve_data_root,
    settings,
    verify_bearer_token,
)

logger = logging.getLogger("nlgcp_api.runtime")

_MAX_PROCESSING_ERRORS = 20


def _default_runtime_status() -> dict[str, Any]:
    return {
        "state": "NOT_ATTACHED",
        "reason": "runtime attachment has not run",
        "caster": "NOT_ATTACHED",
        "replay": "NOT_ATTACHED",
        "processing": "NOT_ATTACHED",
        "network_engine": "NOT_ATTACHED",
        "control_enabled": bool(settings.control_enabled),
        "data_root_preflight": "NOT_RUN",
    }


class RuntimeSupervisor:
    """Owns attached managers and the processing-job thread."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._processing_thread: threading.Thread | None = None
        self._processing_errors: list[dict[str, str]] = []

    # -- status ------------------------------------------------------------
    def record_processing_error(self, code: str, message: str) -> None:
        with self._lock:
            self._processing_errors.append({"code": code, "message": message})
            del self._processing_errors[:-_MAX_PROCESSING_ERRORS]

    # -- lifecycle ---------------------------------------------------------
    def attach(self) -> dict[str, Any]:
        """Attach supervised managers if prerequisites exist. Idempotent."""
        from nlgcp_api import v1_router as router_module

        state = router_module.control_plane_state
        with self._lock:
            if state.replay_orchestrator is not None or state.attached_caster is not None:
                return dict(state.runtime_status)

            status = _default_runtime_status()
            status["control_enabled"] = bool(settings.control_enabled)
            try:
                data_root = resolve_data_root(settings)
            except Exception as exc:  # fail closed, honestly reported
                status.update(
                    state="DEGRADED",
                    reason=f"data root unavailable ({type(exc).__name__})",
                    data_root_preflight="FAILED",
                )
                state.runtime_status = status
                return dict(status)

            # AUD-14 preflight: mandatory storage must be present, inside
            # the configured root, and writable/readable by THIS process
            # (the deployment container's unprivileged user) before any
            # manager attaches. Catalogue serving continues; runtime
            # reports DEGRADED — never ready — until preflight passes.
            # The application never creates directories implicitly; the
            # deployment preflight tool (scripts/preflight_data_root.py,
            # invoked by deploy.sh with --create) owns creation.
            problems = preflight_data_root(data_root)
            if problems:
                status.update(
                    state="DEGRADED",
                    reason="data-root preflight failed",
                    data_root_preflight="FAILED",
                    data_root_problems=problems,
                )
                state.runtime_status = status
                return dict(status)
            status["data_root_preflight"] = "OK"

            try:
                from nlgcp_correction_service import (
                    DEFAULT_MOUNTPOINT,
                    EXPERIMENTAL_VRS_MOUNTPOINT,
                )
                from nlgcp_correction_service.caster import LocalNtripCaster
                from nlgcp_correction_service.config import CasterConfig
                from nlgcp_correction_service.events import BoundedEventBus
                from nlgcp_correction_service.historical_replay import (
                    HistoricalReplayOrchestrator,
                )
                from nlgcp_correction_service.mountpoints import (
                    MountpointDefinition,
                    MountpointRegistry,
                    experimental_vrs_mountpoint,
                )

                bus = BoundedEventBus(max_retained=4096)
                caster_cfg = CasterConfig(
                    host="127.0.0.1",
                    port=0,
                    mountpoint=DEFAULT_MOUNTPOINT,
                    client_credentials={"ws3_replay_client": secrets.token_urlsafe(18)},
                    source_credentials={"ws3_replay_src": secrets.token_urlsafe(18)},
                    max_clients=4,
                    max_queue_frames=4096,
                    socket_timeout_s=5.0,
                )
                registry = MountpointRegistry(
                    (
                        MountpointDefinition(name=DEFAULT_MOUNTPOINT),
                        experimental_vrs_mountpoint(name=EXPERIMENTAL_VRS_MOUNTPOINT),
                    )
                )
                caster = LocalNtripCaster(caster_cfg, registry=registry)
                caster.start()
                orchestrator = HistoricalReplayOrchestrator(
                    data_root=Path(data_root),
                    caster=caster,
                    event_bus=bus,
                    default_speed=float(settings.replay_speed),
                )
                state.attached_caster = caster
                state.event_bus = bus
                state.replay_orchestrator = orchestrator
                status.update(
                    state="AVAILABLE",
                    reason="replay runtime attached (loopback caster, ephemeral internal port)",
                    caster="ATTACHED",
                    replay="ATTACHED",
                )
            except Exception as exc:
                logger.warning("runtime attach failed: %s", type(exc).__name__)
                status.update(
                    state="DEGRADED",
                    reason=f"replay runtime attach failed ({type(exc).__name__})",
                )
                state.runtime_status = status
                return dict(status)

            # Processing manager needs the pinned RTKLIB binary; without it
            # the component stays honestly detached (source runtime has it).
            processing_status = "NOT_ATTACHED"
            if shutil.which("rnx2rtkp") is None:
                processing_status = "NOT_ATTACHED"
                status["processing_reason"] = (
                    "rnx2rtkp not on PATH in this runtime (processing unavailable)"
                )
            else:
                try:
                    from nlgcp_correction_service.gnss_processing import (
                        GnssProcessingManager,
                    )

                    # In the container the station catalogues live under the
                    # packaged assets root (NLGCP_API_ASSETS_ROOT=/app/assets
                    # mirrors the repo layout); on the host the manager's
                    # repo-root default applies.
                    manager_kwargs: dict[str, Any] = {}
                    if settings.api_assets_root is not None:
                        manager_kwargs["repo_root"] = Path(settings.api_assets_root)
                    manager = GnssProcessingManager(
                        data_root=Path(data_root),
                        caster=state.attached_caster,
                        event_bus=state.event_bus,
                        **manager_kwargs,
                    )
                    state.processing_manager = manager
                    processing_status = "ATTACHED"
                except Exception as exc:
                    logger.warning("processing attach failed: %s", type(exc).__name__)
                    status["processing_reason"] = f"processing attach failed ({type(exc).__name__})"
            status["processing"] = processing_status

            # WS5 rover-aware network engine (decision/streaming layer).
            # Construction is cheap (catalogue only; archived datasets load
            # lazily inside the provider on first generation).
            try:
                from nlgcp_correction_service.network_engine import (
                    ArchivedFixedVrsProvider,
                    EngineConfig,
                    NetworkRtkEngine,
                    StationRecord,
                )

                stations: dict[str, StationRecord] = {}
                for record in router_module._load_verified_station_catalogue():
                    chosen = None
                    for epoch in record.get("epochs", []):
                        if epoch.get("truth_ready") and epoch.get("ecef_x_m"):
                            chosen = epoch  # keep latest truth-ready epoch
                    if chosen is not None:
                        stations[record["station_id"]] = StationRecord(
                            station_id=record["station_id"],
                            ecef_m=(
                                float(chosen["ecef_x_m"]),
                                float(chosen["ecef_y_m"]),
                                float(chosen["ecef_z_m"]),
                            ),
                            reference_frame=str(chosen.get("reference_frame") or ""),
                            coordinate_epoch=str(chosen.get("coordinate_epoch") or ""),
                        )
                if stations:
                    state.network_engine = NetworkRtkEngine(
                        stations=stations,
                        config=EngineConfig(),
                        provider=ArchivedFixedVrsProvider(Path(data_root)),
                    )
                    status["network_engine"] = "ATTACHED"
                else:
                    status["network_reason"] = "no truth-ready catalogue stations"
            except Exception as exc:
                logger.warning("network engine attach failed: %s", type(exc).__name__)
                status["network_reason"] = f"engine attach failed ({type(exc).__name__})"
            if processing_status != "ATTACHED":
                status["state"] = "DEGRADED"
                status["reason"] = "replay attached; processing unavailable in this runtime"
            state.runtime_status = status
            return dict(status)

    def detach(self) -> None:
        """Stop active work and clear attachments. Idempotent."""
        from nlgcp_api import v1_router as router_module

        state = router_module.control_plane_state
        with self._lock:
            thread = self._processing_thread
            orchestrator = state.replay_orchestrator
            caster = state.attached_caster
        if orchestrator is not None:
            with suppress(Exception):
                orchestrator.stop(timeout_s=5.0)
        if caster is not None:
            with suppress(Exception):
                caster.stop()
        with self._lock:
            if thread is not None and thread.is_alive():
                # Processing runs are bounded by dataset size; join briefly
                # then abandon the (daemon) thread — recorded honestly.
                thread.join(timeout=5.0)
            state.attached_caster = None
            state.event_bus = None
            state.replay_orchestrator = None
            state.processing_manager = None
            state.network_engine = None
            state.runtime_status = _default_runtime_status()
            state.runtime_status["reason"] = "detached at shutdown"

    # -- processing jobs -----------------------------------------------------
    def start_processing_run(self, config: Any) -> dict[str, Any]:
        """Run one processing job on a single supervised worker thread."""
        from nlgcp_api import v1_router as router_module

        manager = router_module.control_plane_state.processing_manager
        if manager is None:
            return {"accepted": False, "reason": "processing manager not attached"}
        with self._lock:
            if self._processing_thread is not None and self._processing_thread.is_alive():
                return {"accepted": False, "reason": "processing run already active"}

            def _run() -> None:
                try:
                    manager.run_processing(config)
                except Exception as exc:  # recorded, never raised into HTTP layer
                    self.record_processing_error(
                        type(exc).__name__, "processing run failed (see manager status)"
                    )

            self._processing_thread = threading.Thread(
                target=_run, name="nlgcp-processing-run", daemon=True
            )
            self._processing_thread.start()
            return {"accepted": True, "reason": "processing run started"}

    # -- control gate --------------------------------------------------------
    def control_gate(
        self,
        authorization: str | None,
        supplied_control_token: str | None = None,
    ) -> tuple[bool, str]:
        """Return (allowed, reason). Disabled by default; token required when on.

        AUD-02 two-token transport: the deployment proxy presents the read
        token in ``Authorization`` (satisfying the router-level read-token
        dependency, which applies to POSTs too) and the control token in
        ``X-NLGCP-Control-Token``. A present custom header — including an
        empty or whitespace-only value — is authoritative and never falls
        back to ``Authorization``. Only when the custom header is absent
        (``None``) does the legacy Bearer parsing below apply, preserving
        lab/direct-API callers.
        """
        if not settings.control_enabled:
            return False, "CONTROL_DISABLED"
        if not settings.control_token and not settings.control_token_hash:
            return False, "CONTROL_TOKEN_NOT_CONFIGURED"
        if supplied_control_token is not None:
            supplied = supplied_control_token.strip()
        else:
            supplied = ""
            if authorization and authorization.lower().startswith("bearer "):
                supplied = authorization[7:].strip()
        if not verify_bearer_token(
            supplied,
            plaintext=settings.control_token,
            pbkdf2_hash=settings.control_token_hash,
        ):
            return False, "UNAUTHORIZED"
        return True, "OK"


supervisor = RuntimeSupervisor()
