"""Sprint S2 SEC-02 API token tests: hashed control token + optional read token.

Lab defaults must be unchanged when no new settings are configured
(existing suites cover that); these tests cover the opt-in hardened paths.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from nlgcp_api.config import settings
from nlgcp_api.main import app
from nlgcp_api.runtime import supervisor


def _pbkdf2_hash(token: str) -> str:
    salt = bytes.fromhex("00112233445566778899aabbccddeeff")
    digest = hashlib.pbkdf2_hmac("sha256", token.encode("utf-8"), salt, 1000)
    return f"pbkdf2-sha256$1000${salt.hex()}${digest.hex()}"


@pytest.fixture(autouse=True)
def _preserve_settings() -> Iterator[None]:
    saved = (
        settings.control_enabled,
        settings.control_token,
        settings.control_token_hash,
        settings.api_read_token,
        settings.api_read_token_hash,
    )
    settings.control_token_hash = None
    settings.api_read_token = None
    settings.api_read_token_hash = None
    yield
    supervisor.detach()
    (
        settings.control_enabled,
        settings.control_token,
        settings.control_token_hash,
        settings.api_read_token,
        settings.api_read_token_hash,
    ) = saved


def test_control_gate_accepts_hashed_token_only() -> None:
    settings.control_enabled = True
    settings.control_token = None
    settings.control_token_hash = _pbkdf2_hash("hash-token-value")
    supervisor.detach()
    with TestClient(app, raise_server_exceptions=False) as client:
        wrong = client.post(
            "/api/v1/replay/pause", headers={"Authorization": "Bearer wrong"}
        )
        assert wrong.status_code == 401
        # Correct hashed-token bearer passes the gate; detached replay then
        # honestly conflicts (409), proving the gate — not the token — passed.
        ok = client.post(
            "/api/v1/replay/pause",
            headers={"Authorization": "Bearer hash-token-value"},
        )
        assert ok.status_code == 409


def test_read_token_gates_v1_but_not_health() -> None:
    settings.api_read_token = "read-secret-value"
    with TestClient(app, raise_server_exceptions=False) as client:
        assert client.get("/api/v1/runtime/status").status_code == 401
        assert (
            client.get(
                "/api/v1/runtime/status",
                headers={"Authorization": "Bearer wrong"},
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/api/v1/runtime/status",
                headers={"Authorization": "Bearer read-secret-value"},
            ).status_code
            == 200
        )
        assert client.get("/health").status_code == 200


def test_read_token_hash_takes_precedence_over_plaintext() -> None:
    settings.api_read_token = "plaintext-must-not-work"
    settings.api_read_token_hash = _pbkdf2_hash("hashed-read-value")
    with TestClient(app, raise_server_exceptions=False) as client:
        assert (
            client.get(
                "/api/v1/runtime/status",
                headers={"Authorization": "Bearer plaintext-must-not-work"},
            ).status_code
            == 401
        )
        assert (
            client.get(
                "/api/v1/runtime/status",
                headers={"Authorization": "Bearer hashed-read-value"},
            ).status_code
            == 200
        )
