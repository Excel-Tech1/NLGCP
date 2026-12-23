"""Sprint S2 security tests: SEC-02 expiry, SEC-11 audit events, SEC-13 eviction.

SYNTHETIC TEST DATA — NOT VALID FOR NAVIGATION OR SCIENTIFIC RESULTS.
Loopback-only, ephemeral credentials, Phase 11 synthetic bundle frames.
"""

from __future__ import annotations

import socket
import time
from types import TracebackType

from nlgcp_correction_service import DEFAULT_MOUNTPOINT, LOOPBACK_HOST
from nlgcp_correction_service.auth import CredentialStore, basic_auth_header
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.config import CasterConfig
from nlgcp_correction_service.pipeline import generate_phase11_synthetic_bundle
from nlgcp_rtcm_generation.generator import CorrectionGenerator

USER = "s2_user"
PASS = "s2_ephemeral_secret"
SRC = "s2_src"
SRC_PASS = "s2_src_secret"


def test_credential_expiry_fails_closed() -> None:
    expired = CredentialStore({USER: PASS}, expires_at={USER: time.time() - 10})
    result = expired.verify_basic(basic_auth_header(USER, PASS))
    assert not result.authenticated
    assert result.reason == "credentials_expired"
    v1 = expired.verify_v1_source_password(PASS)
    assert not v1.authenticated
    assert v1.reason == "credentials_expired"

    valid = CredentialStore({USER: PASS}, expires_at={USER: time.time() + 3600})
    assert valid.verify_basic(basic_auth_header(USER, PASS)).authenticated
    # No expiry configured = never expires (lab default unchanged).
    assert CredentialStore({USER: PASS}).verify_basic(
        basic_auth_header(USER, PASS)
    ).authenticated


def test_credential_expiry_via_caster_config() -> None:
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={USER: PASS},
        source_credentials={SRC: SRC_PASS},
        client_credential_expires_at={USER: time.time() - 1},
    )
    with LocalNtripCaster(cfg) as caster:
        auth = caster._client_auth.verify_basic(basic_auth_header(USER, PASS))  # noqa: SLF001
        assert not auth.authenticated
        assert auth.reason == "credentials_expired"


class _CasterCtx:
    def __init__(self, **kw: object) -> None:
        self._cfg = CasterConfig(
            host=LOOPBACK_HOST,
            port=0,
            mountpoint=DEFAULT_MOUNTPOINT,
            client_credentials={USER: PASS},
            source_credentials={SRC: SRC_PASS},
            **kw,  # type: ignore[arg-type]
        )

    def __enter__(self) -> LocalNtripCaster:
        self._caster = LocalNtripCaster(self._cfg)
        self._caster.start()
        return self._caster

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._caster.stop()


def _raw_request(caster: LocalNtripCaster, payload: bytes) -> bytes:
    with socket.create_connection((LOOPBACK_HOST, caster.port), timeout=5) as sock:
        sock.sendall(payload)
        sock.settimeout(3)
        data = b""
        try:
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                data += chunk
        except TimeoutError:
            pass
        return data


def test_sec11_sourcetable_and_malformed_rejections_emit_fault_events() -> None:
    with _CasterCtx() as caster:
        resp = _raw_request(
            caster,
            (
                "GET / HTTP/1.1\r\n"
                f"Host: {LOOPBACK_HOST}:{caster.port}\r\n"
                "Ntrip-Version: Ntrip/2.0\r\n\r\n"
            ).encode("ascii"),
        )
        assert b"401" in resp.split(b"\r\n", 1)[0]
        resp2 = _raw_request(caster, b"GARBAGE\r\n\r\n")
        assert b"400" in resp2.split(b"\r\n", 1)[0]
        events = {
            f["reason_code"] for f in caster.diagnostics.recent_faults_snapshot(limit=50)
        }
        assert "HTTP_401_SOURCETABLE" in events
        assert "BAD_REQUEST_LINE" in events


def test_sec13_stalled_subscriber_evicted_healthy_unaffected() -> None:
    bundle = generate_phase11_synthetic_bundle()
    generator = CorrectionGenerator()
    with _CasterCtx(max_queue_frames=2, max_consecutive_queue_overflows=2) as caster:
        slow = caster.broker.subscribe(
            "slow", DEFAULT_MOUNTPOINT, USER, replay_backlog=False
        )
        fast = caster.broker.subscribe(
            "fast", DEFAULT_MOUNTPOINT, USER, replay_backlog=False
        )
        try:
            received = 0
            for _ in range(3):
                for res in bundle:
                    caster.publish_phase11_result(res, artifact=generator.handoff(res))
                    item = fast.queue.get_nowait()
                    assert item is not None
                    received += 1
            assert received == 9
            assert slow.closed is True
            snap = caster.status_snapshot()
            assert snap["queue_overflow_evictions"] >= 1
            assert snap["queue_overflow_drops"] >= 2
            events = caster.diagnostics.recent_faults_snapshot(limit=50)
            assert any(e["event_type"] == "QUEUE_OVERFLOW_EVICTION" for e in events)
        finally:
            caster.broker.unsubscribe(slow)
            caster.broker.unsubscribe(fast)
