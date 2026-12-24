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


# --- AUD-02 two-token control authentication (S2) ---------------------------
# The router-level read-token dependency applies to POSTs too
# (main.main include_router dependencies are method-agnostic), so a control
# POST must present the read token in Authorization AND the distinct
# control token in X-NLGCP-Control-Token. Neither substitutes for the other.
# Detail strings distinguish the layers: read dependency -> "Unauthorized",
# control gate -> "UNAUTHORIZED"; auth-pass with detached state -> 409.

_READ = "test-read-token-value"
_CONTROL = "test-control-token-value"
_X_CONTROL = "X-NLGCP-Control-Token"


def _configure_both_token_gate() -> None:
    settings.control_enabled = True
    settings.control_token = None
    settings.control_token_hash = _pbkdf2_hash(_CONTROL)
    settings.api_read_token = None
    settings.api_read_token_hash = _pbkdf2_hash(_READ)
    supervisor.detach()


def _detail(response: object) -> str:
    return str(response.json().get("detail"))  # type: ignore[attr-defined]


def test_both_tokens_required_and_sufficient_for_control_posts() -> None:
    _configure_both_token_gate()
    with TestClient(app, raise_server_exceptions=False) as client:
        # Missing / missing -> read-token layer rejects.
        resp = client.post("/api/v1/replay/pause")
        assert resp.status_code == 401
        assert _detail(resp) == "Unauthorized"

        # Valid read only -> passes read layer, control gate rejects.
        resp = client.post(
            "/api/v1/replay/pause", headers={"Authorization": f"Bearer {_READ}"}
        )
        assert resp.status_code == 401
        assert _detail(resp) == "UNAUTHORIZED"

        # Valid control only (legacy Authorization transport) -> read layer rejects.
        resp = client.post(
            "/api/v1/replay/pause", headers={"Authorization": f"Bearer {_CONTROL}"}
        )
        assert resp.status_code == 401
        assert _detail(resp) == "Unauthorized"

        # Valid control only (custom header, no Authorization) -> read layer rejects.
        resp = client.post("/api/v1/replay/pause", headers={_X_CONTROL: _CONTROL})
        assert resp.status_code == 401
        assert _detail(resp) == "Unauthorized"

        # Swapped credentials -> read layer rejects (control value in Authorization).
        resp = client.post(
            "/api/v1/replay/pause",
            headers={"Authorization": f"Bearer {_CONTROL}", _X_CONTROL: _READ},
        )
        assert resp.status_code == 401
        assert _detail(resp) == "Unauthorized"

        # Both valid -> authentication passes; detached replay then honestly
        # conflicts (409), proving endpoint validation continued.
        resp = client.post(
            "/api/v1/replay/pause",
            headers={"Authorization": f"Bearer {_READ}", _X_CONTROL: _CONTROL},
        )
        assert resp.status_code == 409
        assert _detail(resp) == "REPLAY_NOT_ATTACHED"


def test_custom_control_header_precedence_never_falls_back() -> None:
    _configure_both_token_gate()
    # Unit level: present-but-empty/whitespace/invalid custom header is
    # authoritative even when Authorization carries the valid control token.
    assert supervisor.control_gate(f"Bearer {_CONTROL}", "") == (False, "UNAUTHORIZED")
    assert supervisor.control_gate(f"Bearer {_CONTROL}", "   ") == (False, "UNAUTHORIZED")
    assert supervisor.control_gate(f"Bearer {_CONTROL}", "wrong-value") == (
        False,
        "UNAUTHORIZED",
    )
    # Absent custom header (None) -> legacy Authorization fallback preserved.
    assert supervisor.control_gate(f"Bearer {_CONTROL}", None) == (True, "OK")
    # Custom header valid regardless of Authorization content (read layer is
    # a separate dependency; at gate level Authorization is not consulted).
    assert supervisor.control_gate("Bearer irrelevant", _CONTROL) == (True, "OK")

    # HTTP level (read gate configured, so Authorization must be the read token):
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/v1/replay/pause",
            headers={"Authorization": f"Bearer {_READ}", _X_CONTROL: "wrong-value"},
        )
        assert resp.status_code == 401
        assert _detail(resp) == "UNAUTHORIZED"


def test_both_tokens_reach_processing_rover_and_network_validation() -> None:
    _configure_both_token_gate()
    both = {"Authorization": f"Bearer {_READ}", _X_CONTROL: _CONTROL}
    read_only = {"Authorization": f"Bearer {_READ}"}
    with TestClient(app, raise_server_exceptions=False) as client:
        # Processing/rover: both valid -> application state check (409),
        # read-only -> control gate rejects before any state handling.
        resp = client.post("/api/v1/processing/run", json={}, headers=both)
        assert resp.status_code == 409
        assert _detail(resp) == "PROCESSING_NOT_ATTACHED"
        resp = client.post("/api/v1/rover/run", json={}, headers=both)
        assert resp.status_code == 409
        assert _detail(resp) == "PROCESSING_NOT_ATTACHED"
        resp = client.post("/api/v1/processing/run", json={}, headers=read_only)
        assert resp.status_code == 401
        assert _detail(resp) == "UNAUTHORIZED"

        # Network rover intake: same two-token gate, then engine state.
        resp = client.post(
            "/api/v1/network/rover/observation", json={}, headers=both
        )
        assert resp.status_code == 409
        assert _detail(resp) == "NETWORK_ENGINE_NOT_ATTACHED"
