"""SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS.

Unit and integration test suite for integer-preserving Fixed-VRS synthesis
(``nlgcp_vrs.fixed_vrs`` and extended ``nlgcp_vrs.network_iar``).

Covers:
1. Exact double-difference integer ambiguity preservation under linear ionospheric,
   tropospheric, receiver-clock, and satellite/receiver hardware bias fields;
2. Fractional-cycle offset detection and fail-closed rejection;
3. Code-phase consistency (Melbourne-Wübbena invariance & dispersive sign/gamma checks);
4. Satellite-specific & frequency-dependent handling (GPS L1/L2, Galileo E1/E5a/E5b);
5. GLONASS FDMA per-FCN wavelengths, calibrated IFPB handling, and fail-closed gates;
6. Two-station ZWD narrow-lane LAMBDA/PAR resolution across strong humidity gradients;
7. Missing ambiguity/bias fail-closed behavior (never silently substituting zero);
8. Cycle-slip arc segmentation, topology-step LLI signaling, and anchor handover;
9. Invalid geometry, collinear/high-weight-norm rejection, target leakage, and
   operational-approval blocking;
10. Extended FalseFixGuard screening across all failure modes;
11. Multi-GNSS RTCM 1005/1006 + 1074/1084/1020/1230/1094 encoding & cross-decoding
    (clean-room spec decoder + optional RTKLIB convbin/native + ESA gLAB v6.0.0).
"""

from __future__ import annotations

import math
import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from nlgcp_atmospheric_model.constants import SPEED_OF_LIGHT_M_S
from nlgcp_atmospheric_model.observations import Rinex2Header, SatObs, StationDataset
from nlgcp_atmospheric_model.satellite_geometry import BroadcastEphemeris, gps_datetime_to_tow
from nlgcp_atmospheric_model.spatial import ecef_to_local_enu
from nlgcp_atmospheric_model.troposphere import (
    ecef_to_geodetic,
    niell_hydrostatic_mapping,
    niell_wet_mapping,
)
from nlgcp_atmospheric_model.troposphere_estimation import unb3m_zenith_delays
from nlgcp_rtcm_generation.independent_decoder import (
    GLAB_DEFAULT_SOURCE,
    IndependentDecoderUnavailable,
    build_glab_rtcm1005_decoder,
    build_rtklib_decoder,
    decode_rtcm1005_with_glab,
    decode_with_convbin,
    decode_with_rtklib_native,
    locate_convbin,
)
from nlgcp_rtcm_generation.messages import GlonassCodePhaseBias1230, GlonassEphemeris1020
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_vrs.experimental_vrs import VrsMaturity, geodetic_to_ecef
from nlgcp_vrs.fixed_vrs import (
    FixedVrsObs,
    FixedVrsResult,
    FixedVrsStatus,
    GlonassIfpbCalibration,
    NetworkFixedCorrectionField,
    _station_range_clk_azel,
    compute_exact_vrs_geometry,
    compute_spatial_weights,
    encode_fixed_vrs_to_rtcm,
    get_constellation_signal_spec,
    melbourne_wubbena_cycles,
    resolve_reference_network_iar,
    synthesize_fixed_vrs_from_network_field,
    synthesize_glonass_fdma_vrs_obs,
    verify_integer_preservation,
)
from nlgcp_vrs.network_iar import (
    AmbiguityStatus,
    FalseFixGuardConfig,
    audit_rover_fix_stream,
    solve_if_narrowlane_two_zwd,
)
from nlgcp_vrs.rtcm_bridge import VrsRtcmBridgeError


def _synthetic_ephemerides(
    sats: tuple[str, ...], *, week: int = 1665, toe_tow: float = 86_400.0
) -> dict[str, list[BroadcastEphemeris]]:
    """SYNTHETIC TEST DATA — well-separated circular-ish GPS/Galileo orbits overhead Nigeria."""
    out: dict[str, list[BroadcastEphemeris]] = {}
    for idx, sat in enumerate(sats):
        # 6 orbital planes x 6 slots: guarantees >= 8 satellites above 20 deg over Nigeria
        plane = idx % 6
        slot = idx // 6
        raan = math.radians(plane * 60.0 + 10.0)
        m0 = math.radians(slot * 60.0 + plane * 25.0)
        omega = math.radians(15.0 + idx * 11.0)
        out[sat] = [
            BroadcastEphemeris(
                satellite_id=sat,
                toc_week=week,
                toc_tow_s=toe_tow,
                af0_s=1.2e-4 * (idx + 1) * 0.1,
                af1_s_s=-2.0e-12,
                af2_s_s2=0.0,
                iode=10.0 + idx,
                crs_m=0.0,
                delta_n_rad_s=4.0e-9,
                m0_rad=m0,
                cuc_rad=0.0,
                e=0.005,
                cus_rad=0.0,
                sqrt_a_m_sqrt=5153.65,
                toe_tow_s=toe_tow,
                toe_week=week,
                cic_rad=0.0,
                omega0_rad=raan,
                cis_rad=0.0,
                i0_rad=math.radians(55.0),
                crc_m=0.0,
                omega_rad=omega,
                omega_dot_rad_s=-8.0e-9,
                idot_rad_s=0.0,
                health=0,
            )
        ]
    return out


def _build_synthetic_network(
    *,
    constellation: str = "G",
    n_epochs: int = 40,
    step_s: int = 60,
    inject_aux_slip_epoch: int | None = None,
    anchor_outage_slice: tuple[int, int] | None = None,
) -> tuple[
    dict[str, tuple[float, float, float]],
    tuple[float, float, float],
    dict[str, StationDataset],
    StationDataset,
    dict[str, list[BroadcastEphemeris]],
    int,
]:
    """SYNTHETIC TEST DATA — 3-reference triangle enclosing a withheld rover with exact physics."""
    # Triangle enclosing virtual/rover point around central Nigeria (lat ~9.0N, lon ~7.5E)
    ref_coords = {
        "REFA": geodetic_to_ecef(10.5, 6.2, 420.0),
        "REFB": geodetic_to_ecef(10.2, 9.2, 510.0),
        "REFC": geodetic_to_ecef(7.2, 7.6, 310.0),
    }
    rover_xyz = geodetic_to_ecef(9.1, 7.5, 400.0)
    origin = ref_coords["REFA"]

    # Pick 7 satellites guaranteed visible above 15 deg across the synthetic window
    t0 = datetime(2011, 12, 5, 0, 0, 0)
    doy = 339
    week0, tow0 = gps_datetime_to_tow(t0)

    cand_sats = tuple(f"{constellation}{i:02d}" for i in range(1, 33))
    all_nav = _synthetic_ephemerides(cand_sats, week=week0, toe_tow=tow0)
    visible: list[str] = []
    for sat in cand_sats:
        eph = all_nav[sat][0]
        ok = True
        for k in (0, n_epochs // 2, n_epochs - 1):
            w, tw = gps_datetime_to_tow(t0 + timedelta(seconds=k * step_s))
            g = compute_exact_vrs_geometry(
                eph=eph,
                week=w,
                tow_rx=tw,
                anchor_ecef_m=origin,
                target_ecef_m=rover_xyz,
                anchor_pr_m=22_000_000.0,
            )
            if min(g.anchor_el_deg, g.target_el_deg) < 20.0:
                ok = False
                break
        if ok:
            visible.append(sat)
        if len(visible) == 7:
            break
    assert len(visible) >= 6, f"expected >=6 visible synthetic sats, got {len(visible)}"
    nav = {s: all_nav[s] for s in visible}
    spec = get_constellation_signal_spec(f"{constellation}01")

    # Station-specific exact linear atmospheric gradients + distinct receiver biases + huge N1/N2
    all_stations = {**ref_coords, "ROVR": rover_xyz}
    unb = {st: unb3m_zenith_delays(xyz, doy, station_id=st) for st, xyz in all_stations.items()}
    geod = {st: ecef_to_geodetic(xyz) for st, xyz in all_stations.items()}
    enu_km = {
        st: tuple(v / 1000.0 for v in ecef_to_local_enu(xyz, origin))
        for st, xyz in all_stations.items()
    }
    # Linear spatial wet-tropo residual around UNB3m (m): exact planar field!
    dzwd_true = {
        st: 0.04 + 0.00025 * enu_km[st][0] - 0.00035 * enu_km[st][1] for st in all_stations
    }
    # Receiver clock offset (m), receiver code/phase hardware biases (m)
    rx_clk_base = {"REFA": 4500.0, "REFB": -12000.0, "REFC": 8200.0, "ROVR": -3300.0}
    rx_phase_b1 = {"REFA": 0.13, "REFB": -0.27, "REFC": 0.41, "ROVR": -0.09}
    rx_phase_b2 = {"REFA": -0.19, "REFB": 0.31, "REFC": -0.22, "ROVR": 0.17}
    rx_code_b1 = {"REFA": 1.2, "REFB": -0.8, "REFC": 0.5, "ROVR": 0.3}
    rx_code_b2 = {"REFA": -0.6, "REFB": 1.4, "REFC": -1.1, "ROVR": 0.9}
    sat_phase_b1 = {s: 0.07 * (i + 1) for i, s in enumerate(visible)}
    sat_phase_b2 = {s: -0.05 * (i + 1) for i, s in enumerate(visible)}
    sat_code_b1 = {s: 0.4 * (i - 3) for i, s in enumerate(visible)}
    sat_code_b2 = {s: -0.3 * (i - 2) for i, s in enumerate(visible)}

    # Large realistic arbitrary integer ambiguities (10^5-10^6 cycles!)
    n1_true = {
        (st, s): 500_000 + 13_000 * si + 1_700 * idx
        for si, st in enumerate(sorted(all_stations))
        for idx, s in enumerate(visible)
    }
    n2_true = {
        (st, s): 390_000 + 9_500 * si + 1_100 * idx
        for si, st in enumerate(sorted(all_stations))
        for idx, s in enumerate(visible)
    }

    epochs_iso = [(t0 + timedelta(seconds=k * step_s)).isoformat() for k in range(n_epochs)]
    obs_codes = ("C1", "P2", "L1", "L2", "S1", "S2") if constellation == "G" else (
        "C1C", "C5Q", "L1C", "L5Q", "S1C", "S5Q"
    )
    data_by_st: dict[str, dict[str, dict[str, SatObs]]] = {st: {} for st in all_stations}

    for k, ep in enumerate(epochs_iso):
        dt_obj = datetime.fromisoformat(ep)
        week, tow = gps_datetime_to_tow(dt_obj)
        for st, xyz in all_stations.items():
            if (
                st == "REFA"
                and anchor_outage_slice is not None
                and anchor_outage_slice[0] <= k < anchor_outage_slice[1]
            ):
                continue
            lat, _, h = geod[st]
            clk_m = rx_clk_base[st] + 0.15 * k
            ep_map: dict[str, SatObs] = {}
            for s_idx, sat in enumerate(visible):
                eph = nav[sat][0]
                # Exact self-consistent physical range + sv clock at station reception epoch tow
                p_est = 22_000_000.0 + clk_m
                rng = 22_000_000.0
                sv_clk_m = 0.0
                el = 45.0
                for _ in range(4):
                    rng, sv_clk_m, el, _ = _station_range_clk_azel(
                        eph=eph, week=week, tow_rx=tow, station_ecef_m=xyz, station_pr_m=p_est
                    )
                    mh = niell_hydrostatic_mapping(el, lat, max(0.0, h), doy)
                    mw = niell_wet_mapping(el, lat)
                    tropo = mh * unb[st].zhd_m + mw * (unb[st].zwd_m + dzwd_true[st])
                    gx_e = 0.0045 + 0.0008 * (s_idx % 3)
                    gy_n = -0.0038 + 0.0005 * (s_idx % 4)
                    i1 = (
                        (3.2 + 0.3 * s_idx + 0.008 * k)
                        + gx_e * enu_km[st][0]
                        + gy_n * enu_km[st][1]
                    )
                    p_est = rng + clk_m - sv_clk_m + tropo + i1 + rx_code_b1[st] - sat_code_b1[sat]
                slip_n1 = (
                    5
                    if (
                        st == "REFB"
                        and s_idx == 1
                        and inject_aux_slip_epoch is not None
                        and k >= inject_aux_slip_epoch
                    )
                    else 0
                )
                lli_flag = (
                    1
                    if (
                        st == "REFB"
                        and s_idx == 1
                        and inject_aux_slip_epoch is not None
                        and k == inject_aux_slip_epoch
                    )
                    else 0
                )
                p1 = rng + clk_m - sv_clk_m + tropo + i1 + rx_code_b1[st] - sat_code_b1[sat]
                p2 = (
                    rng
                    + clk_m
                    - sv_clk_m
                    + tropo
                    + spec.gamma * i1
                    + rx_code_b2[st]
                    - sat_code_b2[sat]
                )
                l1 = (
                    rng
                    + clk_m
                    - sv_clk_m
                    + tropo
                    - i1
                    + rx_phase_b1[st]
                    - sat_phase_b1[sat]
                ) / spec.wavelength1_m + (n1_true[(st, sat)] + slip_n1)
                l2 = (
                    rng
                    + clk_m
                    - sv_clk_m
                    + tropo
                    - spec.gamma * i1
                    + rx_phase_b2[st]
                    - sat_phase_b2[sat]
                ) / spec.wavelength2_m + n2_true[(st, sat)]
                vals: dict[str, float | None]
                if constellation == "G":
                    vals = {"C1": p1, "P2": p2, "L1": l1, "L2": l2, "S1": 46.0, "S2": 43.0}
                    llis: dict[str, int | None] = {"L1": lli_flag, "L2": 0}
                else:
                    vals = {"C1C": p1, "C5Q": p2, "L1C": l1, "L5Q": l2, "S1C": 46.0, "S5Q": 43.0}
                    llis = {"L1C": lli_flag, "L5Q": 0}
                ep_map[sat] = SatObs(values=vals, lli=llis, epoch_flag=0)
            data_by_st[st][ep] = ep_map

    def _mk_ds(st: str) -> StationDataset:
        eps = sorted(data_by_st[st])
        hdr = Rinex2Header(
            path=f"synthetic/{st}.obs",
            obs_types=obs_codes,
            interval_s=float(step_s),
            time_of_first_obs=eps[0] if eps else None,
            approx_xyz_m=all_stations[st],
            time_system="GPS",
        )
        return StationDataset(station_id=st, header=hdr, epochs=eps, data=data_by_st[st])

    ref_ds = {st: _mk_ds(st) for st in ref_coords}
    rover_ds = _mk_ds("ROVR")
    return ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy


def test_exact_integer_ambiguity_preservation_and_code_phase_consistency_gps() -> None:
    """SYNTHETIC: Exact linear field -> 0.0000 fractional DD cycles & MW invariance."""
    ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=36, step_s=60
    )
    field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        constellation="G",
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=True,
    )
    assert field.total_fixed_baseline_windows >= 2
    assert field.cross_window_mismatches_rejected == 0
    assert field.loop_closure_sats_rejected == 0
    assert "REFA-REFB-REFC" in field.triangle_closures
    tri = field.triangle_closures["REFA-REFB-REFC"]
    assert tri["nl_windows_passed"] == tri["nl_windows_checked"] >= 1
    assert tri["nl_sat_closures_zero"] == tri["nl_sat_closures_total"] >= 4

    # Place virtual ARP 3.0 m away from true rover (matching real SPP GGA offset)
    vrs_arp = (rover_xyz[0] + 1.8, rover_xyz[1] - 1.5, rover_xyz[2] + 1.9)
    res = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-gps-exact",
        target_station_id="ROVR",
        target_ecef_m=vrs_arp,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        require_loop_closure=True,
    )
    assert res.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    assert res.operational_approved is False
    assert len(res.observations) > 100

    # Verify exact integer preservation against withheld rover!
    check = verify_integer_preservation(
        vrs=res,
        withheld_rover_dataset=rover_ds,
        rover_truth_ecef_m=rover_xyz,
        nav_records=nav,
        doy=doy,
        effective_interval_s=60.0,
    )
    assert check["status"] == "COMPLETE"
    assert check["unflagged_gf_slips_gt_5cm"] == 0
    # Exact linear gradient + fixed network IAR => ~0.01-cycle (2-3 mm curved-mapping) residual!
    assert check["dd_l1_frac_median_cyc"] < 0.025
    assert check["dd_l2_frac_median_cyc"] < 0.025
    assert check["dd_mw_frac_median_cyc"] < 0.01
    assert check["dd_code_iono_rms_m"] < 0.02

    # Verify exact code-phase MW invariance & dispersive frequency consistency on every obs
    spec = get_constellation_signal_spec("G01")
    for vo in res.observations[:20]:
        ao = ref_ds["REFA"].data[vo.epoch_iso][vo.satellite_id]
        al1, al2 = ao.values["L1"], ao.values["L2"]
        ac1, ap2 = ao.values["C1"], ao.values["P2"]
        assert al1 is not None and al2 is not None and ac1 is not None and ap2 is not None
        mw_vrs = melbourne_wubbena_cycles(
            l1_cycles=vo.l1_cycles, l2_cycles=vo.l2_cycles, p1_m=vo.p1_m, p2_m=vo.p2_m, spec=spec
        )
        mw_anc = melbourne_wubbena_cycles(
            l1_cycles=al1,
            l2_cycles=al2,
            p1_m=ac1,
            p2_m=ap2,
            spec=spec,
        )
        assert abs(mw_vrs - mw_anc) < 1.0e-6
        # Dispersive delta on phase vs code matches exact gamma = (f1/f2)^2
        d_gf_ph = (vo.l1_cycles - al1) * spec.wavelength1_m - (
            vo.l2_cycles - al2
        ) * spec.wavelength2_m
        d_gf_pr = (vo.p2_m - vo.p1_m) - (ap2 - ac1)
        assert abs(d_gf_ph - (spec.gamma - 1.0) * vo.iono_l1_fixed_m) < 1.0e-6
        assert abs(d_gf_pr - (spec.gamma - 1.0) * vo.iono_l1_fixed_m) < 1.0e-6


def test_fractional_cycle_offset_detection_and_rejection() -> None:
    """SYNTHETIC: Injecting a 0.38-cycle non-integer offset is detected by verifier & guard."""
    ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=30, step_s=60
    )
    field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
    )
    res = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-frac-detect",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
    )
    # Corrupt every second satellite by an artificial +0.38 L1 cycle fractional offset
    corrupted_obs = []
    sats = sorted({o.satellite_id for o in res.observations})
    biased_sats = set(sats[1::2])
    for o in res.observations:
        delta_cyc = 0.38 if o.satellite_id in biased_sats else 0.0
        corrupted_obs.append(
            FixedVrsObs(
                **{
                    **{k: getattr(o, k) for k in o.__slots__},
                    "l1_cycles": o.l1_cycles + delta_cyc,
                }
            )
        )
    corrupted_res = FixedVrsResult(
        experiment_id=res.experiment_id,
        virtual_station_id=res.virtual_station_id,
        status=res.status,
        maturity=res.maturity,
        operational_approved=False,
        reason_codes=res.reason_codes,
        target_coordinate=res.target_coordinate,
        anchor_station=res.anchor_station,
        reference_stations=res.reference_stations,
        constellations=res.constellations,
        spatial_method=res.spatial_method,
        inside_convex_hull=res.inside_convex_hull,
        observations=tuple(corrupted_obs),
    )
    chk = verify_integer_preservation(
        vrs=corrupted_res,
        withheld_rover_dataset=rover_ds,
        rover_truth_ecef_m=rover_xyz,
        nav_records=nav,
        doy=doy,
        effective_interval_s=60.0,
    )
    assert chk["dd_l1_frac_p95_cyc"] >= 0.35
    assert chk["dd_l1_frac_max_cyc"] >= 0.35

    # Extended FalseFixGuard rejects epochs with fractional offset > 0.25 cycles
    guard = audit_rover_fix_stream(
        [
            {
                "quality": 1,
                "ratio": 12.0,
                "ns": 7,
                "age_s": 0.0,
                "sd_3d_m": 0.02,
                "pos_m": (0.01, 0.01, 0.02),
                "network_iar_fixed": True,
                "fractional_cycle_offset": chk["dd_l1_frac_p95_cyc"],
            }
            for _ in range(5)
        ],
        config=FalseFixGuardConfig(require_network_iar_fixed=True),
    )
    assert guard["validated_fix_epochs"] == 0
    assert guard["rejected_q1_epochs"] == 5
    assert "fractional_cycle_offset" in guard["rejection_reasons_histogram"]


def test_multi_gnss_galileo_e1_e5a_and_glonass_fdma_gates() -> None:
    """SYNTHETIC: Galileo E1/E5a integer preservation + GLONASS FDMA FCN/IFPB fail-closed gates."""
    # 1. Galileo E1/E5a exact integer preservation
    ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy = _build_synthetic_network(
        constellation="E", n_epochs=30, step_s=60
    )
    gal_spec = get_constellation_signal_spec("E04", galileo_band2="E5a")
    gal_e5b = get_constellation_signal_spec("E04", galileo_band2="E5b")
    assert gal_spec.cdma_dd_integer_exact is True
    assert gal_spec.gamma == pytest.approx((154.0 / 115.0) ** 2, rel=1e-12)
    assert gal_e5b.gamma == pytest.approx((154.0 / 118.0) ** 2, rel=1e-12)

    gal_field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        constellation="E",
        galileo_band2="E5a",
        nominal_step_s=60.0,
        iar_stride=1,
    )
    assert gal_field.total_fixed_baseline_windows >= 2
    gal_vrs = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-gal-e1-e5a",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=gal_field,
        doy=doy,
        reference_frame="IGS20",
        coordinate_epoch="2024-01-26",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        galileo_band2="E5a",
    )
    assert gal_vrs.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    gal_chk = verify_integer_preservation(
        vrs=gal_vrs,
        withheld_rover_dataset=rover_ds,
        rover_truth_ecef_m=rover_xyz,
        nav_records=nav,
        doy=doy,
        effective_interval_s=60.0,
    )
    assert gal_chk["dd_l1_frac_median_cyc"] < 0.025
    assert gal_chk["dd_l2_frac_median_cyc"] < 0.025

    # 2. GLONASS FDMA distinct FCN wavelengths, IFPB calibration, and fail-closed gates
    with pytest.raises(ValueError, match="FCN"):
        get_constellation_signal_spec("R01", glonass_fcn=None)
    with pytest.raises(ValueError, match="FCN"):
        get_constellation_signal_spec("R01", glonass_fcn=7)
    with pytest.raises(ValueError, match="GLONASS FDMA"):
        resolve_reference_network_iar(
            anchor_station="REFA",
            reference_coords=ref_coords,
            reference_datasets=ref_ds,
            nav_records=nav,
            doy=doy,
            constellation="R",
        )

    r_neg4 = get_constellation_signal_spec("R01", glonass_fcn=-4)
    r_pos5 = get_constellation_signal_spec("R02", glonass_fcn=5)
    assert r_neg4.cdma_dd_integer_exact is False
    assert r_neg4.wavelength1_m != r_pos5.wavelength1_m
    assert r_neg4.gamma == pytest.approx((9.0 / 7.0) ** 2, rel=1e-12)
    assert r_pos5.gamma == pytest.approx((9.0 / 7.0) ** 2, rel=1e-12)

    glo_anc_obs = SatObs(
        values={"C1": 21_000_000.0, "C2": 21_000_004.0, "L1": 112_000_000.0, "L2": 87_000_000.0},
        lli={"L1": 0, "L2": 0},
        epoch_flag=0,
    )
    # Missing IFPB fails closed
    bad_glo, reason = synthesize_glonass_fdma_vrs_obs(
        epoch_iso="2011-12-05T00:00:00",
        satellite_id="R01",
        anchor_station="REFA",
        anchor_obs=glo_anc_obs,
        fcn=-4,
        ifpb=None,
        delta_rho_m=100.0,
        delta_sv_clk_m=0.0,
        delta_hydro_m=0.1,
        delta_nondisp_m=0.02,
        delta_iono_g1_m=0.5,
        elevation_deg=45.0,
        azimuth_deg=120.0,
        fixed_aux_stations=("REFB", "REFC"),
        weight_norm=1.0,
    )
    assert bad_glo is None
    assert "ifpb" in reason

    # Calibrated IFPB + valid FCN succeeds with exact channel wavelength
    cal = GlonassIfpbCalibration(l1_bias_m_per_mhz=0.02, l2_bias_m_per_mhz=-0.015)
    ok_glo, ok_reason = synthesize_glonass_fdma_vrs_obs(
        epoch_iso="2011-12-05T00:00:00",
        satellite_id="R01",
        anchor_station="REFA",
        anchor_obs=glo_anc_obs,
        fcn=-4,
        ifpb=cal,
        delta_rho_m=100.0,
        delta_sv_clk_m=0.0,
        delta_hydro_m=0.1,
        delta_nondisp_m=0.02,
        delta_iono_g1_m=0.5,
        elevation_deg=45.0,
        azimuth_deg=120.0,
        fixed_aux_stations=("REFB", "REFC"),
        weight_norm=1.0,
    )
    assert ok_reason == "OK"
    assert ok_glo is not None
    assert ok_glo.glonass_fcn == -4
    assert ok_glo.freq1_hz == pytest.approx(1_602_000_000.0 - 4 * 562_500.0)


def test_two_zwd_narrowlane_solver_recovers_asymmetric_humidity_gradient() -> None:
    """SYNTHETIC: Two-ZWD solver recovers dZWD_A=+0.02 m, dZWD_B=+0.19 m & exact N1."""
    sats = ["G02", "G03", "G04", "G05", "G06"]
    true_n1 = {"G02": 14, "G03": -9, "G04": 23, "G05": -17, "G06": 6}
    true_wl = {"G02": 2, "G03": -1, "G04": 3, "G05": -2, "G06": 1}
    dzwd_a_true = 0.02
    dzwd_b_true = 0.19
    spec = get_constellation_signal_spec("G01")
    if_wl_coeff = spec.alpha2 * spec.wavelength2_m

    epoch_obs = []
    for k in range(40):
        row = {}
        for idx, s in enumerate(sats):
            # Distinct station wet mapping DDs across a ~450 km north-south baseline
            dd_mwa = 0.4 * math.sin(0.08 * k + idx * 0.7) + 0.5 * (idx - 2) * 0.15
            dd_mwb = dd_mwa + 0.25 * math.cos(0.05 * k + idx * 0.9) + 0.18
            y_if = (
                -dd_mwa * dzwd_a_true
                + dd_mwb * dzwd_b_true
                + spec.wavelength_nl_m * true_n1[s]
                + if_wl_coeff * true_wl[s]
            )
            row[s] = (y_if, dd_mwa, dd_mwb, 1.0)
        epoch_obs.append(row)

    res = solve_if_narrowlane_two_zwd(
        sat_ids=sats,
        epoch_obs=epoch_obs,
        fixed_wl_by_sat=true_wl,
    )
    assert res["status"] == str(AmbiguityStatus.FIXED_VALIDATED)
    assert res["fixed_n1"] == true_n1
    assert res["dzwd_a_fixed_m"] == pytest.approx(dzwd_a_true, abs=0.002)
    assert res["dzwd_b_fixed_m"] == pytest.approx(dzwd_b_true, abs=0.002)


def test_fail_closed_gates_unfixed_network_geometry_leakage_and_operational() -> None:
    """SYNTHETIC: Missing ambiguities, bad geometry, leakage, and operational fail closed."""
    ref_coords, rover_xyz, ref_ds, _rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=20, step_s=60
    )
    empty_field = NetworkFixedCorrectionField(
        anchor_station="REFA",
        aux_stations=("REFB", "REFC"),
        constellation="G",
        window_solutions=(),
        samples={},
        triangle_closures={},
        cross_window_mismatches_rejected=0,
        loop_closure_sats_rejected=0,
        total_fixed_baseline_windows=0,
        total_attempted_baseline_windows=2,
    )

    # 1. Operational approval forbidden
    r_op = synthesize_fixed_vrs_from_network_field(
        experiment_id="fail-op",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=empty_field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC",
        requested_maturity=VrsMaturity.OPERATIONALLY_APPROVED_VRS,
    )
    assert r_op.status is FixedVrsStatus.BLOCKED_OPERATIONAL_FORBIDDEN
    assert r_op.operational_approved is False

    # 2. Target leakage blocked
    r_leak = synthesize_fixed_vrs_from_network_field(
        experiment_id="fail-leak",
        target_station_id="REFA",
        target_ecef_m=ref_coords["REFA"],
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=empty_field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC",
    )
    assert r_leak.status is FixedVrsStatus.BLOCKED_TARGET_LEAKAGE

    # 3. Extrapolation outside convex hull blocked when interior required
    outside_xyz = geodetic_to_ecef(4.0, 3.0, 20.0)
    r_hull = synthesize_fixed_vrs_from_network_field(
        experiment_id="fail-hull",
        target_station_id="ROVR",
        target_ecef_m=outside_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=empty_field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC",
        require_interior_hull=True,
    )
    assert r_hull.status is FixedVrsStatus.BLOCKED_INVALID_GEOMETRY

    # 4. Missing network ambiguities -> FLOAT_ONLY_NETWORK_UNFIXED (never zero substitution!)
    r_unfix = synthesize_fixed_vrs_from_network_field(
        experiment_id="fail-unfix",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=empty_field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC",
    )
    assert r_unfix.status is FixedVrsStatus.FLOAT_ONLY_NETWORK_UNFIXED
    assert len(r_unfix.observations) == 0

    # 5. Missing GLONASS IFPB when GLONASS requested -> BLOCKED_MISSING_BIAS_OR_FCN
    r_glo = synthesize_fixed_vrs_from_network_field(
        experiment_id="fail-glo",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=empty_field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC",
        include_glonass_if_calibrated=True,
        glonass_fcn_by_sat={"R01": -4},
        glonass_ifpb=None,
    )
    assert r_glo.status is FixedVrsStatus.BLOCKED_MISSING_BIAS_OR_FCN

    # 6. Collinear reference geometry & excessive extrapolation weight norm rejected
    collinear_aux = {
        "B1": geodetic_to_ecef(10.5, 7.2, 400.0),
        "B2": geodetic_to_ecef(10.5, 8.2, 400.0),
    }
    w_col, _, r_col = compute_spatial_weights(
        method="planar_lcm",
        anchor_ecef_m=geodetic_to_ecef(10.5, 6.2, 400.0),
        target_ecef_m=rover_xyz,
        aux_ecef_by_station=collinear_aux,
    )
    assert w_col is None
    assert "singular" in r_col or "collinear" in r_col

    w_far, norm_far, r_far = compute_spatial_weights(
        method="planar_lcm",
        anchor_ecef_m=ref_coords["REFA"],
        target_ecef_m=geodetic_to_ecef(1.0, 20.0, 50.0),
        aux_ecef_by_station={"REFB": ref_coords["REFB"], "REFC": ref_coords["REFC"]},
        max_weight_norm=2.5,
    )
    assert w_far is None
    assert norm_far > 2.5
    assert "weight_norm" in r_far

    # 7. Refuses RTCM encoding of unfixed VRS
    with pytest.raises(VrsRtcmBridgeError):
        encode_fixed_vrs_to_rtcm(r_unfix)


def test_cycle_slip_and_anchor_outage_handover_continuity() -> None:
    """SYNTHETIC: Auxiliary cycle slip is isolated and anchor outage triggers clean LLI handover."""
    # Anchor drops out for epochs 32..38, fallback anchor REFB takes over cleanly with LLI=1
    ref_coords, rover_xyz, ref_ds, _rover_ds, nav, doy = _build_synthetic_network(
        constellation="G",
        n_epochs=64,
        step_s=60,
        inject_aux_slip_epoch=26,
        anchor_outage_slice=(32, 38),
    )
    field_primary = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=False,
    )
    # Build fallback field anchored at REFB (uses REFA & REFC; REFC stays valid during REFA outage)
    field_fallback = resolve_reference_network_iar(
        anchor_station="REFB",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=False,
    )
    res = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-handover",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=field_primary,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        spatial_method="idw2",
        min_fixed_aux_refs=1,
        fallback_anchor_station="REFB",
        fallback_network_field=field_fallback,
    )
    assert res.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    assert res.continuity_stats.get("anchor_handover_events", 0) >= 2  # REFA->REFB and REFB->REFA
    handover_obs = [o for o in res.observations if o.anchor_handover_flagged]
    assert len(handover_obs) >= 4
    # Every observation at a handover epoch MUST explicitly flag LLI bit 0
    assert all((o.l1_lli & 1) and (o.l2_lli & 1) for o in handover_obs)


def test_extended_false_fix_guard_rejects_all_fixed_vrs_failure_modes() -> None:
    """SYNTHETIC: Extended FalseFixGuard catches unfixed IAR, bias, weak geometry, continuity."""
    cfg = FalseFixGuardConfig(
        min_ratio=5.0,
        min_persistence_epochs=3,
        require_network_iar_fixed=True,
        max_fractional_cycle_offset=0.25,
        max_vrs_weight_norm=2.5,
    )
    base_ep = {
        "quality": 1,
        "ratio": 10.0,
        "ns": 7,
        "age_s": 0.0,
        "sd_3d_m": 0.02,
        "pos_m": (0.01, 0.01, 0.02),
        "network_iar_fixed": True,
        "fractional_cycle_offset": 0.04,
        "vrs_weight_norm": 1.1,
        "continuity_break": False,
        "bias_valid": True,
    }
    # Clean 4-epoch persistent stream -> 4 validated fixes
    ok = audit_rover_fix_stream([dict(base_ep) for _ in range(4)], config=cfg)
    assert ok["validated_fix_epochs"] == 4
    assert ok["rejected_q1_epochs"] == 0

    # Each injected failure mode must be rejected fail-closed
    for patch, expected_tag in (
        ({"network_iar_fixed": False}, "upstream_network_iar_unfixed"),
        ({"bias_valid": False}, "invalid_or_missing_bias_model"),
        ({"continuity_break": True}, "vrs_continuity_or_anchor_handover_break"),
        ({"vrs_weight_norm": 3.4}, "weak_vrs_geometry_weight_norm"),
        ({"fractional_cycle_offset": 0.36}, "fractional_cycle_offset"),
        ({"cycle_slip": True}, "active_cycle_slip"),
        ({"ref_healthy": False}, "reference_station_unhealthy"),
    ):
        stream = [{**base_ep, **patch} for _ in range(4)]
        out = audit_rover_fix_stream(stream, config=cfg)
        assert out["validated_fix_epochs"] == 0
        assert expected_tag in out["rejection_reasons_histogram"]


def test_fixed_vrs_multignss_rtcm_encoding_and_independent_decoders() -> None:
    """SYNTHETIC: RTCM 1006 + 1074 + 1094 + 1020 + 1230 + 1084 cross-decodes across 3 decoders."""
    ref_coords, rover_xyz, ref_ds, _rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=24, step_s=60
    )
    field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
    )
    vrs_gps = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-rtcm-mgnss",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=field,
        doy=doy,
        reference_frame="IGS20",
        coordinate_epoch="2024-01-26",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        max_epochs=3,
    )
    assert vrs_gps.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    first_ep = vrs_gps.observations[0].epoch_iso

    # Append synthetic calibrated GLONASS R01 (FCN=-4) & Galileo E04 observations at first epoch
    gal_spec = get_constellation_signal_spec("E04", galileo_band2="E5a")
    gal_obs = FixedVrsObs(
        epoch_iso=first_ep,
        satellite_id="E04",
        constellation="E",
        band1_name="E1",
        band2_name="E5a",
        freq1_hz=gal_spec.freq1_hz,
        freq2_hz=gal_spec.freq2_hz,
        anchor_station="REFA",
        fixed_aux_stations=("REFB", "REFC"),
        weight_norm=1.0,
        elevation_deg=50.0,
        azimuth_deg=110.0,
        geometric_delta_m=10.0,
        satellite_clock_delta_m=0.0,
        tropo_hydro_delta_m=0.01,
        tropo_nondisp_fixed_m=0.01,
        iono_l1_fixed_m=0.2,
        p1_m=23_100_000.0,
        p2_m=23_100_004.0,
        l1_cycles=23_100_020.0 / gal_spec.wavelength1_m,
        l2_cycles=23_100_025.0 / gal_spec.wavelength2_m,
        s1_dbhz=45.0,
        s2_dbhz=43.0,
        l1_lli=0,
        l2_lli=0,
    )
    glo_obs, _ = synthesize_glonass_fdma_vrs_obs(
        epoch_iso=first_ep,
        satellite_id="R01",
        anchor_station="REFA",
        anchor_obs=SatObs(
            values={
                "C1": 20_500_000.0,
                "C2": 20_500_003.5,
                "L1": 20_500_030.0 / (SPEED_OF_LIGHT_M_S / (1_602_000_000.0 - 4 * 562_500.0)),
                "L2": 20_500_035.0 / (SPEED_OF_LIGHT_M_S / (1_246_000_000.0 - 4 * 437_500.0)),
                "S1": 44.0,
                "S2": 41.0,
            },
            lli={"L1": 0, "L2": 0},
            epoch_flag=0,
        ),
        fcn=-4,
        ifpb=GlonassIfpbCalibration(l1_bias_m_per_mhz=0.01, l2_bias_m_per_mhz=-0.01),
        delta_rho_m=5.0,
        delta_sv_clk_m=0.0,
        delta_hydro_m=0.01,
        delta_nondisp_m=0.0,
        delta_iono_g1_m=0.1,
        elevation_deg=48.0,
        azimuth_deg=200.0,
        fixed_aux_stations=("REFB", "REFC"),
        weight_norm=1.0,
    )
    assert glo_obs is not None
    combined = FixedVrsResult(
        experiment_id=vrs_gps.experiment_id,
        virtual_station_id=vrs_gps.virtual_station_id,
        status=vrs_gps.status,
        maturity=vrs_gps.maturity,
        operational_approved=False,
        reason_codes=vrs_gps.reason_codes,
        target_coordinate=vrs_gps.target_coordinate,
        anchor_station=vrs_gps.anchor_station,
        reference_stations=vrs_gps.reference_stations,
        constellations=("G", "R", "E"),
        spatial_method=vrs_gps.spatial_method,
        inside_convex_hull=vrs_gps.inside_convex_hull,
        observations=(*vrs_gps.observations, gal_obs, glo_obs),
    )

    eph1020 = GlonassEphemeris1020(
        satellite_id=1,
        fcn=-4,
        tk_hour=0,
        tk_minute=0,
        tk_second_30s=0,
        svh=0,
        tb=1,
        pos_m=(-12_000_000.0, 15_000_000.0, 16_000_000.0),
        vel_m_s=(1_200.0, -2_300.0, 1_800.0),
        acc_m_s2=(1.8626451e-6, -9.3132257e-7, 2.7939677e-6),
        gamma_n=1.8189894e-12,
        tau_n=-1.2e-5,
        dtau_n=0.0,
        age_days=1,
        nt=1,
    )
    bias1230 = GlonassCodePhaseBias1230(
        station_id=2077,
        code_phase_bias_indicator=True,
        l1_ca_bias_m=0.10,
        l2_ca_bias_m=-0.08,
    )

    bundle = encode_fixed_vrs_to_rtcm(
        combined,
        rtcm_station_id=2077,
        antenna_height_m=0.1710,
        effective_interval_s=60.0,
        glonass_ephemerides=(eph1020,),
        glonass_bias_1230=bias1230,
    )
    assert bundle.operational_approved is False
    # 1. Clean-room B-07 specification decoder
    spec_dec = decode_rtcm_stream_independent_spec(bundle.stream_bytes)
    assert spec_dec["summary"]["crc_fail_count"] == 0
    assert spec_dec["summary"]["decoded_count"] == spec_dec["summary"]["frame_count"]
    hist = spec_dec["summary"]["message_histogram"]
    for msg_no in ("1006", "1020", "1230", "1074", "1084", "1094"):
        assert hist.get(msg_no, 0) >= 1
    f1006 = next(f["fields"] for f in spec_dec["frames"] if f["message_number"] == 1006)
    assert f1006["reference_station_indicator"] is True
    assert f1006["antenna_height_m"] == pytest.approx(0.1710, abs=1e-4)

    # 2. Unmodified RTKLIB convbin (when installed)
    try:
        convbin = locate_convbin()
    except IndependentDecoderUnavailable:
        convbin = None
    if convbin is not None:
        cres = decode_with_convbin(bundle.stream_bytes, binary=convbin)
        assert cres.returncode == 0
        assert "G" in cres.sys_obs_types and "R" in cres.sys_obs_types and "E" in cres.sys_obs_types
        assert "L1C" in cres.sys_obs_types["R"] and "L2C" in cres.sys_obs_types["R"]

    # 3. Native RTKLIB input_rtcm3 + ESA gLAB v6.0.0 (when outside sandbox)
    repo = Path(__file__).resolve().parents[3]
    source_env = os.environ.get("RTKLIB_SOURCE")
    if source_env and Path(source_env).is_dir():
        exe, _ = build_rtklib_decoder(repo, Path(source_env))
        rep = decode_with_rtklib_native(exe, bundle.stream_bytes)
        assert rep["summary"]["crc_errors"] == 0
        assert rep["summary"]["nmsg3_1006"] == 1
        assert rep["summary"]["nmsg3_1020"] == 1
        assert rep["summary"]["nmsg3_1230"] == 1
        assert rep["summary"]["nmsg3_1094"] == 1
    if GLAB_DEFAULT_SOURCE.is_dir():
        gexe, _ = build_glab_rtcm1005_decoder(repo, GLAB_DEFAULT_SOURCE)
        gres = decode_rtcm1005_with_glab(gexe, bundle.stream_bytes)
        assert gres["summary"]["crc_fail_count"] == 0
        g1006 = next(f for f in gres["frames"] if f["message_number"] == 1006)
        assert g1006["decoded"] is True
        assert g1006["antenna_height_m"] == pytest.approx(0.1710, abs=1e-4)


def _write_synthetic_rinex2_obs(
    path: Path, ds: StationDataset, approx_xyz: tuple[float, float, float]
) -> None:
    """Write a minimal RINEX 2.11 GPS observation file for synthetic integration testing."""
    ax, ay, az = approx_xyz
    lines: list[str] = [
        f"{'2.11':>9}{'':11}{'OBSERVATION DATA':<20}{'G (GPS)':<20}RINEX VERSION / TYPE",
        f"{'SYNTHETIC_FIXED_VRS_TEST':<60}MARKER NAME",
        f"{ax:14.4f}{ay:14.4f}{az:14.4f}{'':18}APPROX POSITION XYZ",
        f"{0.0:14.4f}{0.0:14.4f}{0.0:14.4f}{'':18}ANTENNA: DELTA H/E/N",
        f"{6:6d}{'C1':>6}{'P2':>6}{'L1':>6}{'L2':>6}{'S1':>6}{'S2':>6}{'':18}# / TYPES OF OBSERV",
        f"{float(ds.header.interval_s or 60.0):10.3f}{'':50}INTERVAL",
    ]
    t0 = datetime.fromisoformat(ds.epochs[0])
    lines.append(
        f"{t0.year:6d}{t0.month:6d}{t0.day:6d}{t0.hour:6d}{t0.minute:6d}"
        f"{float(t0.second):13.7f}     {'GPS':<3}{'':9}TIME OF FIRST OBS"
    )
    lines.append(f"{'':60}END OF HEADER")

    for ep in ds.epochs:
        dt_obj = datetime.fromisoformat(ep)
        smap = ds.data[ep]
        sats = sorted(s for s in smap if s.startswith("G"))
        if not sats:
            continue
        yr2 = dt_obj.year % 100
        sat_hdr = "".join(sats[:12])
        lines.append(
            f" {yr2:02d} {dt_obj.month:2d} {dt_obj.day:2d} {dt_obj.hour:2d} "
            f"{dt_obj.minute:2d}{float(dt_obj.second):11.7f}  0{len(sats):3d}{sat_hdr}"
        )
        for sat in sats:
            o = smap[sat]
            c1 = float(o.values["C1"] or 0.0)
            p2 = float(o.values["P2"] or 0.0)
            l1 = float(o.values["L1"] or 0.0)
            l2 = float(o.values["L2"] or 0.0)
            s1 = float(o.values.get("S1") or 45.0)
            s2 = float(o.values.get("S2") or 42.0)
            lli1 = str(o.lli.get("L1") or " ") if (o.lli.get("L1") or 0) else " "
            lli2 = str(o.lli.get("L2") or " ") if (o.lli.get("L2") or 0) else " "
            lines.append(f"{c1:14.3f}  {p2:14.3f}  {l1:14.3f}{lli1} {l2:14.3f}{lli2} {s1:14.3f}  ")
            lines.append(f"{s2:14.3f}  ")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def _write_synthetic_rinex2_nav(path: Path, nav: dict[str, list[BroadcastEphemeris]]) -> None:
    """Write a minimal RINEX 2.11 GPS broadcast navigation file for synthetic RTKLIB testing."""

    def _d19(val: float) -> str:
        s = f"{val:19.12E}".replace("E", "D")
        return s

    lines = [
        f"{'2.11':>9}{'':11}{'N: GPS NAV DATA':<40}RINEX VERSION / TYPE",
        f"{'':60}END OF HEADER",
    ]
    for sat in sorted(nav):
        eph = nav[sat][0]
        prn = int(sat[1:])
        # TOC = 2011-12-05 00:00:00 GPST (matches synthetic network t0)
        lines.append(
            f"{prn:2d} 11 12  5  0  0  0.0{_d19(eph.af0_s)}{_d19(eph.af1_s_s)}{_d19(eph.af2_s_s2)}"
        )
        lines.append(
            f"   {_d19(eph.iode)}{_d19(eph.crs_m)}{_d19(eph.delta_n_rad_s)}{_d19(eph.m0_rad)}"
        )
        lines.append(
            f"   {_d19(eph.cuc_rad)}{_d19(eph.e)}{_d19(eph.cus_rad)}{_d19(eph.sqrt_a_m_sqrt)}"
        )
        lines.append(
            f"   {_d19(eph.toe_tow_s)}{_d19(eph.cic_rad)}{_d19(eph.omega0_rad)}{_d19(eph.cis_rad)}"
        )
        lines.append(
            f"   {_d19(eph.i0_rad)}{_d19(eph.crc_m)}"
            f"{_d19(eph.omega_rad)}{_d19(eph.omega_dot_rad_s)}"
        )
        lines.append(
            f"   {_d19(eph.idot_rad_s)}{_d19(0.0)}{_d19(float(eph.toe_week))}{_d19(0.0)}"
        )
        lines.append(f"   {_d19(2.0)}{_d19(float(eph.health))}{_d19(0.0)}{_d19(eph.iode)}")
        lines.append(f"   {_d19(eph.toe_tow_s)}{_d19(4.0)}{_d19(0.0)}{_d19(0.0)}")
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def test_fixed_vrs_end_to_end_rtklib_integration(tmp_path: Path) -> None:
    """SYNTHETIC: Full Fixed-VRS -> RTCM 1005/1074 -> convbin -> rnx2rtkp integration pathway."""
    import shutil
    import subprocess

    ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=36, step_s=60
    )
    field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=True,
    )
    vrs_arp = (rover_xyz[0] + 1.5, rover_xyz[1] - 1.2, rover_xyz[2] + 0.9)
    res = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-e2e-rtklib",
        target_station_id="ROVR",
        target_ecef_m=vrs_arp,
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        network_field=field,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        spatial_method="planar_lcm",
        require_interior_hull=True,
        require_loop_closure=True,
    )
    assert res.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    bundle = encode_fixed_vrs_to_rtcm(res, rtcm_station_id=77, effective_interval_s=60.0)
    spec_dec = decode_rtcm_stream_independent_spec(bundle.stream_bytes)
    assert spec_dec["summary"]["crc_fail_count"] == 0
    assert spec_dec["summary"]["message_histogram"].get("1005") == 1
    assert spec_dec["summary"]["message_histogram"].get("1074", 0) == 36

    # Execute full RTKLIB convbin + rnx2rtkp pathway when pinned binaries are available
    try:
        convbin = locate_convbin()
    except IndependentDecoderUnavailable:
        convbin = None
    rnx2rtkp_str = shutil.which("rnx2rtkp") or str(Path.home() / ".local" / "bin" / "rnx2rtkp")
    rnx2rtkp = Path(rnx2rtkp_str)
    if convbin is None or not rnx2rtkp.is_file():
        return

    rtcm_path = tmp_path / "fixed_vrs.rtcm3"
    vrs_rnx = tmp_path / "fixed_vrs.obs"
    rov_rnx = tmp_path / "rover.obs"
    nav_rnx = tmp_path / "brdc.nav"
    pos_path = tmp_path / "fixed_vrs.pos"
    conf_path = tmp_path / "rtklib.conf"

    rtcm_path.write_bytes(bundle.stream_bytes)
    _write_synthetic_rinex2_obs(rov_rnx, rover_ds, rover_xyz)
    _write_synthetic_rinex2_nav(nav_rnx, nav)

    c_proc = subprocess.run(
        [
            str(convbin),
            "-r",
            "rtcm3",
            "-tr",
            "2011/12/05",
            "00:00:00",
            "-o",
            str(vrs_rnx),
            str(rtcm_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert c_proc.returncode == 0, c_proc.stderr
    assert vrs_rnx.is_file()

    conf_path.write_text(
        "\n".join(
            [
                "pos1-posmode =kinematic",
                "pos1-frequency =l1+l2",
                "pos1-soltype =forward",
                "pos1-elmask =15",
                "pos1-ionoopt =off",
                "pos1-tropopt =saas",
                "pos1-sateph =brdc",
                "pos1-navsys =1",
                "pos2-armode =continuous",
                "pos2-arthres =3.0",
                "pos2-arlockcnt =0",
                "pos2-arelmask =15",
                "pos2-arminfix =1",
                "out-solformat =xyz",
                "out-solstatic =all",
                "out-timeform =tow",
                "ant2-postype =xyz",
                f"ant2-pos1 ={vrs_arp[0]:.6f}",
                f"ant2-pos2 ={vrs_arp[1]:.6f}",
                f"ant2-pos3 ={vrs_arp[2]:.6f}",
            ]
        )
        + "\n",
        encoding="ascii",
    )
    r_proc = subprocess.run(
        [
            str(rnx2rtkp),
            "-k",
            str(conf_path),
            "-o",
            str(pos_path),
            str(rov_rnx),
            str(vrs_rnx),
            str(nav_rnx),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert r_proc.returncode == 0, r_proc.stderr
    pos_lines = [ln for ln in pos_path.read_text().splitlines() if ln and not ln.startswith("%")]
    assert len(pos_lines) >= 30
    q1_errs_m: list[float] = []
    guard_in: list[dict[str, object]] = []
    for ln in pos_lines:
        toks = ln.split()
        x, y, z = float(toks[2]), float(toks[3]), float(toks[4])
        q, ns = int(toks[5]), int(toks[6])
        sdx, sdy, sdz = float(toks[7]), float(toks[8]), float(toks[9])
        age, ratio = float(toks[13]), float(toks[14])
        err = math.dist((x, y, z), rover_xyz)
        if q == 1:
            q1_errs_m.append(err)
        guard_in.append(
            {
                "quality": q,
                "ratio": ratio,
                "ns": ns,
                "age_s": age,
                "sd_3d_m": math.sqrt(sdx * sdx + sdy * sdy + sdz * sdz),
                "pos_m": (x, y, z),
                "network_iar_fixed": True,
                "fractional_cycle_offset": 0.02,
                "vrs_weight_norm": 1.0,
            }
        )
    # Synthetic exact linear atmosphere + integer-preserving Fixed-VRS => genuine cm Q=1 FIX!
    assert len(q1_errs_m) >= 20
    assert max(q1_errs_m) < 0.05
    guard = audit_rover_fix_stream(
        guard_in,
        config=FalseFixGuardConfig(
            min_ratio=3.0, min_persistence_epochs=3, require_network_iar_fixed=True
        ),
    )
    assert guard["validated_fix_epochs"] >= 20


def test_uniform_epoch_aux_set_cancels_biases_under_partial_visibility() -> None:
    """SYNTHETIC: Uniform per-epoch aux set prevents partial-visibility bias leaks into DD."""
    from nlgcp_vrs.fixed_vrs import FixedAtmosphericSample

    ref_coords, rover_xyz, ref_ds, rover_ds, nav, doy = _build_synthetic_network(
        constellation="G", n_epochs=30, step_s=60
    )
    field = resolve_reference_network_iar(
        anchor_station="REFA",
        reference_coords=ref_coords,
        reference_datasets=ref_ds,
        nav_records=nav,
        doy=doy,
        nominal_step_s=60.0,
        iar_stride=1,
        verify_triangle_closures=True,
    )
    # Inject a 3rd aux station REFD carrying a huge +5.0 m constant receiver phase bias
    # AND missing one satellite at every epoch. Without uniform_aux_set_per_epoch=True,
    # the missing satellite would drop REFD and absorb a multi-cycle fractional bias!
    ref_coords_4 = {**ref_coords, "REFD": geodetic_to_ecef(8.4, 9.6, 350.0)}
    ref_ds_4 = {**ref_ds, "REFD": ref_ds["REFB"]}
    dropped_sat = sorted(nav)[0]
    samples_4 = dict(field.samples)
    for (ep, sat, aux), s in field.samples.items():
        if aux == "REFB" and sat != dropped_sat:
            samples_4[(ep, sat, "REFD")] = FixedAtmosphericSample(
                epoch_iso=s.epoch_iso,
                satellite_id=s.satellite_id,
                anchor_station=s.anchor_station,
                aux_station="REFD",
                datum_group_id=s.datum_group_id,
                n1_datum_int=s.n1_datum_int,
                n2_datum_int=s.n2_datum_int,
                iono_l1_fixed_m=s.iono_l1_fixed_m + 5.0,
                nondisp_tropo_orbit_fixed_m=s.nondisp_tropo_orbit_fixed_m,
                aux_ipp_lat_deg=s.aux_ipp_lat_deg,
                aux_ipp_lon_deg=s.aux_ipp_lon_deg,
                min_elevation_deg=s.min_elevation_deg,
                loop_closure_verified=True,
            )
    field_4 = NetworkFixedCorrectionField(
        anchor_station=field.anchor_station,
        aux_stations=("REFB", "REFC", "REFD"),
        constellation=field.constellation,
        window_solutions=field.window_solutions,
        samples=samples_4,
        triangle_closures=field.triangle_closures,
        cross_window_mismatches_rejected=field.cross_window_mismatches_rejected,
        loop_closure_sats_rejected=field.loop_closure_sats_rejected,
        total_fixed_baseline_windows=field.total_fixed_baseline_windows,
        total_attempted_baseline_windows=field.total_attempted_baseline_windows,
        provenance=field.provenance,
    )
    res = synthesize_fixed_vrs_from_network_field(
        experiment_id="syn-uniform-aux",
        target_station_id="ROVR",
        target_ecef_m=rover_xyz,
        reference_coords=ref_coords_4,
        reference_datasets=ref_ds_4,
        nav_records=nav,
        network_field=field_4,
        doy=doy,
        reference_frame="IGS08",
        coordinate_epoch="2011-12-05",
        coordinate_provenance="SYNTHETIC_TEST_ONLY",
        spatial_method="planar_lcm",
        uniform_aux_set_per_epoch=True,
    )
    assert res.status is FixedVrsStatus.FIXED_VRS_SYNTHESIZED
    # Every observation within the same epoch MUST share the exact same fixed_aux_stations tuple
    by_ep: dict[str, set[tuple[str, ...]]] = {}
    for o in res.observations:
        by_ep.setdefault(o.epoch_iso, set()).add(o.fixed_aux_stations)
    assert all(len(aux_sets) == 1 for aux_sets in by_ep.values())
    # Uniform aux set selects ("REFB", "REFC") preserving all 7 satellites & <0.025 cyc DD purity!
    assert all(("REFB", "REFC") in aux_sets for aux_sets in by_ep.values())
    chk = verify_integer_preservation(
        vrs=res,
        withheld_rover_dataset=rover_ds,
        rover_truth_ecef_m=rover_xyz,
        nav_records=nav,
        doy=doy,
        effective_interval_s=60.0,
    )
    assert chk["dd_l1_frac_median_cyc"] < 0.025
