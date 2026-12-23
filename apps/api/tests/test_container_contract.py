"""Runtime import and OpenAPI contract tests for the API image."""

from __future__ import annotations

import importlib

import pytest
from httpx import ASGITransport, AsyncClient
from nlgcp_api.main import app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def test_container_runtime_imports() -> None:
    for module in (
        "nlgcp_api.main",
        "nlgcp_rtcm_generation.registry",
        "nlgcp_rtcm_replay.framing",
    ):
        assert importlib.import_module(module) is not None


@pytest.mark.anyio
async def test_openapi_exposes_thirtytwo_paths() -> None:
    # 15 original + 9 Master Programme/MC-2.0 GETs + WS3 GET /runtime/status
    # + WS5 GET /network/status + 5 gated control POSTs (replay start/pause/
    # resume/stop, processing/run) + sprint S5 POST /network/rover/observation
    # + supervisor-workflow POST /rover/run and GETs /processing/runs[/files].
    # Everything else remains GET-only; POSTs are disabled unless
    # CONTROL_ENABLED + token (test_runtime_control / test_network_rover_intake).
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert len(paths) == 35
    control_posts = {
        "/api/v1/replay/start",
        "/api/v1/replay/pause",
        "/api/v1/replay/resume",
        "/api/v1/replay/stop",
        "/api/v1/processing/run",
        "/api/v1/rover/run",
        "/api/v1/network/rover/observation",
    }
    for path, ops in paths.items():
        if path in control_posts:
            assert set(ops) == {"post"}, path
        else:
            assert set(ops) == {"get"}, path


@pytest.mark.anyio
async def test_api_remains_read_only_and_operational_approval_is_false() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        post = await client.post("/api/v1/replay/status")
        readiness = await client.get("/api/v1/readiness/scientific")

    assert post.status_code == 405
    assert readiness.status_code == 200
    assert readiness.json()["operational_approved"] is False
    assert readiness.json()["operational_classification"] == "FORBIDDEN"
    assert readiness.json()["gates"]["phase7_operational_vrs_mode"] == "VRS_GEOMETRY_ONLY"
    assert readiness.json()["gates"]["phase12_network_boundary"] == "127.0.0.1_LOOPBACK_ONLY"
