"""Tests for Milestone B-08 Read-Only /api/v1 Control-Plane Endpoints & Migration."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from nlgcp_api.main import app


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_all_ten_v1_control_plane_endpoints_read_only_and_fail_closed() -> None:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Existing /health remains byte-identical
        r0 = await client.get("/health")
        assert r0.status_code == 200
        assert r0.json() == {"status": "ok", "service": "nlgcp-api"}

        # 1. Health summary separates process health from scientific validity
        r1 = await client.get("/api/v1/health/summary")
        assert r1.status_code == 200
        d1 = r1.json()
        assert d1["process_health"] == "OK"
        assert d1["scientific_validity"] == "NOT_ASSESSED"
        assert d1["operational_approved"] is False

        # 2. Stations catalogue (read-only B-04 provenance)
        r2 = await client.get("/api/v1/stations")
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2["count"] >= 9
        assert d2["live_cors_ingestion_status"] == "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS"

        r2_osgf = await client.get("/api/v1/stations/OSGF")
        assert r2_osgf.status_code == 200
        assert r2_osgf.json()["station_id"] == "OSGF"
        assert r2_osgf.json()["live_stream_connected"] is False

        r2_miss = await client.get("/api/v1/stations/NONEXISTENT99")
        assert r2_miss.status_code == 404

        # 3. Correction engine status
        r3 = await client.get("/api/v1/correction/engine/status")
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3["phase6_operational_spatial_default"] == "ZERO"
        assert d3["phase7_operational_vrs_mode"] == "VRS_GEOMETRY_ONLY"
        assert d3["operational_approved"] is False
        assert d3["operational_classification_policy"] == "FORBIDDEN"

        # 4. RTCM stats
        r4 = await client.get("/api/v1/correction/rtcm/stats")
        assert r4.status_code == 200
        d4 = r4.json()
        assert d4["operational_approved"] is False
        families = {row["family_id"]: row["status"] for row in d4["message_families"]}
        assert families["REFERENCE_STATION_1005"] == "SYNTHETICALLY_VALIDATED"
        assert "OPERATIONALLY_APPROVED" not in families.values()

        # 5-7. Caster status, clients, mountpoints
        r5 = await client.get("/api/v1/caster/status")
        assert r5.status_code == 200
        assert r5.json()["network_boundary"] == "127.0.0.1_LOOPBACK_ONLY"

        r6 = await client.get("/api/v1/caster/clients")
        assert r6.status_code == 200
        assert "sessions" in r6.json()

        r7 = await client.get("/api/v1/caster/mountpoints")
        assert r7.status_code == 200
        assert "mountpoints" in r7.json()

        # 8-9. Diagnostics & errors
        r8 = await client.get("/api/v1/diagnostics")
        assert r8.status_code == 200
        assert "SCIENTIFIC_READINESS" in r8.json()["caster_health"]

        r9 = await client.get("/api/v1/diagnostics/errors?limit=10")
        assert r9.status_code == 200
        assert r9.json()["limit"] == 10

        # 10. Scientific readiness gate ledger
        r10 = await client.get("/api/v1/readiness/scientific")
        assert r10.status_code == 200
        d10 = r10.json()
        assert d10["operational_approved"] is False
        assert d10["operational_classification"] == "FORBIDDEN"
        assert d10["gates"]["phase6_operational_spatial_model"] == "ZERO"


def test_b08_alembic_migration_chains_cleanly_off_phase2_head() -> None:
    mig = (
        Path(__file__).resolve().parents[3]
        / "database/alembic/versions/9c4a7e2f1b08_add_b08_runtime_control_plane_tables.py"
    )
    assert mig.is_file()
    spec = importlib.util.spec_from_file_location("b08_mig", mig)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.revision == "9c4a7e2f1b08"
    assert mod.down_revision == "5d50ff0e583d"
    assert callable(mod.upgrade) and callable(mod.downgrade)


@pytest.mark.anyio
async def test_phase14b_2024_igs20_stations_and_replay_status_endpoint(tmp_path: Path) -> None:
    from nlgcp_api.v1_router import control_plane_state
    from nlgcp_correction_service import EXPERIMENTAL_VRS_MOUNTPOINT
    from nlgcp_correction_service.events import BoundedEventBus
    from nlgcp_correction_service.historical_replay import (
        HistoricalReplayDataset,
        HistoricalReplayOrchestrator,
    )
    from nlgcp_rtcm_replay.framing import encode_payload_frame

    prev_orch = control_plane_state.replay_orchestrator
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Verify all 4 2024 IGS20 stations + 9 existing 2011 stations
            r_sta = await client.get("/api/v1/stations")
            assert r_sta.status_code == 200
            sta_data = r_sta.json()
            assert sta_data["count"] == 13
            by_id = {s["station_id"]: s for s in sta_data["stations"]}
            for sid in ("ABFC00NGA", "EKAK00NGA", "MGBO00NGA", "PHRI00NGA"):
                assert sid in by_id
                assert by_id[sid]["live_stream_connected"] is False
                ep = by_id[sid]["epochs"][0]
                assert ep["reference_frame"] == "IGS20"
                assert ep["verification_status"] == "VERIFIED_IGS20_PPP_AR"
                assert ep["truth_ready"] is True

            r_phri = await client.get("/api/v1/stations/PHRI00NGA")
            assert r_phri.status_code == 200
            phri_ep = r_phri.json()["epochs"][0]
            assert phri_ep["ecef_x_m"] == "6308877.98392"
            assert phri_ep["ecef_y_m"] == "772269.10256"
            assert phri_ep["ecef_z_m"] == "530087.60603"
            assert phri_ep["receiver_type"] == "TRIMBLE NETR9"

            # 2. Detached /api/v1/replay/status is honest IDLE and read-only (POST -> 405)
            control_plane_state.replay_orchestrator = None
            r_idle = await client.get("/api/v1/replay/status")
            assert r_idle.status_code == 200
            idle = r_idle.json()
            assert idle["attached"] is False
            assert idle["replay_state"] == "IDLE"
            assert idle["source_classification"] == "HISTORICAL_REPLAY"
            assert idle["safety_notice"] == "HISTORICAL DATA REPLAY — NOT LIVE CORS"
            assert idle["live_cors"] is False
            assert idle["operational_approved"] is False
            assert len(idle["available_datasets"]) >= 2

            r_post = await client.post("/api/v1/replay/status")
            assert r_post.status_code == 405

            # 3. Attached orchestrator reports live state & exposes zero filesystem paths
            hdr = (
                ((1074 & 0xFFF) << 44)
                | ((2024 & 0xFFF) << 32)
                | ((435_480_000 & 0x3FFFFFFF) << 2)
            )
            raw_frame = encode_payload_frame(hdr.to_bytes(7, "big") + bytes(16))
            rtcm_file = tmp_path / "phri_test.rtcm3"
            rtcm_file.write_bytes(raw_frame)
            ds = HistoricalReplayDataset(
                dataset_id="2024-01-26_igs20_unit",
                label="2024-01-26 IGS20 Unit",
                historical_date="2024-01-26",
                reference_frame="IGS20",
                gps_week_start_utc="2024-01-21T00:00:00Z",
                relative_rtcm_path="phri_test.rtcm3",
                expected_sha256=None,
                mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
                target_station="PHRI00NGA",
                reference_stations=("ABFC00NGA", "EKAK00NGA", "MGBO00NGA"),
                anchor_station="EKAK00NGA",
                archive_dataset_id="NLGCP-DATA-2026-001",
                scientific_notice="Unit test replay provenance.",
            )
            bus = BoundedEventBus(max_retained=32)
            orch = HistoricalReplayOrchestrator(
                data_root=tmp_path,
                event_bus=bus,
                datasets=(ds,),
                default_speed=1000.0,
            )
            control_plane_state.replay_orchestrator = orch
            orch.start(ds.dataset_id)
            orch.wait_until_done(timeout_s=5.0)

            r_live = await client.get("/api/v1/replay/status")
            assert r_live.status_code == 200
            live = r_live.json()
            assert live["attached"] is True
            assert live["replay_state"] == "COMPLETED"
            assert live["selected_dataset"]["dataset_id"] == "2024-01-26_igs20_unit"
            assert live["selected_dataset"]["source_file_name"] == "phri_test.rtcm3"
            assert live["progress"]["frames_replayed"] == 1
            assert live["progress"]["progress_pct"] == 100.0
            assert str(tmp_path) not in r_live.text
    finally:
        control_plane_state.replay_orchestrator = prev_orch


@pytest.mark.anyio
async def test_phase14c_processing_status_endpoint_detached_and_attached(
    tmp_path: Path,
) -> None:
    """Verify read-only GET /api/v1/processing/status (detached + attached, POST -> 405)."""
    import httpx
    from nlgcp_api.v1_router import control_plane_state
    from nlgcp_correction_service.events import BoundedEventBus
    from nlgcp_correction_service.gnss_processing import (
        GENERATED_CORRECTIONS_CLASSIFICATION,
        GNSS_PROCESSING_CLASSIFICATION,
        GnssProcessingManager,
    )

    prev_mgr = control_plane_state.processing_manager
    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            control_plane_state.processing_manager = None
            r_idle = await client.get("/api/v1/processing/status")
            assert r_idle.status_code == 200
            idle = r_idle.json()
            assert idle["attached"] is False
            assert idle["processing_state"] == "IDLE"
            assert idle["pipeline_classification"] == GNSS_PROCESSING_CLASSIFICATION
            assert idle["correction_classification"] == GENERATED_CORRECTIONS_CLASSIFICATION
            assert idle["live_cors"] is False
            assert idle["operational_approved"] is False
            assert len(idle["available_datasets"]) >= 2

            r_post = await client.post("/api/v1/processing/status")
            assert r_post.status_code == 405

            bus = BoundedEventBus(max_retained=32)
            mgr = GnssProcessingManager(data_root=tmp_path, event_bus=bus)
            control_plane_state.processing_manager = mgr
            r_att = await client.get("/api/v1/processing/status")
            assert r_att.status_code == 200
            att = r_att.json()
            assert att["attached"] is True
            assert att["processing_state"] == "IDLE"
            assert att["event_bus"]["attached"] is True
            assert str(tmp_path) not in r_att.text
    finally:
        control_plane_state.processing_manager = prev_mgr


@pytest.mark.anyio
async def test_phase14e_validation_status_endpoint() -> None:
    """Phase 14E validation endpoint is strictly read-only, path-free, and fail-closed."""
    from nlgcp_api.v1_router import control_plane_state

    prev_summary = control_plane_state.phase14e_validation_summary
    control_plane_state.phase14e_validation_summary = None
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            r_unatt = await client.get("/api/v1/validation/phase14e/status")
            assert r_unatt.status_code == 200
            body = r_unatt.json()
            assert body["attached"] is False
            assert body["status"] == "UNAVAILABLE"
            assert body["roti_status"] == "UNAVAILABLE"
            assert body["dop_status"] == "UNAVAILABLE"
            assert body["live_cors"] is False
            assert body["operational_approved"] is False
            assert body["operational_classification"] == "FORBIDDEN"
            assert body["stream_source_classification"] == (
                "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS"
            )

            # Strictly read-only: POST must be rejected with 405
            r_post = await client.post("/api/v1/validation/phase14e/status", json={})
            assert r_post.status_code == 405

            # Attached sanitized summary must never leak filesystem paths or secrets
            control_plane_state.phase14e_validation_summary = {
                "run_id": "phase14e-test-run",
                "completed_utc": "2026-12-03T12:00:00Z",
                "secret_token": "DO_NOT_LEAK_SECRET",
                "local_path": "/home/excellence/nlgcp-data/raw/secret",
                "experiments": {
                    "2024_ekak_abfc_gre": {
                        "experiment_id": "2024_ekak_abfc_gre",
                        "observation_date": "2024-01-26",
                        "reference_frame": "IGS20",
                        "base_station_id": "EKAK00NGA",
                        "rover_station_id": "ABFC00NGA",
                        "baseline_km": 487.636,
                        "rtcm_generation": {
                            "constellations_encoded": ["G", "R", "E"],
                            "message_counts": {"1006": 1, "1020": 4, "1074": 30},
                        },
                        "independent_reconstruction_audit": {
                            "clean_room_spec_decoder": {"passed": True}
                        },
                        "monitoring": {
                            "rover_roti": {"status": "AVAILABLE", "p95_tecu_per_min": 0.18},
                            "rover_dop": {
                                "gps_only": {"pdop": {"mean": 3.2}},
                                "gps_plus_galileo": {"pdop": {"mean": 1.7}},
                            },
                        },
                        "positioning_matrix": [],
                    }
                },
            }
            r_att = await client.get("/api/v1/validation/phase14e/status")
            assert r_att.status_code == 200
            att = r_att.json()
            assert att["attached"] is True
            assert att["constellations_active"] == ["E", "G", "R"]
            assert att["roti_status"] == "AVAILABLE"
            assert att["dop_status"] == "AVAILABLE"
            assert "DO_NOT_LEAK_SECRET" not in r_att.text
            assert "/home/excellence" not in r_att.text
    finally:
        control_plane_state.phase14e_validation_summary = prev_summary
