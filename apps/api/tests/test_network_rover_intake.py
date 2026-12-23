"""Sprint S5: authenticated rover-intake endpoint (POST /network/rover/observation).

Uses the real WS5 engine over verified B-04 catalogue coordinates with
freshly observed stations; asserts gate behaviour and fail-closed intake.
No accuracy claim is made by these wiring tests.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from nlgcp_api import v1_router as router_module
from nlgcp_api.config import settings
from nlgcp_api.main import app
from nlgcp_api.runtime import supervisor
from nlgcp_correction_service.network_engine import NetworkRtkEngine, StationRecord

STATIONS = {
    "ABUZ": StationRecord(
        "ABUZ", (6203493.81097, 833088.72082, 1225614.64397), "IGS08", "2011.93149"
    ),
    "BKFP": StationRecord(
        "BKFP", (6211960.33686, 459365.49965, 1368115.05586), "IGS08", "2011.93149"
    ),
    "CGGT": StationRecord(
        "CGGT", (6201032.26787, 995277.26572, 1113815.53117), "IGS08", "2011.93149"
    ),
    "OSGF": StationRecord(
        "OSGF", (6246471.24804, 820848.75467, 994267.94146), "IGS08", "2011.93149"
    ),
    "UNEC": StationRecord(
        "UNEC", (6284298.29773, 827900.53385, 708988.59782), "IGS08", "2011.93149"
    ),
}
TOKEN = "intake-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def _gga(lat_deg: float, lon_deg: float, height: float = 500.0) -> str:
    def dm(v: float, width_deg: int) -> str:
        deg = int(abs(v))
        minutes = (abs(v) - deg) * 60.0
        return f"{deg:0{width_deg}d}{minutes:08.5f}"

    body = f"GPGGA,000000.00,{dm(lat_deg, 2)},N,{dm(lon_deg, 3)},E,1,08,1.0,{height:.1f},M,0.0,M,,"
    chk = 0
    for ch in body:
        chk ^= ord(ch)
    return f"${body}*{chk:02X}"


@pytest.fixture(autouse=True)
def _preserve_state() -> Iterator[None]:
    saved_engine = router_module.control_plane_state.network_engine
    saved = (settings.control_enabled, settings.control_token, settings.control_token_hash)
    yield
    router_module.control_plane_state.network_engine = saved_engine
    settings.control_enabled, settings.control_token, settings.control_token_hash = saved


def _attach_engine() -> None:
    engine = NetworkRtkEngine(stations=STATIONS)
    now = datetime.now(UTC)
    for sid in STATIONS:
        engine.observe(sid, now, constellations=("G",), arrival_utc=now)
    router_module.control_plane_state.network_engine = engine


def test_intake_disabled_by_default() -> None:
    settings.control_enabled = False
    with TestClient(app, raise_server_exceptions=False) as client:
        _attach_engine()
        resp = client.post(
            "/api/v1/network/rover/observation",
            json={"session_id": "s1", "gga": _gga(9.027665977, 7.486341909)},
            headers=AUTH,
        )
    assert resp.status_code == 403


def test_intake_engine_not_attached_conflicts() -> None:
    settings.control_enabled = True
    settings.control_token = TOKEN
    with TestClient(app, raise_server_exceptions=False) as client:
        supervisor.detach()
        router_module.control_plane_state.network_engine = None
        resp = client.post(
            "/api/v1/network/rover/observation",
            json={"session_id": "s1", "latitude_deg": 9.0, "longitude_deg": 7.4},
            headers=AUTH,
        )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "NETWORK_ENGINE_NOT_ATTACHED"


def test_intake_gga_interior_geometry_only_lock() -> None:
    settings.control_enabled = True
    settings.control_token = TOKEN
    with TestClient(app, raise_server_exceptions=False) as client:
        _attach_engine()
        resp = client.post(
            "/api/v1/network/rover/observation",
            json={"session_id": "g1", "gga": _gga(9.027665977, 7.486341909)},
            headers=AUTH,
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["inside_hull"] is True
    assert body["mode"] == "GEOMETRY_ONLY"
    assert body["operational_approved"] is False
    assert "OPERATIONAL_LOCK_GEOMETRY_ONLY" in body["reasons"]


def test_intake_bad_checksum_blocked_not_accepted() -> None:
    settings.control_enabled = True
    settings.control_token = TOKEN
    bad = _gga(9.0, 7.0)[:-2] + "FF"
    with TestClient(app, raise_server_exceptions=False) as client:
        _attach_engine()
        resp = client.post(
            "/api/v1/network/rover/observation",
            json={"session_id": "g2", "gga": bad},
            headers=AUTH,
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["accepted"] is False
    assert "INVALID_OR_MISSING_GGA_FIX" in body["reasons"]


def test_intake_invalid_coordinates_rejected() -> None:
    settings.control_enabled = True
    settings.control_token = TOKEN
    with TestClient(app, raise_server_exceptions=False) as client:
        _attach_engine()
        resp = client.post(
            "/api/v1/network/rover/observation",
            json={"session_id": "g3", "latitude_deg": 999.0, "longitude_deg": 7.4},
            headers=AUTH,
        )
    assert resp.status_code == 400
