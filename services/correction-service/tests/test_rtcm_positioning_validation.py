"""Phase 14D End-to-End Generated-RTCM Positioning Validation Tests.

Covers every required Phase 14D verification category:
1. Coordinate transformation (WGS84 local ENU) and error metrics
   (mean, std, RMS, p95, max, availability, explicit solution-type breakdown).
2. Exact epoch matching and paired Baseline A vs Baseline B comparison.
3. Synthetic RTCM 3.2 generation (1005 + 1074) -> Loopback LocalNtripCaster
   -> Authenticated LocalNtripClient -> Stream integrity -> Independent decoding.
4. Observation reconstruction auditing (RINEX 3.02 completeness & missing epochs).
5. All 8 required negative & failure-injection scenarios:
   - invalid RTCM frames (corrupt CRC-24Q);
   - missing observation epochs / disjoint overlap;
   - incompatible reference frames (IGS08 vs IGS20);
   - invalid/unverified station coordinates and base == rover rejection;
   - missing navigation data;
   - interrupted NTRIP connection;
   - incomplete RTCM messages (missing 1005 or 1074, truncated bytes);
   - insufficient observations below threshold.
6. End-to-end reproducibility (deterministic RTCM SHA-256 & identical RMS) on
   authentic Evaluation A (2011-12-05 IGS08 CGGT -> OSGF) and Evaluation B
   (2024-01-26 IGS20 EKAK00NGA -> PHRI00NGA) with raw archive SHA-256 invariance.
"""

from __future__ import annotations

import hashlib
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from nlgcp_correction_service import EXPERIMENTAL_VRS_MOUNTPOINT
from nlgcp_correction_service.gnss_processing import (
    DEFAULT_RAW_GNSS_DATASETS,
    RawGnssDatasetSpec,
    VerifiedStationMeta,
)
from nlgcp_correction_service.rtcm_positioning_validation import (
    PositioningStrategy,
    ValidationConfig,
    ValidationFailureError,
    audit_reconstructed_rinex3,
    compare_baselines_matched_epochs,
    deliver_rtcm_over_loopback_ntrip,
    evaluate_solution_against_truth,
    run_phase14d_validation,
    validate_pair_scientific_compatibility,
)
from nlgcp_rover_benchmark.models import BenchmarkOutcome
from nlgcp_rover_benchmark.rtklib_pipeline import validate_rtcm_stream_integrity
from nlgcp_rtcm_generation.messages import (
    Msm4Cell,
    Msm4Message,
    MsmSystem,
    ReferenceStation1005,
)
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_rtcm_replay.framing import encode_payload_frame, parse_stream
from nlgcp_rtcm_replay.models import CRCStatus
from nlgcp_single_base.coordinates import (
    EcefCoordinate,
    ecef_to_geodetic,
)
from nlgcp_single_base.solution import (
    ParseDiagnostics,
    ParsedSolution,
    SolutionEpoch,
    SolutionQuality,
)


def _enu_offset_to_ecef(
    truth: EcefCoordinate, de: float, dn: float, du: float
) -> EcefCoordinate:
    ref = ecef_to_geodetic(truth)
    lat = math.radians(ref.latitude_deg)
    lon = math.radians(ref.longitude_deg)
    slat, clat = math.sin(lat), math.cos(lat)
    slon, clon = math.sin(lon), math.cos(lon)
    dx = -slon * de - slat * clon * dn + clat * clon * du
    dy = clon * de - slat * slon * dn + clat * slon * du
    dz = clat * dn + slat * du
    return EcefCoordinate(truth.x_m + dx, truth.y_m + dy, truth.z_m + dz)


def _synthetic_solution(
    truth: EcefCoordinate,
    offsets_enu: list[tuple[float, float, float, int]],
    *,
    start_offset_s: int = 0,
) -> ParsedSolution:
    """Build a synthetic ParsedSolution with known ENU offsets (SYNTHETIC TEST DATA)."""
    base_dt = datetime(2024, 1, 26, 0, 0, 0, tzinfo=UTC) + timedelta(seconds=start_offset_s)
    q_map = {
        1: SolutionQuality.FIX,
        2: SolutionQuality.FLOAT,
        4: SolutionQuality.DGPS,
        5: SolutionQuality.SINGLE,
        6: SolutionQuality.PPP,
    }
    epochs: list[SolutionEpoch] = []
    for idx, (de, dn, du, qcode) in enumerate(offsets_enu):
        est_ecef = _enu_offset_to_ecef(truth, de, dn, du)
        geod = ecef_to_geodetic(est_ecef)
        epochs.append(
            SolutionEpoch(
                epoch=base_dt + timedelta(seconds=idx * 30),
                coordinate=geod,
                quality_code=qcode,
                quality=q_map[qcode],
                satellites=8,
                age_s=0.0,
                ratio=12.0 if qcode == 1 else 1.2,
            )
        )
    return ParsedSolution(
        epochs=epochs,
        diagnostics=ParseDiagnostics(valid_rows=len(epochs), malformed_rows=[]),
    )


def _synthetic_1005_and_1074_frames() -> tuple[bytes, bytes]:
    """Build synthetic RTCM 3.2 1005 + GPS MSM4 1074 frames (SYNTHETIC TEST DATA)."""
    msg_1005 = ReferenceStation1005(
        station_id=1001,
        itrf_realization_year=0,
        gps_indicator=True,
        glonass_indicator=False,
        galileo_indicator=False,
        reference_station_indicator=False,
        ecef_x_m=6201032.2679,
        ecef_y_m=995277.2657,
        ecef_z_m=1113815.5312,
        oscillator_indicator=True,
        quarter_cycle_indicator=0,
    )
    msg_1074 = Msm4Message(
        system=MsmSystem.GPS,
        station_id=1001,
        epoch=86_400_000,
        multiple_message=False,
        iod=0,
        clock_steering=0,
        external_clock=0,
        smoothing=False,
        smoothing_interval=0,
        cells=(
            Msm4Cell(
                satellite_id=5,
                signal_id=2,  # GPS L1 C/A
                pseudorange_m=21_234_567.89,
                phase_range_m=21_234_567.91,
                lock_time_s=60.0,
                half_cycle_ambiguity=False,
                cnr_dbhz=45.0,
            ),
            Msm4Cell(
                satellite_id=5,
                signal_id=10,  # GPS L2 P
                pseudorange_m=21_234_570.12,
                phase_range_m=21_234_570.15,
                lock_time_s=60.0,
                half_cycle_ambiguity=False,
                cnr_dbhz=42.0,
            ),
        ),
    )
    return encode_payload_frame(msg_1005.encode()), encode_payload_frame(msg_1074.encode())


def test_coordinate_transformation_and_error_metrics() -> None:
    """SYNTHETIC TEST DATA — verify ENU rotation, RMS/p95/max, availability, solution classes."""
    truth = EcefCoordinate(6308877.98392, 772269.10256, 530087.60603)
    # 5 synthetic epochs spanning FLOAT, SINGLE, DGPS, PPP with exact known ENU errors
    parsed = _synthetic_solution(
        truth,
        [
            (0.03, 0.04, 0.10, 2),
            (-0.06, 0.08, -0.20, 2),
            (0.12, -0.16, 0.30, 5),
            (0.24, 0.32, -0.40, 4),
            (0.00, 0.00, 0.00, 6),
        ],
    )
    metrics = evaluate_solution_against_truth(
        parsed=parsed,
        truth_ecef=truth,
        expected_epoch_count=6,  # 1 missing/unavailable epoch
    )
    assert metrics["valid_epochs"] == 5
    assert metrics["rejected_or_unavailable_epochs"] == 1
    assert metrics["availability_pct"] == pytest.approx(83.33, abs=0.01)
    assert metrics["solution_breakdown"]["float_ambiguity"] == 2
    assert metrics["solution_breakdown"]["single_point_positioning"] == 1
    assert metrics["solution_breakdown"]["differential_dgps"] == 1
    assert metrics["solution_breakdown"]["ppp"] == 1
    assert metrics["solution_breakdown"]["ppp_ar"] == 0
    assert metrics["solution_breakdown"]["fixed_ambiguity_raw_q1"] == 0
    assert metrics["solution_breakdown"]["fixed_ambiguity_guard_validated"] == 0

    expected_h_rms = math.sqrt((0.05**2 + 0.10**2 + 0.20**2 + 0.40**2 + 0.0**2) / 5.0)
    expected_v_rms = math.sqrt((0.10**2 + 0.20**2 + 0.30**2 + 0.40**2 + 0.0**2) / 5.0)
    assert metrics["horizontal"]["rms_m"] == pytest.approx(expected_h_rms, abs=1e-4)
    assert metrics["horizontal"]["max_m"] == pytest.approx(0.40, abs=1e-4)
    assert metrics["vertical"]["rms_m"] == pytest.approx(expected_v_rms, abs=1e-4)
    assert metrics["east"]["rms_m"] == pytest.approx(
        math.sqrt((0.03**2 + 0.06**2 + 0.12**2 + 0.24**2) / 5.0), abs=1e-4
    )
    assert metrics["north"]["rms_m"] == pytest.approx(
        math.sqrt((0.04**2 + 0.08**2 + 0.16**2 + 0.32**2) / 5.0), abs=1e-4
    )


def test_epoch_matching_and_baseline_comparison() -> None:
    """SYNTHETIC TEST DATA — verify exact epoch matching and disjoint-epoch refusal."""
    truth = EcefCoordinate(6246471.24804, 820848.75467, 994267.94146)
    direct = _synthetic_solution(
        truth, [(0.10, 0.00, 0.20, 2), (0.20, 0.00, 0.20, 2), (0.30, 0.00, 0.20, 2)]
    )
    rtcm = _synthetic_solution(
        truth,
        [(0.202, 0.00, 0.201, 2), (0.302, 0.00, 0.201, 2)],
        start_offset_s=30,
    )
    comp = compare_baselines_matched_epochs(
        direct_parsed=direct, rtcm_parsed=rtcm, truth_ecef=truth
    )
    assert comp["comparable"] is True
    assert comp["common_epochs"] == 2
    assert comp["direct_only_epochs"] == 1
    assert comp["rtcm_only_epochs"] == 0
    assert comp["quality_code_agreement_pct"] == 100.0
    assert comp["epoch_diff_rtcm_minus_direct"]["east"]["rms_m"] == pytest.approx(0.002, abs=1e-4)

    disjoint = _synthetic_solution(truth, [(0.1, 0.0, 0.1, 2)], start_offset_s=3600)
    comp_none = compare_baselines_matched_epochs(
        direct_parsed=direct, rtcm_parsed=disjoint, truth_ecef=truth
    )
    assert comp_none["comparable"] is False
    assert comp_none["common_epochs"] == 0


def test_synthetic_rtcm_generation_ntrip_delivery_and_decoding(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — RTCM 1005/1074 -> LocalNtripCaster -> LocalNtripClient -> decode."""
    frame_1005, frame_1074 = _synthetic_1005_and_1074_frames()
    recv_path = tmp_path / "synthetic_recv.rtcm3"
    ntrip = deliver_rtcm_over_loopback_ntrip(
        frames_raw=[frame_1005, frame_1074],
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        received_rtcm_path=recv_path,
    )
    assert ntrip["byte_exact_match"] is True
    assert ntrip["caster_connection_status"] == "RUNNING"
    assert ntrip["client_connection_status"] == "CONNECTED_OK"
    assert ntrip["client_http_status"] == 200
    assert ntrip["frames_generated"] == 2
    assert ntrip["frames_transmitted"] == 2
    assert ntrip["frames_received"] == 2
    assert ntrip["missing_frames"] == 0
    assert ntrip["stream_interruptions"] == 0
    assert ntrip["message_counts_received"] == {"1005": 1, "1074": 1}

    raw_recv = recv_path.read_bytes()
    parsed = parse_stream(raw_recv)
    assert len(parsed.frames) == 2
    assert all(f.record.crc_status == CRCStatus.PASS for f in parsed.frames)

    spec = decode_rtcm_stream_independent_spec(raw_recv)
    assert spec["summary"]["crc_fail_count"] == 0
    assert spec["summary"]["decoded_count"] == 2
    assert spec["summary"]["message_histogram"] == {"1005": 1, "1074": 1}
    arp_fields = spec["frames"][0]["fields"]
    assert arp_fields["reference_station_indicator"] is False
    assert arp_fields["ecef_x_m"] == pytest.approx(6201032.2679, abs=1e-4)

    with pytest.raises(ValidationFailureError, match="empty RTCM frame list"):
        deliver_rtcm_over_loopback_ntrip(
            frames_raw=[],
            mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
            received_rtcm_path=tmp_path / "empty.rtcm3",
        )


def test_observation_reconstruction_audit_and_missing_epochs(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — RINEX 3.02 reconstruction audit detects missing epochs accurately."""
    rnx_path = tmp_path / "synthetic_reconstructed.obs"
    rnx_path.write_text(
        "\n".join(
            [
                "     3.02           OBSERVATION DATA    M: Mixed            RINEX VERSION / TYPE",
                "  6201032.2679   995277.2657  1113815.5312                  APPROX POSITION XYZ ",
                "G    4 C1C L1C C2P L2P                                      SYS / # / OBS TYPES ",
                "                                                            END OF HEADER       ",
                "> 2011 12 05 00 00  0.0000000  0  2",
                "G05  21234567.890  111588424.123   21234570.120   86952019.456",
                "G08  22234567.890  116843211.000   22234571.000   91046658.123",
                "> 2011 12 05 00 01  0.0000000  0  1",
                "G05  21234000.000  111585440.000   21234002.100   86949694.000",
                "",
            ]
        ),
        encoding="ascii",
    )
    # Expect 4 epochs when only 2 are present (2 missing observation epochs)
    audit = audit_reconstructed_rinex3(
        rinex3_path=rnx_path,
        expected_epochs=4,
        expected_base_ecef_m=(6201032.26787, 995277.26572, 1113815.53117),
    )
    assert audit["rinex_version"] == "3.02"
    assert audit["has_dual_freq_gps_l1_l2"] is True
    assert audit["reconstructed_epochs"] == 2
    assert audit["expected_epochs"] == 4
    assert audit["epoch_completeness_pct"] == 50.0
    assert audit["total_gps_sat_observations"] == 3
    assert audit["dual_freq_gps_sat_observations"] == 3
    assert audit["arp_ecef_error_vs_truth_m"] < 0.001

    with pytest.raises(ValidationFailureError, match="reconstructed RINEX file missing"):
        audit_reconstructed_rinex3(
            rinex3_path=tmp_path / "does_not_exist.obs",
            expected_epochs=1,
            expected_base_ecef_m=(6201032.26787, 995277.26572, 1113815.53117),
        )


def test_negative_invalid_and_incomplete_rtcm_frames() -> None:
    """Negative tests: corrupt CRC-24Q, incomplete 1005-only stream, and truncated RTCM frame."""
    frame_1005, _frame_1074 = _synthetic_1005_and_1074_frames()

    corrupt = bytearray(frame_1005)
    corrupt[-1] ^= 0xFF
    out_corrupt, _ = validate_rtcm_stream_integrity(bytes(corrupt))
    assert out_corrupt == BenchmarkOutcome.FAILED_INVALID_RTCM

    # 1005 only (missing 1074 observation message)
    out_incomplete, _ = validate_rtcm_stream_integrity(frame_1005)
    assert out_incomplete == BenchmarkOutcome.FAILED_INVALID_RTCM

    # Truncated frame bytes
    out_trunc, _ = validate_rtcm_stream_integrity(frame_1005[:-4])
    assert out_trunc == BenchmarkOutcome.FAILED_TRUNCATED_RTCM


def test_negative_incompatible_frames_invalid_coords_and_base_eq_rover() -> None:
    """Negative tests: base == rover, IGS08 vs IGS20 mismatch, unverified & invalid ECEF."""
    valid_base = VerifiedStationMeta(
        station_id="CGGT",
        reference_frame="IGS08",
        coordinate_epoch="2011.93149",
        ecef_xyz_m=(6201032.26787, 995277.26572, 1113815.53117),
        classification="VERIFIED_IGS08_PPP_FLOAT",
        truth_ready=True,
        antenna_type="TRM59800.00",
        receiver_type="TRIMBLE NETR8",
        antenna_delta_h_m=0.171,
        catalogue_sha256="abc",
    )
    valid_rover_igs20 = VerifiedStationMeta(
        station_id="PHRI00NGA",
        reference_frame="IGS20",
        coordinate_epoch="2024-01-26T11:59:42Z",
        ecef_xyz_m=(6308877.98392, 772269.10256, 530087.60603),
        classification="VERIFIED_IGS20_PPP_AR",
        truth_ready=True,
        antenna_type="TRM59900.00",
        receiver_type="TRIMBLE NETR9",
        antenna_delta_h_m=0.171,
        catalogue_sha256="def",
    )

    with pytest.raises(ValidationFailureError, match="cannot be identical"):
        validate_pair_scientific_compatibility(base_meta=valid_base, rover_meta=valid_base)

    with pytest.raises(ValidationFailureError, match="incompatible coordinate reference frames"):
        validate_pair_scientific_compatibility(base_meta=valid_base, rover_meta=valid_rover_igs20)

    unverified = VerifiedStationMeta(
        **{
            **{f: getattr(valid_base, f) for f in valid_base.__dataclass_fields__},
            "station_id": "RUST",
            "truth_ready": False,
        }
    )
    with pytest.raises(ValidationFailureError, match="not truth-ready"):
        validate_pair_scientific_compatibility(base_meta=valid_base, rover_meta=unverified)

    bad_xyz = VerifiedStationMeta(
        **{
            **{f: getattr(valid_base, f) for f in valid_base.__dataclass_fields__},
            "station_id": "ZERO",
            "ecef_xyz_m": (0.0, 0.0, 0.0),
        }
    )
    with pytest.raises(ValidationFailureError, match="invalid rover ECEF"):
        validate_pair_scientific_compatibility(base_meta=valid_base, rover_meta=bad_xyz)

    co_located = VerifiedStationMeta(
        **{
            **{f: getattr(valid_base, f) for f in valid_base.__dataclass_fields__},
            "station_id": "DUP1",
            "ecef_xyz_m": (6201032.26787, 995277.26572, 1113815.53117),
        }
    )
    with pytest.raises(ValidationFailureError, match="degenerate zero-length baseline"):
        validate_pair_scientific_compatibility(base_meta=valid_base, rover_meta=co_located)


def test_negative_ntrip_interruption_and_invalid_config(tmp_path: Path) -> None:
    """Negative tests: interrupted NTRIP delivery and invalid ValidationConfig bounds."""
    frame_1005, frame_1074 = _synthetic_1005_and_1074_frames()
    ntrip_interrupted = deliver_rtcm_over_loopback_ntrip(
        frames_raw=[frame_1005, frame_1074, frame_1074, frame_1074],
        mountpoint=EXPERIMENTAL_VRS_MOUNTPOINT,
        received_rtcm_path=tmp_path / "interrupted.rtcm3",
        simulate_disconnect_after_frames=2,
    )
    assert ntrip_interrupted["byte_exact_match"] is False
    assert ntrip_interrupted["frames_received"] == 2
    assert ntrip_interrupted["missing_frames"] == 2
    assert ntrip_interrupted["stream_interruptions"] == 1

    with pytest.raises(ValidationFailureError, match="positioning_modes"):
        ValidationConfig(
            evaluation_id="2011_cggt_osgf",
            output_dir=str(tmp_path),
            positioning_modes=("invalid_mode",),
        ).validate()

    with pytest.raises(ValidationFailureError, match="rtcm_station_id"):
        ValidationConfig(
            evaluation_id="2011_cggt_osgf",
            output_dir=str(tmp_path),
            rtcm_station_id=5000,
        ).validate()


def test_negative_missing_navigation_and_insufficient_observations(tmp_path: Path) -> None:
    """Negative tests: missing navigation product & insufficient base/rover common epochs."""
    ds_2011 = next(
        d for d in DEFAULT_RAW_GNSS_DATASETS if d.dataset_id == "2011-12-05_igs08_raw_nignet"
    )
    missing_nav_ds = RawGnssDatasetSpec(
        **{
            **{f: getattr(ds_2011, f) for f in ds_2011.__dataclass_fields__},
            "relative_nav_path": "nonexistent/missing_brdc.11n.Z",
        }
    )
    with pytest.raises(Exception, match="navigation"):
        run_phase14d_validation(
            ValidationConfig(
                evaluation_id="2011_cggt_osgf",
                output_dir=str(tmp_path / "missing_nav_out"),
                strategies=(PositioningStrategy.STANDARD_BRDC_SAAS,),
                positioning_modes=("static",),
                max_epochs=10,
            ),
            data_root=Path("/home/excellence/nlgcp-data"),
            raw_datasets=(missing_nav_ds,),
        )

    cggt = Path(
        "/home/excellence/nlgcp-data/processed/b04-coordinate-verification/"
        "rinex_extracted/cggt3390.11o"
    )
    if cggt.is_file():
        with pytest.raises(ValidationFailureError, match="insufficient base/rover epoch overlap"):
            run_phase14d_validation(
                ValidationConfig(
                    evaluation_id="2011_cggt_osgf",
                    output_dir=str(tmp_path / "insuff_out"),
                    strategies=(PositioningStrategy.STANDARD_BRDC_SAAS,),
                    positioning_modes=("static",),
                    max_epochs=10,
                    min_common_epochs=10_000,
                ),
                data_root=Path("/home/excellence/nlgcp-data"),
            )


def test_authentic_reproducible_rtcm_vs_direct_positioning_both_pairs(tmp_path: Path) -> None:
    """Run authentic quick-window Evaluation A & B + verify determinism & raw archive invariance."""
    data_root = Path("/home/excellence/nlgcp-data")
    cggt_obs = data_root / "processed/b04-coordinate-verification/rinex_extracted/cggt3390.11o"
    ekak_raw = data_root / "raw/nignet/2024/EKAK00NGA/026/observation/EKAK0260.24D.Z"
    if not cggt_obs.is_file() or not ekak_raw.is_file():
        pytest.skip("External 2011/2024 historical GNSS archives unavailable")

    before_2011_sha = hashlib.sha256(cggt_obs.read_bytes()).hexdigest()
    before_2024_sha = hashlib.sha256(ekak_raw.read_bytes()).hexdigest()

    # Run Evaluation A twice to verify strict reproducibility
    cfg_a = ValidationConfig(
        evaluation_id="2011_cggt_osgf",
        output_dir=str(tmp_path / "eval_a"),
        strategies=(PositioningStrategy.STANDARD_BRDC_SAAS,),
        positioning_modes=("static",),
        max_epochs=30,
    )
    res_a1 = run_phase14d_validation(cfg_a, data_root=data_root)
    res_a2 = run_phase14d_validation(cfg_a, data_root=data_root)

    assert res_a1["status"] == "COMPLETED"
    assert res_a1["config_sha256"] == res_a2["config_sha256"]
    assert res_a1["rtcm_generation"]["stream_sha256"] == res_a2["rtcm_generation"]["stream_sha256"]
    assert res_a1["ntrip_delivery"]["byte_exact_match"] is True
    assert res_a1["rtcm_decoding"]["clean_room_spec_decoder"]["passed"] is True
    assert res_a1["observation_reconstruction"]["reconstructed_epochs"] == 30
    exp_a1 = res_a1["positioning_experiments"]["standard_brdc_saas_static"]
    exp_a2 = res_a2["positioning_experiments"]["standard_brdc_saas_static"]
    assert exp_a1["matched_epoch_comparison"]["comparable"] is True
    assert exp_a1["matched_epoch_comparison"]["common_epochs"] == 30
    assert (
        exp_a1["baseline_b_rtcm_mediated"]["metrics"]["horizontal"]["rms_m"]
        == exp_a2["baseline_b_rtcm_mediated"]["metrics"]["horizontal"]["rms_m"]
    )

    # Run Evaluation B (2024 raw Hatanaka *.24D.Z -> RTCM -> NTRIP -> convbin -> rnx2rtkp)
    cfg_b = ValidationConfig(
        evaluation_id="2024_ekak_phri",
        output_dir=str(tmp_path / "eval_b"),
        strategies=(PositioningStrategy.STANDARD_BRDC_SAAS,),
        positioning_modes=("static",),
        max_epochs=30,
    )
    res_b = run_phase14d_validation(cfg_b, data_root=data_root)
    assert res_b["status"] == "COMPLETED"
    assert res_b["ntrip_delivery"]["byte_exact_match"] is True
    spec_b = res_b["rtcm_decoding"]["clean_room_spec_decoder"]
    assert spec_b["arp_ecef_error_vs_verified_base_m"] < 0.001
    assert res_b["observation_reconstruction"]["reconstructed_epochs"] == 30
    exp_b = res_b["positioning_experiments"]["standard_brdc_saas_static"]
    assert exp_b["matched_epoch_comparison"]["comparable"] is True
    assert exp_b["matched_epoch_comparison"]["common_epochs"] == 30

    # Verify raw archives remain 100% bit-identical
    assert hashlib.sha256(cggt_obs.read_bytes()).hexdigest() == before_2011_sha
    assert hashlib.sha256(ekak_raw.read_bytes()).hexdigest() == before_2024_sha
