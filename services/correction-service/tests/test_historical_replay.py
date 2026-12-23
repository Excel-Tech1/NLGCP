"""Phase 14B tests for HistoricalReplayOrchestrator, runtime wiring, and archive provenance."""

from __future__ import annotations

import hashlib
import threading
import time
from pathlib import Path

import pytest
from nlgcp_correction_service import DEFAULT_MOUNTPOINT, EXPERIMENTAL_VRS_MOUNTPOINT, LOOPBACK_HOST
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.events import BoundedEventBus
from nlgcp_correction_service.historical_replay import (
    DEFAULT_HISTORICAL_DATASETS,
    HISTORICAL_REPLAY_CLASSIFICATION,
    HISTORICAL_REPLAY_SAFETY_NOTICE,
    HistoricalReplayDataset,
    HistoricalReplayOrchestrator,
    ReplayDatasetError,
    ReplayError,
    ReplayState,
    ReplayStateError,
    extract_gps_msm_epoch_ms,
    load_and_prepare_historical_frames,
    validate_replay_speed,
)
from nlgcp_correction_service.mountpoints import (
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)
from nlgcp_rtcm_replay.framing import encode_payload_frame


def _make_gps_1074_frame(epoch_ms: int, station_id: int = 2077) -> bytes:
    """Build a minimal CRC-24Q valid RTCM 1074 payload header with exact 30-bit epoch_ms."""
    # bits 0..11 = 1074, bits 12..23 = station_id, bits 24..53 = epoch_ms, bits 54..55 = 0
    header_56 = (
        ((1074 & 0xFFF) << 44)
        | ((station_id & 0xFFF) << 32)
        | ((epoch_ms & 0x3FFFFFFF) << 2)
    )
    payload = header_56.to_bytes(7, "big") + bytes(16)
    return encode_payload_frame(payload)


def _make_1005_frame(station_id: int = 2077) -> bytes:
    """Build a minimal CRC-24Q valid RTCM 1005 frame."""
    header_24 = ((1005 & 0xFFF) << 12) | (station_id & 0xFFF)
    payload = header_24.to_bytes(3, "big") + bytes(16)
    return encode_payload_frame(payload)


def _write_test_dataset(
    tmp_path: Path,
    *,
    frame_count: int = 6,
    step_ms: int = 30_000,
    corrupt_crc: bool = False,
    synthetic_data: bool = False,
) -> tuple[HistoricalReplayDataset, Path, list[bytes], str]:
    frames = [_make_1005_frame()]
    base_ms = 86_400_000  # Monday 00:00:00 GPST (2011-12-05T00:00:00Z)
    for i in range(frame_count):
        frames.append(_make_gps_1074_frame(base_ms + i * step_ms))
    raw = bytearray(b"".join(frames))
    if corrupt_crc:
        raw[-1] ^= 0xFF
    rtcm_file = tmp_path / "historical" / "dec2011_sample.rtcm3"
    rtcm_file.parent.mkdir(parents=True, exist_ok=True)
    rtcm_file.write_bytes(bytes(raw))
    sha = hashlib.sha256(bytes(raw)).hexdigest()
    ds = HistoricalReplayDataset(
        dataset_id="test_2011_12_05_igs08",
        label="Test 2011-12-05 IGS08 Stream",
        historical_date="2011-12-05",
        reference_frame="IGS08",
        gps_week_start_utc="2011-12-04T00:00:00Z",
        relative_rtcm_path="historical/dec2011_sample.rtcm3",
        expected_sha256=sha,
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        target_station="OSGF",
        reference_stations=("ABUZ", "BKFP", "CGGT", "UNEC"),
        anchor_station="CGGT",
        archive_dataset_id="NLGCP-DATA-2011-001",
        scientific_notice="Controlled replay unit fixture.",
        synthetic_data=synthetic_data,
    )
    return ds, rtcm_file, frames, sha


def _make_caster() -> tuple[LocalNtripCaster, str, str]:
    user = "replay_tester"
    secret = "Replay_Secret_Lab_Only_14B!"
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: secret},
        source_credentials={"src": "Src_Secret_Lab_Only_14B!"},
        max_clients=4,
        max_queue_frames=512,
        socket_timeout_s=1.5,
    )
    reg = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=EXPERIMENTAL_VRS_MOUNTPOINT),
        )
    )
    return LocalNtripCaster(cfg, registry=reg), user, secret


def test_timestamp_extraction_and_preservation(tmp_path: Path) -> None:
    ds, _, _, _ = _write_test_dataset(tmp_path, frame_count=4, step_ms=30_000)
    frames, sha, size_b, warnings = load_and_prepare_historical_frames(ds, data_root=tmp_path)
    assert len(frames) == 5
    assert sha == ds.expected_sha256
    assert size_b > 0
    assert warnings == []
    assert frames[0].message_number == 1005
    assert frames[0].historical_timestamp_utc == "2011-12-05T00:00:00Z"
    assert frames[1].message_number == 1074
    assert frames[1].historical_timestamp_utc == "2011-12-05T00:00:00Z"
    assert frames[2].historical_timestamp_utc == "2011-12-05T00:00:30Z"
    assert frames[3].historical_timestamp_utc == "2011-12-05T00:01:00Z"
    assert frames[4].historical_timestamp_utc == "2011-12-05T00:01:30Z"
    assert extract_gps_msm_epoch_ms(frames[2].raw_bytes[3:-3], 1074) == 86_430_000


def test_speed_validation_and_dataset_error_guards(tmp_path: Path) -> None:
    assert validate_replay_speed(1.0) == 1.0
    assert validate_replay_speed(1000.0) == 1000.0
    for bad in (0.0, -5.0, float("nan"), float("inf"), 100_000.0, True):
        with pytest.raises(ReplayError):
            validate_replay_speed(bad)

    # Synthetic dataset cannot be replayed as historical observations
    syn_ds, _, _, _ = _write_test_dataset(tmp_path, synthetic_data=True)
    with pytest.raises(ReplayDatasetError, match="synthetic"):
        load_and_prepare_historical_frames(syn_ds, data_root=tmp_path)

    # Corrupt CRC fails closed
    bad_crc_ds, _, _, _ = _write_test_dataset(tmp_path / "corrupt", corrupt_crc=True)
    with pytest.raises(ReplayDatasetError, match="CRC-24Q"):
        load_and_prepare_historical_frames(bad_crc_ds, data_root=tmp_path / "corrupt")

    # SHA-256 mismatch fails closed
    ds, _, _, _ = _write_test_dataset(tmp_path / "mismatch")
    tampered_ds = HistoricalReplayDataset(
        dataset_id=ds.dataset_id,
        label=ds.label,
        historical_date=ds.historical_date,
        reference_frame=ds.reference_frame,
        gps_week_start_utc=ds.gps_week_start_utc,
        relative_rtcm_path=ds.relative_rtcm_path,
        expected_sha256="0" * 64,
        mountpoint=ds.mountpoint,
        target_station=ds.target_station,
        reference_stations=ds.reference_stations,
        anchor_station=ds.anchor_station,
        archive_dataset_id=ds.archive_dataset_id,
        scientific_notice=ds.scientific_notice,
    )
    orch = HistoricalReplayOrchestrator(data_root=tmp_path / "mismatch", datasets=(tampered_ds,))
    with pytest.raises(ReplayDatasetError, match="SHA-256 mismatch"):
        orch.start(tampered_ds.dataset_id)
    snap = orch.status_snapshot()
    assert snap["replay_state"] == ReplayState.ERROR
    assert len(snap["errors"]) == 1
    assert str(tmp_path) not in str(snap)


def test_state_machine_pause_resume_stop_concurrency_and_repeatability(tmp_path: Path) -> None:
    ds, _, expected_frames, _ = _write_test_dataset(tmp_path, frame_count=12, step_ms=10_000)
    bus = BoundedEventBus(max_retained=256)
    caster, _, _ = _make_caster()

    with caster:
        orch = HistoricalReplayOrchestrator(
            data_root=tmp_path,
            caster=caster,
            event_bus=bus,
            datasets=(ds,),
            default_speed=100.0,  # 0.1s per frame
        )
        assert orch.state == ReplayState.IDLE
        # Invalid transitions from IDLE
        with pytest.raises(ReplayStateError):
            orch.pause()
        with pytest.raises(ReplayStateError):
            orch.resume()
        with pytest.raises(ReplayStateError):
            orch.stop()

        # Unknown dataset rejected
        with pytest.raises(ReplayDatasetError):
            orch.select_dataset("nonexistent_dataset")

        # Start session
        orch.select_dataset(ds.dataset_id)
        start_snap = orch.start(speed=100.0)
        assert start_snap["replay_state"] == ReplayState.RUNNING
        assert start_snap["source_classification"] == HISTORICAL_REPLAY_CLASSIFICATION
        assert start_snap["safety_notice"] == HISTORICAL_REPLAY_SAFETY_NOTICE
        assert start_snap["live_cors"] is False
        assert start_snap["operational_approved"] is False

        # Concurrent start and dataset switch forbidden while active
        with pytest.raises(ReplayStateError, match="concurrent"):
            orch.start(ds.dataset_id)
        with pytest.raises(ReplayStateError):
            orch.select_dataset(ds.dataset_id)
        with pytest.raises(ReplayStateError):
            orch.resume()

        # Pause and verify cursor freezes cleanly
        time.sleep(0.15)
        paused_snap = orch.pause()
        assert paused_snap["replay_state"] == ReplayState.PAUSED
        with pytest.raises(ReplayStateError):
            orch.pause()
        with pytest.raises(ReplayStateError, match="concurrent"):
            orch.start(ds.dataset_id)
        frozen_count = paused_snap["progress"]["frames_replayed"]
        time.sleep(0.2)
        assert orch.status_snapshot()["progress"]["frames_replayed"] == frozen_count

        # Speed adjustment while paused + resume -> stop cleanly
        assert orch.set_speed(500.0) == 500.0
        resumed = orch.resume()
        assert resumed["replay_state"] == ReplayState.RUNNING
        stopped = orch.stop()
        assert stopped["replay_state"] == ReplayState.STOPPED
        assert orch.has_active_worker() is False

        # Repeatability: restart at fast speed and run to natural completion
        orch.start(ds.dataset_id, speed=10000.0)
        done = orch.wait_until_done(timeout_s=10.0)
        assert done["replay_state"] == ReplayState.COMPLETED
        assert done["progress"]["frames_replayed"] == len(expected_frames)
        assert done["progress"]["total_frames"] == len(expected_frames)
        assert done["progress"]["progress_pct"] == 100.0
        assert done["current_historical_timestamp_utc"] == "2011-12-05T00:01:50Z"
        assert orch.has_active_worker() is False
        assert str(tmp_path) not in str(done)


def test_runtime_integration_caster_client_and_event_bus_continuity(tmp_path: Path) -> None:
    ds, _, expected_frames, _ = _write_test_dataset(tmp_path, frame_count=8, step_ms=5_000)
    bus = BoundedEventBus(max_retained=256)
    caster, user, secret = _make_caster()
    received: list[bytes] = []

    with caster:
        orch = HistoricalReplayOrchestrator(
            data_root=tmp_path,
            caster=caster,
            event_bus=bus,
            datasets=(ds,),
            default_speed=1000.0,
        )
        orch.start(ds.dataset_id, speed=1000.0)
        client_cfg = ClientConfig(
            host=LOOPBACK_HOST,
            port=caster.port,
            mountpoint=ds.mountpoint,
            username=user,
            password=secret,
            connect_timeout_s=2.0,
            read_timeout_s=2.0,
        )

        def _consume() -> None:
            client = LocalNtripClient(client_cfg)
            res = client.receive_frames(
                max_frames=len(expected_frames), allow_reconnect=False
            )
            for frame in res.valid_frames:
                received.append(frame.raw)

        t = threading.Thread(target=_consume, daemon=True)
        t.start()
        final_snap = orch.wait_until_done(timeout_s=10.0)
        t.join(timeout=10.0)

        assert final_snap["replay_state"] == ReplayState.COMPLETED
        assert received == expected_frames
        assert final_snap["caster"]["crc_failures"] == 0
        assert final_snap["event_bus"]["events_published"] == len(expected_frames)
        history = bus.recent(limit=len(expected_frames))
        assert len(history) == len(expected_frames)
        assert all(ev.subject == "correction.replay.OSGF" for ev in history)
        assert all(ev.data_classification == "HISTORICAL_REPLAY" for ev in history)
        assert all(ev.operational_approved is False for ev in history)


@pytest.mark.parametrize(
    ("dataset_id", "expected_frames"),
    [
        ("2011-12-05_igs08_fixed_vrs", 2641),
        ("2024-01-26_igs20_exp_vrs", 31),
    ],
)
def test_verified_historical_archives_replay_read_only_checksum_intact(
    dataset_id: str, expected_frames: int
) -> None:
    data_root = Path("/home/excellence/nlgcp-data")
    ds = next(d for d in DEFAULT_HISTORICAL_DATASETS if d.dataset_id == dataset_id)
    rtcm_path = ds.resolve_path(data_root)
    if not rtcm_path.is_file():
        pytest.skip(f"External historical archive unavailable: {rtcm_path.name}")

    before_sha = hashlib.sha256(rtcm_path.read_bytes()).hexdigest()
    assert before_sha == ds.expected_sha256

    bus = BoundedEventBus(max_retained=4096)
    caster, _, _ = _make_caster()
    with caster:
        orch = HistoricalReplayOrchestrator(
            data_root=data_root,
            caster=caster,
            event_bus=bus,
            default_speed=10000.0,
            frame_wait_cap_s=0.0,
        )
        orch.start(dataset_id, speed=10000.0)
        done = orch.wait_until_done(timeout_s=30.0)

    after_sha = hashlib.sha256(rtcm_path.read_bytes()).hexdigest()
    assert after_sha == before_sha
    assert done["replay_state"] == ReplayState.COMPLETED
    assert done["progress"]["frames_replayed"] == expected_frames
    assert done["progress"]["total_frames"] == expected_frames
    assert done["source_classification"] == "HISTORICAL_REPLAY"
    assert done["safety_notice"] == "HISTORICAL DATA REPLAY — NOT LIVE CORS"
    assert done["selected_dataset"]["historical_date"] in ("2011-12-05", "2024-01-26")
    assert done["first_historical_timestamp_utc"].startswith(
        done["selected_dataset"]["historical_date"]
    )
    assert "/home/" not in str(done)
