"""WS5 rover-aware Network RTK engine tests (decisions + streaming gates)."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from nlgcp_correction_service.network_engine import (
    MODE_FIXED_VRS_EXPERIMENTAL,
    MODE_GEOMETRY_ONLY,
    ArchivedFixedVrsProvider,
    Decision,
    EngineConfig,
    NetworkRtkEngine,
    RoverPosition,
    StationRecord,
    parse_gga,
)

T0 = datetime(2024, 1, 26, 0, 0, tzinfo=UTC)

# Verified B-04 2011_DEC coordinates (docs/research catalogue).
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
OSGF_LATLON = RoverPosition(9.027665977, 7.486341909, 532.63918, "CATALOGUE", T0)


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


def _observe_all(
    engine: NetworkRtkEngine, stations: tuple[str, ...], *, arrival: datetime = T0
) -> None:
    for sid in stations:
        engine.observe(sid, T0, constellations=("G",), arrival_utc=arrival)


def test_gga_parse_and_checksum_rejection() -> None:
    pos = parse_gga(_gga(9.027665977, 7.486341909), received_utc=T0)
    assert pos is not None
    assert abs(pos.latitude_deg - 9.027665977) < 1e-4
    assert abs(pos.longitude_deg - 7.486341909) < 1e-4
    bad = _gga(9.0, 7.0)[:-2] + "FF"
    assert parse_gga(bad, received_utc=T0) is None


def test_interior_rover_geometry_only_lock() -> None:
    engine = NetworkRtkEngine(stations=STATIONS)
    _observe_all(engine, tuple(STATIONS))
    decision = engine.update_rover("s1", OSGF_LATLON, now_utc=T0)
    assert decision.inside_hull is True
    assert decision.mode == MODE_GEOMETRY_ONLY
    assert decision.status == "BLOCKED"
    assert "OPERATIONAL_LOCK_GEOMETRY_ONLY" in decision.reasons
    assert decision.operational_approved is False


def test_interior_rover_experimental_eligible_when_opted_in() -> None:
    cfg = EngineConfig(mode=MODE_FIXED_VRS_EXPERIMENTAL, allow_experimental=True)
    engine = NetworkRtkEngine(stations=STATIONS, config=cfg)
    _observe_all(engine, tuple(STATIONS))
    decision = engine.update_rover("s1", OSGF_LATLON, now_utc=T0)
    assert decision.status == "ELIGIBLE"
    assert decision.mode == MODE_FIXED_VRS_EXPERIMENTAL


def test_exterior_rover_blocked() -> None:
    cfg = EngineConfig(mode=MODE_FIXED_VRS_EXPERIMENTAL, allow_experimental=True)
    engine = NetworkRtkEngine(stations=STATIONS, config=cfg)
    _observe_all(engine, tuple(STATIONS))
    far = RoverPosition(13.5, 2.0, 300.0, "TEST", T0)  # far NW of the network
    decision = engine.update_rover("s2", far, now_utc=T0)
    assert decision.status == "BLOCKED"
    assert decision.inside_hull is False
    assert "OUTSIDE_NETWORK_HULL" in decision.reasons


def test_stale_batch_generates_nothing() -> None:
    cfg = EngineConfig(mode=MODE_FIXED_VRS_EXPERIMENTAL, allow_experimental=True, freshness_s=60.0)
    calls: list[object] = []

    class _Provider:
        def generate(
            self, *, rover_ecef_m: tuple[float, float, float], decision: Decision
        ) -> dict[str, object]:
            calls.append(decision)
            return {"status": "FIXED_VRS_SYNTHESIZED", "frames": 3}

    engine = NetworkRtkEngine(stations=STATIONS, config=cfg, provider=_Provider())
    engine.update_rover("s1", OSGF_LATLON, now_utc=T0)
    obs: list[tuple[str, datetime, tuple[str, ...], datetime]] = [
        (sid, T0, ("G",), T0) for sid in STATIONS
    ]
    result = engine.process_batch("s1", obs, now_utc=T0 + timedelta(hours=2))
    assert result["status"] == "BLOCKED_STALE"
    assert calls == []


def test_fresh_batch_calls_provider_and_station_loss_blocks() -> None:
    cfg = EngineConfig(mode=MODE_FIXED_VRS_EXPERIMENTAL, allow_experimental=True, freshness_s=300.0)

    class _Provider:
        def generate(
            self, *, rover_ecef_m: tuple[float, float, float], decision: Decision
        ) -> dict[str, object]:
            return {"status": "FIXED_VRS_SYNTHESIZED", "frames": 3}

    engine = NetworkRtkEngine(stations=STATIONS, config=cfg, provider=_Provider())
    quad = ("ABUZ", "BKFP", "CGGT", "UNEC")
    _observe_all(engine, quad)
    engine.update_rover("s1", OSGF_LATLON, now_utc=T0)
    obs: list[tuple[str, datetime, tuple[str, ...], datetime]] = [
        (sid, T0, ("G",), T0) for sid in quad
    ]
    assert engine.process_batch("s1", obs, now_utc=T0)["status"] == "FIXED_VRS_SYNTHESIZED"
    # Station loss: only 2 usable stations remain fresh -> blocked, no generation.
    later = T0 + timedelta(seconds=30)
    obs2: list[tuple[str, datetime, tuple[str, ...], datetime]] = [
        (sid, later, ("G",), later) for sid in ("ABUZ", "CGGT")
    ]
    result2 = engine.process_batch("s1", obs2, now_utc=later + timedelta(hours=1))
    assert result2["correction"] is None
    assert result2["decision"]["status"] == "BLOCKED"


def test_gga_rover_flow() -> None:
    engine = NetworkRtkEngine(stations=STATIONS)
    _observe_all(engine, tuple(STATIONS))
    decision = engine.update_rover_gga("g1", _gga(9.027665977, 7.486341909), received_utc=T0)
    assert decision.inside_hull is True


_ARCHIVE = Path(os.environ.get("NLGCP_DATA_ROOT", "/home/excellence/nlgcp-data"))


@pytest.mark.skipif(
    not (_ARCHIVE / "incoming/southern-nignet/NIGNET2011.zip").is_file(),
    reason="2011 archive not present on this host",
)
def test_archived_provider_osgf_window() -> None:
    cfg = EngineConfig(mode=MODE_FIXED_VRS_EXPERIMENTAL, allow_experimental=True)
    quad = ("ABUZ", "BKFP", "CGGT", "UNEC")
    provider = ArchivedFixedVrsProvider(_ARCHIVE, stride=60, max_epochs=3)
    engine = NetworkRtkEngine(stations=STATIONS, config=cfg, provider=provider)
    _observe_all(engine, quad)
    engine.update_rover("s1", OSGF_LATLON, now_utc=T0)
    obs: list[tuple[str, datetime, tuple[str, ...], datetime]] = [
        (sid, T0, ("G",), T0) for sid in quad
    ]
    result = engine.process_batch("s1", obs, now_utc=T0)
    # Synthesis outcome is whatever the validated batch algorithms decide
    # for this window — the engine must pass it through honestly.
    assert result["correction"] is not None
    assert result["correction"]["status"] in (
        "FIXED_VRS_SYNTHESIZED",
        "FLOAT_ONLY_NETWORK_UNFIXED",
        "BLOCKED_MISSING_OBSERVATIONS",
    )
    assert result["correction"]["operational_approved"] is False
