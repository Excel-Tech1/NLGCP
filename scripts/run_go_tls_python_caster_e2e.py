#!/usr/bin/env python3
"""Sprint S2 E2E: Go ingestor (validated TLS) <-> Python TLS NTRIP caster.

SYNTHETIC TEST DATA — NOT VALID FOR NAVIGATION OR SCIENTIFIC RESULTS.
Frames are the Phase 11 synthetic bundle published on a loopback TLS
caster with ephemeral credentials and an ephemeral self-signed cert
(generated in a temp dir, never committed). The Go ingestor binary is
built from this repo and pointed at the caster with
NLGCP_NTRIP_TLS=1 + NLGCP_NTRIP_TLS_CA_FILE + server name ``localhost``.
PASS = ingestor reports >=3 frames received over the TLS stream, then
exits 0 on SIGTERM. Loopback only; no live source is contacted.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
for _rel in (
    "research/rover_benchmark/src",
    "research/single_base_rtk/src",
    "research/vrs_generator/src",
    "research/atmospheric_model/src",
    "research/rtcm_generation/src",
    "research/rtcm_replay/src",
    "research/ntrip_ingestion/src",
    "services/correction-service/src",
):
    _p = str(_REPO_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from nlgcp_correction_service import LOOPBACK_HOST  # noqa: E402
from nlgcp_correction_service.caster import LocalNtripCaster  # noqa: E402
from nlgcp_correction_service.config import CasterConfig  # noqa: E402
from nlgcp_correction_service.pipeline import generate_phase11_synthetic_bundle  # noqa: E402
from nlgcp_rtcm_generation.generator import CorrectionGenerator  # noqa: E402

USER = "sprint_e2e_user"
PASS = "sprint_e2e_ephemeral_secret"
SRC = "sprint_e2e_src"
SRC_PASS = "sprint_e2e_src_secret"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind((LOOPBACK_HOST, 0))
        return int(sock.getsockname()[1])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=3)
    parser.add_argument("--timeout-s", type=float, default=30.0)
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="nlgcp-go-tls-e2e-") as tmp:
        tmp_path = Path(tmp)
        cert = tmp_path / "caster.crt"
        key = tmp_path / "caster.key"
        subprocess.run(
            [
                "openssl", "req", "-x509", "-newkey", "rsa:2048",
                "-keyout", str(key), "-out", str(cert), "-days", "1", "-nodes",
                "-subj", "/CN=localhost",
                "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1",
            ],
            check=True,
            capture_output=True,
        )
        # Build the Go ingestor from this repo.
        binary = tmp_path / "ingestor"
        subprocess.run(
            ["go", "build", "-o", str(binary), "./cmd/ingestor"],
            cwd=_REPO_ROOT / "services" / "gnss-ingestor",
            check=True,
            capture_output=True,
        )
        caster_port = _free_port()
        health_port = _free_port()
        caster = LocalNtripCaster(
            CasterConfig(
                host=LOOPBACK_HOST,
                port=caster_port,
                mountpoint="NLGCP_TEST",
                client_credentials={USER: PASS},
                source_credentials={SRC: SRC_PASS},
                tls_cert_file=str(cert),
                tls_key_file=str(key),
            )
        )
        caster.start()
        try:
            bundle = generate_phase11_synthetic_bundle()
            generator = CorrectionGenerator()
            for res in bundle[: args.frames]:
                caster.publish_phase11_result(res, artifact=generator.handoff(res))
            env = {
                **os.environ,
                "NLGCP_NTRIP_HOST": LOOPBACK_HOST,
                "NLGCP_NTRIP_PORT": str(caster_port),
                "NLGCP_NTRIP_MOUNTPOINT": "NLGCP_TEST",
                "NLGCP_NTRIP_USERNAME": USER,
                "NLGCP_NTRIP_PASSWORD": PASS,
                "NLGCP_NTRIP_TLS": "1",
                "NLGCP_NTRIP_TLS_CA_FILE": str(cert),
                "NLGCP_NTRIP_TLS_SERVER_NAME": "localhost",
                "NLGCP_INGESTOR_ADDRESS": f"{LOOPBACK_HOST}:{health_port}",
            }
            proc = subprocess.Popen(
                [str(binary)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
            )
            try:
                deadline = time.time() + args.timeout_s
                status: dict[str, Any] = {}
                frames = 0
                while time.time() < deadline:
                    if proc.poll() is not None:
                        break
                    try:
                        with urllib.request.urlopen(
                            f"http://{LOOPBACK_HOST}:{health_port}/status", timeout=2
                        ) as resp:
                            status = json.loads(resp.read().decode("utf-8"))
                        frames = int(
                            status.get("ingestion", {}).get("frames_received", 0)
                        )
                        if frames >= args.frames:
                            break
                    except (OSError, ValueError):
                        pass
                    time.sleep(0.25)
                proc.send_signal(signal.SIGTERM)
                out, _ = proc.communicate(timeout=10)
                ok = frames >= args.frames and proc.returncode == 0
                print(
                    json.dumps(
                        {
                            "result": "PASS" if ok else "FAIL",
                            "frames_received": frames,
                            "expected_frames": args.frames,
                            "ingestor_exit_code": proc.returncode,
                            "transport": "go-validated-tls->python-tls-caster (loopback)",
                            "data": "SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS",
                            "caster_tls_enabled": caster.status_snapshot().get("tls_enabled"),
                        },
                        indent=2,
                    )
                )
                if not ok:
                    print(out.decode("utf-8", errors="replace")[-2000:], file=sys.stderr)
                return 0 if ok else 1
            finally:
                if proc.poll() is None:
                    proc.kill()
        finally:
            caster.stop()


if __name__ == "__main__":
    raise SystemExit(main())
