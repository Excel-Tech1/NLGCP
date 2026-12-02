"""Phase 14C GNSS Processing & Correction-Generation Integration Tests.

Covers:
1. Configuration validation, reproducibility (config SHA-256), and fail-closed guards.
2. Protected raw/incoming output directory rejection and anti-synthetic guards.
3. Synthetic RINEX fixture end-to-end processing, RTCM generation, independent
   spec_decoder validation, EventBus classification separation (GNSS_PROCESSING &
   GENERATED_CORRECTIONS vs HISTORICAL_REPLAY), loopback NTRIP delivery, and
   corrupt RINEX failure reporting (SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS).
4. Authentic 2011-12-05 (IGS08) and 2024-01-26 (IGS20) read-only raw GNSS
   processing, Hatanaka staging, Phase 4 QC, pinned RTKLIB baseline, independent
   RTCM 3.2 (1005 + 1074) generation + convbin round-trip decode, fail-closed
   degraded RUST & exterior 2024 PHRI VRS checks, and raw archive checksum invariance.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from nlgcp_correction_service import (
    DEFAULT_MOUNTPOINT,
    EXPERIMENTAL_VRS_MOUNTPOINT,
    LOOPBACK_HOST,
)
from nlgcp_correction_service.caster import LocalNtripCaster
from nlgcp_correction_service.client import LocalNtripClient
from nlgcp_correction_service.config import CasterConfig, ClientConfig
from nlgcp_correction_service.events import BoundedEventBus
from nlgcp_correction_service.gnss_processing import (
    GENERATED_CORRECTIONS_CLASSIFICATION,
    GNSS_PROCESSING_CLASSIFICATION,
    GNSS_PROCESSING_SAFETY_NOTICE,
    GnssProcessingConfig,
    GnssProcessingError,
    GnssProcessingManager,
    GnssProcessingMode,
    ProcessingState,
    RawGnssDatasetSpec,
    RawStationFileSpec,
)
from nlgcp_correction_service.historical_replay import HISTORICAL_REPLAY_CLASSIFICATION
from nlgcp_correction_service.mountpoints import (
    MountpointDefinition,
    MountpointRegistry,
    experimental_vrs_mountpoint,
)


def _make_caster() -> tuple[LocalNtripCaster, str, str]:
    user = "proc_tester"
    secret = "Proc_Secret_Lab_Only_14C!"
    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={user: secret},
        source_credentials={"src": "Src_Secret_Lab_Only_14C!"},
        max_clients=4,
        max_queue_frames=512,
        socket_timeout_s=2.0,
    )
    reg = MountpointRegistry(
        (
            MountpointDefinition(name=DEFAULT_MOUNTPOINT),
            experimental_vrs_mountpoint(name=EXPERIMENTAL_VRS_MOUNTPOINT),
        )
    )
    return LocalNtripCaster(cfg, registry=reg), user, secret


def _write_synthetic_rinex_fixture(tmp_path: Path) -> tuple[RawGnssDatasetSpec, Path, Path]:
    """Build minimal RINEX 2.11 obs + GPS nav + CSV catalogue (SYNTHETIC TEST DATA)."""
    data_root = tmp_path / "data"
    repo_root = tmp_path / "repo"
    (data_root / "obs").mkdir(parents=True)
    (data_root / "nav").mkdir(parents=True)
    (repo_root / "docs" / "research").mkdir(parents=True)

    # SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS
    obs_lines = [
        "     2.11           OBSERVATION DATA    G (GPS)             RINEX VERSION / TYPE",
        "TEST                SYNTHETIC           20240126 000000 UTC PGM / RUN BY / DATE",
        "TEST00NGA                                                   MARKER NAME",
        "00000000            SYNTHETIC RECEIVER  1.0                 REC # / TYPE / VERS",
        "00000000            SYNTHETIC ANTENNA   NONE                ANT # / TYPE",
        "  6296841.3252   875621.0042   512343.1243                  APPROX POSITION XYZ",
        "        0.1710        0.0000        0.0000                  ANTENNA: DELTA H/E/N",
        "     1     1                                                WAVELENGTH FACT L1/2",
        "     6    C1    P2    L1    L2    S1    S2                  # / TYPES OF OBSERV",
        "    30.000                                                  INTERVAL",
        "  2024     1    26     0     0    0.0000000     GPS         TIME OF FIRST OBS",
        "                                                            END OF HEADER",
    ]
    # Generate 2,400 epochs (20 h at 30 s = 83.3% daily availability) so the
    # fixture genuinely passes unmodified Phase 4 single_base_rtk QC thresholds.
    for i in range(2400):
        total_sec = i * 30
        hh = total_sec // 3600
        mm = (total_sec % 3600) // 60
        ss = float(total_sec % 60)
        obs_lines.append(f" 24  1 26 {hh:2d} {mm:2d} {ss:10.7f}  0  2G01G05")
        c1_a = 21_500_000.125 + (i % 120) * 1.5
        p2_a = c1_a + 1.45
        l1_a = c1_a / 0.19029367279836487 + 1234.0
        l2_a = p2_a / 0.24421021342456825 + 567.0
        obs_lines.append(
            f"{c1_a:14.3f}  {p2_a:14.3f}  {l1_a:14.3f}  {l2_a:14.3f}  {46.0:14.3f}  "
        )
        obs_lines.append(f"{44.0:14.3f}  ")
        c1_b = 22_100_000.500 - (i % 120) * 1.2
        p2_b = c1_b + 1.85
        l1_b = c1_b / 0.19029367279836487 + 2222.0
        l2_b = p2_b / 0.24421021342456825 + 888.0
        obs_lines.append(
            f"{c1_b:14.3f}  {p2_b:14.3f}  {l1_b:14.3f}  {l2_b:14.3f}  {45.0:14.3f}  "
        )
        obs_lines.append(f"{43.0:14.3f}  ")

    obs_path = data_root / "obs" / "test0260.24o"
    obs_path.write_text("\n".join(obs_lines) + "\n", encoding="ascii")

    corrupt_path = data_root / "obs" / "bad0260.24o"
    corrupt_path.write_text("CORRUPT NOT A RINEX HEADER\n", encoding="ascii")

    nav_lines = [
        "     2.10           N: GPS NAV DATA                         RINEX VERSION / TYPE",
        "TEST                SYNTHETIC           20240126 000000 UTC PGM / RUN BY / DATE",
        "                                                            END OF HEADER",
        " 1 24  1 26  0  0  0.0 1.000000000000D-04 0.000000000000D+00 0.000000000000D+00",
        "    1.000000000000D+01 0.000000000000D+00 4.000000000000D-09 1.000000000000D+00",
        "    0.000000000000D+00 1.000000000000D-03 0.000000000000D+00 5.153650000000D+03",
        "    4.320000000000D+05 0.000000000000D+00 1.000000000000D+00 0.000000000000D+00",
        "    9.600000000000D-01 0.000000000000D+00 0.000000000000D+00-8.000000000000D-09",
        "    0.000000000000D+00 1.000000000000D+00 2.298000000000D+03 0.000000000000D+00",
        "    2.000000000000D+00 0.000000000000D+00 0.000000000000D+00 1.000000000000D+01",
        "    4.320000000000D+05 0.000000000000D+00 0.000000000000D+00 0.000000000000D+00",
    ]
    nav_path = data_root / "nav" / "brdc0260.24n"
    nav_path.write_text("\n".join(nav_lines) + "\n", encoding="ascii")

    cat_csv = repo_root / "docs" / "research" / "test_catalogue.csv"
    cat_csv.write_text(
        "station_id,window,native_frame,epoch_year,coordinate_epoch,x_m,y_m,z_m,"
        "antenna_type,antenna_delta_h_m,antex_model,receiver_type,processing_mode,"
        "primary_products,pos_file_sha256,classification,truth_ready\n"
        "TEST00NGA,2024_JAN,IGS20,2024.070,2024-01-26T11:59:42Z,"
        "6296841.32517,875621.00415,512343.12428,SYNTHETIC ANTENNA,0.1710,IGS20,"
        "SYNTHETIC RECEIVER,UNIT_TEST,NONE,0000,VERIFIED_IGS20_PPP_AR,True\n"
        "BAD00NGA,2024_JAN,IGS20,2024.070,2024-01-26T11:59:42Z,"
        "6296841.32517,875621.00415,512343.12428,SYNTHETIC ANTENNA,0.1710,IGS20,"
        "SYNTHETIC RECEIVER,UNIT_TEST,NONE,0000,VERIFIED_IGS20_PPP_AR,True\n",
        encoding="utf-8",
    )

    spec = RawGnssDatasetSpec(
        dataset_id="unit_test_2024_01_26",
        label="Synthetic Unit Fixture (SYNTHETIC TEST DATA)",
        observation_date="2024-01-26",
        year=2024,
        doy=26,
        reference_frame="IGS20",
        coordinate_epoch="2024.070",
        archive_dataset_id="UNIT-TEST-FIXTURE",
        relative_nav_path="nav/brdc0260.24n",
        nav_compression="plain",
        nav_rinex_version="2.10",
        catalogue_csv_relpath="docs/research/test_catalogue.csv",
        stations=(
            RawStationFileSpec(
                station_id="TEST00NGA",
                relative_obs_path="obs/test0260.24o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G",),
                truth_ready=True,
                compatibility_note="Unit fixture valid station.",
            ),
            RawStationFileSpec(
                station_id="BAD00NGA",
                relative_obs_path="obs/bad0260.24o",
                compression="plain",
                rinex_version="2.11",
                constellations=("G",),
                truth_ready=True,
                compatibility_note="Unit fixture corrupt RINEX station.",
            ),
        ),
        constellations_supported=("G",),
        frequencies_supported=("L1", "L2"),
        default_reference_station="TEST00NGA",
        default_secondary_station="TEST00NGA",
        scientific_notice="SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS.",
        synthetic_data=False,
    )
    return spec, data_root, repo_root


def test_config_validation_reproducibility_and_fail_closed_guards(tmp_path: Path) -> None:
    c1 = GnssProcessingConfig(
        dataset_id="2011-12-05_igs08_raw_nignet",
        reference_station_id="CGGT",
        output_dir=str(tmp_path / "out_a"),
    )
    c2 = GnssProcessingConfig(
        dataset_id="2011-12-05_igs08_raw_nignet",
        reference_station_id="CGGT",
        output_dir=str(tmp_path / "out_a"),
    )
    assert c1.config_sha256() == c2.config_sha256()

    with pytest.raises(GnssProcessingError, match="rtklib_mode"):
        GnssProcessingConfig(
            dataset_id="x", rtklib_mode="invalid", output_dir=str(tmp_path)
        ).validate()
    with pytest.raises(GnssProcessingError, match="GPS"):
        GnssProcessingConfig(
            dataset_id="x", constellations=("R",), output_dir=str(tmp_path)
        ).validate()
    with pytest.raises(GnssProcessingError, match="output_dir"):
        GnssProcessingConfig(dataset_id="x", output_dir="").validate()

    spec, data_root, repo_root = _write_synthetic_rinex_fixture(tmp_path)
    (data_root / "raw").mkdir(parents=True, exist_ok=True)
    mgr = GnssProcessingManager(data_root=data_root, repo_root=repo_root, datasets=(spec,))

    # Protected raw directory output must fail closed
    with pytest.raises(GnssProcessingError, match="protected archive boundary"):
        mgr.run_processing(
            GnssProcessingConfig(
                dataset_id=spec.dataset_id,
                output_dir=str(data_root / "raw" / "bad_out"),
            )
        )

    # Synthetic-flagged dataset must fail closed as historical GNSS
    syn_spec = RawGnssDatasetSpec(
        **{
            **{f: getattr(spec, f) for f in spec.__dataclass_fields__},
            "dataset_id": "flagged_synthetic",
            "synthetic_data": True,
        }
    )
    syn_mgr = GnssProcessingManager(
        data_root=data_root, repo_root=repo_root, datasets=(syn_spec,)
    )
    with pytest.raises(GnssProcessingError, match="synthetic"):
        syn_mgr.run_processing(
            GnssProcessingConfig(dataset_id="flagged_synthetic", output_dir=str(tmp_path / "out"))
        )


def test_synthetic_rinex_to_rtcm_control_plane_and_corrupt_failure(tmp_path: Path) -> None:
    spec, data_root, repo_root = _write_synthetic_rinex_fixture(tmp_path)
    bus = BoundedEventBus(max_retained=128)
    caster, user, secret = _make_caster()
    out_dir = tmp_path / "derived_runs"

    with caster:
        mgr = GnssProcessingManager(
            data_root=data_root,
            repo_root=repo_root,
            caster=caster,
            event_bus=bus,
            datasets=(spec,),
        )
        manifest = mgr.run_processing(
            GnssProcessingConfig(
                dataset_id=spec.dataset_id,
                processing_mode=GnssProcessingMode.SINGLE_BASE_RTCM,
                reference_station_id="TEST00NGA",
                max_epochs=6,
                publish_to_caster=True,
                mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
                output_dir=str(out_dir),
            )
        )
        assert manifest["status"] == str(ProcessingState.CORRECTION_GENERATION_COMPLETED)
        assert manifest["pipeline_classification"] == GNSS_PROCESSING_CLASSIFICATION
        assert manifest["correction_classification"] == GENERATED_CORRECTIONS_CLASSIFICATION
        assert manifest["pipeline_classification"] != HISTORICAL_REPLAY_CLASSIFICATION
        assert manifest["live_cors"] is False
        assert manifest["operational_approved"] is False

        gen = manifest["generated_corrections"]
        assert gen["frame_count"] == 7  # 1x 1005 + 6x 1074
        assert gen["message_type_counts"] == {"1005": 1, "1074": 6}
        assert gen["validation"]["passed"] is True
        assert gen["validation"]["spec_decoder"]["arp_ecef_error_m"] < 0.001
        assert gen["validation"]["spec_decoder"]["reference_station_indicator_match"] is True
        assert gen["caster_frames_published"] == 7

        # Verify byte-exact delivery over loopback NTRIP client
        client = LocalNtripClient(
            ClientConfig(
                host=LOOPBACK_HOST,
                port=caster.port,
                mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
                username=user,
                password=secret,
                connect_timeout_s=2.0,
                read_timeout_s=2.0,
            )
        )
        recv = client.receive_frames(max_frames=7, allow_reconnect=False)
        assert recv.ok is True
        assert len(recv.valid_frames) == 7
        recv_sha = hashlib.sha256(b"".join(f.raw for f in recv.valid_frames)).hexdigest()
        assert recv_sha == gen["stream_sha256"]

        # Verify EventBus classifications distinguish GNSS_PROCESSING & GENERATED_CORRECTIONS
        events = bus.recent(limit=10)
        classes = {ev.data_classification for ev in events}
        assert GNSS_PROCESSING_CLASSIFICATION in classes
        assert GENERATED_CORRECTIONS_CLASSIFICATION in classes
        assert HISTORICAL_REPLAY_CLASSIFICATION not in classes
        assert all(ev.operational_approved is False for ev in events)

        # Verify status snapshot contains zero absolute filesystem paths
        snap = mgr.status_snapshot()
        assert snap["processing_state"] == str(ProcessingState.CORRECTION_GENERATION_COMPLETED)
        assert snap["safety_notice"] == GNSS_PROCESSING_SAFETY_NOTICE
        assert str(tmp_path) not in str(snap)

        # Corrupt RINEX must fail closed cleanly and report error
        bad_manifest = mgr.run_processing(
            GnssProcessingConfig(
                dataset_id=spec.dataset_id,
                reference_station_id="BAD00NGA",
                output_dir=str(out_dir),
            )
        )
        assert bad_manifest["status"] == str(ProcessingState.FAILED)
        assert bad_manifest["stage_statuses"]["dataset_validation"] == "FAILED"
        assert bad_manifest["errors"]
        assert mgr.state == ProcessingState.FAILED


def test_authentic_2011_igs08_raw_processing_rtcm_rtklib_and_rust_rejection(
    tmp_path: Path,
) -> None:
    data_root = Path("/home/excellence/nlgcp-data")
    cggt_obs = data_root / "processed/b04-coordinate-verification/rinex_extracted/cggt3390.11o"
    if not cggt_obs.is_file():
        pytest.skip("External 2011-12-05 historical archive unavailable")

    before_sha = hashlib.sha256(cggt_obs.read_bytes()).hexdigest()
    bus = BoundedEventBus(max_retained=64)
    mgr = GnssProcessingManager(data_root=data_root, event_bus=bus)

    # 1. Single-Base RTCM generation + pinned RTKLIB diagnostic baseline (CGGT -> OSGF)
    manifest = mgr.run_processing(
        GnssProcessingConfig(
            dataset_id="2011-12-05_igs08_raw_nignet",
            processing_mode=GnssProcessingMode.SINGLE_BASE_RTCM,
            reference_station_id="CGGT",
            secondary_station_id="OSGF",
            max_epochs=20,
            run_rtklib_baseline=True,
            output_dir=str(tmp_path / "runs_2011"),
        )
    )
    after_sha = hashlib.sha256(cggt_obs.read_bytes()).hexdigest()
    assert after_sha == before_sha
    assert manifest["status"] == str(ProcessingState.CORRECTION_GENERATION_COMPLETED)
    assert manifest["qc_reports"]["CGGT"]["classification"] == "ACCEPT"
    assert manifest["qc_reports"]["OSGF"]["classification"] == "ACCEPT"
    assert manifest["rtklib_baseline"]["return_code"] == 0
    assert manifest["rtklib_baseline"]["matches_recorded_binary"] is True
    assert manifest["rtklib_baseline"]["epochs_solved"] > 0

    gen = manifest["generated_corrections"]
    assert gen["frame_count"] == 21  # 1x 1005 + 20x 1074
    assert gen["first_historical_epoch_utc"].startswith("2011-12-05T00:00:00")
    assert gen["validation"]["passed"] is True
    assert gen["validation"]["spec_decoder"]["arp_ecef_error_m"] < 0.001
    assert gen["validation"]["rtklib_convbin"]["passed"] is True

    # 2. Authentic degraded RUST (L2/P2=0% outage) must fail closed
    rust_manifest = mgr.run_processing(
        GnssProcessingConfig(
            dataset_id="2011-12-05_igs08_raw_nignet",
            processing_mode=GnssProcessingMode.SINGLE_BASE_RTCM,
            reference_station_id="RUST",
            max_epochs=10,
            output_dir=str(tmp_path / "runs_2011"),
        )
    )
    assert rust_manifest["status"] == str(ProcessingState.FAILED)
    assert any("RUST" in e for e in rust_manifest["errors"])


def test_authentic_2024_igs20_raw_hatanaka_staging_rtcm_and_vrs_hull_block(
    tmp_path: Path,
) -> None:
    data_root = Path("/home/excellence/nlgcp-data")
    ekak_raw = data_root / "raw/nignet/2024/EKAK00NGA/026/observation/EKAK0260.24D.Z"
    nav_raw = data_root / "external-products/brdc/2024/BRDC00IGS_R_20240260000_01D_MN.rnx.gz"
    if not ekak_raw.is_file() or not nav_raw.is_file():
        pytest.skip("External 2024-01-26 historical archive unavailable")

    before_ekak_sha = hashlib.sha256(ekak_raw.read_bytes()).hexdigest()
    before_nav_sha = hashlib.sha256(nav_raw.read_bytes()).hexdigest()

    mgr = GnssProcessingManager(data_root=data_root)

    # 1. Raw *.24D.Z -> CRX2RNX staging -> Phase 4 QC -> RTCM 1005 + 1074 + convbin
    manifest = mgr.run_processing(
        GnssProcessingConfig(
            dataset_id="2024-01-26_igs20_raw_nignet",
            processing_mode=GnssProcessingMode.SINGLE_BASE_RTCM,
            reference_station_id="EKAK00NGA",
            max_epochs=15,
            output_dir=str(tmp_path / "runs_2024"),
        )
    )
    assert hashlib.sha256(ekak_raw.read_bytes()).hexdigest() == before_ekak_sha
    assert hashlib.sha256(nav_raw.read_bytes()).hexdigest() == before_nav_sha
    assert manifest["status"] == str(ProcessingState.CORRECTION_GENERATION_COMPLETED)
    assert manifest["qc_reports"]["EKAK00NGA"]["classification"] == "ACCEPT"
    assert manifest["reference_station"]["reference_frame"] == "IGS20"

    gen = manifest["generated_corrections"]
    assert gen["frame_count"] == 16  # 1x 1005 + 15x 1074
    assert gen["first_historical_epoch_utc"].startswith("2024-01-26T00:00:00")
    assert gen["validation"]["passed"] is True
    assert gen["validation"]["spec_decoder"]["arp_ecef_error_m"] < 0.001
    assert gen["validation"]["rtklib_convbin"]["passed"] is True

    # 2. Exterior 2024 PHRI00NGA must fail closed under require_interior_hull=True
    vrs_manifest = mgr.run_processing(
        GnssProcessingConfig(
            dataset_id="2024-01-26_igs20_raw_nignet",
            processing_mode=GnssProcessingMode.EXPERIMENTAL_VRS_RTCM,
            reference_station_id="EKAK00NGA",
            secondary_station_id="PHRI00NGA",
            max_epochs=5,
            require_interior_hull=True,
            output_dir=str(tmp_path / "runs_2024"),
        )
    )
    assert vrs_manifest["status"] == str(ProcessingState.CORRECTION_GENERATION_FAILED)
    assert vrs_manifest["errors"]
