#!/usr/bin/env python3
"""Phase 14C Loopback GNSS Processing & Correction-Generation CLI Runner.

Executes a reproducible Phase 14C pipeline run from verified raw historical
Nigerian GNSS RINEX observations and broadcast navigation files:
  Raw RINEX -> Read-Only Staging -> Phase 4 QC -> GNSS Processing (optional
  pinned RTKLIB v2.4.2-p13) -> Independent RTCM 3.2 Generation (1005 + 1074)
  -> 3-Stage RTCM Validation (Phase 9 + spec_decoder + RTKLIB convbin)
  -> BoundedEventBus + optional loopback LocalNtripCaster (127.0.0.1).

Strictly loopback-only (127.0.0.1). Never modifies immutable raw GNSS archives.
Operational approval remains FORBIDDEN.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from pathlib import Path
from typing import Any

_SERVICE_SRC = Path(__file__).resolve().parents[1] / "services" / "correction-service" / "src"
if str(_SERVICE_SRC) not in sys.path:
    sys.path.insert(0, str(_SERVICE_SRC))

from nlgcp_correction_service import (  # noqa: E402
    DEFAULT_MOUNTPOINT,
    EXPERIMENTAL_VRS_MOUNTPOINT,
    LOOPBACK_HOST,
)
from nlgcp_correction_service.caster import LocalNtripCaster  # noqa: E402
from nlgcp_correction_service.client import LocalNtripClient  # noqa: E402
from nlgcp_correction_service.config import CasterConfig, ClientConfig  # noqa: E402
from nlgcp_correction_service.events import BoundedEventBus  # noqa: E402
from nlgcp_correction_service.gnss_processing import (  # noqa: E402
    DEFAULT_RAW_GNSS_DATASETS,
    GnssProcessingConfig,
    GnssProcessingManager,
    GnssProcessingMode,
)
from nlgcp_correction_service.mountpoints import (  # noqa: E402
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)


def _build_caster() -> tuple[LocalNtripCaster, str, str]:
    user = "phase14c_lab_client"
    secret = f"Phase14C_Lab_{secrets.token_hex(8)}!"
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: secret},
        source_credentials={"phase14c_src": f"Phase14C_Src_{secrets.token_hex(8)}!"},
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
    return LocalNtripCaster(cfg, registry=registry), user, secret


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run reproducible Phase 14C historical GNSS processing & RTCM generation."
    )
    parser.add_argument(
        "--dataset",
        default="2011-12-05_igs08_raw_nignet",
        choices=[d.dataset_id for d in DEFAULT_RAW_GNSS_DATASETS],
        help="Verified raw historical GNSS dataset identifier.",
    )
    parser.add_argument(
        "--mode",
        default=str(GnssProcessingMode.SINGLE_BASE_RTCM),
        choices=[str(m) for m in GnssProcessingMode],
        help="Processing workflow mode.",
    )
    parser.add_argument("--ref-station", default=None, help="Reference station ID.")
    parser.add_argument("--rover-station", default=None, help="Secondary/target station ID.")
    parser.add_argument("--rtklib-mode", default="static", choices=["static", "kinematic"])
    parser.add_argument("--max-epochs", type=int, default=30, help="Epoch limit for run.")
    parser.add_argument("--epoch-stride", type=int, default=1, help="RINEX epoch stride.")
    parser.add_argument("--run-rtklib", action="store_true", help="Also run pinned rnx2rtkp.")
    parser.add_argument(
        "--publish-to-caster",
        action="store_true",
        help="Publish validated RESEARCH_VALIDATION RTCM frames to loopback NLGCP_VRS_EXP.",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data")),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Isolated derived output directory (must not be inside raw/ or incoming/).",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run end-to-end processing + loopback NTRIP client byte-exact check.",
    )
    args = parser.parse_args(argv)

    bus = BoundedEventBus(max_retained=256)
    publish = bool(args.publish_to_caster or args.smoke)
    config = GnssProcessingConfig(
        dataset_id=args.dataset,
        processing_mode=GnssProcessingMode(args.mode),
        reference_station_id=args.ref_station,
        secondary_station_id=args.rover_station,
        rtklib_mode=args.rtklib_mode,
        max_epochs=args.max_epochs,
        epoch_stride=args.epoch_stride,
        run_rtklib_baseline=bool(args.run_rtklib),
        publish_to_caster=publish,
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        output_dir=str(args.output_dir),
    )

    ntrip_verification: dict[str, Any] | None = None
    if publish:
        caster, user, secret = _build_caster()
        with caster:
            mgr = GnssProcessingManager(
                data_root=args.data_root,
                caster=caster,
                event_bus=bus,
            )
            manifest = mgr.run_processing(config)
            gen = manifest.get("generated_corrections")
            if args.smoke and isinstance(gen, dict) and gen.get("frame_count", 0) > 0:
                expected_frames = int(gen["frame_count"])
                client = LocalNtripClient(
                    ClientConfig(
                        host=LOOPBACK_HOST,
                        port=caster.port,
                        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
                        username=user,
                        password=secret,
                        connect_timeout_s=2.0,
                        read_timeout_s=2.0,
                    )
                )
                recv = client.receive_frames(max_frames=expected_frames, allow_reconnect=False)
                recv_bytes = b"".join(f.raw for f in recv.valid_frames)
                ntrip_verification = {
                    "ok": recv.ok and len(recv.valid_frames) == expected_frames,
                    "frames_received": len(recv.valid_frames),
                    "frames_expected": expected_frames,
                    "bytes_received": len(recv_bytes),
                    "byte_exact_sha256_match": (
                        len(recv_bytes) == int(gen["stream_bytes_len"])
                        and gen["stream_sha256"]
                        == __import__("hashlib").sha256(recv_bytes).hexdigest()
                    ),
                }
            status_snap = mgr.status_snapshot()
    else:
        mgr = GnssProcessingManager(data_root=args.data_root, event_bus=bus)
        manifest = mgr.run_processing(config)
        status_snap = mgr.status_snapshot()

    report = {
        "ok": manifest["status"] in ("COMPLETED", "CORRECTION_GENERATION_COMPLETED")
        and (ntrip_verification["ok"] if ntrip_verification is not None else True),
        "manifest": manifest,
        "event_bus_stats": bus.stats(),
        "ntrip_loopback_verification": ntrip_verification,
        "status_snapshot": status_snap,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
