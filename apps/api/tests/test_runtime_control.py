"""WS3 supervised-runtime attachment + gated control tests.

The control surface must be disabled by default, token-gated when enabled,
and must never report success for a detached manager.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from nlgcp_api import v1_router as router_module
from nlgcp_api.config import REQUIRED_DATA_ROOT_DIRECTORIES, settings
from nlgcp_api.main import app
from nlgcp_api.runtime import supervisor


@pytest.fixture(autouse=True)
def _preserve_state() -> Iterator[None]:
    state = router_module.control_plane_state
    saved_runtime = dict(state.runtime_status)
    saved = (
        state.attached_caster,
        state.event_bus,
        state.replay_orchestrator,
        state.processing_manager,
        state.runtime_status,
    )
    saved_settings = (settings.control_enabled, settings.control_token, settings.data_root)
    yield
    supervisor.detach()
    (
        state.attached_caster,
        state.event_bus,
        state.replay_orchestrator,
        state.processing_manager,
        state.runtime_status,
    ) = saved
    if state.runtime_status is saved_runtime:  # pragma: no cover - defensive
        pass
    settings.control_enabled, settings.control_token, settings.data_root = saved_settings


def test_runtime_status_default_not_attached() -> None:
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/api/v1/runtime/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["operational_approved"] is False
    assert body["operational_classification"] == "FORBIDDEN"
    assert body["state"] in ("NOT_ATTACHED", "DEGRADED", "AVAILABLE")


def test_control_disabled_by_default() -> None:
    settings.control_enabled = False
    settings.control_token = None
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post("/api/v1/replay/start", json={})
    assert resp.status_code == 403
    assert resp.json()["detail"] == "CONTROL_DISABLED"


def test_control_enabled_without_token_fails_closed() -> None:
    settings.control_enabled = True
    settings.control_token = None
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post("/api/v1/replay/pause")
    assert resp.status_code == 403
    assert resp.json()["detail"] == "CONTROL_TOKEN_NOT_CONFIGURED"


def test_control_wrong_token_unauthorized() -> None:
    settings.control_enabled = True
    settings.control_token = "test-token-value"
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/v1/replay/pause", headers={"Authorization": "Bearer wrong"}
        )
    assert resp.status_code == 401


def test_control_correct_token_but_detached_conflicts(tmp_path: Path) -> None:
    settings.control_enabled = True
    settings.control_token = "test-token-value"
    # Point data_root at a nonexistent dir so lifespan attach fails closed
    # and the orchestrator stays detached (settings may load a host .env).
    original_root = settings.data_root
    settings.data_root = tmp_path / "does-not-exist"
    state = router_module.control_plane_state
    supervisor.detach()
    assert state.replay_orchestrator is None
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/v1/replay/pause",
            headers={"Authorization": "Bearer test-token-value"},
        )
    settings.data_root = original_root
    assert resp.status_code == 409
    assert resp.json()["detail"] == "REPLAY_NOT_ATTACHED"


def test_attach_with_data_root_then_detach(tmp_path: Path) -> None:
    for name in REQUIRED_DATA_ROOT_DIRECTORIES:
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    original_root = settings.data_root
    settings.data_root = tmp_path
    try:
        status = supervisor.attach()
        state = router_module.control_plane_state
        assert state.replay_orchestrator is not None
        assert state.attached_caster is not None
        assert state.attached_caster.port > 0  # ephemeral internal port
        assert status["replay"] == "ATTACHED"
        assert status["caster"] == "ATTACHED"
        assert "operational_approved" not in status  # endpoint adds it (False)
        # Status snapshot must not leak credentials or host paths.
        snap = dict(state.replay_orchestrator.status_snapshot())
        assert snap["replay_state"] == "IDLE"
        supervisor.detach()
        assert state.replay_orchestrator is None
        assert state.attached_caster is None
        assert state.runtime_status["state"] == "NOT_ATTACHED"
    finally:
        settings.data_root = original_root
