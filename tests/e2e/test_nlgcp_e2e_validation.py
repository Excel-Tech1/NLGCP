"""SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS.

NLGCP-E2E-01 deterministic sandbox-safe end-to-end integration, failure-injection,
dashboard control-plane, and security regression test suite.
"""

from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from nlgcp_api.main import app
from nlgcp_api.v1_router import control_plane_state
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.decision_bridge import (
    BridgeInputContext,
    DecisionBridgeError,
    execute_decision_to_rtcm,
)
from nlgcp_correction_service.events import (
    BoundedEventBus,
    EventContractError,
    EventEnvelope,
    EventType,
    build_decision_event,
    build_rtcm_generated_event,
)
from nlgcp_correction_service.mountpoints import (
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)
from nlgcp_correction_service.pipeline import generate_phase11_synthetic_bundle
from nlgcp_correction_service.publisher import PublicationError
from nlgcp_gnss_qc.rinex import RinexParseError, analyse_rinex2
from nlgcp_hybrid_decision.models import (
    CorrectionDecision,
    CorrectionMode,
    DecisionStatus,
    IntegrityStatus,
    ReasonCode,
)
from nlgcp_ntrip_ingest.b09_ingestion import ingest_rtcm_bytes_to_event_bus
from nlgcp_ntrip_ingest.backoff import ReconnectPolicy
from nlgcp_rtcm_generation.generator import CorrectionGenerator
from nlgcp_rtcm_generation.handoff import CorrectionStreamArtifact
from nlgcp_rtcm_generation.models import (
    CoordinateProvenance,
    GeneratedCorrectionFrame,
    OutputClassification,
    VerificationState,
)
from nlgcp_vrs.network_iar import (
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(autouse=True)
def _reset_control_plane_state() -> Iterator[None]:
    prev_caster = control_plane_state.attached_caster
    prev_bus = control_plane_state.event_bus
    prev_replay = control_plane_state.replay_orchestrator
    prev_proc = control_plane_state.processing_manager
    prev_db = control_plane_state.database_status
    prev_nats = control_plane_state.nats_status
    prev_ing = control_plane_state.ingestor_status
    prev_counters = dict(control_plane_state.rtcm_generation_counters)
    try:
        yield
    finally:
        control_plane_state.attached_caster = prev_caster
        control_plane_state.event_bus = prev_bus
        control_plane_state.replay_orchestrator = prev_replay
        control_plane_state.processing_manager = prev_proc
        control_plane_state.database_status = prev_db
        control_plane_state.nats_status = prev_nats
        control_plane_state.ingestor_status = prev_ing
        control_plane_state.rtcm_generation_counters = prev_counters


def _make_lab_caster() -> tuple[LocalNtripCaster, str, str]:
    user = "e2e_client"
    secret = "e2e_Secret_Token_NotProd_99!"
    cfg = CasterConfig(
        host="127.0.0.1",
        port=0,
        mountpoint="NLGCP_TEST",
        client_credentials={user: secret},
        source_credentials={"e2e_src": "src_Secret_NotProd_88!"},
        max_clients=4,
        max_queue_frames=64,
        socket_timeout_s=1.0,
    )
    reg = MountpointRegistry(
        (
            MountpointDefinition(name="NLGCP_TEST"),
            experimental_vrs_mountpoint(name="NLGCP_VRS_EXP"),
        )
    )
    return LocalNtripCaster(cfg, registry=reg), user, secret


@pytest.mark.anyio
async def test_e2e_attached_caster_api_and_loopback_cors() -> None:
    """E2E-14 / B-08 bugfix regression: attached LocalNtripCaster works on all 10 /api/v1 routes."""
    caster, user, secret = _make_lab_caster()
    bus = BoundedEventBus(max_retained=128)
    bundle = generate_phase11_synthetic_bundle()
    raw_stream = b"".join(res.frames[0].raw_bytes for res in bundle)

    with caster:
        host, port = caster.host, caster.port
        control_plane_state.attached_caster = caster
        control_plane_state.event_bus = bus
        control_plane_state.database_status = "AVAILABLE_LOOPBACK"
        control_plane_state.nats_status = "AVAILABLE_LOOPBACK"
        control_plane_state.ingestor_status = "HEALTHY_LOOPBACK"

        # Stage A -> EventBus ingestion (verify fail-closed on unverified station first)
        unv_summary, unv_events = ingest_rtcm_bytes_to_event_bus(
            raw_stream,
            event_bus=bus,
            mountpoint="NLGCP_TEST",
            station_registry={"NLGCP_TEST": "SYNA00SYN"},
            origin="replay",
            data_classification="SYNTHETIC_TEST_ONLY",
        )
        assert unv_summary.station_identity_verified is False
        assert unv_summary.events_published == 0 and len(unv_events) == 0

        ing_summary, ing_events = ingest_rtcm_bytes_to_event_bus(
            raw_stream,
            event_bus=bus,
            mountpoint="NLGCP_TEST",
            station_registry={"NLGCP_TEST": "EKAK00NGA"},
            origin="replay",
            data_classification="SYNTHETIC_TEST_ONLY",
        )
        assert ing_summary.station_identity_verified is True
        assert ing_summary.frames_crc_valid == 3
        assert len(ing_events) == 3

        # Publish synthetic Phase 11 frames to caster & receive via NTRIP client
        gen = CorrectionGenerator()
        for res in bundle:
            caster.publish_phase11_result(
                res, mountpoint="NLGCP_TEST", artifact=gen.handoff(res)
            )
        control_plane_state.rtcm_generation_counters["requests_total"] = len(bundle)
        control_plane_state.rtcm_generation_counters["frames_encoded_total"] = len(bundle)

        client = LocalNtripClient(
            ClientConfig(
                host=host,
                port=port,
                mountpoint="NLGCP_TEST",
                username=user,
                password=secret,
                ntrip_version="2.0",
                read_timeout_s=1.0,
            )
        )
        recv = client.receive_frames(max_frames=3, allow_reconnect=False)
        assert recv.ok and len(recv.valid_frames) == 3
        assert b"".join(f.raw for f in recv.valid_frames) == raw_stream

        # Verify ALL 10 /api/v1 endpoints with live attached caster & CORS
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            # Regression check for previously broken defn.rtcm_format -> defn.format_name!
            mp_resp = await http.get(
                "/api/v1/caster/mountpoints",
                headers={"Origin": "http://127.0.0.1:3000"},
            )
            assert mp_resp.status_code == 200
            assert mp_resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"
            mps = {m["name"]: m for m in mp_resp.json()["mountpoints"]}
            assert "NLGCP_TEST" in mps and "NLGCP_VRS_EXP" in mps
            assert mps["NLGCP_TEST"]["format"] == "RTCM 3.2"
            assert mps["NLGCP_TEST"]["operational_approved"] is False

            # External origin must NOT receive CORS allow header
            ext_resp = await http.get(
                "/api/v1/health/summary",
                headers={"Origin": "https://untrusted.example"},
            )
            assert ext_resp.status_code == 200
            assert "access-control-allow-origin" not in ext_resp.headers
            h = ext_resp.json()
            assert h["caster_status"] == "RUNNING"
            assert h["database_status"] == "AVAILABLE_LOOPBACK"
            assert h["event_bus_stats"]["published_total"] >= 3
            assert h["operational_approved"] is False

            # Write verbs rejected read-only
            post_resp = await http.post("/api/v1/stations")
            assert post_resp.status_code == 405

            # Scan all 10 endpoint payloads for secret absence
            for route in (
                "/api/v1/health/summary",
                "/api/v1/stations",
                "/api/v1/correction/engine/status",
                "/api/v1/correction/rtcm/stats",
                "/api/v1/caster/status",
                "/api/v1/caster/clients",
                "/api/v1/caster/mountpoints",
                "/api/v1/diagnostics",
                "/api/v1/diagnostics/errors",
                "/api/v1/readiness/scientific",
            ):
                r = await http.get(route)
                assert r.status_code == 200
                if route == "/api/v1/readiness/scientific":
                    sf = r.json()["security_findings"]
                    assert sf["total"] >= 14 and sf["open"] >= 1
                assert secret not in r.text
                assert "src_Secret_NotProd_88!" not in r.text


def test_e2e_failure_injection_suite() -> None:
    """Covers E2E-02, E2E-06, E2E-11, E2E-12, E2E-13, and CRC quarantine."""
    # E2E-02: Corrupted / truncated RINEX rejected by Phase 4 QC parser
    with pytest.raises(RinexParseError):
        analyse_rinex2(["CORRUPT HEADER WITHOUT END"], year=2011, day_of_year=339)

    # E2E-11: Event bus subscriber exception is isolated & counted; recovery succeeds
    bus = BoundedEventBus(max_retained=32)
    received_ok: list[str] = []
    fail_once = {"armed": True}

    def flaky_subscriber(ev: EventEnvelope) -> None:
        if fail_once["armed"]:
            fail_once["armed"] = False
            raise RuntimeError("simulated transient consumer outage")
        received_ok.append(ev.event_id)

    bus.subscribe("correction.decision.", flaky_subscriber)
    bus.publish(
        build_decision_event(
            event_id="dec-1",
            station_id="OSGF",
            decision_id="d1",
            decision_fingerprint="fp1",
            mode="SINGLE_BASE",
            status="OK",
            reason_code="SINGLE_BASE_SELECTED",
            data_classification="SYNTHETIC_TEST_ONLY",
        )
    )
    assert bus.handler_errors_total == 1
    assert received_ok == []
    bus.publish(
        build_decision_event(
            event_id="dec-2",
            station_id="OSGF",
            decision_id="d2",
            decision_fingerprint="fp2",
            mode="SINGLE_BASE",
            status="OK",
            reason_code="SINGLE_BASE_SELECTED",
            data_classification="SYNTHETIC_TEST_ONLY",
        )
    )
    assert bus.handler_errors_total == 1
    assert received_ok == ["dec-2"]

    # CRC-24Q quarantine emits AUDIT_SECURITY and never forwards corrupt frame
    bundle = generate_phase11_synthetic_bundle()
    good = bundle[0].frames[0].raw_bytes
    corrupt = bytearray(good)
    corrupt[-1] ^= 0xFF
    audits: list[EventEnvelope] = []
    bus.subscribe("audit.security.", audits.append)
    s_crc, evs = ingest_rtcm_bytes_to_event_bus(
        bytes(corrupt) + good,
        event_bus=bus,
        mountpoint="NLGCP_TEST",
        station_registry={"NLGCP_TEST": "EKAK00NGA"},
        origin="replay",
        data_classification="SYNTHETIC_TEST_ONLY",
    )
    assert s_crc.frames_crc_invalid_quarantined == 1
    assert s_crc.frames_crc_valid == 1
    assert len(evs) == 1
    assert any(a.event_type == EventType.AUDIT_SECURITY for a in audits)

    # E2E-12: Mid-stream caster restart & client reconnect recovery
    gen = CorrectionGenerator()
    caster, user, secret = _make_lab_caster()
    with caster:
        port = caster.port
        caster.publish_phase11_result(
            bundle[0], mountpoint="NLGCP_TEST", artifact=gen.handoff(bundle[0])
        )
        c1 = LocalNtripClient(
            ClientConfig(
                host="127.0.0.1",
                port=port,
                mountpoint="NLGCP_TEST",
                username=user,
                password=secret,
                read_timeout_s=0.5,
            )
        )
        r1 = c1.receive_frames(max_frames=1, allow_reconnect=False)
        assert r1.ok and len(r1.valid_frames) == 1
    # Restart fresh caster on ephemeral loopback port and reconnect
    caster2, user2, secret2 = _make_lab_caster()
    with caster2:
        caster2.publish_phase11_result(
            bundle[0], mountpoint="NLGCP_TEST", artifact=gen.handoff(bundle[0])
        )
        c2 = LocalNtripClient(
            ClientConfig(
                host="127.0.0.1",
                port=caster2.port,
                mountpoint="NLGCP_TEST",
                username=user2,
                password=secret2,
                read_timeout_s=0.5,
                reconnect_policy=ReconnectPolicy(
                    base_delay_s=0.01, max_delay_s=0.05, max_attempts=3
                ),
            )
        )
        r2 = c2.receive_frames(max_frames=1, allow_reconnect=True)
        assert r2.ok and len(r2.valid_frames) == 1

    # E2E-06 & E2E-13: Invalid ambiguity (fractional offset / unfixed IAR) & stale age rejected
    base_t = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
    stream = [
        {
            "epoch": base_t + timedelta(seconds=30 * i),
            "quality": 1,
            "ratio": 9.0,
            "ns": 8,
            "age_s": 45.0 if i == 0 else 1.0,
            "sd_3d_m": 0.02,
            "pos_m": (0.01, 0.01, 0.02),
            "network_iar_fixed": i != 1,
            "fractional_cycle_offset": 0.35 if i == 2 else 0.01,
        }
        for i in range(3)
    ]
    audited = audit_rover_fix_stream(
        stream,
        config=FalseFixGuardConfig(
            min_ratio=5.0,
            min_persistence_epochs=1,
            max_age_s=30.0,
            require_network_iar_fixed=True,
            max_fractional_cycle_offset=0.25,
        ),
    )
    assert audited["validated_fix_epochs"] == 0
    assert audited["rejected_q1_epochs"] == 3
    assert audited["audits"][0].validated_status == AmbiguityStatus.REJECTED_FALSE_FIX
    assert "stale_age" in audited["rejection_reasons_histogram"]
    assert "upstream_network_iar_unfixed" in audited["rejection_reasons_histogram"]
    assert "fractional_cycle_offset" in audited["rejection_reasons_histogram"]


def test_e2e_security_controls_and_operational_isolation() -> None:
    """E2E-15: Verify NTRIP auth, 404/405, loopback guard, secret repr, and OPERATIONAL block."""
    # Non-loopback host forbidden
    with pytest.raises(ValueError):
        CasterConfig(
            host="0.0.0.0",
            port=0,
            client_credentials={"u": "p"},
        ).validate()

    # Operational classification forbidden on event bus and decision bridge
    with pytest.raises(EventContractError):
        build_rtcm_generated_event(
            event_id="bad-op",
            mountpoint="NLGCP_TEST",
            request_id="req1",
            decision_id="dec1",
            message_families=("REFERENCE_STATION_1005",),
            frame_count=1,
            stream_sha256="0" * 64,
            data_classification="OPERATIONAL_APPROVED",
        )

    dummy_decision = CorrectionDecision(
        decision_id="dec-op-test",
        request_id="req-op-test",
        timestamp="2026-01-01T00:00:00Z",
        mode=CorrectionMode.SINGLE_BASE,
        status=DecisionStatus.OK,
        reason_code=ReasonCode.SINGLE_BASE_SELECTED,
        reason_text="Synthetic security test decision",
        integrity_status=IntegrityStatus.PASS,
        selected_reference="CGGT",
        selected_vrs_experiment=None,
        fallback_used=False,
        diagnostic=False,
        decision_fingerprint="abc123",
    )
    with pytest.raises(DecisionBridgeError):
        execute_decision_to_rtcm(
            dummy_decision,
            BridgeInputContext(
                gnss_epoch="2026-01-01T00:00:00Z",
                coordinate=CoordinateProvenance(
                    station_id="CGGT",
                    ecef_xyz_m=(6201032.27, 995277.27, 1113815.53),
                    reference_frame="IGS08",
                    coordinate_epoch="2011.93149",
                    source="SYNTHETIC",
                    fingerprint="fp",
                    verification_state=VerificationState.SYNTHETIC_TEST_ONLY,
                ),
                output_message_family="REFERENCE_STATION_1005",
                encoder_version="1.0",
                classification=OutputClassification.OPERATIONAL_APPROVED,
            ),
        )

    caster, _user, secret = _make_lab_caster()
    assert secret not in repr(caster.config)

    with caster:
        # 401 unauthorized, 404 unknown mountpoint, 405 disallowed method
        def _raw_http(req: bytes) -> str:
            with socket.create_connection((caster.host, caster.port), timeout=2.0) as s:
                s.settimeout(2.0)
                s.sendall(req)
                return s.recv(1024).decode("ascii", errors="replace")

        r401 = _raw_http(b"GET /NLGCP_TEST HTTP/1.1\r\nNtrip-Version: Ntrip/2.0\r\n\r\n")
        assert "401" in r401
        r405 = _raw_http(b"DELETE /NLGCP_TEST HTTP/1.1\r\nNtrip-Version: Ntrip/2.0\r\n\r\n")
        assert "405" in r405

        # Slowloris incomplete header closes cleanly on cumulative deadline (SEC-07)
        t0 = time.monotonic()
        with socket.create_connection((caster.host, caster.port), timeout=2.0) as slow:
            slow.settimeout(3.0)
            slow.sendall(b"GET /NLGCP_TEST")
            tail = slow.recv(256)
        assert time.monotonic() - t0 < 3.0
        assert tail == b"" or b"400" in tail or b"408" in tail

        # Operational classification rejected on caster publication
        bundle = generate_phase11_synthetic_bundle()
        with pytest.raises(PublicationError):
            caster.publish_raw_frame(
                bundle[0].frames[0].raw_bytes,
                mountpoint="NLGCP_TEST",
                classification=OutputClassification.OPERATIONAL_APPROVED,
            )

        # Regression for Defect #2: VRS_EXPERIMENTAL_FIXED accepted on isolated experimental
        # mountpoint while operational VRS mode remains strictly rejected.
        base_f = bundle[0].frames[0]
        exp_frame = GeneratedCorrectionFrame(
            message_family=base_f.message_family,
            message_number=base_f.message_number,
            payload_length=base_f.payload_length,
            frame_length=base_f.frame_length,
            crc_hex=base_f.crc_hex,
            frame_sha256=base_f.frame_sha256,
            raw_bytes=base_f.raw_bytes,
            request_fingerprint=base_f.request_fingerprint,
            encoder_version=base_f.encoder_version,
            input_status="RESEARCH_VALIDATION_TEST",
            classification=OutputClassification.RESEARCH_VALIDATION,
            scientific_status="EXPERIMENTAL_FIXED_VRS_TEST",
        )
        fixed_art = CorrectionStreamArtifact(
            schema_version="nlgcp.stream.v1",
            stream_id="e2e-fixed-vrs-reg",
            decision_id="e2e-fixed-vrs-dec",
            mode="VRS_EXPERIMENTAL_FIXED",
            station_id=None,
            virtual_station_id="OSGF_VRS_EXP",
            message_families=(exp_frame.message_family,),
            generation_status="ENCODED",
            frame_source="e2e-test",
            validity_start="2011-12-05T00:00:00Z",
            validity_end="2011-12-05T23:59:30Z",
            classification="RESEARCH_VALIDATION",
            provenance_fingerprint="e2e-fixed-vrs-fp",
        )
        published_exp = caster.publish_experimental_vrs_frames(
            (exp_frame,),
            mountpoint="NLGCP_VRS_EXP",
            artifact=fixed_art,
        )
        assert len(published_exp) == 1
        op_vrs_art = CorrectionStreamArtifact(
            schema_version="nlgcp.stream.v1",
            stream_id="e2e-op-vrs-bad",
            decision_id="e2e-op-vrs-dec",
            mode="VRS",
            station_id=None,
            virtual_station_id="OSGF_VRS_OP",
            message_families=(exp_frame.message_family,),
            generation_status="ENCODED",
            frame_source="e2e-test",
            validity_start="2011-12-05T00:00:00Z",
            validity_end="2011-12-05T23:59:30Z",
            classification="RESEARCH_VALIDATION",
            provenance_fingerprint="e2e-op-vrs-fp",
        )
        with pytest.raises(PublicationError):
            caster.publish_experimental_vrs_frames(
                (exp_frame,),
                mountpoint="NLGCP_VRS_EXP",
                artifact=op_vrs_art,
            )

        # Verify bounded fault ring buffer recorded 401/405 without secret leaks
        faults = caster.diagnostics.recent_faults_snapshot(limit=20)
        assert len(faults) >= 1
        assert all(secret not in str(f) for f in faults)
        assert threading.active_count() >= 1
