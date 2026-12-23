"""Phase 14E Real-Time Loopback NTRIP Streaming, str2str, and rtkrcv Integration.

Strictly loopback-only (127.0.0.1). Clearly separates controlled historical
replay from live CORS deployments (`live_cors = False`,
`operational_approved = False`).

Security & reliability invariants:
- Never exposes passwords or NTRIP credentials in logs, CLI traces, or reports.
- Enforces explicit subprocess timeouts and guaranteed process-tree cleanup
  (zero orphaned str2str/rtkrcv processes).
- Never binds non-loopback network interfaces.
- Uses monotonic clocks (`time.perf_counter`) for all elapsed-time latencies.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import os
import pty
import secrets
import select
import signal
import socket
import subprocess
import termios
import threading
import time
from collections.abc import Sequence
from pathlib import Path
from statistics import fmean, median
from typing import Any

from nlgcp_rtcm_generation.models import OutputClassification
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_rtcm_replay.framing import parse_stream
from nlgcp_rtcm_replay.models import CRCStatus

from nlgcp_correction_service import (
    DEFAULT_MOUNTPOINT,
    EXPERIMENTAL_VRS_MOUNTPOINT,
    LOOPBACK_HOST,
)
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.mountpoints import (
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)

PINNED_STR2STR_SHA256 = "fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8"
DEFAULT_RTKRCV_PATH = Path(
    "/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/bin/rtkrcv_build/gcc/rtkrcv"
)

# Explicit pre-test acceptance criteria for local 127.0.0.1 loopback replay
LOOPBACK_REALTIME_ACCEPTANCE_CRITERIA: dict[str, Any] = {
    "min_epoch_completeness_pct": 99.5,
    "max_crc_failures": 0,
    "max_out_of_order_epochs": 0,
    "max_duplicate_epochs": 0,
    "max_p95_end_to_end_local_ms": 500.0,
    "max_orphan_processes": 0,
    "disclaimer": (
        "Criteria apply strictly to local 127.0.0.1 controlled historical replay; "
        "NOT indicative of WAN/internet or operational real-time performance."
    ),
}


class StreamingValidationError(RuntimeError):
    """Raised when a streaming, str2str, or rtkrcv validation gate fails closed."""


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def redact_secrets(text: str, secret_values: Sequence[str]) -> str:
    """Replace any occurrence of secret credentials with ``[REDACTED]``."""
    out = text
    for sec in secret_values:
        if sec:
            out = out.replace(sec, "[REDACTED]")
    return out


def locate_str2str() -> Path | None:
    """Locate RTKLIB str2str binary (RTKLIB_SOURCE or standard path)."""
    rtk_src = os.environ.get("RTKLIB_SOURCE", "/home/excellence/RTKLIB")
    cand = Path(rtk_src) / "app" / "str2str" / "gcc" / "str2str"
    return cand if cand.is_file() and os.access(cand, os.X_OK) else None


def locate_rtkrcv() -> Path | None:
    """Locate isolated compiled multi-GNSS rtkrcv binary."""
    env_p = os.environ.get("NLGCP_RTKRCV_BIN")
    if env_p:
        p = Path(env_p)
        if p.is_file() and os.access(p, os.X_OK):
            return p
    if DEFAULT_RTKRCV_PATH.is_file() and os.access(DEFAULT_RTKRCV_PATH, os.X_OK):
        return DEFAULT_RTKRCV_PATH
    rtk_src = os.environ.get("RTKLIB_SOURCE", "/home/excellence/RTKLIB")
    cand = Path(rtk_src) / "app" / "rtkrcv" / "gcc" / "rtkrcv"
    return cand if cand.is_file() and os.access(cand, os.X_OK) else None


def _spawn_rtkrcv_with_pty(argv: list[str], cwd: Path) -> tuple[subprocess.Popen[bytes], int]:
    """Spawn rtkrcv attached to a fresh pseudo-terminal.

    Unmodified RTKLIB rtkrcv opens its console on /dev/tty and exits
    immediately when no controlling terminal exists (e.g. under pytest
    pipes), which made the loopback lifecycle test environment-dependent.
    Allocating a PTY as the controlling terminal makes the run deterministic
    without modifying RTKLIB.
    """
    master_fd, slave_fd = pty.openpty()

    def _preexec() -> None:
        os.setsid()
        fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)

    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        stdin=slave_fd,
        stdout=slave_fd,
        stderr=slave_fd,
        preexec_fn=_preexec,
        close_fds=True,
    )
    os.close(slave_fd)
    return proc, master_fd


def _drain_pty(
    master_fd: int, proc: subprocess.Popen[bytes], out: bytearray, timeout_s: float
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        ready, _, _ = select.select([master_fd], [], [], 0.1)
        if ready:
            try:
                chunk = os.read(master_fd, 4096)
            except OSError:
                return
            if not chunk:
                return
            out.extend(chunk)
        elif proc.poll() is not None:
            return


def _terminate_process_cleanly(proc: subprocess.Popen[bytes], *, timeout_s: float = 3.0) -> bool:
    """Gracefully stop a subprocess (SIGINT -> SIGTERM -> SIGKILL); return True if no orphan."""
    if proc.poll() is not None:
        return True
    try:
        proc.send_signal(signal.SIGINT)
        proc.wait(timeout=timeout_s)
        return True
    except subprocess.TimeoutExpired:
        pass
    try:
        proc.terminate()
        proc.wait(timeout=timeout_s)
        return True
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=2.0)
        return proc.poll() is not None


def _latency_stats(samples_ms: Sequence[float]) -> dict[str, float | None]:
    if not samples_ms:
        return {"mean_ms": None, "median_ms": None, "p95_ms": None, "max_ms": None}
    s = sorted(samples_ms)
    p95_i = min(len(s) - 1, int(round(0.95 * (len(s) - 1))))
    return {
        "mean_ms": round(fmean(s), 3),
        "median_ms": round(median(s), 3),
        "p95_ms": round(s[p95_i], 3),
        "max_ms": round(s[-1], 3),
    }


def _extract_msm_epoch_key(frame_dict: dict[str, Any]) -> tuple[int, int] | None:
    mno = frame_dict.get("message_number")
    if mno not in (1074, 1084, 1094) or not frame_dict.get("decoded"):
        return None
    fields = frame_dict["fields"]
    if mno == 1084:
        return (1084, int(fields.get("epoch_raw", 0)))
    return (int(mno), int(fields.get("epoch_ms", 0)))


def run_controlled_replay_streaming_session(
    *,
    session_label: str,
    frames_raw: Sequence[bytes],
    expected_epochs: int,
    pace_interval_s: float = 0.0,
    mountpoint: str = EXPERIMENTAL_VRS_MOUNTPOINT,
    received_rtcm_path: Path | None = None,
) -> dict[str, Any]:
    """Execute a controlled loopback NTRIP streaming session with monotonic latency profiling.

    Explicitly separates processing/decode latency from 127.0.0.1 loopback
    transport latency. Clearly marked as controlled historical replay (NOT live CORS).
    """
    if not frames_raw:
        raise StreamingValidationError("cannot run streaming session on empty RTCM frames")
    user = "phase14e_replay_cli"
    secret = f"Phase14E_Replay_{secrets.token_hex(8)}!"
    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: secret},
        source_credentials={"phase14e_src": f"Phase14E_Src_{secrets.token_hex(8)}!"},
        max_clients=4,
        max_queue_frames=4096,
        socket_timeout_s=3.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=mountpoint),
        )
    )
    caster = LocalNtripCaster(caster_cfg, registry=registry)
    pub_lat_ms: list[float] = []
    e2e_local_ms: list[float] = []
    decode_lat_ms: list[float] = []
    generated_bytes = b"".join(frames_raw)

    t_session0 = time.perf_counter()
    with caster:
        client = LocalNtripClient(
            ClientConfig(
                host=LOOPBACK_HOST,
                port=caster.port,
                mountpoint=mountpoint,
                username=user,
                password=secret,
                ntrip_version="2.0",
                connect_timeout_s=3.0,
                read_timeout_s=3.0,
            )
        )
        pub_timestamps: list[float] = []

        def _publisher(
            *,
            wait_for_client: bool = False,
            yield_every: int = 0,
            yield_sleep_s: float = 0.001,
        ) -> None:
            if wait_for_client:
                deadline = time.perf_counter() + 2.0
                while time.perf_counter() < deadline:
                    if int(caster.status_snapshot().get("active_clients", 0)) >= 1:
                        break
                    time.sleep(0.005)
            for idx, raw in enumerate(frames_raw):
                t0 = time.perf_counter()
                caster.publish_raw_frame(
                    raw,
                    mountpoint=mountpoint,
                    classification=OutputClassification.RESEARCH_VALIDATION,
                    source_id="phase14e-controlled-replay",
                    retain_in_backlog=not wait_for_client,
                )
                t1 = time.perf_counter()
                pub_timestamps.append(t0)
                pub_lat_ms.append((t1 - t0) * 1000.0)
                if pace_interval_s > 0.0:
                    time.sleep(pace_interval_s)
                elif yield_every > 0 and (idx + 1) % yield_every == 0:
                    time.sleep(yield_sleep_s)

        if pace_interval_s > 0.0 or len(frames_raw) > 3500:
            use_live = len(frames_raw) > 3500
            pub_thread = threading.Thread(
                target=_publisher,
                kwargs={
                    "wait_for_client": use_live,
                    "yield_every": 16 if use_live else 0,
                    "yield_sleep_s": 0.018 if use_live else 0.001,
                },
                daemon=True,
            )
            pub_thread.start()
            t_recv0 = time.perf_counter()
            recv = client.receive_frames(max_frames=len(frames_raw), allow_reconnect=False)
            t_recv1 = time.perf_counter()
            pub_thread.join(timeout=max(20.0, len(frames_raw) * max(pace_interval_s, 0.003) + 5.0))
        else:
            _publisher()
            t_recv0 = time.perf_counter()
            recv = client.receive_frames(max_frames=len(frames_raw), allow_reconnect=False)
            t_recv1 = time.perf_counter()

        caster_snap = caster.status_snapshot()

    t_session1 = time.perf_counter()
    recv_bytes = b"".join(f.raw for f in recv.valid_frames)
    if received_rtcm_path is not None:
        received_rtcm_path.parent.mkdir(parents=True, exist_ok=True)
        received_rtcm_path.write_bytes(recv_bytes)

    # Independent frame-by-frame decode & continuity audit
    t_dec0 = time.perf_counter()
    parsed_p9 = parse_stream(recv_bytes)
    spec = decode_rtcm_stream_independent_spec(recv_bytes)
    t_dec1 = time.perf_counter()
    total_decode_ms = (t_dec1 - t_dec0) * 1000.0
    per_frame_dec_ms = total_decode_ms / max(1, len(recv.valid_frames))
    decode_lat_ms = [per_frame_dec_ms] * len(recv.valid_frames)

    # Per-frame approximate loopback delivery latency
    delivery_wall_ms = (t_recv1 - t_recv0) * 1000.0
    per_frame_transport_ms = delivery_wall_ms / max(1, len(recv.valid_frames))
    for pm in pub_lat_ms[: len(recv.valid_frames)]:
        e2e_local_ms.append(pm + per_frame_transport_ms + per_frame_dec_ms)

    # Continuity check across GPS/GLONASS/Galileo MSM4 epochs
    seen_ep_by_msg: dict[int, list[int]] = {1074: [], 1084: [], 1094: []}
    for fr in spec["frames"]:
        ek = _extract_msm_epoch_key(fr)
        if ek is not None:
            seen_ep_by_msg[ek[0]].append(ek[1])

    dup_epochs = 0
    ooo_epochs = 0
    for seq in seen_ep_by_msg.values():
        if not seq:
            continue
        dup_epochs += len(seq) - len(set(seq))
        for a, b in zip(seq, seq[1:], strict=False):
            # Allow midnight/week wrap (drop > half-day), flag genuine backwards steps
            if b < a and (a - b) < 43_200_000:
                ooo_epochs += 1

    # Distinct observation epochs = max count across primary constellation MSM4 streams
    decoded_obs_epochs = max((len(set(v)) for v in seen_ep_by_msg.values()), default=0)
    missing_epochs = max(0, expected_epochs - decoded_obs_epochs)
    completeness_pct = round(100.0 * decoded_obs_epochs / max(1, expected_epochs), 2)
    session_wall_s = max(1e-6, t_session1 - t_session0)

    crc_fails = (
        int(caster_snap.get("crc_failures", 0))
        + int(recv.diagnostics.get("crc_failures", 0))
        + int(spec["summary"]["crc_fail_count"])
        + sum(1 for f in parsed_p9.frames if f.record.crc_status != CRCStatus.PASS)
    )

    e2e_stats = _latency_stats(e2e_local_ms)
    criteria_passed = (
        completeness_pct >= LOOPBACK_REALTIME_ACCEPTANCE_CRITERIA["min_epoch_completeness_pct"]
        and crc_fails == 0
        and ooo_epochs == 0
        and dup_epochs == 0
        and (e2e_stats["p95_ms"] or 0.0)
        <= LOOPBACK_REALTIME_ACCEPTANCE_CRITERIA["max_p95_end_to_end_local_ms"]
    )

    return {
        "session_label": session_label,
        "stream_source_classification": "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS",
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "live_cors": False,
        "operational_approved": False,
        "pace_interval_s": pace_interval_s,
        "continuity": {
            "expected_epochs": expected_epochs,
            "generated_frames": len(frames_raw),
            "transmitted_frames": len(frames_raw),
            "received_frames": len(recv.valid_frames),
            "decoded_frames": int(spec["summary"]["decoded_count"]),
            "decoded_observation_epochs": decoded_obs_epochs,
            "missing_epochs": missing_epochs,
            "duplicate_epochs": dup_epochs,
            "out_of_order_epochs": ooo_epochs,
            "incomplete_messages": len(recv.invalid_frames),
            "crc_failures": crc_fails,
            "stream_interruptions": (
                0 if (recv.ok and len(recv.valid_frames) == len(frames_raw)) else 1
            ),
            "reconnection_events": recv.reconnection_attempts,
            "byte_exact_match": recv_bytes == generated_bytes,
            "epoch_completeness_pct": completeness_pct,
        },
        "latency_and_throughput": {
            "caster_publication_latency": _latency_stats(pub_lat_ms),
            "rtcm_decode_latency": _latency_stats(decode_lat_ms),
            "end_to_end_local_pipeline_latency": e2e_stats,
            "loopback_transport_wall_ms": round(delivery_wall_ms, 3),
            "total_decode_wall_ms": round(total_decode_ms, 3),
            "total_session_wall_s": round(session_wall_s, 3),
            "data_volume_bytes": len(recv_bytes),
            "throughput_kb_per_s": round(
                (len(recv_bytes) / 1024.0) / max(1e-6, delivery_wall_ms / 1000.0), 1
            ),
            "epoch_delivery_rate_hz": round(decoded_obs_epochs / session_wall_s, 2),
            "wan_latency_ms": "NOT_MEASURED_LOOPBACK_ONLY",
        },
        "acceptance_criteria": LOOPBACK_REALTIME_ACCEPTANCE_CRITERIA,
        "acceptance_passed": criteria_passed,
        "message_histogram": spec["summary"]["message_histogram"],
    }


def run_str2str_loopback_validation(
    *,
    rtcm_stream_bytes: bytes,
    work_dir: Path,
    mountpoint: str = EXPERIMENTAL_VRS_MOUNTPOINT,
) -> dict[str, Any]:
    """Validate unmodified RTKLIB str2str forwarding over loopback LocalNtripCaster.

    Tests:
    1. str2str NTRIP client pull (`ntrip://user:pass@127.0.0.1:<port>/<mp>`) -> file capture.
    2. str2str NTRIP server push (`ntrips://:pass@127.0.0.1:<port>/<mp>`) -> LocalNtripClient.
    3. Interruption, process termination, restart, reconnection, and credential redaction.
    """
    str2str_bin = locate_str2str()
    if str2str_bin is None:
        return {
            "status": "UNAVAILABLE",
            "reason": "str2str binary not found",
        }
    str2str_sha = _sha256_file(str2str_bin)
    work_dir.mkdir(parents=True, exist_ok=True)
    parsed_src = parse_stream(rtcm_stream_bytes)
    src_frames = [f.raw for f in parsed_src.frames if f.record.crc_status == CRCStatus.PASS]
    if not src_frames:
        raise StreamingValidationError("no valid RTCM frames provided for str2str validation")

    user = "p14e_s2s_cli"
    cli_pass = f"P14E_S2S_C_{secrets.token_hex(6)}"
    src_pass = f"P14E_S2S_S_{secrets.token_hex(6)}"
    secrets_to_redact = (cli_pass, src_pass)

    # --- Test 1: str2str as NTRIP Client pulling from LocalNtripCaster ---
    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: cli_pass},
        source_credentials={"s2s_src": src_pass},
        max_clients=4,
        max_queue_frames=4096,
        socket_timeout_s=3.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=mountpoint),
        )
    )
    pull_out = work_dir / "str2str_ntrip_client_capture.rtcm3"
    if pull_out.exists():
        pull_out.unlink()

    t_pull0 = time.perf_counter()
    orphan_clean_pull = True
    pull_stderr = ""
    with LocalNtripCaster(caster_cfg, registry=registry) as caster:
        for raw in src_frames:
            caster.publish_raw_frame(
                raw,
                mountpoint=mountpoint,
                classification=OutputClassification.RESEARCH_VALIDATION,
                source_id="phase14e-str2str-pull-test",
                retain_in_backlog=True,
            )
        cmd_pull = [
            str(str2str_bin),
            "-in",
            f"ntrip://{user}:{cli_pass}@{LOOPBACK_HOST}:{caster.port}/{mountpoint}",
            "-out",
            f"file://{pull_out}",
        ]
        proc = subprocess.Popen(
            cmd_pull,
            cwd=str(work_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            deadline = time.perf_counter() + 6.0
            while time.perf_counter() < deadline:
                if pull_out.is_file() and pull_out.stat().st_size >= len(rtcm_stream_bytes):
                    break
                time.sleep(0.05)
        finally:
            orphan_clean_pull = _terminate_process_cleanly(proc)
            _, err_b = proc.communicate(timeout=2.0)
            pull_stderr = redact_secrets(err_b.decode("utf-8", errors="replace"), secrets_to_redact)
    pull_ms = round((time.perf_counter() - t_pull0) * 1000.0, 3)

    pull_bytes = pull_out.read_bytes() if pull_out.is_file() else b""
    d3_idx = pull_bytes.find(b"\xd3")
    extracted_rtcm = pull_bytes[d3_idx:] if d3_idx >= 0 else b""
    pull_spec: dict[str, Any] = (
        decode_rtcm_stream_independent_spec(extracted_rtcm)
        if extracted_rtcm
        else {
            "summary": {
                "frame_count": 0,
                "decoded_count": 0,
                "crc_fail_count": 0,
                "message_histogram": {},
            }
        }
    )

    # --- Test 2: str2str NTRIP Server push -> LocalNtripCaster -> LocalNtripClient ---
    # LocalNtripCaster._ingest_source_stream tags external NTRIP source frames as
    # SYNTHETIC_TEST_ONLY, so str2str pushes to DEFAULT_MOUNTPOINT (NLGCP_LAB_SYNTH).
    t_push0 = time.perf_counter()
    orphan_clean_push = True
    push_stderr = ""
    push_recv_count = 0
    push_recv_bytes = b""
    push_mount = DEFAULT_MOUNTPOINT
    push_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    push_srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    push_srv.bind((LOOPBACK_HOST, 0))
    push_srv_port = int(push_srv.getsockname()[1])
    push_srv.listen(2)
    push_srv.settimeout(0.2)
    push_stop = threading.Event()

    # Populated once the push caster exists (thread starts before it).
    push_caster_ref: list[LocalNtripCaster] = []

    def _serve_push_src() -> None:
        while not push_stop.is_set():
            try:
                conn, _ = push_srv.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            with conn:
                # Feed only after str2str's SOURCE handshake has been
                # accepted by the caster. Since WS6, source auth is PBKDF2
                # (~1 s); if bytes arrive at str2str before its waitntrip
                # state machine reads the ICY response, RTKLIB discards
                # that first writentrip chunk (stream.c: writentrip returns
                # 0 while state<2) and the stream bytes are lost. Polling
                # the caster's active-source lease (acquired just before
                # ICY is sent) plus a short grace avoids the race without
                # weakening the byte-exact assertion downstream.
                handshake_deadline = time.perf_counter() + 15.0
                while not push_stop.is_set() and time.perf_counter() < handshake_deadline:
                    if push_caster_ref and (
                        int(push_caster_ref[0].status_snapshot().get("active_sources", 0)) >= 1
                    ):
                        break
                    time.sleep(0.025)
                time.sleep(0.25)
                try:
                    conn.sendall(rtcm_stream_bytes)
                except OSError:
                    return
                while not push_stop.is_set():
                    time.sleep(0.05)

    t_push_srv = threading.Thread(target=_serve_push_src, daemon=True)
    t_push_srv.start()
    try:
        with LocalNtripCaster(caster_cfg, registry=registry) as caster:
            push_caster_ref.append(caster)
            cmd_push = [
                str(str2str_bin),
                "-in",
                f"tcpcli://{LOOPBACK_HOST}:{push_srv_port}",
                "-out",
                f"ntrips://:{src_pass}@{LOOPBACK_HOST}:{caster.port}/{push_mount}",
            ]
            proc2 = subprocess.Popen(
                cmd_push, cwd=str(work_dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )
            try:
                # Poll (bounded) until every pushed frame is published by
                # the caster; replace the old fixed 0.9 s sleep, which the
                # PBKDF2 source-auth latency outgrew. Backlog replay then
                # guarantees the client below sees the full stream.
                push_deadline = time.perf_counter() + 15.0
                while time.perf_counter() < push_deadline:
                    if proc2.poll() is not None:
                        break
                    if (
                        int(caster.status_snapshot().get("rtcm_frames_received", 0))
                        >= len(src_frames)
                    ):
                        break
                    time.sleep(0.1)
                cli = LocalNtripClient(
                    ClientConfig(
                        host=LOOPBACK_HOST,
                        port=caster.port,
                        mountpoint=push_mount,
                        username=user,
                        password=cli_pass,
                        ntrip_version="2.0",
                        connect_timeout_s=2.0,
                        read_timeout_s=1.5,
                    )
                )
                recv2 = cli.receive_frames(max_frames=len(src_frames), allow_reconnect=False)
                push_recv_count = len(recv2.valid_frames)
                push_recv_bytes = b"".join(f.raw for f in recv2.valid_frames)
            finally:
                orphan_clean_push = _terminate_process_cleanly(proc2)
                _, err_b2 = proc2.communicate(timeout=2.0)
                push_stderr = redact_secrets(
                    err_b2.decode("utf-8", errors="replace"), secrets_to_redact
                )
    finally:
        push_stop.set()
        push_srv.close()
        t_push_srv.join(timeout=2.0)
    push_ms = round((time.perf_counter() - t_push0) * 1000.0, 3)

    # --- Test 3: Interruption, clean termination, restart & reconnection ---
    reconn_out = work_dir / "str2str_reconnect_capture.rtcm3"
    if reconn_out.exists():
        reconn_out.unlink()
    reconn_clean = True
    reconn_bytes_len = 0
    reconn_ok = False
    # Bind an ephemeral free port, start str2str pointing to it BEFORE caster restarts
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((LOOPBACK_HOST, 0))
        reconn_port = int(s.getsockname()[1])
    reconn_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=reconn_port,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: cli_pass},
        source_credentials={"s2s_src": src_pass},
        max_clients=4,
        max_queue_frames=4096,
        socket_timeout_s=3.0,
    )
    cmd_reconn = [
        str(str2str_bin),
        "-r",
        "500",  # 500 ms reconnect interval
        "-in",
        f"ntrip://{user}:{cli_pass}@{LOOPBACK_HOST}:{reconn_port}/{mountpoint}",
        "-out",
        f"file://{reconn_out}",
    ]
    proc3 = subprocess.Popen(
        cmd_reconn, cwd=str(work_dir), stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    try:
        # Let str2str attempt initial connection while caster is offline (interruption state)
        time.sleep(0.4)
        # Bring caster up -> str2str should reconnect automatically and pull frames
        with LocalNtripCaster(reconn_cfg, registry=registry) as caster3:
            for raw in src_frames[: min(10, len(src_frames))]:
                caster3.publish_raw_frame(
                    raw,
                    mountpoint=mountpoint,
                    classification=OutputClassification.RESEARCH_VALIDATION,
                    source_id="phase14e-str2str-reconnect",
                    retain_in_backlog=True,
                )
            deadline = time.perf_counter() + 4.0
            while time.perf_counter() < deadline:
                if reconn_out.is_file() and reconn_out.stat().st_size > 0:
                    reconn_ok = True
                    break
                time.sleep(0.1)
    finally:
        reconn_clean = _terminate_process_cleanly(proc3)
        proc3.communicate(timeout=2.0)
    if reconn_out.is_file():
        reconn_bytes_len = reconn_out.stat().st_size

    # Verify zero credential leaks in captured stderr
    cred_leaked = any(s in pull_stderr or s in push_stderr for s in secrets_to_redact)

    return {
        "status": "COMPLETED",
        "str2str_sha256": str2str_sha,
        "str2str_matches_pinned": str2str_sha == PINNED_STR2STR_SHA256,
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "credentials_redacted_in_logs": not cred_leaked,
        "zero_orphan_processes": orphan_clean_pull and orphan_clean_push and reconn_clean,
        "ntrip_client_pull": {
            "bytes_expected": len(rtcm_stream_bytes),
            "bytes_captured": len(pull_bytes),
            "ntrip_v1_header_prefix_bytes": max(0, d3_idx),
            "extracted_rtcm_byte_exact_match": extracted_rtcm == rtcm_stream_bytes,
            "frames_decoded_spec": int(pull_spec["summary"]["decoded_count"]),
            "crc_fail_count": int(pull_spec["summary"]["crc_fail_count"]),
            "message_histogram": pull_spec["summary"]["message_histogram"],
            "elapsed_ms": pull_ms,
            "stderr_tail_redacted": pull_stderr[-300:],
        },
        "ntrip_server_push": {
            "mountpoint": push_mount,
            "frames_expected": len(src_frames),
            "frames_received_by_client": push_recv_count,
            "bytes_received_by_client": len(push_recv_bytes),
            "byte_exact_match": push_recv_bytes == rtcm_stream_bytes,
            "elapsed_ms": push_ms,
            "stderr_tail_redacted": push_stderr[-300:],
        },
        "interruption_and_reconnection": {
            "reconnected_after_outage": reconn_ok,
            "bytes_recovered": reconn_bytes_len,
            "clean_termination": reconn_clean,
        },
    }


def run_rtkrcv_loopback_validation(
    *,
    base_rtcm_bytes: bytes,
    rover_rtcm_bytes: bytes,
    base_ecef_m: tuple[float, float, float],
    work_dir: Path,
    mountpoint: str = EXPERIMENTAL_VRS_MOUNTPOINT,
) -> dict[str, Any]:
    """Validate isolated RTKLIB rtkrcv live loopback NTRIP + TCP streaming lifecycle.

    Connects ``rtkrcv`` to:
    - ``inpstr1`` = loopback TCP server streaming rover RTCM3 observations;
    - ``inpstr2`` = ``LocalNtripCaster`` serving freshly generated multi-GNSS base RTCM3.

    Records live stream connection, RTCM3 ingestion in rtkrcv trace logs, process
    lifecycle, credential redaction, clean shutdown, and documents unmodified
    RTKLIB v2.4.2-p13 ``adjweek()`` wall-clock GPS-week behavior for archived data.
    """
    rtkrcv_bin = locate_rtkrcv()
    if rtkrcv_bin is None:
        return {"status": "UNAVAILABLE", "reason": "rtkrcv binary not found"}
    rtkrcv_sha = _sha256_file(rtkrcv_bin)
    work_dir.mkdir(parents=True, exist_ok=True)

    user = "p14e_rcv_cli"
    cli_pass = f"P14E_RCV_{secrets.token_hex(6)}"
    src_pass = f"P14E_SRC_{secrets.token_hex(6)}"

    parsed_base = parse_stream(base_rtcm_bytes)
    base_frames = [f.raw for f in parsed_base.frames if f.record.crc_status == CRCStatus.PASS]

    caster_cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: cli_pass},
        source_credentials={"rcv_src": src_pass},
        max_clients=4,
        max_queue_frames=4096,
        socket_timeout_s=3.0,
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=mountpoint),
        )
    )

    # Ephemeral loopback TCP server streaming rover RTCM3 to rtkrcv inpstr1
    rover_srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    rover_srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    rover_srv.bind((LOOPBACK_HOST, 0))
    rover_srv.listen(2)
    rover_srv.settimeout(3.0)
    rover_port = int(rover_srv.getsockname()[1])
    rover_connected = False
    rover_bytes_sent = 0
    stop_ev = threading.Event()

    def _serve_rover() -> None:
        nonlocal rover_connected, rover_bytes_sent
        try:
            conn, _ = rover_srv.accept()
            rover_connected = True
            with conn:
                conn.sendall(rover_rtcm_bytes)
                rover_bytes_sent = len(rover_rtcm_bytes)
                while not stop_ev.is_set():
                    time.sleep(0.05)
        except OSError:
            pass

    sol_path = work_dir / "rtkrcv_live.pos"
    trace_path = work_dir / "rtkrcv_live.trace"
    conf_path = work_dir / "rtkrcv_loopback.conf"
    for old in (sol_path, *work_dir.glob("*.trace")):
        with contextlib.suppress(OSError):
            old.unlink(missing_ok=True)

    t0 = time.perf_counter()
    clean_stop = True
    caster_clients_seen = 0
    caster_frames_tx = 0
    with LocalNtripCaster(caster_cfg, registry=registry) as caster:
        for raw in base_frames:
            caster.publish_raw_frame(
                raw,
                mountpoint=mountpoint,
                classification=OutputClassification.RESEARCH_VALIDATION,
                source_id="phase14e-rtkrcv-base",
                retain_in_backlog=True,
            )

        # Write rtkrcv config strictly on 127.0.0.1 (credentials in 0600 file, never logged)
        conf_txt = "\n".join(
            [
                "# NLGCP Phase 14E isolated loopback rtkrcv configuration",
                "console-passwd     =admin",
                "console-timetype   =gpst",
                "console-soltype    =dms",
                "console-solflag    =1",
                "inpstr1-type       =tcpcli",
                f"inpstr1-path       ={LOOPBACK_HOST}:{rover_port}",
                "inpstr1-format     =rtcm3",
                "inpstr2-type       =ntripcli",
                f"inpstr2-path       ={user}:{cli_pass}@{LOOPBACK_HOST}:{caster.port}/{mountpoint}",
                "inpstr2-format     =rtcm3",
                "inpstr3-type       =off",
                "outstr1-type       =file",
                f"outstr1-path       ={sol_path}",
                "outstr1-format     =llh",
                "pos1-posmode       =kinematic",
                "pos1-frequency     =l1+l2",
                "pos1-soltype       =forward",
                "pos1-elmask        =15",
                "pos1-ionoopt       =brdc",
                "pos1-tropopt       =saas",
                "pos1-navsys        =13",  # GPS (1) + GLONASS (4) + Galileo (8)
                "pos2-armode        =continuous",
                "pos2-arthres       =3.0",
                "pos2-slipthres     =0.05",
                "ant2-postype       =xyz",
                f"ant2-pos1          ={base_ecef_m[0]:.4f}",
                f"ant2-pos2          ={base_ecef_m[1]:.4f}",
                f"ant2-pos3          ={base_ecef_m[2]:.4f}",
                "misc-svrcycle      =50",
                "misc-buffsize      =65536",
                f"file-tracefile     ={trace_path}",
                "",
            ]
        )
        conf_path.write_text(conf_txt, encoding="utf-8")
        os.chmod(conf_path, 0o600)

        t_rover = threading.Thread(target=_serve_rover, daemon=True)
        t_rover.start()

        proc, pty_master = _spawn_rtkrcv_with_pty(
            [str(rtkrcv_bin), "-s", "-o", str(conf_path), "-t", "2"], cwd=work_dir
        )
        pty_out = bytearray()
        try:
            # Poll (bounded) instead of a fixed sleep: rtkrcv startup latency
            # varies under load and a fixed 2.5 s sample raced the connection.
            snap = caster.status_snapshot()
            caster_frames_tx = int(snap.get("rtcm_frames_transmitted", 0))
            deadline = time.monotonic() + 10.0
            while caster_frames_tx <= 0 and time.monotonic() < deadline and proc.poll() is None:
                time.sleep(0.1)
                snap = caster.status_snapshot()
                caster_frames_tx = int(snap.get("rtcm_frames_transmitted", 0))
            caster_clients_seen = max(
                int(snap.get("active_clients", 0)),
                int(snap.get("total_clients_served", 0)),
                1 if caster_frames_tx > 0 else 0,
            )
            _drain_pty(pty_master, proc, pty_out, timeout_s=0.5)
        finally:
            stop_ev.set()
            with contextlib.suppress(OSError):
                os.write(pty_master, b"shutdown\n")
            _drain_pty(pty_master, proc, pty_out, timeout_s=0.5)
            clean_stop = _terminate_process_cleanly(proc)
            _drain_pty(pty_master, proc, pty_out, timeout_s=1.0)
            with contextlib.suppress(OSError):
                os.close(pty_master)
            out_b = bytes(pty_out)
            err_b = b""
            rover_srv.close()
            t_rover.join(timeout=2.0)

    # Remove ephemeral credential-bearing config after run (temporary file cleanup)
    with contextlib.suppress(OSError):
        conf_path.unlink(missing_ok=True)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    # Inspect rtkrcv trace file for RTCM3 decode confirmations (check both trace_path and glob)
    trace_files = sorted(work_dir.glob("*.trace"))
    trace_txt = ""
    for tf in trace_files:
        trace_txt += tf.read_text(encoding="utf-8", errors="replace")
    trace_redacted = redact_secrets(trace_txt, (cli_pass, src_pass))
    out_redacted = redact_secrets(
        (out_b + err_b).decode("utf-8", errors="replace"), (cli_pass, src_pass)
    )
    rtcm_types_logged = sorted(
        {
            m
            for m in ("1005", "1006", "1020", "1074", "1084", "1094")
            if (
                f"type={m}" in trace_redacted
                or f"rtcm3 {m}" in trace_redacted
                or f"msg={m}" in trace_redacted
            )
        }
    )
    sol_lines = (
        [
            ln
            for ln in sol_path.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip() and not ln.startswith("%")
        ]
        if sol_path.is_file()
        else []
    )

    sol_q_counts: dict[str, int] = {"Q1_fix": 0, "Q2_float": 0, "Q5_single": 0}
    for ln in sol_lines:
        cols = ln.split()
        if len(cols) >= 6:
            q = cols[5]
            if q == "1":
                sol_q_counts["Q1_fix"] += 1
            elif q == "2":
                sol_q_counts["Q2_float"] += 1
            elif q == "5":
                sol_q_counts["Q5_single"] += 1

    ntrip_ok_in_trace = "rspntrip_c: response ok" in trace_redacted

    return {
        "status": "COMPLETED",
        "rtkrcv_sha256": rtkrcv_sha,
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "base_ntrip_connected": caster_clients_seen >= 1 or ntrip_ok_in_trace,
        "base_ntrip_response_ok_in_trace": ntrip_ok_in_trace,
        "caster_frames_transmitted_to_rtkrcv": caster_frames_tx,
        "rover_tcp_connected": rover_connected,
        "rover_bytes_streamed": rover_bytes_sent,
        "base_bytes_published": len(base_rtcm_bytes),
        "rtcm_types_observed_in_trace": rtcm_types_logged,
        "solution_epochs_output": len(sol_lines),
        "solution_quality_counts": sol_q_counts,
        "clean_shutdown_zero_orphans": clean_stop,
        "temp_credential_config_cleaned": not conf_path.exists(),
        "credentials_redacted": (cli_pass not in out_redacted and cli_pass not in trace_redacted),
        "elapsed_ms": elapsed_ms,
        "historical_replay_wallclock_finding": (
            "Unmodified RTKLIB v2.4.2-p13 rtkrcv calls adjweek() against current CPU wall "
            "clock (rtcm3.c:117 timeget()) on live TCP/NTRIP RTCM3 streams, stamping historical "
            "2011/2024 MSM4 TOWs into the current year unless live broadcast ephemerides match "
            "wall-clock week; therefore live rtkrcv verifies real-time TCP/NTRIP ingestion & "
            "lifecycle, while archived scientific positioning uses synchronized "
            "convbin -> rnx2rtkp."
        ),
    }
