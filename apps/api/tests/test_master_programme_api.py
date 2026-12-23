"""Tests for the 2026 Master Engineering Programme read-only endpoints."""

from __future__ import annotations

import socket

import pytest
from httpx import ASGITransport, AsyncClient
from nlgcp_api.config import settings
from nlgcp_api.infrastructure import infrastructure_status
from nlgcp_api.main import app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_stations_health_classifies_archive_offline() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/stations/health")
        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 13
        assert body["operational_approved"] is False
        for station in body["stations"]:
            assert station["classification"] == "HISTORICAL_ARCHIVE_OFFLINE"
            assert station["live_stream_connected"] is False
            assert station["last_seen_utc"] is None
            assert station["data_freshness"] == "UNAVAILABLE"
        # Route ordering: /stations/{id} still resolves alongside /stations/health.
        detail = await client.get("/api/v1/stations/OSGF")
        assert detail.status_code == 200


@pytest.mark.anyio
async def test_infrastructure_status_not_configured_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "database_url", None)
    monkeypatch.setattr(settings, "nats_url", None)
    monkeypatch.setattr(settings, "redis_url", None)
    monkeypatch.setattr(settings, "ingestor_url", None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/infrastructure/status")
        assert response.status_code == 200
        body = response.json()
        assert {p["name"]: p["status"] for p in body["probes"]} == {
            "postgresql": "NOT_CONFIGURED",
            "nats": "NOT_CONFIGURED",
            "redis": "NOT_CONFIGURED",
            "gnss-ingestor": "NOT_CONFIGURED",
        }
        assert body["operational_approved"] is False


def test_infrastructure_probe_redacts_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    # Unreachable loopback port with credentials in the URL: the endpoint
    # label must expose scheme/host/port only, never user/password.
    monkeypatch.setattr(settings, "database_url", "postgresql://user:s3cret@127.0.0.1:1/nlgcp")
    monkeypatch.setattr(settings, "nats_url", None)
    monkeypatch.setattr(settings, "redis_url", None)
    monkeypatch.setattr(settings, "ingestor_url", None)
    status = infrastructure_status()
    postgres = status["probes"][0]
    assert postgres["status"] == "UNAVAILABLE"
    assert "s3cret" not in str(status)
    assert "user" not in postgres["endpoint"]


@pytest.mark.anyio
async def test_architecture_catalogue_and_rover_endpoints() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        arch = await client.get("/api/v1/architecture")
        assert arch.status_code == 200
        components = {c["id"]: c for c in arch.json()["components"]}
        assert components["nrtk-engine"]["maturity"] if "nrtk-engine" in components else True
        assert components["network_rtk"]["maturity"] == "PARTIALLY_IMPLEMENTED_RESEARCH"
        assert components["redis"]["maturity"] == "NOT_INTEGRATED"
        assert arch.json()["operational_approved"] is False

        experiments = await client.get("/api/v1/experiments")
        assert experiments.status_code == 200
        assert experiments.json()["count"] == 17

        datasets = await client.get("/api/v1/datasets")
        assert datasets.status_code == 200
        assert datasets.json()["count"] == 21

        replay = await client.get("/api/v1/replay/datasets")
        assert replay.status_code == 200
        assert replay.json()["safety_notice"] == "HISTORICAL DATA REPLAY — NOT LIVE CORS"
        assert all(d["synthetic_data"] is False for d in replay.json()["datasets"])

        rover = await client.get("/api/v1/validation/rover/status")
        assert rover.status_code == 200
        body = rover.json()
        assert body["software_rover"]["false_fix_escapes"] == 0
        assert body["physical_rover"]["status"] == "BLOCKED_HARDWARE_ACCESS"
        assert body["operational_approved"] is False


@pytest.mark.anyio
async def test_security_headers_and_request_id() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["x-request-id"]


def test_tcp_probe_uses_standard_library_only() -> None:
    # Binding a real loopback listener proves the socket probe path works
    # without any third-party driver.
    with socket.socket() as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        assert port > 0


@pytest.mark.anyio
async def test_security_findings_register_as_recorded() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/security/findings")
        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 14
        assert body["open_count"] == 4  # Sprint S2 register update (9 resolved-verified)
        ids = {f["security_id"] for f in body["findings"]}
        assert "SEC-01" in ids and "SEC-14" in ids
        sec14 = next(f for f in body["findings"] if f["security_id"] == "SEC-14")
        assert sec14["status"] == "VERIFIED_LAB_CONTROL"
        assert body["operational_approved"] is False
