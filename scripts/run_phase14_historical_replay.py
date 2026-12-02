#!/usr/bin/env python3
"""Phase 14B Loopback Historical Data Replay & Control-Plane Demonstration Runner.

Starts a strictly local loopback (127.0.0.1) runtime integrating:
- ``LocalNtripCaster`` (isolated ``NLGCP_VRS_EXP`` + ``NLGCP_TEST`` mountpoints);
- ``BoundedEventBus`` (``nlgcp.events.v1``, ``correction.replay.*``);
- ``HistoricalReplayOrchestrator`` (verified 2011-12-05 IGS08 & 2024-01-26 IGS20);
- ``apps/api`` FastAPI read-only control plane (``/api/v1/replay/status`` + all
  read-only ``/api/v1/*`` telemetry routes).

Strictly loopback-only (127.0.0.1). Operational approval remains FORBIDDEN.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import signal
import sys
import threading
from pathlib import Path
from typing import Any

_SERVICE_SRC = Path(__file__).resolve().parents[1] / "services" / "correction-service" / "src"
if str(_SERVICE_SRC) not in sys.path:
    sys.path.insert(0, str(_SERVICE_SRC))

import uvicorn  # noqa: E402
from nlgcp_api.main import app as fastapi_app  # noqa: E402
from nlgcp_api.v1_router import control_plane_state  # noqa: E402
from nlgcp_correction_service import (  # noqa: E402
    DEFAULT_MOUNTPOINT,
    EXPERIMENTAL_VRS_MOUNTPOINT,
    LOOPBACK_HOST,
)
from nlgcp_correction_service.caster import LocalNtripCaster  # noqa: E402
from nlgcp_correction_service.client import LocalNtripClient  # noqa: E402
from nlgcp_correction_service.config import CasterConfig, ClientConfig  # noqa: E402
from nlgcp_correction_service.events import BoundedEventBus  # noqa: E402
from nlgcp_correction_service.historical_replay import (  # noqa: E402
    DEFAULT_HISTORICAL_DATASETS,
    HistoricalReplayOrchestrator,
)
from nlgcp_correction_service.mountpoints import (  # noqa: E402
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)


def build_parser() -> argparse.ArgumentParser:
    dataset_ids = [d.dataset_id for d in DEFAULT_HISTORICAL_DATASETS]
    parser = argparse.ArgumentParser(
        description="Run NLGCP Phase 14B strictly-loopback historical RTCM replay runtime."
    )
    parser.add_argument(
        "--dataset",
        default=dataset_ids[0],
        choices=dataset_ids,
        help="Verified historical dataset to replay.",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data")),
        help="Read-only path to NLGCP historical data root.",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=30.0,
        help="Replay speed multiplier (e.g., 1.0 real-time, 30.0 = 1s per 30s epoch).",
    )
    parser.add_argument(
        "--loop",
        action="store_true",
        help="Continuously loop the selected historical stream until interrupted.",
    )
    parser.add_argument(
        "--caster-port",
        type=int,
        default=0,
        help="Loopback NTRIP caster port on 127.0.0.1 (0 selects an ephemeral port).",
    )
    parser.add_argument(
        "--api-port",
        type=int,
        default=8000,
        help="Loopback FastAPI control-plane port on 127.0.0.1.",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run one complete fast loopback replay + NTRIP client verification and exit.",
    )
    return parser


def run_smoke_verification(
    *,
    dataset_id: str,
    data_root: Path,
    speed: float,
) -> dict[str, Any]:
    """Execute a repeatable loopback replay + NTRIP client + control-plane smoke check."""
    client_user = "phase14_replay_client"
    client_pass = secrets.token_urlsafe(18)
    source_pass = secrets.token_urlsafe(18)

    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={client_user: client_pass},
        source_credentials={"phase14_src": source_pass},
        max_clients=4,
        max_queue_frames=4096,
        socket_timeout_s=2.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=EXPERIMENTAL_VRS_MOUNTPOINT),
        )
    )
    bus = BoundedEventBus(max_retained=4096)
    caster = LocalNtripCaster(caster_cfg, registry=registry)
    orchestrator = HistoricalReplayOrchestrator(
        data_root=data_root,
        caster=caster,
        event_bus=bus,
        default_speed=speed,
        frame_wait_cap_s=0.001,
    )

    with caster:
        control_plane_state.attached_caster = caster
        control_plane_state.event_bus = bus
        control_plane_state.replay_orchestrator = orchestrator
        try:
            ds = orchestrator.select_dataset(dataset_id)
            client_cfg = ClientConfig(
                host=LOOPBACK_HOST,
                port=caster.port,
                mountpoint=ds.mountpoint,
                username=client_user,
                password=client_pass,
                connect_timeout_s=2.0,
                read_timeout_s=2.0,
            )
            received: list[bytes] = []
            client_err: list[str] = []

            def _recv_worker(expected_frames: int) -> None:
                client = LocalNtripClient(client_cfg)
                try:
                    res = client.receive_frames(
                        max_frames=expected_frames, allow_reconnect=False
                    )
                    for frame in res.valid_frames:
                        received.append(frame.raw)
                    if not res.ok:
                        client_err.append(res.reason or "client receive failed")
                except Exception as exc:  # pragma: no cover - surfaced in report
                    client_err.append(str(exc))

            # Start replay first with backlog retention so subscriber receives every frame
            start_snap = orchestrator.start(dataset_id=dataset_id, speed=speed, loop=False)
            total_frames = int(start_snap["progress"]["total_frames"])
            recv_thread = threading.Thread(
                target=_recv_worker, args=(total_frames,), daemon=True
            )
            recv_thread.start()

            final_snap = orchestrator.wait_until_done(timeout_s=60.0)
            recv_thread.join(timeout=15.0)
            caster_snap = caster.status_snapshot()
        finally:
            control_plane_state.attached_caster = None
            control_plane_state.event_bus = None
            control_plane_state.replay_orchestrator = None

    return {
        "ok": (
            final_snap["replay_state"] == "COMPLETED"
            and len(received) == total_frames
            and not client_err
            and caster_snap["crc_failures"] == 0
        ),
        "dataset_id": dataset_id,
        "frames_expected": total_frames,
        "frames_received_by_ntrip_client": len(received),
        "bytes_received_by_ntrip_client": sum(len(b) for b in received),
        "client_errors": client_err,
        "replay_status": final_snap,
        "event_bus_stats": bus.stats(),
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.smoke:
        report = run_smoke_verification(
            dataset_id=args.dataset,
            data_root=args.data_root,
            speed=max(args.speed, 1000.0),
        )
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["ok"] else 1

    client_user = os.environ.get("NLGCP_REPLAY_NTRIP_USER", "nlgcp_replay_demo")
    client_pass = os.environ.get("NLGCP_REPLAY_NTRIP_PASS") or secrets.token_urlsafe(18)
    source_pass = secrets.token_urlsafe(18)

    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=args.caster_port,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={client_user: client_pass},
        source_credentials={"phase14_src": source_pass},
        max_clients=8,
        max_queue_frames=4096,
        socket_timeout_s=5.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=EXPERIMENTAL_VRS_MOUNTPOINT),
        )
    )
    bus = BoundedEventBus(max_retained=4096)
    caster = LocalNtripCaster(caster_cfg, registry=registry)
    orchestrator = HistoricalReplayOrchestrator(
        data_root=args.data_root,
        caster=caster,
        event_bus=bus,
        default_speed=args.speed,
    )

    api_server = uvicorn.Server(
        uvicorn.Config(
            fastapi_app,
            host=LOOPBACK_HOST,
            port=args.api_port,
            log_level="info",
        )
    )

    def _handle_signal(_signum: int, _frame: Any) -> None:
        api_server.should_exit = True

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    with caster:
        control_plane_state.attached_caster = caster
        control_plane_state.event_bus = bus
        control_plane_state.replay_orchestrator = orchestrator
        try:
            orchestrator.start(dataset_id=args.dataset, speed=args.speed, loop=args.loop)
            print(
                f"NLGCP Phase 14B Historical Replay Runtime ACTIVE on {LOOPBACK_HOST} "
                f"(API :{args.api_port}, Caster :{caster.port}, dataset={args.dataset}, "
                "HISTORICAL DATA REPLAY — NOT LIVE CORS)",
                flush=True,
            )
            api_server.run()
        finally:
            if orchestrator.state in ("LOADING", "RUNNING", "PAUSED"):
                orchestrator.stop()
            control_plane_state.attached_caster = None
            control_plane_state.event_bus = None
            control_plane_state.replay_orchestrator = None
    return 0


if __name__ == "__main__":
    sys.exit(main())
