"""SYNTHETIC TEST DATA — NOT VALID FOR NAVIGATION OR SCIENTIFIC POSITIONING RESULTS.

WS6 security hardening tests: hashed credentials + rotation, per-user
mountpoint ACL, TLS loopback transport, concurrent-client delivery.
All loopback-only with ephemeral synthetic credentials.
"""

from __future__ import annotations

import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any

import pytest
from nlgcp_correction_service import LOOPBACK_HOST
from nlgcp_correction_service.auth import CredentialStore, basic_auth_header
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.mountpoints import MountpointDefinition, MountpointRegistry
from nlgcp_correction_service.pipeline import generate_phase11_synthetic_bundle

USER = "ws6_user"
PASS = "ws6_ephemeral_secret_1"
USER2 = "ws6_user2"
SRC = "ws6_src"
SRC_PASS = "ws6_src_secret_1"


def test_credentials_hashed_and_rotation() -> None:
    store = CredentialStore({USER: PASS})
    assert (
        basic_auth_header(USER, PASS)
        and store.verify_basic(basic_auth_header(USER, PASS)).authenticated
    )
    assert PASS not in str(store._hashes.values())  # noqa: SLF001
    store.rotate({USER: "rotated-secret-2"})
    assert not store.verify_basic(basic_auth_header(USER, PASS)).authenticated
    assert store.verify_basic(basic_auth_header(USER, "rotated-secret-2")).authenticated
    # Pre-hashed entries are accepted without plaintext retention.
    prehashed = CredentialStore._hash("prehashed-pw-value")  # noqa: SLF001
    store2 = CredentialStore({USER: prehashed})
    assert store2.verify_basic(basic_auth_header(USER, "prehashed-pw-value")).authenticated


def _bundle_frames() -> tuple[tuple[Any, ...], Any]:
    from nlgcp_rtcm_generation.generator import CorrectionGenerator as Gen

    bundle = generate_phase11_synthetic_bundle()
    generator = Gen()
    return bundle, generator


def _publish(caster: LocalNtripCaster, count: int = 3) -> None:
    bundle, generator = _bundle_frames()
    for res in bundle[:count]:
        caster.publish_phase11_result(res, artifact=generator.handoff(res))


def _client(
    caster: LocalNtripCaster, *, mountpoint: str = "NLGCP_TEST", **kw: Any
) -> LocalNtripClient:
    cfg = ClientConfig(
        host=LOOPBACK_HOST,
        port=caster.port,
        mountpoint=mountpoint,
        username=kw.pop("username", USER),
        password=kw.pop("password", PASS),
        connect_timeout_s=3.0,
        read_timeout_s=3.0,
        **kw,
    )
    return LocalNtripClient(cfg)


def test_mountpoint_acl_denies_and_allows() -> None:
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS, USER2: "ws6_pass2"},
        source_credentials={SRC: SRC_PASS},
        client_mountpoint_acl={USER: ("NLGCP_OTHER",), USER2: ("NLGCP_TEST",)},
    )
    registry = MountpointRegistry(
        (
            MountpointDefinition(name="NLGCP_TEST"),
            MountpointDefinition(name="NLGCP_OTHER"),
        )
    )
    with LocalNtripCaster(cfg, registry=registry) as caster:
        _publish(caster)
        denied = _client(caster, mountpoint="NLGCP_TEST")  # USER allowed OTHER only
        res = denied.receive_frames(max_frames=1, allow_reconnect=False)
        assert not res.ok or len(res.valid_frames) == 0
        allowed = _client(caster, username=USER2, password="ws6_pass2")
        res2 = allowed.receive_frames(max_frames=3, allow_reconnect=False)
        assert len(res2.valid_frames) == 3


def test_concurrent_clients_both_receive() -> None:
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS, USER2: "ws6_pass2"},
        source_credentials={SRC: SRC_PASS},
        max_clients=4,
    )
    with LocalNtripCaster(cfg) as caster:
        _publish(caster, count=3)
        results: dict[str, list[object]] = {}

        def grab(name: str, user: str, pw: str) -> None:
            client = _client(caster, username=user, password=pw)
            res = client.receive_frames(max_frames=3, allow_reconnect=False)
            results[name] = list(res.valid_frames)

        threads = [
            threading.Thread(target=grab, args=("a", USER, PASS)),
            threading.Thread(target=grab, args=("b", USER2, "ws6_pass2")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        assert len(results.get("a", [])) == 3
        assert len(results.get("b", [])) == 3


@pytest.mark.skipif(shutil.which("openssl") is None, reason="openssl not available")
def test_tls_loopback_and_plain_rejected(tmp_path: Path) -> None:
    cert = tmp_path / "cert.pem"
    key = tmp_path / "key.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-keyout",
            str(key),
            "-out",
            str(cert),
            "-days",
            "1",
            "-subj",
            "/CN=127.0.0.1",
            "-addext",
            "subjectAltName=IP:127.0.0.1",
        ],
        check=True,
        capture_output=True,
        timeout=60,
    )
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS},
        source_credentials={SRC: SRC_PASS},
        tls_cert_file=str(cert),
        tls_key_file=str(key),
    )
    with LocalNtripCaster(cfg) as caster:
        assert caster.status_snapshot()["tls_enabled"] is True
        _publish(caster, count=3)
        plain = _client(caster)
        res_plain = plain.receive_frames(max_frames=1, allow_reconnect=False)
        assert len(res_plain.valid_frames) == 0
        tls_client = _client(caster, use_tls=True, tls_ca_file=str(cert))
        res = tls_client.receive_frames(max_frames=3, allow_reconnect=False)
        assert len(res.valid_frames) == 3


def test_tls_config_requires_cert_and_key_pair() -> None:
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS},
        tls_cert_file="/nonexistent/cert.pem",
    )
    with pytest.raises(Exception, match="together"):
        cfg.validate()


def test_sec03_pre_auth_exhaustion_rejected() -> None:
    import socket as _socket
    import time as _time

    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS},
        source_credentials={SRC: SRC_PASS},
        max_pre_auth_connections=1,
        socket_timeout_s=10.0,
    )
    with LocalNtripCaster(cfg) as caster:
        held = _socket.create_connection((caster.host, caster.port), timeout=3.0)
        try:
            held.sendall(b"GET /NLGCP_TEST HTTP/1.1\r\nX-Slow: ")  # incomplete head
            _time.sleep(0.5)  # let worker take the only pre-auth slot
            second = _socket.create_connection((caster.host, caster.port), timeout=3.0)
            try:
                second.settimeout(3.0)
                second.sendall(b"GET /NLGCP_TEST HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
                resp = second.recv(1024).decode("ascii", errors="replace")
                assert resp.startswith("HTTP/1.1 503"), resp[:80]
            finally:
                second.close()
        finally:
            held.close()


def test_sec08_sourcetable_requires_auth_by_default() -> None:
    import socket as _socket

    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        client_credentials={USER: PASS},
        source_credentials={SRC: SRC_PASS},
    )
    assert cfg.allow_unauthenticated_sourcetable is False
    with LocalNtripCaster(cfg) as caster:
        with _socket.create_connection((caster.host, caster.port), timeout=3.0) as sock:
            sock.settimeout(3.0)
            sock.sendall(b"GET / HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n")
            resp = sock.recv(4096).decode("ascii", errors="replace")
            assert resp.startswith("HTTP/1.1 401"), resp[:80]
        client = _client(caster)
        code, _body = client.fetch_sourcetable()
        assert code == 200


def test_sec12_malformed_sourcetable_recorded() -> None:
    import socket as _socket
    import threading as _threading

    server = _socket.socket()
    server.bind((LOOPBACK_HOST, 0))
    server.listen(1)
    port = server.getsockname()[1]

    def _reply_garbage() -> None:
        conn, _ = server.accept()
        conn.recv(4096)
        conn.sendall(b"NOT-A-STATUS-LINE\r\n\r\n")
        conn.close()
        server.close()

    thread = _threading.Thread(target=_reply_garbage, daemon=True)
    thread.start()
    cfg = ClientConfig(
        host=LOOPBACK_HOST,
        port=port,
        mountpoint="NLGCP_TEST",
        username=USER,
        password=PASS,
        connect_timeout_s=3.0,
        read_timeout_s=3.0,
    )
    client = LocalNtripClient(cfg)
    code, body = client.fetch_sourcetable()
    thread.join(timeout=5)
    assert code is None and body == ""
    # SEC-12 evidence: the malformed response is recorded, not silent.
    assert client.diagnostics.last_error is not None
    assert "malformed_sourcetable" in client.diagnostics.last_error
    assert client.diagnostics.connection_errors >= 1
