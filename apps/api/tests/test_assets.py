"""Tests for required read-only API assets and fail-closed asset handling."""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from nlgcp_api.config import settings
from nlgcp_api.main import app

REPO_ROOT = Path(__file__).resolve().parents[3]
B04 = REPO_ROOT / "docs/research/b04_station_coordinate_catalogue.csv"
IGS20 = REPO_ROOT / "docs/research/igs20_2024_station_coordinate_catalogue.csv"
SECURITY = REPO_ROOT / "research/archive/validation/security_findings_register.json"


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _copy_asset(source: Path, target_root: Path) -> None:
    relative = source.relative_to(REPO_ROOT)
    destination = target_root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def test_authoritative_asset_counts() -> None:
    station_ids: set[str] = set()
    for path in (B04, IGS20):
        with path.open(encoding="utf-8", newline="") as handle:
            station_ids.update(row["station_id"].strip().upper() for row in csv.DictReader(handle))

    findings = json.loads(SECURITY.read_text(encoding="utf-8"))["security_findings"]

    assert len(station_ids) == 13
    assert len(findings) == 14
    assert (
        sum(finding["status"] == "OPEN" for finding in findings) == 4
    )  # Sprint S2: +SEC-11/13 resolved-verified (9 total resolved)


@pytest.mark.anyio
async def test_missing_assets_fail_closed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assets_root = tmp_path / "assets"
    assets_root.mkdir()
    monkeypatch.setattr(settings, "api_assets_root", assets_root)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for path in ("/api/v1/stations", "/api/v1/stations/OSGF", "/api/v1/diagnostics"):
            response = await client.get(path)
            assert response.status_code == 503
            assert response.json()["detail"] == "Required API reference assets are unavailable"
            assert str(tmp_path) not in response.text


@pytest.mark.anyio
async def test_partial_assets_keep_station_and_security_gates_independent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets_root = tmp_path / "assets"
    _copy_asset(B04, assets_root)
    _copy_asset(IGS20, assets_root)
    monkeypatch.setattr(settings, "api_assets_root", assets_root)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        stations = await client.get("/api/v1/stations")
        assert stations.status_code == 200
        assert stations.json()["count"] == 13

        diagnostics = await client.get("/api/v1/diagnostics")
        assert diagnostics.status_code == 503
        readiness = await client.get("/api/v1/readiness/scientific")
        assert readiness.status_code == 503

        _copy_asset(SECURITY, assets_root)

        diagnostics = await client.get("/api/v1/diagnostics")
        assert diagnostics.status_code == 200
        assert diagnostics.json()["security_findings_summary"] == {
            "total": 14,
            "open": 4,
        }  # Sprint S2 register update

        readiness = await client.get("/api/v1/readiness/scientific")
        assert readiness.status_code == 200
        assert readiness.json()["operational_approved"] is False


@pytest.mark.anyio
async def test_invalid_security_register_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assets_root = tmp_path / "assets"
    _copy_asset(B04, assets_root)
    _copy_asset(IGS20, assets_root)
    invalid = assets_root / SECURITY.relative_to(REPO_ROOT)
    invalid.parent.mkdir(parents=True, exist_ok=True)
    invalid.write_text("{not-json", encoding="utf-8")
    monkeypatch.setattr(settings, "api_assets_root", assets_root)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/diagnostics")
        assert response.status_code == 503
        assert str(tmp_path) not in response.text
