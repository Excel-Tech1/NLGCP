"""Phase 14E Test Suite: Multi-GNSS RTCM, Real-Time NTRIP Streaming, Monitoring, and Security.

All inline synthetic test fixtures are explicitly labelled:
    SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from nlgcp_atmospheric_model.observations import (
    Rinex2Header,
    SatObs,
    StationDataset,
)
from nlgcp_correction_service.gnss_processing import VerifiedStationMeta
from nlgcp_correction_service.monitoring_metrics import (
    compute_dop_from_azel,
    compute_roti_and_dop_monitoring,
)
from nlgcp_correction_service.multignss_rtcm import (
    MultiGnssRtcmError,
    encode_multignss_single_base_rinex_to_rtcm,
    glonass_wavelengths_m,
    gps_utc_leap_seconds,
)
from nlgcp_correction_service.phase14e_validation import (
    _stage_rnx211_without_band678,
    _write_multignss_rtklib_config,
)
from nlgcp_correction_service.realtime_streaming import (
    StreamingValidationError,
    locate_rtkrcv,
    locate_str2str,
    redact_secrets,
    run_controlled_replay_streaming_session,
    run_rtkrcv_loopback_validation,
    run_str2str_loopback_validation,
)
from nlgcp_correction_service.rtcm_positioning_validation import PositioningStrategy
from nlgcp_rtcm_generation.messages import (
    GlonassCodePhaseBias1230,
    GlonassEphemeris1020,
)
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_vrs.network_iar import FalseFixGuardConfig, audit_rover_fix_stream

SYNTHETIC_LABEL = "SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS"


def _synthetic_station_meta(
    *,
    station_id: str = "SYN1",
    antenna_delta_h_m: float | None = 0.171,
    truth_ready: bool = True,
) -> VerifiedStationMeta:
    """SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS."""
    return VerifiedStationMeta(
        station_id=station_id,
        reference_frame="IGS20",
        coordinate_epoch="2024.070",
        ecef_xyz_m=(6296841.3252, 875621.0042, 512343.1243),
        classification=SYNTHETIC_LABEL,
        truth_ready=truth_ready,
        antenna_type="SYNTH_ANT",
        receiver_type="SYNTH_RCV",
        antenna_delta_h_m=antenna_delta_h_m,
        catalogue_sha256="0" * 64,
    )


def _synthetic_glonass_ephemeris(slot: int, fcn: int) -> GlonassEphemeris1020:
    """SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS."""
    return GlonassEphemeris1020(
        satellite_id=slot,
        fcn=fcn,
        tk_hour=0,
        tk_minute=0,
        tk_second_30s=0,
        svh=0,
        tb=1,
        pos_m=(12_000_000.0, -15_000_000.0, 16_000_000.0),
        vel_m_s=(-1200.0, 1800.0, 2100.0),
        acc_m_s2=(0.0, 0.0, 0.0),
        gamma_n=0.0,
        tau_n=1e-5,
        dtau_n=0.0,
        age_days=0,
        nt=26,
    )


def _synthetic_multignss_dataset(
    *,
    num_epochs: int = 5,
    include_glo: bool = True,
    include_gal: bool = True,
    gal_band2: str = "E5a",
) -> StationDataset:
    """SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS."""
    header = Rinex2Header(
        path=SYNTHETIC_LABEL,
        obs_types=("C1", "L1", "P2", "C2", "L2", "C5", "L5", "C7", "L7", "S1", "S2", "S5", "S7"),
        interval_s=30.0,
        time_of_first_obs="2024-01-26T00:00:00Z",
        approx_xyz_m=(6296841.3252, 875621.0042, 512343.1243),
        time_system="GPS",
    )
    epochs: list[str] = []
    data: dict[str, dict[str, SatObs]] = {}
    for k in range(num_epochs):
        ep = f"2024-01-26T00:{k // 2:02d}:{(k % 2) * 30:02d}Z"
        epochs.append(ep)
        sats: dict[str, SatObs] = {}
        for prn in (2, 7, 14, 21):
            r_m = 21_500_000.0 + prn * 15_000.0 + k * 40.0
            sats[f"G{prn:02d}"] = SatObs(
                values={
                    "C1": r_m,
                    "P2": r_m + 3.2,
                    "L1": r_m / 0.19029367279836487,
                    "L2": (r_m + 3.2) / 0.24421021342456825,
                    "S1": 45.0,
                    "S2": 42.0,
                },
                lli={"L1": 0, "L2": 0},
            )
        if include_glo:
            for slot, fcn in ((7, 5), (8, 6), (21, 4)):
                wl1, wl2 = glonass_wavelengths_m(fcn)
                r_m = 20_100_000.0 + slot * 12_000.0 + k * 35.0
                sats[f"R{slot:02d}"] = SatObs(
                    values={
                        "C1": r_m,
                        "C2": r_m + 2.8,
                        "L1": r_m / wl1,
                        "L2": (r_m + 2.8) / wl2,
                        "S1": 44.0,
                        "S2": 40.0,
                    },
                    lli={"L1": 0, "L2": 0},
                )
        if include_gal:
            for prn in (7, 13, 21):
                r_m = 23_800_000.0 + prn * 18_000.0 + k * 25.0
                vals: dict[str, float | None] = {
                    "C1": r_m,
                    "L1": r_m / (299_792_458.0 / 1_575_420_000.0),
                    "S1": 46.0,
                }
                lli: dict[str, int | None] = {"L1": 0}
                if gal_band2 == "E5a":
                    vals["C5"] = r_m + 4.1
                    vals["L5"] = (r_m + 4.1) / (299_792_458.0 / 1_176_450_000.0)
                    vals["S5"] = 43.0
                    lli["L5"] = 0
                else:
                    vals["C7"] = r_m + 3.9
                    vals["L7"] = (r_m + 3.9) / (299_792_458.0 / 1_207_140_000.0)
                    vals["S7"] = 43.0
                    lli["L7"] = 0
                sats[f"E{prn:02d}"] = SatObs(values=vals, lli=lli)
        data[ep] = sats
    return StationDataset(station_id="SYN1", header=header, epochs=epochs, data=data)


# ---------------------------------------------------------------------------
# 1. RTCM Multi-GNSS Encoding, Decoding, CRC, and Rejection Tests
# ---------------------------------------------------------------------------


def test_multignss_rtcm_1006_1020_1074_1084_1094_roundtrip() -> None:
    """Verify GPS + GLONASS + Galileo MSM4, 1006, 1020 encode & spec-decode cleanly."""
    ds = _synthetic_multignss_dataset(num_epochs=4, include_glo=True, include_gal=True)
    meta = _synthetic_station_meta(antenna_delta_h_m=0.171)
    glo_ephs = [
        _synthetic_glonass_ephemeris(7, 5),
        _synthetic_glonass_ephemeris(8, 6),
        _synthetic_glonass_ephemeris(21, 4),
    ]
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="test-gre",
        station_dataset=ds,
        station_meta=meta,
        constellations=("G", "R", "E"),
        glonass_ephemerides=glo_ephs,
        use_1006=True,
        galileo_band2="E5a",
    )
    assert bundle.constellations_encoded == ("G", "R", "E")
    assert bundle.message_counts == {"1006": 1, "1020": 3, "1074": 4, "1084": 4, "1094": 4}
    assert "1230" not in bundle.message_counts  # Never fabricated when unvalidated

    spec = decode_rtcm_stream_independent_spec(bundle.stream_bytes)
    assert spec["summary"]["crc_fail_count"] == 0
    assert spec["summary"]["decoded_count"] == 16
    assert spec["summary"]["message_histogram"] == {
        "1006": 1,
        "1020": 3,
        "1074": 4,
        "1084": 4,
        "1094": 4,
    }
    f1006 = next(f for f in spec["frames"] if f["message_number"] == 1006)
    assert abs(float(f1006["fields"]["antenna_height_m"]) - 0.171) < 1e-4

    # Check MSM multiple_message flag: 1074=1, 1084=1, 1094=0 per epoch
    msm_frames = [f for f in spec["frames"] if f["message_number"] in (1074, 1084, 1094)]
    for i in range(0, len(msm_frames), 3):
        assert msm_frames[i]["message_number"] == 1074
        assert msm_frames[i]["fields"]["multiple_message"] == 1
        assert msm_frames[i + 1]["message_number"] == 1084
        assert msm_frames[i + 1]["fields"]["multiple_message"] == 1
        assert msm_frames[i + 2]["message_number"] == 1094
        assert msm_frames[i + 2]["fields"]["multiple_message"] == 0


def test_multignss_1005_fallback_when_antenna_height_absent_and_galileo_e5b() -> None:
    """When antenna height is absent, emit 1005 (never fabricate height) + verify E5b."""
    ds = _synthetic_multignss_dataset(
        num_epochs=2, include_glo=False, include_gal=True, gal_band2="E5b"
    )
    meta = _synthetic_station_meta(antenna_delta_h_m=None)
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="test-ge-e5b",
        station_dataset=ds,
        station_meta=meta,
        constellations=("G", "E"),
        use_1006=True,
        galileo_band2="E5b",
    )
    assert bundle.antenna_height_m is None
    assert "1005" in bundle.message_counts
    assert "1006" not in bundle.message_counts
    assert bundle.supported_signals_by_constellation["E"] == ("1C", "7Q")
    spec = decode_rtcm_stream_independent_spec(bundle.stream_bytes)
    assert spec["summary"]["crc_fail_count"] == 0
    assert spec["summary"]["decoded_count"] == spec["summary"]["frame_count"]


def test_glonass_1230_emitted_only_when_explicitly_supplied_synthetic() -> None:
    """SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS: verify 1230 round-trip."""
    ds = _synthetic_multignss_dataset(num_epochs=2, include_glo=True, include_gal=False)
    meta = _synthetic_station_meta()
    bias = GlonassCodePhaseBias1230(
        station_id=1001,
        code_phase_bias_indicator=True,
        l1_ca_bias_m=0.02,
        l1_p_bias_m=0.02,
        l2_ca_bias_m=-0.04,
        l2_p_bias_m=-0.04,
    )
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="test-1230-synth",
        station_dataset=ds,
        station_meta=meta,
        constellations=("G", "R"),
        glonass_ephemerides=[_synthetic_glonass_ephemeris(7, 5)],
        glonass_fcn_map={7: 5, 8: 6, 21: 4},
        glonass_bias_1230=bias,
    )
    assert bundle.message_counts.get("1230") == 1
    spec = decode_rtcm_stream_independent_spec(bundle.stream_bytes)
    assert spec["summary"]["crc_fail_count"] == 0
    assert spec["summary"]["message_histogram"].get("1230") == 1


def test_multignss_encoder_rejects_invalid_inputs() -> None:
    """Fail closed on unverified stations, bad station IDs, unsupported constellations."""
    ds = _synthetic_multignss_dataset(num_epochs=2)
    unverified = _synthetic_station_meta(truth_ready=False)
    with pytest.raises(MultiGnssRtcmError, match="unverified station"):
        encode_multignss_single_base_rinex_to_rtcm(
            run_id="bad1", station_dataset=ds, station_meta=unverified
        )
    valid = _synthetic_station_meta()
    with pytest.raises(MultiGnssRtcmError, match="rtcm_station_id"):
        encode_multignss_single_base_rinex_to_rtcm(
            run_id="bad2", station_dataset=ds, station_meta=valid, rtcm_station_id=9999
        )
    with pytest.raises(MultiGnssRtcmError, match="unsupported constellation"):
        encode_multignss_single_base_rinex_to_rtcm(
            run_id="bad3", station_dataset=ds, station_meta=valid, constellations=("G", "C")
        )
    with pytest.raises(MultiGnssRtcmError, match="galileo_band2"):
        encode_multignss_single_base_rinex_to_rtcm(
            run_id="bad4", station_dataset=ds, station_meta=valid, galileo_band2="E6"
        )


def test_glonass_leap_seconds_and_fdma_wavelength_physics() -> None:
    """Verify exact GLONASS FDMA wavelengths and historical GPS-UTC leap seconds."""
    wl1_0, wl2_0 = glonass_wavelengths_m(0)
    assert abs(wl1_0 - 299_792_458.0 / 1_602_000_000.0) < 1e-12
    assert abs(wl2_0 - 299_792_458.0 / 1_246_000_000.0) < 1e-12
    assert gps_utc_leap_seconds(datetime(2011, 12, 5, tzinfo=UTC)) == 15
    assert gps_utc_leap_seconds(datetime(2024, 1, 26, tzinfo=UTC)) == 18
    with pytest.raises(MultiGnssRtcmError, match="outside valid range"):
        glonass_wavelengths_m(7)


# ---------------------------------------------------------------------------
# 2. Controlled Replay Streaming, str2str & rtkrcv Loopback Tests
# ---------------------------------------------------------------------------


def test_controlled_replay_streaming_continuity_and_latency() -> None:
    """Loopback controlled replay achieves 100% completeness, 0 CRC fails, and replay labelling."""
    ds = _synthetic_multignss_dataset(num_epochs=6, include_glo=True, include_gal=True)
    meta = _synthetic_station_meta()
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="test-stream",
        station_dataset=ds,
        station_meta=meta,
        constellations=("G", "R", "E"),
        glonass_ephemerides=[_synthetic_glonass_ephemeris(7, 5)],
        glonass_fcn_map={7: 5, 8: 6, 21: 4},
    )
    res = run_controlled_replay_streaming_session(
        session_label="unit_6ep",
        frames_raw=[f.raw_bytes for f in bundle.frames],
        expected_epochs=6,
        pace_interval_s=0.002,
    )
    assert res["stream_source_classification"] == "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS"
    assert res["live_cors"] is False
    assert res["operational_approved"] is False
    assert res["network_boundary"] == "127.0.0.1_LOOPBACK_ONLY"
    assert res["acceptance_passed"] is True
    assert res["continuity"]["epoch_completeness_pct"] == 100.0
    assert res["continuity"]["crc_failures"] == 0
    assert res["continuity"]["byte_exact_match"] is True
    assert res["latency_and_throughput"]["wan_latency_ms"] == "NOT_MEASURED_LOOPBACK_ONLY"

    with pytest.raises(StreamingValidationError, match="empty"):
        run_controlled_replay_streaming_session(
            session_label="empty", frames_raw=[], expected_epochs=1
        )


def test_str2str_and_rtkrcv_loopback_when_binaries_available(tmp_path: Path) -> None:
    """Verify str2str pull/push/reconnect and rtkrcv lifecycle with zero orphans & redaction."""
    ds = _synthetic_multignss_dataset(num_epochs=5, include_glo=True, include_gal=True)
    meta = _synthetic_station_meta()
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="test-rtklib-stream",
        station_dataset=ds,
        station_meta=meta,
        constellations=("G", "R", "E"),
        glonass_ephemerides=[_synthetic_glonass_ephemeris(7, 5)],
        glonass_fcn_map={7: 5, 8: 6, 21: 4},
    )

    if locate_str2str() is not None:
        s2s = run_str2str_loopback_validation(
            rtcm_stream_bytes=bundle.stream_bytes, work_dir=tmp_path / "str2str"
        )
        assert s2s["status"] == "COMPLETED"
        assert s2s["credentials_redacted_in_logs"] is True
        assert s2s["zero_orphan_processes"] is True
        assert s2s["ntrip_client_pull"]["extracted_rtcm_byte_exact_match"] is True
        assert s2s["ntrip_client_pull"]["crc_fail_count"] == 0
        assert s2s["ntrip_server_push"]["byte_exact_match"] is True
        assert s2s["interruption_and_reconnection"]["reconnected_after_outage"] is True

    if locate_rtkrcv() is not None:
        rcv = run_rtkrcv_loopback_validation(
            base_rtcm_bytes=bundle.stream_bytes,
            rover_rtcm_bytes=bundle.stream_bytes,
            base_ecef_m=meta.ecef_xyz_m,
            work_dir=tmp_path / "rtkrcv",
        )
        assert rcv["status"] == "COMPLETED"
        assert rcv["base_ntrip_connected"] is True
        assert rcv["rover_tcp_connected"] is True
        assert rcv["clean_shutdown_zero_orphans"] is True
        assert rcv["temp_credential_config_cleaned"] is True
        assert rcv["credentials_redacted"] is True


# ---------------------------------------------------------------------------
# 3. FalseFixGuard Expected-Epoch FIX Denominator & ROTI/DOP Gate Tests
# ---------------------------------------------------------------------------


def test_false_fix_guard_incomplete_session_expected_epochs_denominator() -> None:
    """Incomplete session: 40 validated FIX out of 100 expected epochs MUST be 40.0%, not 100%."""
    good_epochs: list[dict[str, Any]] = [
        {
            "quality": 1,
            "ratio": 12.0,
            "ns": 9,
            "age_s": 0.0,
            "sd_3d_m": 0.02,
            "pos_m": (6296841.0, 875621.0, 512343.0),
            "roti_tecu_per_min": 0.12,
            "dop": 1.8,
        }
        for _ in range(40)
    ]
    res = audit_rover_fix_stream(
        good_epochs,
        config=FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5),
        baseline_km=10.0,
        ionosphere_corrected=True,
        expected_epochs=100,
    )
    assert res["total_epochs"] == 40
    assert res["expected_epochs"] == 100
    assert res["validated_fix_epochs"] == 40
    assert res["validated_fix_pct"] == 40.0
    assert res["validated_fix_pct_of_observed"] == 100.0


def test_false_fix_guard_rejects_high_roti_and_poor_dop() -> None:
    """Guard must reject raw Q=1 FIX epochs when ROTI > 0.5 TECU/min or PDOP > 4.0."""
    epochs: list[dict[str, Any]] = [
        {
            "quality": 1,
            "ratio": 15.0,
            "ns": 8,
            "age_s": 0.0,
            "sd_3d_m": 0.02,
            "pos_m": (6296841.0, 875621.0, 512343.0),
            "roti_tecu_per_min": 0.85,
            "dop": 1.9,
        }
        for _ in range(6)
    ] + [
        {
            "quality": 1,
            "ratio": 15.0,
            "ns": 8,
            "age_s": 0.0,
            "sd_3d_m": 0.02,
            "pos_m": (6296841.0, 875621.0, 512343.0),
            "roti_tecu_per_min": 0.10,
            "dop": 5.5,
        }
        for _ in range(6)
    ]
    res = audit_rover_fix_stream(
        epochs,
        config=FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5),
        baseline_km=10.0,
        ionosphere_corrected=True,
        expected_epochs=12,
    )
    assert res["validated_fix_epochs"] == 0
    assert res["rejected_q1_epochs"] == 12
    assert res["rejection_reasons_histogram"]["disturbed_iono_roti"] == 6
    assert res["rejection_reasons_histogram"]["poor_geometry_dop"] == 6


def test_multignss_rtklib_config_preserves_phase14d_slipthres(tmp_path: Path) -> None:
    """Phase 14D primary 0.050 m pos2-slipthres, l1+l2 for G/G+R, and l1+l2+l5 for Galileo."""
    conf_gre = tmp_path / "test_gre.conf"
    txt_gre = _write_multignss_rtklib_config(
        conf_path=conf_gre,
        mode="static",
        strategy=PositioningStrategy.LONG_BASELINE_EST_STEC,
        navsys=13,
        base_ecef_m=(6296841.3252, 875621.0042, 512343.1243),
    )
    assert "pos2-slipthres     =0.0500" in txt_gre
    assert "pos1-navsys        =13" in txt_gre
    assert "pos1-frequency     =l1+l2+l5" in txt_gre
    assert "pos2-gloarmode     =off" in txt_gre
    assert "pos1-ionoopt       =est-stec" in txt_gre

    conf_gr = tmp_path / "test_gr.conf"
    txt_gr = _write_multignss_rtklib_config(
        conf_path=conf_gr,
        mode="static",
        strategy=PositioningStrategy.LONG_BASELINE_EST_STEC,
        navsys=5,
        base_ecef_m=(6296841.3252, 875621.0042, 512343.1243),
    )
    assert "pos1-frequency     =l1+l2\n" in txt_gr


def test_multignss_deterministic_output_and_boundary_values() -> None:
    """Repeated multi-GNSS encoding is byte-identical; boundary IDs & FCNs validate cleanly."""
    ds = _synthetic_multignss_dataset(num_epochs=3, include_glo=True, include_gal=True)
    meta_max = _synthetic_station_meta(antenna_delta_h_m=6.5535)
    ephs = [
        _synthetic_glonass_ephemeris(7, -7),
        _synthetic_glonass_ephemeris(8, 6),
        _synthetic_glonass_ephemeris(21, 0),
    ]
    b1 = encode_multignss_single_base_rinex_to_rtcm(
        run_id="det-run",
        station_dataset=ds,
        station_meta=meta_max,
        constellations=("G", "R", "E"),
        rtcm_station_id=4095,
        glonass_ephemerides=ephs,
        use_1006=True,
    )
    b2 = encode_multignss_single_base_rinex_to_rtcm(
        run_id="det-run",
        station_dataset=ds,
        station_meta=meta_max,
        constellations=("G", "R", "E"),
        rtcm_station_id=4095,
        glonass_ephemerides=ephs,
        use_1006=True,
    )
    assert b1.stream_bytes == b2.stream_bytes
    assert b1.stream_sha256 == b2.stream_sha256
    assert "1006" in b1.message_counts

    # Out-of-range antenna height (>6.5535 m) falls back to 1005 rather than failing or truncating
    meta_oob = _synthetic_station_meta(antenna_delta_h_m=7.5)
    b_oob = encode_multignss_single_base_rinex_to_rtcm(
        run_id="oob-hgt",
        station_dataset=ds,
        station_meta=meta_oob,
        constellations=("G",),
        rtcm_station_id=0,
        use_1006=True,
    )
    assert b_oob.antenna_height_m is None
    assert "1005" in b_oob.message_counts and "1006" not in b_oob.message_counts


def test_stage_rnx211_without_band678_strips_overflow_bands(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS: verify band 6/7/8 stripping."""
    src = tmp_path / "SYN0260.24O"
    dst = tmp_path / "SYN0260_clean.24O"
    src.write_text(
        "\n".join(
            [
                "     2.11           OBSERVATION DATA    M (MIXED)           RINEX VERSION / TYPE",
                "    14    C1    L1    L2    P2    P1    C2    C5    L5    C6# / TYPES OF OBSERV",
                "          L6    C7    L7    C8    L8                        # / TYPES OF OBSERV",
                "                                                            END OF HEADER",
                " 24  1 26  0  0  0.0000000  0  1E07",
                "  25311506.617 7 133012921.505 7",
                "                  25311514.215 7  99327894.084 7  25311508.295 8 107965061.541 8",
                "  25311510.671 8 101919036.741 8  25311512.335 8 100623466.988 8",
            ]
        )
        + "\n",
        encoding="ascii",
    )
    assert _stage_rnx211_without_band678(src, dst) is True
    txt = dst.read_text(encoding="ascii")
    assert "     8    C1    L1    L2    P2    P1    C2    C5    L5      # / TYPES OF OBSERV" in txt
    assert "107965061.541" not in txt
    assert "25311506.617" in txt
    assert "25311514.215" in txt
    assert "99327894.084" in txt


def test_corrupt_rtcm_stream_and_unauthorised_ntrip_rejected() -> None:
    """Corrupt RTCM CRC fails independent decoder; wrong NTRIP credentials fail closed."""
    from nlgcp_correction_service import DEFAULT_MOUNTPOINT, LOOPBACK_HOST
    from nlgcp_correction_service.caster import LocalNtripCaster
    from nlgcp_correction_service.client import LocalNtripClient
    from nlgcp_correction_service.config import CasterConfig, ClientConfig

    ds = _synthetic_multignss_dataset(num_epochs=2, include_glo=False, include_gal=False)
    bundle = encode_multignss_single_base_rinex_to_rtcm(
        run_id="corrupt-test",
        station_dataset=ds,
        station_meta=_synthetic_station_meta(),
        constellations=("G",),
    )
    corrupted = bytearray(bundle.stream_bytes)
    corrupted[-1] ^= 0xFF
    spec = decode_rtcm_stream_independent_spec(bytes(corrupted))
    assert spec["summary"]["crc_fail_count"] >= 1

    cfg = CasterConfig(
        host=LOOPBACK_HOST,
        port=0,
        mountpoint=DEFAULT_MOUNTPOINT,
        client_credentials={"valid_user": "ValidPass_14E!"},
        source_credentials={"src": "SrcPass_14E!"},
    )
    with LocalNtripCaster(cfg) as caster:
        bad_cli = LocalNtripClient(
            ClientConfig(
                host=LOOPBACK_HOST,
                port=caster.port,
                mountpoint=DEFAULT_MOUNTPOINT,
                username="valid_user",
                password="WrongPassword!",
                ntrip_version="2.0",
                connect_timeout_s=2.0,
                read_timeout_s=1.0,
            )
        )
        res = bad_cli.receive_frames(max_frames=1, allow_reconnect=False)
        assert res.ok is False
        assert len(res.valid_frames) == 0


# ---------------------------------------------------------------------------
# 4. ROTI & DOP Monitoring and Security Tests
# ---------------------------------------------------------------------------


def test_dop_exact_geometry_and_unavailable_when_insufficient_sats() -> None:
    """Verify DOP identities (GDOP^2 = PDOP^2 + TDOP^2) and None for < 4 sats."""
    assert compute_dop_from_azel([(0.0, 45.0), (120.0, 45.0), (240.0, 45.0)]) is None
    dop = compute_dop_from_azel(
        [(0.0, 25.0), (90.0, 25.0), (180.0, 25.0), (270.0, 25.0), (45.0, 82.0)]
    )
    assert dop is not None
    assert abs(dop["gdop"] ** 2 - (dop["pdop"] ** 2 + dop["tdop"] ** 2)) < 1e-2
    assert abs(dop["pdop"] ** 2 - (dop["hdop"] ** 2 + dop["vdop"] ** 2)) < 1e-2
    assert dop["hdop"] < dop["vdop"] < dop["pdop"] < dop["gdop"]


def test_monitoring_returns_explicit_unavailable_when_nav_missing(tmp_path: Path) -> None:
    """Never fabricate ROTI or DOP when broadcast navigation is absent."""
    ds = _synthetic_multignss_dataset(num_epochs=4)
    res = compute_roti_and_dop_monitoring(
        station_dataset=ds,
        station_ecef_m=(6296841.3252, 875621.0042, 512343.1243),
        staged_nav_path=tmp_path / "does_not_exist.rnx",
    )
    assert res["roti"]["status"] == "UNAVAILABLE"
    assert res["dop"]["status"] == "UNAVAILABLE"
    assert res["per_epoch_max_roti"] == {}
    assert res["per_epoch_pdop"] == {}


def test_credential_redaction_helper() -> None:
    """Credentials must never survive log redaction."""
    secret = "SuperSecretNtripPass_9981!"
    raw = f"ntrip://user:{secret}@127.0.0.1:2101/NLGCP_VRS_EXP error for {secret}"
    redacted = redact_secrets(raw, (secret,))
    assert secret not in redacted
    assert redacted.count("[REDACTED]") == 2
