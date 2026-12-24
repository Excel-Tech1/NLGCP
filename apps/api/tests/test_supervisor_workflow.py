"""Supervisor experiment workflow tests.

Covers: server-fixed processing output root (client ``output_dir``
ignored), the gated software-rover baseline endpoint, persisted-run
listing/downloads with traversal resistance, and control audit records.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from nlgcp_api import v1_router as router_module
from nlgcp_api.config import REQUIRED_DATA_ROOT_DIRECTORIES, settings
from nlgcp_api.main import app
from nlgcp_api.runtime import supervisor

TOKEN = "workflow-test-token"
RUN_ID = "proc-20260101T000000Z-abcd1234"


class _FakeManager:
    def __init__(self) -> None:
        self.configs: list[Any] = []

    def run_processing(self, config: Any) -> dict[str, Any]:
        self.configs.append(config)
        return {}


@pytest.fixture(autouse=True)
def _workflow_state(tmp_path: Path) -> Iterator[Path]:
    for name in REQUIRED_DATA_ROOT_DIRECTORIES:
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    state = router_module.control_plane_state
    saved = (
        state.attached_caster,
        state.event_bus,
        state.replay_orchestrator,
        state.processing_manager,
        state.runtime_status,
    )
    saved_settings = (
        settings.control_enabled,
        settings.control_token,
        settings.control_token_hash,
        settings.data_root,
    )
    settings.control_enabled = True
    settings.control_token = TOKEN
    settings.control_token_hash = None
    settings.data_root = tmp_path
    supervisor.detach()
    yield tmp_path
    supervisor.detach()
    (
        state.attached_caster,
        state.event_bus,
        state.replay_orchestrator,
        state.processing_manager,
        state.runtime_status,
    ) = saved
    (
        settings.control_enabled,
        settings.control_token,
        settings.control_token_hash,
        settings.data_root,
    ) = saved_settings


def _auth() -> dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN}"}


def _seed_persisted_run(root: Path) -> None:
    run_dir = root / "processed" / "api-runs" / RUN_ID
    (run_dir / "intermediate" / "rtklib").mkdir(parents=True)
    (run_dir / "corrections").mkdir(parents=True)
    manifest = {
        "run_id": RUN_ID,
        "status": "COMPLETED",
        "dataset_id": "2011-12-05_igs08_raw_nignet",
        "completed_at_utc": "2026-01-01T00:01:00Z",
        "duration_s": 12.5,
        "config_sha256": "abc123",
        "rtklib_baseline": {"epochs_solved": 60, "fix_epochs": 42},
    }
    (run_dir / "processing_manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    (run_dir / "intermediate" / "rtklib" / "solution.pos").write_text(
        "solution line\n", encoding="utf-8"
    )
    (run_dir / "corrections" / f"{RUN_ID}.rtcm3").write_bytes(b"\xd3\x00fake")


def test_rover_run_uses_fixed_output_root_and_baseline(
    _workflow_state: Path, caplog: pytest.LogCaptureFixture
) -> None:
    fake = _FakeManager()
    try:
        with (
            TestClient(app, raise_server_exceptions=False) as client,
            caplog.at_level(logging.INFO, logger="nlgcp_api.audit"),
        ):
            # Assign after lifespan attach so the real manager (host RTKLIB
            # present) does not overwrite the fake.
            router_module.control_plane_state.processing_manager = fake
            resp = client.post(
                "/api/v1/rover/run",
                json={
                    "dataset_id": "2011-12-05_igs08_raw_nignet",
                    "secondary_station_id": "OSGF",
                    "output_dir": "/etc/evil",
                },
                headers=_auth(),
            )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["accepted"] is True
        assert body["run_rtklib_baseline"] is True
        thread = supervisor._processing_thread  # noqa: SLF001 - test join
        assert thread is not None
        thread.join(timeout=5)
        assert len(fake.configs) == 1
        config = fake.configs[0]
        assert config.run_rtklib_baseline is True
        expected_root = _workflow_state / "processed" / "api-runs"
        assert Path(config.output_dir) == expected_root
        assert "control_action" in caplog.text and "rover_run" in caplog.text
    finally:
        router_module.control_plane_state.processing_manager = None


def test_rover_run_requires_secondary_station(_workflow_state: Path) -> None:
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            router_module.control_plane_state.processing_manager = _FakeManager()
            resp = client.post(
                "/api/v1/rover/run",
                json={"dataset_id": "2011-12-05_igs08_raw_nignet"},
                headers=_auth(),
            )
        assert resp.status_code == 400
        assert "secondary_station_id" in resp.json()["detail"]
    finally:
        router_module.control_plane_state.processing_manager = None


@pytest.mark.parametrize(
    "bad_epochs", [2881, 999999, 0, -5, "60", 60.5, True, None]
)
def test_processing_run_rejects_out_of_range_max_epochs(
    _workflow_state: Path, bad_epochs: object
) -> None:
    # AUD-17 API-layer workload bound: single-day datasets cap at 2,880
    # epochs; invalid types/values are rejected before any run starts.
    fake = _FakeManager()
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            router_module.control_plane_state.processing_manager = fake
            resp = client.post(
                "/api/v1/processing/run",
                json={
                    "dataset_id": "2011-12-05_igs08_raw_nignet",
                    "max_epochs": bad_epochs,
                },
                headers=_auth(),
            )
        assert resp.status_code == 400
        assert "max_epochs" in resp.json()["detail"]
        assert fake.configs == []
    finally:
        router_module.control_plane_state.processing_manager = None


def test_processing_run_still_gated(_workflow_state: Path) -> None:
    settings.control_enabled = False
    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/v1/processing/run",
            json={"dataset_id": "2011-12-05_igs08_raw_nignet"},
        )
    assert resp.status_code == 403


def test_persisted_runs_list_and_download(_workflow_state: Path) -> None:
    _seed_persisted_run(_workflow_state)
    with TestClient(app, raise_server_exceptions=False) as client:
        listing = client.get("/api/v1/processing/runs")
        assert listing.status_code == 200
        runs = listing.json()["runs"]
        assert len(runs) == 1
        assert runs[0]["run_id"] == RUN_ID
        assert runs[0]["rtklib_epochs_solved"] == 60
        assert set(runs[0]["available_files"]) == {
            "processing_manifest.json",
            "solution.pos",
            "generated.rtcm3",
        }

        manifest = client.get(f"/api/v1/processing/runs/{RUN_ID}/files/processing_manifest.json")
        assert manifest.status_code == 200
        assert manifest.json()["run_id"] == RUN_ID

        solution = client.get(f"/api/v1/processing/runs/{RUN_ID}/files/solution.pos")
        assert solution.status_code == 200
        assert "solution line" in solution.text

        rtcm = client.get(f"/api/v1/processing/runs/{RUN_ID}/files/generated.rtcm3")
        assert rtcm.status_code == 200
        assert rtcm.content == b"\xd3\x00fake"


def test_run_download_rejects_traversal_and_unknown_files(
    _workflow_state: Path,
) -> None:
    _seed_persisted_run(_workflow_state)
    with TestClient(app, raise_server_exceptions=False) as client:
        bad_run = client.get("/api/v1/processing/runs/..%2F..%2Fsecret/files/solution.pos")
        assert bad_run.status_code == 404
        bad_file = client.get(f"/api/v1/processing/runs/{RUN_ID}/files/..%2Fsecret")
        assert bad_file.status_code == 404
        unknown = client.get(f"/api/v1/processing/runs/{RUN_ID}/files/passwd")
        assert unknown.status_code == 404
        missing_run = client.get(
            "/api/v1/processing/runs/proc-20260101T000000Z-00000000/files/solution.pos"
        )
        assert missing_run.status_code == 404
