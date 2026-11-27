"""Integer-Preserving Fixed-VRS Synthesis Engine (Research Validation Only).

Implements scientifically defensible Network-IAR-derived Virtual Reference Station
(VRS) synthesis that preserves exact double-difference carrier-phase integer
ambiguity relationships without relying on per-arc median subtraction or noisy
code-to-phase float leveling.

Core mathematical pipeline (Wübbena et al. 1996; Vollath et al. 2000; Landau et al.
2002; Wanninger 2002; Odijk 2002):

1. **Reference-Network Double-Difference IAR (Strictly Rover-Independent):**
   - Resolves exact integer DD wide-lane (``N_WL``) and two-ZWD ionosphere-free
     narrow-lane (``N_1``) ambiguities via LAMBDA ILS + PAR on reference baselines
     ``anchor -> aux_r`` (and cross-baselines for exact triangle loop closure
     ``N_AB + N_BC - N_AC == 0``).
   - Maintains a continuous single-difference integer ambiguity datum
     ``(N_tilde_1, N_tilde_2) in Z^2`` anchored ONCE per slip-free datum group via
     exact integer initialization ``(N1_init, N2_init) in Z^2``, eliminating pivot-
     switch discontinuities and verifying cross-window integer consistency.
2. **Ambiguity-Fixed Atmospheric Decomposition (Code-Free, DCB-Free, Median-Free):**
   - Dispersive L1 slant ionosphere:
     ``I1_fixed = (Phi_tilde_1 - Phi_tilde_2) / (gamma - 1)``
     (clock-free, geometry-free, troposphere-free, zero code noise, zero DCB).
   - Non-dispersive residual troposphere + broadcast orbit:
     ``dT_fixed = (alpha_1 * Phi_tilde_1 - alpha_2 * Phi_tilde_2) - c * ddt_rx_hat``
     (ionosphere-free; common epoch clock cancels identically in rover DD).
3. **Constrained Spatial Interpolation with Continuity Signaling:**
   - Supports constrained weighted planar Linear Combination Model (``planar_lcm``),
     ``ipp_idw2``, and ``idw2`` strictly over validated fixed auxiliary references.
   - Enforces fail-closed geometry/weight-norm guards (``sum(|w_k|) <= max_weight_norm``)
     and flags ``LLI |= 1`` explicitly whenever a topology transition or anchor
     handover induces a dispersive step exceeding ``max_gf_step_m``.
4. **Multi-GNSS Constellation Separation & Fail-Closed Gates:**
   - GPS (``G``, CDMA L1/L2) and Galileo (``E``, CDMA E1/E5a or E1/E5b) maintain
     strictly separate per-constellation DD pivots and physical frequencies.
   - GLONASS (``R``, FDMA) requires explicit per-slot FCN ``k in [-7, +6]`` AND
     explicit receiver inter-frequency phase-bias calibration (``ifpb_calibrated``);
     missing either fails closed to ``FLOAT_ONLY`` / excluded from fixed synthesis.
5. **Mandatory Operational Safety Controls:**
   - ``operational_approved = False`` ALWAYS; ``OPERATIONAL_APPROVED`` requests are
     strictly blocked.
   - Operational Phase 6 ``BEST = ZERO`` and Phase 7 ``VRS_GEOMETRY_ONLY`` remain
     untouched. All outputs are ``RESEARCH_VALIDATION`` / experimental only.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from statistics import fmean, median
from typing import Any

from nlgcp_atmospheric_model.constants import (
    EARTH_GM_M3_S2,
    EARTH_ROT_RATE_RAD_S,
    GPS_L1_HZ,
    GPS_L2_HZ,
    SPEED_OF_LIGHT_M_S,
)
from nlgcp_atmospheric_model.dataset_audit import convex_hull_2d, point_in_convex_hull_2d
from nlgcp_atmospheric_model.ionosphere_estimation import slm_mapping_and_ipp
from nlgcp_atmospheric_model.observations import SatObs, StationDataset
from nlgcp_atmospheric_model.satellite_geometry import (
    BroadcastEphemeris,
    broadcast_position,
    elevation_azimuth_deg,
    gps_datetime_to_tow,
    select_ephemeris,
)
from nlgcp_atmospheric_model.spatial import baseline_length_m, ecef_to_local_enu
from nlgcp_atmospheric_model.troposphere import (
    ecef_to_geodetic,
    niell_hydrostatic_mapping,
    niell_wet_mapping,
)
from nlgcp_atmospheric_model.troposphere_estimation import unb3m_zenith_delays
from nlgcp_rtcm_generation.handoff import CorrectionStreamArtifact
from nlgcp_rtcm_generation.messages import (
    FINE_PSEUDORANGE_LIMIT_M,
    GlonassCodePhaseBias1230,
    GlonassEphemeris1020,
    Msm4Cell,
    Msm4Message,
    MsmSystem,
    ReferenceStation1005,
    ReferenceStation1006,
)
from nlgcp_rtcm_generation.models import (
    GeneratedCorrectionFrame,
    GenerationStatus,
    OutputClassification,
)
from nlgcp_rtcm_generation.provenance import fingerprint
from nlgcp_rtcm_replay.framing import encode_payload_frame

from nlgcp_vrs.experimental_vrs import (
    VrsCoordinateRecord,
    VrsMaturity,
    validate_vrs_coordinate,
)
from nlgcp_vrs.network_iar import (
    AmbiguityStatus,
    _solve_linear_system,
    check_network_loop_closure,
    resolve_dd_widelane,
    solve_if_narrowlane_two_zwd,
)
from nlgcp_vrs.rtcm_bridge import (
    GPS_SIGNAL_1C,
    GPS_SIGNAL_2P,
    MAX_FINE_PHASE_REBASE_M,
    IntegerArcOffset,
    VrsRtcmBridgeError,
)

FIXED_VRS_VERSION = "nlgcp-fixed-vrs-v1.0"
FIXED_VRS_WATERMARK = (
    "EXPERIMENTAL INTEGER-PRESERVING FIXED-VRS RESEARCH OUTPUT — NOT OPERATIONALLY APPROVED"
)
# IS-GPS-200 Table 20-IV relativistic clock correction constant F = -2 * sqrt(mu) / c^2
_RELATIVISTIC_F_S_SQRT_M = -4.442807633e-10
_WEEK_S = 604_800.0
_HALF_WEEK_S = 302_400.0
_MAX_CODE_SPREAD_M = FINE_PSEUDORANGE_LIMIT_M - 30.0

GALILEO_E1_HZ = 1_575_420_000.0
GALILEO_E5A_HZ = 1_176_450_000.0
GALILEO_E5B_HZ = 1_207_140_000.0
GLONASS_L1_BASE_HZ = 1_602_000_000.0
GLONASS_L1_STEP_HZ = 562_500.0
GLONASS_L2_BASE_HZ = 1_246_000_000.0
GLONASS_L2_STEP_HZ = 437_500.0

GALILEO_SIGNAL_1C = 2  # Galileo E1 C
GALILEO_SIGNAL_5Q = 23  # Galileo E5a Q
GALILEO_SIGNAL_7Q = 15  # Galileo E5b Q
GLONASS_SIGNAL_1C = 2  # GLONASS L1 C/A
GLONASS_SIGNAL_2C = 8  # GLONASS L2 C/A


class FixedVrsStatus(StrEnum):
    """Explicit fail-closed outcome states for integer-preserving Fixed-VRS synthesis."""

    FIXED_VRS_SYNTHESIZED = "FIXED_VRS_SYNTHESIZED"
    FLOAT_ONLY_NETWORK_UNFIXED = "FLOAT_ONLY_NETWORK_UNFIXED"
    BLOCKED_INVALID_GEOMETRY = "BLOCKED_INVALID_GEOMETRY"
    BLOCKED_MISSING_OBSERVATIONS = "BLOCKED_MISSING_OBSERVATIONS"
    BLOCKED_MISSING_BIAS_OR_FCN = "BLOCKED_MISSING_BIAS_OR_FCN"
    BLOCKED_TARGET_LEAKAGE = "BLOCKED_TARGET_LEAKAGE"
    BLOCKED_OPERATIONAL_FORBIDDEN = "BLOCKED_OPERATIONAL_FORBIDDEN"


@dataclass(frozen=True, slots=True)
class ConstellationSignalSpec:
    """Explicit per-constellation (and per-FCN for GLONASS) physical signal parameters."""

    constellation: str  # "G" | "E" | "R"
    band1_name: str
    band2_name: str
    freq1_hz: float
    freq2_hz: float
    cdma_dd_integer_exact: bool
    glonass_fcn: int | None = None

    @property
    def wavelength1_m(self) -> float:
        return SPEED_OF_LIGHT_M_S / self.freq1_hz

    @property
    def wavelength2_m(self) -> float:
        return SPEED_OF_LIGHT_M_S / self.freq2_hz

    @property
    def gamma(self) -> float:
        return (self.freq1_hz / self.freq2_hz) ** 2

    @property
    def alpha1(self) -> float:
        f1_sq = self.freq1_hz**2
        f2_sq = self.freq2_hz**2
        return f1_sq / (f1_sq - f2_sq)

    @property
    def alpha2(self) -> float:
        f1_sq = self.freq1_hz**2
        f2_sq = self.freq2_hz**2
        return f2_sq / (f1_sq - f2_sq)

    @property
    def wavelength_wl_m(self) -> float:
        return SPEED_OF_LIGHT_M_S / (self.freq1_hz - self.freq2_hz)

    @property
    def wavelength_nl_m(self) -> float:
        return SPEED_OF_LIGHT_M_S / (self.freq1_hz + self.freq2_hz)


def get_constellation_signal_spec(
    satellite_id: str,
    *,
    galileo_band2: str = "E5a",
    glonass_fcn: int | None = None,
) -> ConstellationSignalSpec:
    """Return physical frequencies and ambiguity-structure metadata for a satellite.

    Fails closed (raises ``ValueError``) for unsupported constellations or GLONASS
    without a valid FDMA Frequency Channel Number ``k in [-7, +6]``.
    """
    if not satellite_id or len(satellite_id) < 2:
        raise ValueError(f"invalid satellite_id: {satellite_id!r}")
    sys_code = satellite_id[0]
    if sys_code == "G":
        return ConstellationSignalSpec(
            constellation="G",
            band1_name="L1",
            band2_name="L2",
            freq1_hz=GPS_L1_HZ,
            freq2_hz=GPS_L2_HZ,
            cdma_dd_integer_exact=True,
        )
    if sys_code == "E":
        if galileo_band2 == "E5a":
            return ConstellationSignalSpec(
                constellation="E",
                band1_name="E1",
                band2_name="E5a",
                freq1_hz=GALILEO_E1_HZ,
                freq2_hz=GALILEO_E5A_HZ,
                cdma_dd_integer_exact=True,
            )
        if galileo_band2 == "E5b":
            return ConstellationSignalSpec(
                constellation="E",
                band1_name="E1",
                band2_name="E5b",
                freq1_hz=GALILEO_E1_HZ,
                freq2_hz=GALILEO_E5B_HZ,
                cdma_dd_integer_exact=True,
            )
        raise ValueError(f"unsupported Galileo secondary band: {galileo_band2!r}")
    if sys_code == "R":
        if glonass_fcn is None or not (-7 <= glonass_fcn <= 6):
            raise ValueError(
                f"GLONASS FDMA satellite {satellite_id} requires valid FCN in [-7, +6], "
                f"got {glonass_fcn!r}"
            )
        return ConstellationSignalSpec(
            constellation="R",
            band1_name="G1",
            band2_name="G2",
            freq1_hz=GLONASS_L1_BASE_HZ + glonass_fcn * GLONASS_L1_STEP_HZ,
            freq2_hz=GLONASS_L2_BASE_HZ + glonass_fcn * GLONASS_L2_STEP_HZ,
            cdma_dd_integer_exact=False,
            glonass_fcn=glonass_fcn,
        )
    raise ValueError(f"unsupported GNSS constellation for fixed VRS: {satellite_id!r}")


@dataclass(frozen=True, slots=True)
class GlonassIfpbCalibration:
    """Explicit receiver inter-frequency phase bias calibration for GLONASS FDMA."""

    l1_bias_m_per_mhz: float
    l2_bias_m_per_mhz: float
    code_l1_bias_m_per_mhz: float = 0.0
    code_l2_bias_m_per_mhz: float = 0.0
    source_provenance: str = "UNSPECIFIED"

    def phase_ifpb_m(self, fcn_k: int, band: int) -> float:
        """Return calibrated linear IFPB (m) relative to channel k=0."""
        if band == 1:
            df_mhz = (fcn_k * GLONASS_L1_STEP_HZ) * 1.0e-6
            return self.l1_bias_m_per_mhz * df_mhz
        if band == 2:
            df_mhz = (fcn_k * GLONASS_L2_STEP_HZ) * 1.0e-6
            return self.l2_bias_m_per_mhz * df_mhz
        raise ValueError(f"band must be 1 or 2, got {band}")

    def code_ifpb_m(self, fcn_k: int, band: int) -> float:
        if band == 1:
            df_mhz = (fcn_k * GLONASS_L1_STEP_HZ) * 1.0e-6
            return self.code_l1_bias_m_per_mhz * df_mhz
        if band == 2:
            df_mhz = (fcn_k * GLONASS_L2_STEP_HZ) * 1.0e-6
            return self.code_l2_bias_m_per_mhz * df_mhz
        raise ValueError(f"band must be 1 or 2, got {band}")


def melbourne_wubbena_cycles(
    *,
    l1_cycles: float,
    l2_cycles: float,
    p1_m: float,
    p2_m: float,
    spec: ConstellationSignalSpec,
) -> float:
    """Constellation-general Melbourne-Wübbena wide-lane observable in WL cycles."""
    l_wl_m = spec.wavelength_wl_m * (l1_cycles - l2_cycles)
    p_nl_m = (spec.freq1_hz * p1_m + spec.freq2_hz * p2_m) / (spec.freq1_hz + spec.freq2_hz)
    return (l_wl_m - p_nl_m) / spec.wavelength_wl_m


def _broadcast_sv_clock_with_relativity_s(
    eph: BroadcastEphemeris, week: int, t_tx: float
) -> float:
    """IS-GPS-200 satellite clock offset (s) including Keplerian relativistic term."""
    dt_clk = t_tx - eph.toc_tow_s + (week - eph.toc_week) * _WEEK_S
    if dt_clk > _HALF_WEEK_S:
        dt_clk -= _WEEK_S
    elif dt_clk < -_HALF_WEEK_S:
        dt_clk += _WEEK_S

    tk = t_tx - eph.toe_tow_s + (week - eph.toe_week) * _WEEK_S
    if tk > _HALF_WEEK_S:
        tk -= _WEEK_S
    elif tk < -_HALF_WEEK_S:
        tk += _WEEK_S
    a_m = eph.sqrt_a_m_sqrt**2
    n0 = math.sqrt(EARTH_GM_M3_S2 / (a_m**3))
    mk = eph.m0_rad + (n0 + eph.delta_n_rad_s) * tk
    ek = mk
    for _ in range(8):
        ek_next = mk + eph.e * math.sin(ek)
        if abs(ek_next - ek) < 1.0e-13:
            ek = ek_next
            break
        ek = ek_next
    dt_rel = _RELATIVISTIC_F_S_SQRT_M * eph.e * eph.sqrt_a_m_sqrt * math.sin(ek)
    return eph.af0_s + eph.af1_s_s * dt_clk + eph.af2_s_s2 * (dt_clk**2) + dt_rel


def _sagnac_range_and_azel(
    eph: BroadcastEphemeris,
    week: int,
    t_tx: float,
    rx_ecef: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Compute Sagnac-rotated geometric range (m) and (el_deg, az_deg) at transmit time."""
    sat_pos = broadcast_position(eph, week, t_tx)
    rng = math.dist(rx_ecef, sat_pos)
    for _ in range(2):
        angle = EARTH_ROT_RATE_RAD_S * (rng / SPEED_OF_LIGHT_M_S)
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        sx = cos_a * sat_pos[0] + sin_a * sat_pos[1]
        sy = -sin_a * sat_pos[0] + cos_a * sat_pos[1]
        sz = sat_pos[2]
        rng = math.dist(rx_ecef, (sx, sy, sz))
    angle = EARTH_ROT_RATE_RAD_S * (rng / SPEED_OF_LIGHT_M_S)
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    sx = cos_a * sat_pos[0] + sin_a * sat_pos[1]
    sy = -sin_a * sat_pos[0] + cos_a * sat_pos[1]
    sz = sat_pos[2]
    el_deg, az_deg = elevation_azimuth_deg(rx_ecef, (sx, sy, sz))
    return rng, el_deg, az_deg


@dataclass(frozen=True, slots=True)
class ExactVrsGeometry:
    """Receiver-clock-consistent geometric and relativistic clock translation (anchor -> target)."""

    range_anchor_m: float
    range_target_m: float
    delta_rho_m: float
    delta_sv_clk_m: float
    anchor_el_deg: float
    anchor_az_deg: float
    target_el_deg: float
    target_az_deg: float


def _station_range_clk_azel(
    *,
    eph: BroadcastEphemeris,
    week: int,
    tow_rx: float,
    station_ecef_m: tuple[float, float, float],
    station_pr_m: float,
) -> tuple[float, float, float, float]:
    """Compute physical-station range (m), sv clock (m), el (deg), az (deg) at station t_tx.

    Matches RTKLIB ``satposs()`` + ``geodist()``: uses THAT station's own observed
    pseudorange ``station_pr_m`` so non-zero inter-station receiver clock offsets
    (``dt_B - dt_A``) do not inject satellite-velocity range-rate errors into DD residuals.
    """
    t_tx = tow_rx - station_pr_m / SPEED_OF_LIGHT_M_S
    dts = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx)
    t_tx = tow_rx - station_pr_m / SPEED_OF_LIGHT_M_S - dts
    dts = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx)
    rng, el_deg, az_deg = _sagnac_range_and_azel(eph, week, t_tx, station_ecef_m)
    return rng, SPEED_OF_LIGHT_M_S * dts, el_deg, az_deg


def compute_exact_vrs_geometry(
    *,
    eph: BroadcastEphemeris,
    week: int,
    tow_rx: float,
    anchor_ecef_m: tuple[float, float, float],
    target_ecef_m: tuple[float, float, float],
    anchor_pr_m: float,
) -> ExactVrsGeometry:
    """Compute exact light-time + Sagnac + relativistic clock translation matching RTKLIB.

    Matches ``research/vrs_generator/native/geometry.c`` and RTKLIB ``satposs()``:
    uses anchor pseudorange ``anchor_pr_m`` (preserving anchor receiver clock offset
    ``dt_rx`` in signal transmit time ``t_tx``) and iterates target transmit time at the
    identical reception epoch ``tow_rx``.
    """
    # Anchor transmit time consistent with RTKLIB satposs(): t_tx = t_rx - P/c - dts
    t_tx_a = tow_rx - anchor_pr_m / SPEED_OF_LIGHT_M_S
    dts_a = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx_a)
    t_tx_a = tow_rx - anchor_pr_m / SPEED_OF_LIGHT_M_S - dts_a
    dts_a = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx_a)
    rng_a, el_a, az_a = _sagnac_range_and_azel(eph, week, t_tx_a, anchor_ecef_m)

    # Target transmit time fixed-point iteration at same reception epoch tow_rx
    rng_v, el_v, az_v = _sagnac_range_and_azel(eph, week, t_tx_a, target_ecef_m)
    dts_v = dts_a
    for _ in range(8):
        prev_v = rng_v
        p_v = anchor_pr_m + (rng_v - rng_a) - SPEED_OF_LIGHT_M_S * (dts_v - dts_a)
        t_tx_v = tow_rx - p_v / SPEED_OF_LIGHT_M_S
        dts_v = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx_v)
        t_tx_v = tow_rx - p_v / SPEED_OF_LIGHT_M_S - dts_v
        dts_v = _broadcast_sv_clock_with_relativity_s(eph, week, t_tx_v)
        rng_v, el_v, az_v = _sagnac_range_and_azel(eph, week, t_tx_v, target_ecef_m)
        if abs(rng_v - prev_v) < 1.0e-6:
            break

    return ExactVrsGeometry(
        range_anchor_m=rng_a,
        range_target_m=rng_v,
        delta_rho_m=rng_v - rng_a,
        delta_sv_clk_m=-SPEED_OF_LIGHT_M_S * (dts_v - dts_a),
        anchor_el_deg=el_a,
        anchor_az_deg=az_a,
        target_el_deg=el_v,
        target_az_deg=az_v,
    )


def _extract_dual_freq_obs(
    obs: SatObs,
    spec: ConstellationSignalSpec,
) -> tuple[float, float, float, float, int, int, float | None, float | None] | None:
    """Extract (p1, p2, l1, l2, l1_lli, l2_lli, s1, s2) for GPS/Galileo/GLONASS."""
    if spec.constellation == "G":
        p1 = obs.values.get("C1") if obs.values.get("C1") is not None else obs.values.get("P1")
        p2 = obs.values.get("P2") if obs.values.get("P2") is not None else obs.values.get("C2")
        l1 = obs.values.get("L1")
        l2 = obs.values.get("L2")
        l1_lli = obs.lli.get("L1") or 0
        l2_lli = obs.lli.get("L2") or 0
        s1 = obs.values.get("S1")
        s2 = obs.values.get("S2")
    elif spec.constellation == "E":
        p1 = obs.values.get("C1") if obs.values.get("C1") is not None else obs.values.get("C1C")
        l1 = obs.values.get("L1") if obs.values.get("L1") is not None else obs.values.get("L1C")
        l1_lli = (obs.lli.get("L1") if "L1" in obs.lli else obs.lli.get("L1C")) or 0
        s1 = obs.values.get("S1") if obs.values.get("S1") is not None else obs.values.get("S1C")
        if spec.band2_name == "E5a":
            p2 = (
                obs.values.get("C5") if obs.values.get("C5") is not None else obs.values.get("C5Q")
            )
            l2 = (
                obs.values.get("L5") if obs.values.get("L5") is not None else obs.values.get("L5Q")
            )
            l2_lli = (obs.lli.get("L5") if "L5" in obs.lli else obs.lli.get("L5Q")) or 0
            s2 = (
                obs.values.get("S5") if obs.values.get("S5") is not None else obs.values.get("S5Q")
            )
        else:
            p2 = (
                obs.values.get("C7") if obs.values.get("C7") is not None else obs.values.get("C7Q")
            )
            l2 = (
                obs.values.get("L7") if obs.values.get("L7") is not None else obs.values.get("L7Q")
            )
            l2_lli = (obs.lli.get("L7") if "L7" in obs.lli else obs.lli.get("L7Q")) or 0
            s2 = (
                obs.values.get("S7") if obs.values.get("S7") is not None else obs.values.get("S7Q")
            )
    else:  # GLONASS R
        p1 = obs.values.get("C1") if obs.values.get("C1") is not None else obs.values.get("P1")
        p2 = obs.values.get("C2") if obs.values.get("C2") is not None else obs.values.get("P2")
        l1 = obs.values.get("L1")
        l2 = obs.values.get("L2")
        l1_lli = obs.lli.get("L1") or 0
        l2_lli = obs.lli.get("L2") or 0
        s1 = obs.values.get("S1")
        s2 = obs.values.get("S2")

    if p1 is None or p2 is None or l1 is None or l2 is None:
        return None
    if p1 <= 0.0 or p2 <= 0.0:
        return None
    if not all(math.isfinite(v) for v in (p1, p2, l1, l2)):
        return None
    if (l1_lli & 2) or (l2_lli & 2):
        return None
    return float(p1), float(p2), float(l1), float(l2), int(l1_lli), int(l2_lli), s1, s2


@dataclass(frozen=True, slots=True)
class NetworkBaselineWindowSolution:
    """Validated integer-ambiguity solution for one reference baseline in one UTC window."""

    baseline_id: str
    anchor_station: str
    aux_station: str
    window_idx: int
    ref_sat: str
    status: AmbiguityStatus
    fixed_wl: dict[str, int]
    fixed_n1: dict[str, int]
    fixed_n2: dict[str, int]
    dzwd_anchor_m: float
    dzwd_aux_m: float
    postfix_if_rms_m: float | None
    ratio: float
    bootstrapped_success_rate: float
    loop_closure_checked: bool = False
    loop_closure_passed: bool = False


@dataclass(frozen=True, slots=True)
class FixedAtmosphericSample:
    """Ambiguity-fixed dispersive & non-dispersive correction for one (ep, sat, aux_ref)."""

    epoch_iso: str
    satellite_id: str
    anchor_station: str
    aux_station: str
    datum_group_id: int
    n1_datum_int: int
    n2_datum_int: int
    iono_l1_fixed_m: float
    nondisp_tropo_orbit_fixed_m: float
    aux_ipp_lat_deg: float
    aux_ipp_lon_deg: float
    min_elevation_deg: float
    loop_closure_verified: bool


@dataclass(frozen=True, slots=True)
class NetworkFixedCorrectionField:
    """Complete reference-only network IAR solution & ambiguity-fixed atmospheric field."""

    anchor_station: str
    aux_stations: tuple[str, ...]
    constellation: str
    window_solutions: tuple[NetworkBaselineWindowSolution, ...]
    samples: dict[tuple[str, str, str], FixedAtmosphericSample]
    triangle_closures: dict[str, dict[str, Any]]
    cross_window_mismatches_rejected: int
    loop_closure_sats_rejected: int
    total_fixed_baseline_windows: int
    total_attempted_baseline_windows: int
    provenance: dict[str, Any] = field(default_factory=dict)

    def summary_dict(self) -> dict[str, Any]:
        return {
            "anchor_station": self.anchor_station,
            "aux_stations": list(self.aux_stations),
            "constellation": self.constellation,
            "total_fixed_baseline_windows": self.total_fixed_baseline_windows,
            "total_attempted_baseline_windows": self.total_attempted_baseline_windows,
            "fixed_sample_count": len(self.samples),
            "cross_window_mismatches_rejected": self.cross_window_mismatches_rejected,
            "loop_closure_sats_rejected": self.loop_closure_sats_rejected,
            "triangle_closures": self.triangle_closures,
            "provenance": dict(self.provenance),
        }


def _segment_pair_arcs(
    *,
    epochs: Sequence[str],
    ds_a: StationDataset,
    ds_b: StationDataset,
    spec: ConstellationSignalSpec,
    nominal_step_s: float = 30.0,
    gf_slip_threshold_m: float = 0.25,
) -> dict[tuple[str, str], int]:
    """Assign slip-free continuous pair-arc IDs ``(epoch, sat) -> pair_arc_id``."""
    arc_ids: dict[tuple[str, str], int] = {}
    cur_arc: dict[str, int] = defaultdict(int)
    prev_state: dict[str, tuple[float, float]] = {}

    for ep in epochs:
        t_s = datetime.fromisoformat(ep).timestamp()
        ma = ds_a.data.get(ep, {})
        mb = ds_b.data.get(ep, {})
        for sat in sorted(set(ma) & set(mb)):
            if not sat.startswith(spec.constellation):
                continue
            oa, ob = ma[sat], mb[sat]
            if oa.epoch_flag != 0 or ob.epoch_flag != 0:
                prev_state.pop(sat, None)
                continue
            ex_a = _extract_dual_freq_obs(oa, spec)
            ex_b = _extract_dual_freq_obs(ob, spec)
            if ex_a is None or ex_b is None:
                prev_state.pop(sat, None)
                continue
            _, _, l1a, l2a, lli1a, lli2a, _, _ = ex_a
            _, _, l1b, l2b, lli1b, lli2b, _, _ = ex_b
            sd_gf = (l1b - l1a) * spec.wavelength1_m - (l2b - l2a) * spec.wavelength2_m
            lli_slip = bool((lli1a & 1) or (lli2a & 1) or (lli1b & 1) or (lli2b & 1))
            prev = prev_state.get(sat)
            if prev is None:
                cur_arc[sat] += 1
            else:
                pt, pgf = prev
                dt = t_s - pt
                if (
                    dt <= 0.0
                    or dt > 1.5 * nominal_step_s + 1.0e-6
                    or lli_slip
                    or abs(sd_gf - pgf) > gf_slip_threshold_m
                ):
                    cur_arc[sat] += 1
            arc_ids[(ep, sat)] = cur_arc[sat]
            prev_state[sat] = (t_s, sd_gf)
    return arc_ids


def _solve_baseline_windows(
    *,
    sta_a: str,
    sta_b: str,
    ds_a: StationDataset,
    ds_b: StationDataset,
    coord_a: tuple[float, float, float],
    coord_b: tuple[float, float, float],
    nav_records: Mapping[str, Sequence[BroadcastEphemeris]],
    doy: int,
    spec: ConstellationSignalSpec,
    window_hours: int = 2,
    min_elevation_deg: float = 15.0,
    ratio_threshold: float = 3.0,
    min_success_rate: float = 0.995,
    max_postfix_rms_m: float = 0.025,
    min_par_sats: int = 4,
    nominal_step_s: float = 30.0,
    iar_stride: int = 2,
) -> tuple[
    list[NetworkBaselineWindowSolution],
    dict[tuple[str, str], int],
    dict[tuple[str, str], dict[str, float]],
    int,
]:
    """Run two-ZWD network DD IAR across UTC windows on a single reference baseline."""
    common_ep = sorted(set(ds_a.epochs) & set(ds_b.epochs))
    pair_arcs = _segment_pair_arcs(
        epochs=common_ep,
        ds_a=ds_a,
        ds_b=ds_b,
        spec=spec,
        nominal_step_s=nominal_step_s,
    )
    unb_a = unb3m_zenith_delays(coord_a, doy, station_id=sta_a)
    unb_b = unb3m_zenith_delays(coord_b, doy, station_id=sta_b)
    lat_a, _, h_a = ecef_to_geodetic(coord_a)
    lat_b, _, h_b = ecef_to_geodetic(coord_b)

    # Precompute per-epoch physical single differences at full cadence for later synthesis
    # while running LAMBDA on iar_stride subsampled epochs for fast, identical statistics.
    ep_cache: dict[tuple[str, str], dict[str, float]] = {}
    windows: dict[int, list[str]] = defaultdict(list)

    for ep in common_ep:
        hr = int(ep[11:13])
        w_idx = hr // window_hours
        windows[w_idx].append(ep)

    solutions: list[NetworkBaselineWindowSolution] = []
    attempted = 0
    step = max(1, iar_stride)

    for w_idx, w_epochs in sorted(windows.items()):
        # Build geometry & observable cache for every epoch in this window
        sub_epochs = w_epochs[::step]
        ep_rows: list[dict[str, dict[str, float]]] = []
        sat_el_sum: dict[str, float] = {}
        sat_ep_cnt: dict[str, int] = {}

        for ep in w_epochs:
            dt_obj = datetime.fromisoformat(ep)
            week, tow = gps_datetime_to_tow(dt_obj)
            ma = ds_a.data.get(ep, {})
            mb = ds_b.data.get(ep, {})
            for sat in sorted(set(ma) & set(mb)):
                if (ep, sat) not in pair_arcs:
                    continue
                ex_a = _extract_dual_freq_obs(ma[sat], spec)
                ex_b = _extract_dual_freq_obs(mb[sat], spec)
                if ex_a is None or ex_b is None:
                    continue
                p1a, p2a, l1a, l2a, _, _, _, _ = ex_a
                p1b, p2b, l1b, l2b, _, _, _, _ = ex_b
                eph = select_ephemeris(list(nav_records.get(sat, ())), week, tow)
                if eph is None:
                    continue
                rng_a, clk_a_m, el_a, _az_a = _station_range_clk_azel(
                    eph=eph, week=week, tow_rx=tow, station_ecef_m=coord_a, station_pr_m=p1a
                )
                rng_b, clk_b_m, el_b, az_b = _station_range_clk_azel(
                    eph=eph, week=week, tow_rx=tow, station_ecef_m=coord_b, station_pr_m=p1b
                )
                if min(el_a, el_b) < min_elevation_deg:
                    continue
                mha = niell_hydrostatic_mapping(el_a, lat_a, max(0.0, h_a), doy)
                mwa = niell_wet_mapping(el_a, lat_a)
                mhb = niell_hydrostatic_mapping(el_b, lat_b, max(0.0, h_b), doy)
                mwb = niell_wet_mapping(el_b, lat_b)
                d_hydro = mhb * unb_b.zhd_m - mha * unb_a.zhd_m
                d_wet_ap = mwb * unb_b.zwd_m - mwa * unb_a.zwd_m
                mw_a = melbourne_wubbena_cycles(
                    l1_cycles=l1a, l2_cycles=l2a, p1_m=p1a, p2_m=p2a, spec=spec
                )
                mw_b = melbourne_wubbena_cycles(
                    l1_cycles=l1b, l2_cycles=l2b, p1_m=p1b, p2_m=p2b, spec=spec
                )
                sd_l1_m = (l1b - l1a) * spec.wavelength1_m
                sd_l2_m = (l2b - l2a) * spec.wavelength2_m
                sd_if_m = spec.alpha1 * sd_l1_m - spec.alpha2 * sd_l2_m
                sd_geom = (rng_b - rng_a) - (clk_b_m - clk_a_m)
                ep_cache[(ep, sat)] = {
                    "l1_diff_cyc": l1b - l1a,
                    "l2_diff_cyc": l2b - l2a,
                    "p1_diff_m": p1b - p1a,
                    "p2_diff_m": p2b - p2a,
                    "sd_mw_cyc": mw_b - mw_a,
                    "sd_geom_m": sd_geom,
                    "d_hydro_m": d_hydro,
                    "d_wet_ap_m": d_wet_ap,
                    "sd_if_resid_m": sd_if_m - sd_geom - d_hydro - d_wet_ap,
                    "mwa": mwa,
                    "mwb": mwb,
                    "unb_zwd_a": unb_a.zwd_m,
                    "unb_zwd_b": unb_b.zwd_m,
                    "el_b": el_b,
                    "az_b": az_b,
                    "min_el": min(el_a, el_b),
                    "pair_arc": float(pair_arcs[(ep, sat)]),
                }

        for ep in sub_epochs:
            row: dict[str, dict[str, float]] = {}
            for sat in sorted(set(ds_a.data.get(ep, {})) & set(ds_b.data.get(ep, {}))):
                rec = ep_cache.get((ep, sat))
                if rec is not None:
                    row[sat] = rec
                    sat_el_sum[sat] = sat_el_sum.get(sat, 0.0) + rec["min_el"]
                    sat_ep_cnt[sat] = sat_ep_cnt.get(sat, 0) + 1
            ep_rows.append(row)

        min_ref_ep = max(12, len(sub_epochs) // 2)
        eligible_refs = [s for s, c in sat_ep_cnt.items() if c >= min_ref_ep]
        if len(eligible_refs) < min_par_sats:
            continue
        # Prefer a reference satellite that stays on ONE continuous pair_arc in this window
        ref_sat = max(eligible_refs, key=lambda s: sat_el_sum[s])
        ref_arcs = Counter(
            int(rmap[ref_sat]["pair_arc"]) for rmap in ep_rows if ref_sat in rmap
        )
        dom_ref_arc = ref_arcs.most_common(1)[0][0]

        wl_fixed_map: dict[str, int] = {}
        clean_if: list[dict[str, tuple[float, float, float, float]]] = [
            {} for _ in range(len(ep_rows))
        ]
        other_sats = sorted(s for s in sat_ep_cnt if s != ref_sat and sat_ep_cnt[s] >= 12)
        for sat in other_sats:
            # Keep only the dominant slip-free pair_arc for (ref_sat, sat) in this window
            sat_arcs = Counter(
                int(rmap[sat]["pair_arc"])
                for rmap in ep_rows
                if ref_sat in rmap
                and sat in rmap
                and int(rmap[ref_sat]["pair_arc"]) == dom_ref_arc
            )
            if not sat_arcs:
                continue
            dom_sat_arc = sat_arcs.most_common(1)[0][0]
            mws: list[float] = []
            wts: list[float] = []
            ifs: list[tuple[int, float, float, float, float]] = []
            prev_if: float | None = None
            slipped = False
            for idx, rmap in enumerate(ep_rows):
                if ref_sat not in rmap or sat not in rmap:
                    continue
                dr, ds = rmap[ref_sat], rmap[sat]
                if int(dr["pair_arc"]) != dom_ref_arc or int(ds["pair_arc"]) != dom_sat_arc:
                    continue
                dd_if = ds["sd_if_resid_m"] - dr["sd_if_resid_m"]
                if prev_if is not None and abs(dd_if - prev_if) > 0.25:
                    slipped = True
                    break
                prev_if = dd_if
                w_el = math.sin(math.radians(min(ds["min_el"], dr["min_el"]))) ** 2
                mws.append(ds["sd_mw_cyc"] - dr["sd_mw_cyc"])
                wts.append(w_el)
                ifs.append((idx, dd_if, ds["mwa"] - dr["mwa"], ds["mwb"] - dr["mwb"], w_el))
            if slipped or len(mws) < 12:
                continue
            wres = resolve_dd_widelane(
                ref_sat=ref_sat,
                sat=sat,
                dd_mw_cycles=mws,
                weights=wts,
                min_epochs=12,
                max_frac_cycles=0.20,
                max_sigma_cycles=0.15,
                min_prob=0.999,
            )
            if wres.fixed:
                wl_fixed_map[sat] = wres.nearest_int
                for ei, dd_if, dmwa, dmwb, w_el in ifs:
                    clean_if[ei][sat] = (dd_if, dmwa, dmwb, w_el)

        if len(wl_fixed_map) < min_par_sats:
            continue
        attempted += 1
        nl_res = solve_if_narrowlane_two_zwd(
            sat_ids=sorted(wl_fixed_map),
            epoch_obs=clean_if,
            fixed_wl_by_sat=wl_fixed_map,
            freq1_hz=spec.freq1_hz,
            freq2_hz=spec.freq2_hz,
            prior_zwd_sigma_m=0.20,
            phase_if_sigma_m=0.015,
            ratio_threshold=ratio_threshold,
            min_success_rate=min_success_rate,
            max_postfix_rms_m=max_postfix_rms_m,
            min_par_sats=min_par_sats,
        )
        status = AmbiguityStatus(nl_res["status"])
        fixed_n1 = dict(nl_res.get("fixed_n1", {}))
        fixed_n2 = {s: fixed_n1[s] - wl_fixed_map[s] for s in fixed_n1}
        solutions.append(
            NetworkBaselineWindowSolution(
                baseline_id=f"{sta_a}->{sta_b}",
                anchor_station=sta_a,
                aux_station=sta_b,
                window_idx=w_idx,
                ref_sat=ref_sat,
                status=status,
                fixed_wl={s: wl_fixed_map[s] for s in fixed_n1},
                fixed_n1=fixed_n1,
                fixed_n2=fixed_n2,
                dzwd_anchor_m=float(nl_res.get("dzwd_a_fixed_m", 0.0)),
                dzwd_aux_m=float(nl_res.get("dzwd_b_fixed_m", 0.0)),
                postfix_if_rms_m=(
                    float(nl_res["postfix_if_rms_m"])
                    if nl_res.get("postfix_if_rms_m") is not None
                    else None
                ),
                ratio=float(nl_res.get("ratio", 0.0)),
                bootstrapped_success_rate=float(nl_res.get("bootstrapped_success_rate", 0.0)),
            )
        )
    return solutions, pair_arcs, ep_cache, attempted


def resolve_reference_network_iar(
    *,
    anchor_station: str,
    reference_coords: Mapping[str, tuple[float, float, float]],
    reference_datasets: Mapping[str, StationDataset],
    nav_records: Mapping[str, Sequence[BroadcastEphemeris]],
    doy: int,
    constellation: str = "G",
    galileo_band2: str = "E5a",
    window_hours: int = 2,
    min_elevation_deg: float = 15.0,
    ratio_threshold: float = 3.0,
    min_success_rate: float = 0.995,
    max_postfix_rms_m: float = 0.025,
    min_par_sats: int = 4,
    nominal_step_s: float = 30.0,
    iar_stride: int = 2,
    verify_triangle_closures: bool = True,
    max_cross_baseline_km: float = 650.0,
) -> NetworkFixedCorrectionField:
    """Resolve reference-only network DD IAR and build ambiguity-fixed atmospheric field.

    Strictly operates on reference stations only (never accepts a rover dataset).
    Maintains a continuous integer single-difference datum per baseline across
    windows with cross-window consistency and triangle loop-closure verification.
    """
    if constellation == "R":
        raise ValueError(
            "GLONASS FDMA network DD IAR cannot use CDMA double-difference solver; "
            "requires explicit FCN + calibrated IFPB workflow"
        )
    spec = get_constellation_signal_spec(
        f"{constellation}01", galileo_band2=galileo_band2
    )
    if anchor_station not in reference_coords or anchor_station not in reference_datasets:
        raise ValueError(f"anchor_station {anchor_station!r} missing from reference inputs")

    aux_stations = tuple(sorted(s for s in reference_coords if s != anchor_station))
    sol_by_aux: dict[str, list[NetworkBaselineWindowSolution]] = {}
    cache_by_aux: dict[str, dict[tuple[str, str], dict[str, float]]] = {}
    arcs_by_aux: dict[str, dict[tuple[str, str], int]] = {}
    total_attempted = 0
    total_fixed = 0

    for aux in aux_stations:
        sols, parcs, ecache, att = _solve_baseline_windows(
            sta_a=anchor_station,
            sta_b=aux,
            ds_a=reference_datasets[anchor_station],
            ds_b=reference_datasets[aux],
            coord_a=reference_coords[anchor_station],
            coord_b=reference_coords[aux],
            nav_records=nav_records,
            doy=doy,
            spec=spec,
            window_hours=window_hours,
            min_elevation_deg=min_elevation_deg,
            ratio_threshold=ratio_threshold,
            min_success_rate=min_success_rate,
            max_postfix_rms_m=max_postfix_rms_m,
            min_par_sats=min_par_sats,
            nominal_step_s=nominal_step_s,
            iar_stride=iar_stride,
        )
        sol_by_aux[aux] = sols
        arcs_by_aux[aux] = parcs
        cache_by_aux[aux] = ecache
        total_attempted += att
        total_fixed += sum(
            1
            for s in sols
            if s.status
            in (AmbiguityStatus.FIXED_VALIDATED, AmbiguityStatus.PARTIAL_FIXED_VALIDATED)
        )

    # Independent cross-baseline triangle loop-closure verification: N_ar1 + N_r1r2 - N_ar2 == 0
    triangle_closures: dict[str, dict[str, Any]] = {}
    rejected_by_closure: dict[tuple[str, int], set[str]] = defaultdict(set)
    verified_by_closure: dict[tuple[str, int], set[str]] = defaultdict(set)
    loop_sats_rejected = 0

    if verify_triangle_closures and len(aux_stations) >= 2:
        fixed_aux_win: dict[tuple[str, int], NetworkBaselineWindowSolution] = {}
        for aux, sols in sol_by_aux.items():
            for sol in sols:
                if sol.status in (
                    AmbiguityStatus.FIXED_VALIDATED,
                    AmbiguityStatus.PARTIAL_FIXED_VALIDATED,
                ):
                    fixed_aux_win[(aux, sol.window_idx)] = sol

        for i in range(len(aux_stations)):
            for j in range(i + 1, len(aux_stations)):
                r1, r2 = aux_stations[i], aux_stations[j]
                if (
                    baseline_length_m(reference_coords[r1], reference_coords[r2]) / 1000.0
                    > max_cross_baseline_km
                ):
                    continue
                shared_wins = sorted(
                    {w for (a, w) in fixed_aux_win if a == r1}
                    & {w for (a, w) in fixed_aux_win if a == r2}
                )
                if not shared_wins:
                    continue
                cross_sols, _, _, _ = _solve_baseline_windows(
                    sta_a=r1,
                    sta_b=r2,
                    ds_a=reference_datasets[r1],
                    ds_b=reference_datasets[r2],
                    coord_a=reference_coords[r1],
                    coord_b=reference_coords[r2],
                    nav_records=nav_records,
                    doy=doy,
                    spec=spec,
                    window_hours=window_hours,
                    min_elevation_deg=min_elevation_deg,
                    ratio_threshold=ratio_threshold,
                    min_success_rate=min_success_rate,
                    max_postfix_rms_m=max_postfix_rms_m,
                    min_par_sats=min_par_sats,
                    nominal_step_s=nominal_step_s,
                    iar_stride=iar_stride,
                )
                cross_map = {
                    s.window_idx: s
                    for s in cross_sols
                    if s.status
                    in (AmbiguityStatus.FIXED_VALIDATED, AmbiguityStatus.PARTIAL_FIXED_VALIDATED)
                }
                tri_name = f"{anchor_station}-{r1}-{r2}"
                w_checked = 0
                w_passed = 0
                sat_total = 0
                sat_zero = 0
                for w_idx in shared_wins:
                    if w_idx not in cross_map:
                        continue
                    s_ab = fixed_aux_win[(r1, w_idx)]
                    s_bc = cross_map[w_idx]
                    s_ac = fixed_aux_win[(r2, w_idx)]
                    e_ab = {**s_ab.fixed_n1, s_ab.ref_sat: 0}
                    e_bc = {**s_bc.fixed_n1, s_bc.ref_sat: 0}
                    e_ac = {**s_ac.fixed_n1, s_ac.ref_sat: 0}
                    common = sorted(set(e_ab) & set(e_bc) & set(e_ac))
                    if len(common) < 2:
                        continue
                    piv = common[0]
                    chk = check_network_loop_closure(
                        {s: e_ab[s] - e_ab[piv] for s in common[1:]},
                        {s: e_bc[s] - e_bc[piv] for s in common[1:]},
                        {s: e_ac[s] - e_ac[piv] for s in common[1:]},
                    )
                    w_checked += 1
                    sat_total += chk["common_satellites"]
                    sat_zero += chk["common_satellites"] - len(chk["nonzero_closures"])
                    if chk["passed"]:
                        w_passed += 1
                        verified_by_closure[(r1, w_idx)].update(common)
                        verified_by_closure[(r2, w_idx)].update(common)
                    else:
                        bad_sats = set(chk["nonzero_closures"])
                        rejected_by_closure[(r1, w_idx)].update(bad_sats)
                        rejected_by_closure[(r2, w_idx)].update(bad_sats)
                        loop_sats_rejected += len(bad_sats)
                if w_checked > 0:
                    triangle_closures[tri_name] = {
                        "nl_windows_checked": w_checked,
                        "nl_windows_passed": w_passed,
                        "nl_sat_closures_total": sat_total,
                        "nl_sat_closures_zero": sat_zero,
                    }

    # Build continuous integer single-difference datum & ambiguity-fixed atmospheric field
    samples: dict[tuple[str, str, str], FixedAtmosphericSample] = {}
    all_window_sols: list[NetworkBaselineWindowSolution] = []
    cross_win_mismatches = 0

    for aux in aux_stations:
        ecache = cache_by_aux[aux]
        common_ep = sorted(
            set(reference_datasets[anchor_station].epochs) & set(reference_datasets[aux].epochs)
        )
        epochs_by_win: dict[int, list[str]] = defaultdict(list)
        for ep in common_ep:
            epochs_by_win[int(ep[11:13]) // window_hours].append(ep)

        # Continuous integer datum per (sat, pair_arc) -> (datum_group_id, N1_tilde, N2_tilde)
        locked_datum: dict[tuple[str, int], tuple[int, int, int]] = {}
        # Single satellite-independent, epoch-independent constant offset per datum group (m)
        # that removes the arbitrary integer-init mismatch (off1*lam1 - off2*lam2)/(gamma-1)
        # while preserving all double differences and epoch-to-epoch continuity identically.
        group_iono_offset_m: dict[int, float] = {}
        datum_group = 0

        for sol in sorted(sol_by_aux[aux], key=lambda s: s.window_idx):
            all_window_sols.append(sol)
            if sol.status not in (
                AmbiguityStatus.FIXED_VALIDATED,
                AmbiguityStatus.PARTIAL_FIXED_VALIDATED,
            ):
                continue
            w_eps = epochs_by_win.get(sol.window_idx, [])
            if not w_eps:
                continue

            bad_closure = rejected_by_closure.get((aux, sol.window_idx), set())
            good_closure = verified_by_closure.get((aux, sol.window_idx), set())
            cand_sats = [sol.ref_sat, *sorted(sol.fixed_n1)]
            dd_n1 = {sol.ref_sat: 0, **sol.fixed_n1}
            dd_n2 = {sol.ref_sat: 0, **sol.fixed_n2}

            # Identify dominant continuous pair_arc per candidate satellite in this window
            dom_arc_by_sat: dict[str, int] = {}
            for sat in cand_sats:
                if sat in bad_closure:
                    continue
                cnt = Counter(
                    int(ecache[(ep, sat)]["pair_arc"]) for ep in w_eps if (ep, sat) in ecache
                )
                if cnt:
                    dom_arc_by_sat[sat] = cnt.most_common(1)[0][0]

            if sol.ref_sat not in dom_arc_by_sat:
                continue

            # Anchor window integers to an existing locked datum on the same slip-free pair_arc
            link_sat: str | None = None
            for sat in sorted(dom_arc_by_sat):
                if (sat, dom_arc_by_sat[sat]) in locked_datum:
                    link_sat = sat
                    break

            if link_sat is not None:
                cur_group, ref_n1_tilde, ref_n2_tilde = locked_datum[
                    (link_sat, dom_arc_by_sat[link_sat])
                ]
                off1 = ref_n1_tilde - dd_n1[link_sat]
                off2 = ref_n2_tilde - dd_n2[link_sat]
            else:
                # Start new continuous datum group; anchor ONCE via exact integer N1/N2 init
                datum_group += 1
                cur_group = datum_group
                init_p1_l1: list[float] = []
                init_p2_l2: list[float] = []
                ref_recs: list[dict[str, float]] = []
                for ep in w_eps:
                    rec = ecache.get((ep, sol.ref_sat))
                    if rec is not None and int(rec["pair_arc"]) == dom_arc_by_sat[sol.ref_sat]:
                        init_p1_l1.append(
                            rec["l1_diff_cyc"] - rec["p1_diff_m"] / spec.wavelength1_m
                        )
                        init_p2_l2.append(
                            rec["l2_diff_cyc"] - rec["p2_diff_m"] / spec.wavelength2_m
                        )
                        ref_recs.append(rec)
                if not init_p1_l1:
                    continue
                # Exact integer initialization in Z^2 (eliminates 10^6-cycle SD offset without
                # introducing any fractional cycle or time-varying drift!)
                off1 = int(round(median(init_p1_l1)))
                off2 = int(round(median(init_p2_l2)))
                # Compute ONE satellite-independent, epoch-independent constant offset (m)
                # for this datum group so iono_l1_fixed reflects physical dI1 without a
                # multi-metre (off1*lam1 - off2*lam2)/(gamma-1) init artifact.
                init_iono_diffs: list[float] = []
                for rec in ref_recs:
                    p1_ph = (
                        (rec["l1_diff_cyc"] - off1) * spec.wavelength1_m
                        - rec["sd_geom_m"]
                        - rec["d_hydro_m"]
                    )
                    p2_ph = (
                        (rec["l2_diff_cyc"] - off2) * spec.wavelength2_m
                        - rec["sd_geom_m"]
                        - rec["d_hydro_m"]
                    )
                    iono_ph = (p1_ph - p2_ph) / (spec.gamma - 1.0)
                    iono_cd = (rec["p2_diff_m"] - rec["p1_diff_m"]) / (spec.gamma - 1.0)
                    init_iono_diffs.append(iono_ph - iono_cd)
                group_iono_offset_m[cur_group] = median(init_iono_diffs) if init_iono_diffs else 0.0

            # Verify cross-window integer consistency for every continuing locked satellite
            win_locked: dict[str, tuple[int, int, int]] = {}
            for sat, d_arc in dom_arc_by_sat.items():
                cand_n1 = dd_n1[sat] + off1
                cand_n2 = dd_n2[sat] + off2
                prev_lock = locked_datum.get((sat, d_arc))
                if prev_lock is not None:
                    pg, pn1, pn2 = prev_lock
                    if pg == cur_group and (pn1 != cand_n1 or pn2 != cand_n2):
                        cross_win_mismatches += 1
                        continue
                locked_datum[(sat, d_arc)] = (cur_group, cand_n1, cand_n2)
                win_locked[sat] = (d_arc, cand_n1, cand_n2)

            if len(win_locked) < 2:
                continue

            # Emit exact ambiguity-fixed dispersive & non-dispersive corrections per epoch
            aux_xyz = reference_coords[aux]
            grp_iono_bias = group_iono_offset_m.get(cur_group, 0.0)
            for ep in w_eps:
                ep_fixed_raw: list[tuple[str, dict[str, float], int, int, float, float]] = []
                for sat, (d_arc, n1_t, n2_t) in win_locked.items():
                    rec = ecache.get((ep, sat))
                    if rec is None or int(rec["pair_arc"]) != d_arc:
                        continue
                    phi1_m = (
                        (rec["l1_diff_cyc"] - n1_t) * spec.wavelength1_m
                        - rec["sd_geom_m"]
                        - rec["d_hydro_m"]
                    )
                    phi2_m = (
                        (rec["l2_diff_cyc"] - n2_t) * spec.wavelength2_m
                        - rec["sd_geom_m"]
                        - rec["d_hydro_m"]
                    )
                    # Clock-free, geometry-free, code-free, DCB-free L1 slant ionosphere:
                    # Phi1 - Phi2 = (-I1) - (-gamma * I1) = (gamma - 1) * I1
                    # Subtracting the single group-constant grp_iono_bias cancels identically
                    # in every double difference and epoch difference.
                    iono_l1_m = (phi1_m - phi2_m) / (spec.gamma - 1.0) - grp_iono_bias
                    # Ionosphere-free non-dispersive: c*ddt_rx + dT_wet + dOrbit
                    phi_if_m = spec.alpha1 * phi1_m - spec.alpha2 * phi2_m
                    ep_fixed_raw.append((sat, rec, n1_t, n2_t, iono_l1_m, phi_if_m))

                if len(ep_fixed_raw) < 2:
                    continue

                # Estimate epoch-common receiver clock + IF datum using fixed two-ZWD model
                w_sum = 0.0
                clk_sum = 0.0
                for _sat, rec, _n1, _n2, _iono, phi_if_m in ep_fixed_raw:
                    w = math.sin(math.radians(rec["min_el"])) ** 2
                    t_wet_model = (
                        rec["mwb"] * (rec["unb_zwd_b"] + sol.dzwd_aux_m)
                        - rec["mwa"] * (rec["unb_zwd_a"] + sol.dzwd_anchor_m)
                    )
                    w_sum += w
                    clk_sum += w * (phi_if_m - t_wet_model)
                clk_est_m = clk_sum / max(1.0e-12, w_sum)

                for sat, rec, n1_t, n2_t, iono_l1_m, phi_if_m in ep_fixed_raw:
                    nondisp_m = phi_if_m - clk_est_m
                    _, ilat, ilon = slm_mapping_and_ipp(aux_xyz, rec["el_b"], rec["az_b"])
                    samples[(ep, sat, aux)] = FixedAtmosphericSample(
                        epoch_iso=ep,
                        satellite_id=sat,
                        anchor_station=anchor_station,
                        aux_station=aux,
                        datum_group_id=cur_group,
                        n1_datum_int=n1_t,
                        n2_datum_int=n2_t,
                        iono_l1_fixed_m=iono_l1_m,
                        nondisp_tropo_orbit_fixed_m=nondisp_m,
                        aux_ipp_lat_deg=ilat,
                        aux_ipp_lon_deg=ilon,
                        min_elevation_deg=rec["min_el"],
                        loop_closure_verified=sat in good_closure,
                    )

    return NetworkFixedCorrectionField(
        anchor_station=anchor_station,
        aux_stations=aux_stations,
        constellation=constellation,
        window_solutions=tuple(all_window_sols),
        samples=samples,
        triangle_closures=triangle_closures,
        cross_window_mismatches_rejected=cross_win_mismatches,
        loop_closure_sats_rejected=loop_sats_rejected,
        total_fixed_baseline_windows=total_fixed,
        total_attempted_baseline_windows=total_attempted,
        provenance={
            "algorithm_version": FIXED_VRS_VERSION,
            "window_hours": window_hours,
            "ratio_threshold": ratio_threshold,
            "min_success_rate": min_success_rate,
            "max_postfix_rms_m": max_postfix_rms_m,
            "verify_triangle_closures": verify_triangle_closures,
        },
    )


def _great_circle_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r_km = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r_km * math.asin(min(1.0, math.sqrt(max(0.0, a))))


def compute_spatial_weights(
    *,
    method: str,
    anchor_ecef_m: tuple[float, float, float],
    target_ecef_m: tuple[float, float, float],
    aux_ecef_by_station: Mapping[str, tuple[float, float, float]],
    target_ipp: tuple[float, float] | None = None,
    aux_ipp_by_station: Mapping[str, tuple[float, float]] | None = None,
    anchor_ipp: tuple[float, float] | None = None,
    max_weight_norm: float = 2.5,
) -> tuple[dict[str, float] | None, float, str]:
    """Compute anchor-relative spatial weights ``w_k`` for fixed auxiliary stations.

    For any linear atmospheric field ``f(x) = f(x_a) + g . (x - x_a)``:
    - ``planar_lcm`` solves minimum-weighted-norm ``sum_k w_k (x_k - x_a) = x_v - x_a``
      (exact barycentric planar interpolation for K=2 non-collinear aux stations, and
      inverse-distance-weighted exact planar LCM for K>=3), rejecting ill-conditioned
      or over-extrapolated geometry when ``sum(|w_k|) > max_weight_norm``.
    - ``idw2`` / ``ipp_idw2`` include the anchor at delta=0 so weights stay strictly in
      ``[0, 1]`` with ``sum(w_k) <= 1``.
    """
    aux_list = sorted(aux_ecef_by_station)
    if not aux_list:
        return None, math.inf, "no_fixed_auxiliary_stations"

    if method == "planar_lcm":
        if len(aux_list) < 2:
            return None, math.inf, "planar_lcm_requires_at_least_2_fixed_aux"
        # Local ENU displacements relative to anchor (in km for numerical conditioning)
        de_v, dn_v, _ = ecef_to_local_enu(target_ecef_m, anchor_ecef_m)
        tv = (de_v / 1000.0, dn_v / 1000.0)
        vecs: list[tuple[float, float]] = []
        prior_q: list[float] = []
        for st in aux_list:
            de, dn, _ = ecef_to_local_enu(aux_ecef_by_station[st], anchor_ecef_m)
            vx, vy = de / 1000.0, dn / 1000.0
            vecs.append((vx, vy))
            # Weight closer stations to target higher in minimum-norm underdetermined K>=3 solve
            d_tv = max(10.0, math.hypot(vx - tv[0], vy - tv[1]))
            prior_q.append(1.0 / (d_tv * d_tv))

        # Solve A Q A^T lam = tv where A is 2 x K matrix of [vx_k; vy_k], w = Q A^T lam
        m00 = sum(q * vx * vx for q, (vx, _vy) in zip(prior_q, vecs, strict=True))
        m01 = sum(q * vx * vy for q, (vx, vy) in zip(prior_q, vecs, strict=True))
        m11 = sum(q * vy * vy for q, (_vx, vy) in zip(prior_q, vecs, strict=True))
        det = m00 * m11 - m01 * m01
        trace = m00 + m11
        if trace <= 1.0e-12 or det <= 1.0e-6 * (trace * trace):
            return None, math.inf, "collinear_or_singular_fixed_reference_geometry"
        lam0, lam1 = _solve_linear_system([[m00, m01], [m01, m11]], [tv[0], tv[1]])
        weights = {
            st: prior_q[i] * (vecs[i][0] * lam0 + vecs[i][1] * lam1)
            for i, st in enumerate(aux_list)
        }
        w_norm = sum(abs(w) for w in weights.values())
        if not math.isfinite(w_norm) or w_norm > max_weight_norm:
            return (
                None,
                w_norm,
                f"weight_norm_exceeds_stability_limit({w_norm:.2f}>{max_weight_norm})",
            )
        return weights, w_norm, "OK"

    if method == "idw2":
        d_anc = baseline_length_m(anchor_ecef_m, target_ecef_m)
        if d_anc <= 1.0e-6:
            return {st: 0.0 for st in aux_list}, 0.0, "OK"
        d_aux = [baseline_length_m(aux_ecef_by_station[st], target_ecef_m) for st in aux_list]
        min_d = min(d_anc, *d_aux)
        if min_d <= 1.0e-6:
            weights = {
                st: (1.0 if d == min_d else 0.0) for st, d in zip(aux_list, d_aux, strict=True)
            }
            return weights, sum(abs(w) for w in weights.values()), "OK"
        w_anc = (min_d / d_anc) ** 2.0
        w_aux_raw = [(min_d / d) ** 2.0 for d in d_aux]
        denom = w_anc + sum(w_aux_raw)
        weights = {st: wa / denom for st, wa in zip(aux_list, w_aux_raw, strict=True)}
        return weights, sum(abs(w) for w in weights.values()), "OK"

    if method == "ipp_idw2":
        if target_ipp is None or anchor_ipp is None or aux_ipp_by_station is None:
            return None, math.inf, "missing_ipp_coordinates"
        usable = [st for st in aux_list if st in aux_ipp_by_station]
        if not usable:
            return None, math.inf, "no_aux_ipp_coordinates"
        d_anc = _great_circle_km(target_ipp[0], target_ipp[1], anchor_ipp[0], anchor_ipp[1])
        d_aux = [
            _great_circle_km(
                target_ipp[0], target_ipp[1], aux_ipp_by_station[st][0], aux_ipp_by_station[st][1]
            )
            for st in usable
        ]
        min_d = min(d_anc, *d_aux)
        if min_d <= 1.0e-9:
            weights = {
                st: (1.0 if d == min_d else 0.0) for st, d in zip(usable, d_aux, strict=True)
            }
            return weights, sum(abs(w) for w in weights.values()), "OK"
        w_anc = (min_d / d_anc) ** 2.0
        w_aux_raw = [(min_d / d) ** 2.0 for d in d_aux]
        denom = w_anc + sum(w_aux_raw)
        weights = {st: wa / denom for st, wa in zip(usable, w_aux_raw, strict=True)}
        return weights, sum(abs(w) for w in weights.values()), "OK"

    raise ValueError(f"unsupported fixed-VRS spatial method: {method!r}")


@dataclass(frozen=True, slots=True)
class FixedVrsObs:
    """One dual-frequency integer-preserving VRS observation at the virtual location."""

    epoch_iso: str
    satellite_id: str
    constellation: str
    band1_name: str
    band2_name: str
    freq1_hz: float
    freq2_hz: float
    anchor_station: str
    fixed_aux_stations: tuple[str, ...]
    weight_norm: float
    elevation_deg: float
    azimuth_deg: float
    geometric_delta_m: float
    satellite_clock_delta_m: float
    tropo_hydro_delta_m: float
    tropo_nondisp_fixed_m: float
    iono_l1_fixed_m: float
    p1_m: float
    p2_m: float
    l1_cycles: float
    l2_cycles: float
    s1_dbhz: float | None
    s2_dbhz: float | None
    l1_lli: int
    l2_lli: int
    ambiguity_policy: str = "NETWORK_IAR_FIXED_INTEGER_PRESERVING"
    continuity_slip_flagged: bool = False
    anchor_handover_flagged: bool = False
    loop_closure_verified: bool = False
    glonass_fcn: int | None = None


@dataclass(frozen=True, slots=True)
class FixedVrsResult:
    """Complete outcome of an integer-preserving Fixed-VRS synthesis run."""

    experiment_id: str
    virtual_station_id: str
    status: FixedVrsStatus
    maturity: VrsMaturity
    operational_approved: bool
    reason_codes: tuple[str, ...]
    target_coordinate: VrsCoordinateRecord | None
    anchor_station: str | None
    reference_stations: tuple[str, ...]
    constellations: tuple[str, ...]
    spatial_method: str
    inside_convex_hull: bool
    observations: tuple[FixedVrsObs, ...] = ()
    network_iar_summary: dict[str, Any] = field(default_factory=dict)
    exclusions: dict[str, int] = field(default_factory=dict)
    continuity_stats: dict[str, int] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)
    watermark: str = FIXED_VRS_WATERMARK

    def summary_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "virtual_station_id": self.virtual_station_id,
            "status": str(self.status),
            "maturity": str(self.maturity),
            "operational_approved": self.operational_approved,
            "reason_codes": list(self.reason_codes),
            "target_coordinate": (
                self.target_coordinate.as_dict() if self.target_coordinate else None
            ),
            "anchor_station": self.anchor_station,
            "reference_stations": list(self.reference_stations),
            "constellations": list(self.constellations),
            "spatial_method": self.spatial_method,
            "inside_convex_hull": self.inside_convex_hull,
            "observation_count": len(self.observations),
            "epoch_count": len({o.epoch_iso for o in self.observations}),
            "satellite_count": len({o.satellite_id for o in self.observations}),
            "loop_closure_verified_obs": sum(
                1 for o in self.observations if o.loop_closure_verified
            ),
            "network_iar_summary": dict(self.network_iar_summary),
            "exclusions": dict(self.exclusions),
            "continuity_stats": dict(self.continuity_stats),
            "provenance": dict(self.provenance),
            "watermark": self.watermark,
        }


def synthesize_fixed_vrs_from_network_field(
    *,
    experiment_id: str,
    target_station_id: str,
    target_ecef_m: tuple[float, float, float],
    reference_coords: Mapping[str, tuple[float, float, float]],
    reference_datasets: Mapping[str, StationDataset],
    nav_records: Mapping[str, Sequence[BroadcastEphemeris]],
    network_field: NetworkFixedCorrectionField,
    doy: int,
    reference_frame: str,
    coordinate_epoch: str,
    coordinate_provenance: str,
    spatial_method: str = "planar_lcm",
    galileo_band2: str = "E5a",
    requested_maturity: VrsMaturity = VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
    require_interior_hull: bool = True,
    require_loop_closure: bool = False,
    uniform_aux_set_per_epoch: bool = True,
    min_fixed_aux_refs: int = 2,
    max_weight_norm: float = 2.5,
    min_elevation_deg: float = 15.0,
    max_correction_m: float = 50.0,
    max_gf_step_m: float = 0.035,
    max_epochs: int | None = None,
    fallback_anchor_station: str | None = None,
    fallback_network_field: NetworkFixedCorrectionField | None = None,
    glonass_fcn_by_sat: Mapping[str, int] | None = None,
    glonass_ifpb: GlonassIfpbCalibration | None = None,
    include_glonass_if_calibrated: bool = False,
) -> FixedVrsResult:
    """Synthesize integer-preserving Fixed-VRS observations from a validated Network IAR field.

    Never silently substitutes zero corrections for unfixed satellites or baselines.
    If anchor drops out and ``fallback_anchor_station`` + ``fallback_network_field`` are
    supplied, switches anchor cleanly with explicit ``LLI |= 1`` on every satellite at the
    handover epoch so the rover never absorbs a cross-anchor ambiguity step.
    """
    virtual_id = f"VRS_FIX_{experiment_id}"
    refs_sorted = tuple(sorted(reference_coords))

    def _fail(
        status: FixedVrsStatus,
        reasons: tuple[str, ...],
        *,
        target_rec: VrsCoordinateRecord | None = None,
        anchor: str | None = None,
        inside: bool = False,
    ) -> FixedVrsResult:
        return FixedVrsResult(
            experiment_id=experiment_id,
            virtual_station_id=virtual_id,
            status=status,
            maturity=VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
            operational_approved=False,
            reason_codes=reasons,
            target_coordinate=target_rec,
            anchor_station=anchor,
            reference_stations=refs_sorted,
            constellations=(network_field.constellation,),
            spatial_method=spatial_method,
            inside_convex_hull=inside,
            network_iar_summary=network_field.summary_dict(),
            provenance={
                "algorithm_version": FIXED_VRS_VERSION,
                "coordinate_provenance": coordinate_provenance,
            },
        )

    # Gate 1: Operational promotion strictly forbidden.
    if requested_maturity == VrsMaturity.OPERATIONALLY_APPROVED_VRS:
        return _fail(
            FixedVrsStatus.BLOCKED_OPERATIONAL_FORBIDDEN,
            ("OPERATIONAL_VRS_APPROVAL_FORBIDDEN",),
        )

    # Gate 2: Coordinate & zero-leakage validation.
    target_rec, coord_err = validate_vrs_coordinate(
        station_id=target_station_id,
        ecef_xyz_m=target_ecef_m,
        reference_frame=reference_frame,
        coordinate_epoch=coordinate_epoch,
        provenance_status=coordinate_provenance,
    )
    if target_rec is None:
        return _fail(
            FixedVrsStatus.BLOCKED_INVALID_GEOMETRY,
            (f"INVALID_TARGET_COORDINATE:{coord_err}",),
        )
    if (
        target_station_id in reference_coords
        or target_station_id in reference_datasets
        or target_station_id == network_field.anchor_station
        or target_station_id in network_field.aux_stations
    ):
        return _fail(
            FixedVrsStatus.BLOCKED_TARGET_LEAKAGE,
            ("HELD_OUT_TARGET_LEAKAGE_IN_REFERENCES_OR_NETWORK_IAR",),
            target_rec=target_rec,
        )

    for rid, rxyz in reference_coords.items():
        rrec, rerr = validate_vrs_coordinate(
            station_id=rid,
            ecef_xyz_m=rxyz,
            reference_frame=reference_frame,
            coordinate_epoch=coordinate_epoch,
            provenance_status=coordinate_provenance,
        )
        if rrec is None:
            return _fail(
                FixedVrsStatus.BLOCKED_INVALID_GEOMETRY,
                (f"INVALID_REFERENCE_COORDINATE:{rid}:{rerr}",),
                target_rec=target_rec,
            )

    if len(reference_coords) < 3 or set(reference_coords) != set(reference_datasets):
        return _fail(
            FixedVrsStatus.BLOCKED_INVALID_GEOMETRY,
            ("INSUFFICIENT_OR_MISMATCHED_REFERENCES_MIN_3_REQUIRED",),
            target_rec=target_rec,
        )

    centroid = (
        sum(p[0] for p in reference_coords.values()) / len(reference_coords),
        sum(p[1] for p in reference_coords.values()) / len(reference_coords),
        sum(p[2] for p in reference_coords.values()) / len(reference_coords),
    )
    hull = convex_hull_2d(
        [ecef_to_local_enu(reference_coords[r], centroid)[:2] for r in refs_sorted]
    )
    inside_hull = point_in_convex_hull_2d(ecef_to_local_enu(target_ecef_m, centroid)[:2], hull)
    primary_anchor = network_field.anchor_station

    if require_interior_hull and not inside_hull:
        return _fail(
            FixedVrsStatus.BLOCKED_INVALID_GEOMETRY,
            ("TARGET_OUTSIDE_REFERENCE_CONVEX_HULL_EXTRAPOLATION",),
            target_rec=target_rec,
            anchor=primary_anchor,
            inside=False,
        )

    # Gate 3: GLONASS FDMA fail-closed check if requested
    if include_glonass_if_calibrated and (not glonass_fcn_by_sat or glonass_ifpb is None):
        return _fail(
            FixedVrsStatus.BLOCKED_MISSING_BIAS_OR_FCN,
            ("GLONASS_FDMA_REQUIRES_EXPLICIT_FCN_AND_CALIBRATED_IFPB",),
            target_rec=target_rec,
            anchor=primary_anchor,
            inside=inside_hull,
        )

    # Gate 4: Network IAR must have fixed baseline solutions (never substitute zero!)
    if network_field.total_fixed_baseline_windows == 0 or not network_field.samples:
        return _fail(
            FixedVrsStatus.FLOAT_ONLY_NETWORK_UNFIXED,
            ("NETWORK_IAR_ZERO_FIXED_WINDOWS_FAIL_CLOSED_FLOAT_ONLY",),
            target_rec=target_rec,
            anchor=primary_anchor,
            inside=inside_hull,
        )

    spec = get_constellation_signal_spec(
        f"{network_field.constellation}01", galileo_band2=galileo_band2
    )
    unb_target = unb3m_zenith_delays(target_ecef_m, doy, station_id=target_station_id)
    lat_t, _, h_t = ecef_to_geodetic(target_ecef_m)

    # Precompute UNB3m and geodetic coords for primary + optional fallback anchor
    unb_by_st = {
        st: unb3m_zenith_delays(reference_coords[st], doy, station_id=st) for st in refs_sorted
    }
    geo_by_st = {st: ecef_to_geodetic(reference_coords[st]) for st in refs_sorted}

    all_epochs = sorted(
        set.union(*(set(reference_datasets[st].data) for st in refs_sorted))
    )
    if max_epochs is not None and max_epochs > 0:
        all_epochs = all_epochs[:max_epochs]

    synth: list[FixedVrsObs] = []
    exclusions: Counter[str] = Counter()
    continuity: Counter[str] = Counter()

    prev_anchor_used: str | None = None
    prev_epoch_aux_tuple: tuple[str, ...] | None = None
    # Track per-sat previous (aux_set, datum_group_tuple, delta_iono_l1_m) for slip detection
    prev_sat_state: dict[str, tuple[tuple[str, ...], tuple[int, ...], float]] = {}

    for ep in all_epochs:
        # Select active anchor (primary unless missing at this epoch & fallback available)
        active_anchor = primary_anchor
        active_field = network_field
        if not reference_datasets[primary_anchor].data.get(ep):
            if (
                fallback_anchor_station is not None
                and fallback_network_field is not None
                and reference_datasets[fallback_anchor_station].data.get(ep)
            ):
                active_anchor = fallback_anchor_station
                active_field = fallback_network_field
            else:
                exclusions["anchor_missing_at_epoch"] += 1
                continue

        handover_now = prev_anchor_used is not None and active_anchor != prev_anchor_used
        if handover_now:
            continuity["anchor_handover_events"] += 1
            prev_sat_state.clear()
            prev_epoch_aux_tuple = None
        prev_anchor_used = active_anchor

        moment = datetime.fromisoformat(ep)
        week, tow = gps_datetime_to_tow(moment)
        sats_anchor = reference_datasets[active_anchor].data.get(ep, {})
        anc_xyz = reference_coords[active_anchor]
        lat_a, _, h_a = geo_by_st[active_anchor]
        unb_a = unb_by_st[active_anchor]

        # First pass at epoch: validate anchor observations, geometry, and fixed aux samples
        ep_candidates: list[
            tuple[
                str,
                tuple[float, float, float, float, int, int, float | None, float | None],
                dict[str, FixedAtmosphericSample],
                ExactVrsGeometry,
            ]
        ] = []
        for sat in sorted(sats_anchor):
            if not sat.startswith(spec.constellation):
                exclusions["other_constellation_skipped"] += 1
                continue
            obs_a = sats_anchor[sat]
            if obs_a.epoch_flag != 0:
                exclusions["nonzero_anchor_epoch_flag"] += 1
                continue
            ex_a = _extract_dual_freq_obs(obs_a, spec)
            if ex_a is None:
                exclusions["missing_or_half_cycle_dual_freq_at_anchor"] += 1
                continue
            p1a = ex_a[0]

            # Gather ONLY ambiguity-fixed auxiliary samples for (ep, sat)
            fixed_samples: dict[str, FixedAtmosphericSample] = {}
            for aux in active_field.aux_stations:
                samp = active_field.samples.get((ep, sat, aux))
                if samp is None:
                    continue
                if require_loop_closure and not samp.loop_closure_verified:
                    continue
                fixed_samples[aux] = samp

            if len(fixed_samples) < min_fixed_aux_refs:
                exclusions["insufficient_fixed_network_refs_fail_closed"] += 1
                continue

            eph = select_ephemeris(list(nav_records.get(sat, ())), week, tow)
            if eph is None:
                exclusions["missing_or_unhealthy_ephemeris"] += 1
                continue

            geo = compute_exact_vrs_geometry(
                eph=eph,
                week=week,
                tow_rx=tow,
                anchor_ecef_m=anc_xyz,
                target_ecef_m=target_ecef_m,
                anchor_pr_m=p1a,
            )
            if min(geo.anchor_el_deg, geo.target_el_deg) < min_elevation_deg:
                exclusions["below_elevation_mask"] += 1
                continue
            ep_candidates.append((sat, ex_a, fixed_samples, geo))

        if not ep_candidates:
            continue

        # When uniform_aux_set_per_epoch=True for satellite-independent spatial methods
        # (planar_lcm, idw2), choose ONE common fixed auxiliary subset for the epoch so that
        # all receiver phase biases, receiver DCBs, and integer datum offsets cancel
        # identically to exact zero in every rover double difference!
        uniform_weights: dict[str, float] | None = None
        uniform_w_norm: float = math.inf
        uniform_aux_set: frozenset[str] | None = None
        if uniform_aux_set_per_epoch and spatial_method in ("planar_lcm", "idw2"):
            present_aux = sorted(
                {a for _, _, fs, _ in ep_candidates for a in fs},
                key=lambda st: baseline_length_m(reference_coords[st], target_ecef_m),
            )[:6]
            best_score: tuple[int, int, float, float] | None = None
            best_sub_tuple: tuple[str, ...] | None = None
            n_aux = len(present_aux)
            for mask in range(1, 1 << n_aux):
                sub = tuple(sorted(present_aux[i] for i in range(n_aux) if mask & (1 << i)))
                if len(sub) < min_fixed_aux_refs:
                    continue
                sub_set = frozenset(sub)
                n_sats = sum(1 for _, _, fs, _ in ep_candidates if sub_set.issubset(fs))
                if n_sats < 2:
                    continue
                w_cand, wn_cand, _ = compute_spatial_weights(
                    method=spatial_method,
                    anchor_ecef_m=anc_xyz,
                    target_ecef_m=target_ecef_m,
                    aux_ecef_by_station={a: reference_coords[a] for a in sub},
                    max_weight_norm=max_weight_norm,
                )
                if w_cand is None:
                    continue
                mean_dist_km = fmean(
                    baseline_length_m(reference_coords[a], target_ecef_m) / 1000.0 for a in sub
                )
                # Prioritize: (1) satellite availability, (2) topology continuity hysteresis
                # (avoid gratuitous flickering when distant refs appear/disappear), (3) lower
                # weight-norm amplification, (4) closer mean reference proximity.
                same_topology = 1 if sub == prev_epoch_aux_tuple else 0
                score = (n_sats, same_topology, -round(wn_cand, 3), -round(mean_dist_km, 1))
                if best_score is None or score > best_score:
                    best_score = score
                    uniform_weights = w_cand
                    uniform_w_norm = wn_cand
                    uniform_aux_set = sub_set
                    best_sub_tuple = sub
            if uniform_aux_set is None:
                exclusions["no_valid_uniform_fixed_aux_subset_at_epoch"] += len(ep_candidates)
                continue
            prev_epoch_aux_tuple = best_sub_tuple

        for sat, ex_a, fixed_samples, geo in ep_candidates:
            p1a, p2a, l1a, l2a, l1_lli, l2_lli, s1a, s2a = ex_a
            if uniform_aux_set is not None and uniform_weights is not None:
                if not uniform_aux_set.issubset(fixed_samples):
                    exclusions["excluded_by_uniform_epoch_aux_set"] += 1
                    continue
                weights = uniform_weights
                w_norm = uniform_w_norm
                active_fixed_samples = {a: fixed_samples[a] for a in uniform_weights}
            else:
                _, tgt_ilat, tgt_ilon = slm_mapping_and_ipp(
                    target_ecef_m, geo.target_el_deg, geo.target_az_deg
                )
                _, anc_ilat, anc_ilon = slm_mapping_and_ipp(
                    anc_xyz, geo.anchor_el_deg, geo.anchor_az_deg
                )
                aux_coords = {aux: reference_coords[aux] for aux in fixed_samples}
                aux_ipps = {
                    aux: (s.aux_ipp_lat_deg, s.aux_ipp_lon_deg)
                    for aux, s in fixed_samples.items()
                }
                w_opt, w_norm, w_reason = compute_spatial_weights(
                    method=spatial_method,
                    anchor_ecef_m=anc_xyz,
                    target_ecef_m=target_ecef_m,
                    aux_ecef_by_station=aux_coords,
                    target_ipp=(tgt_ilat, tgt_ilon),
                    aux_ipp_by_station=aux_ipps,
                    anchor_ipp=(anc_ilat, anc_ilon),
                    max_weight_norm=max_weight_norm,
                )
                if w_opt is None:
                    exclusions[f"spatial_weight_gate:{w_reason.split('(', 1)[0]}"] += 1
                    continue
                weights = w_opt
                active_fixed_samples = fixed_samples

            delta_iono_l1 = sum(
                w * active_fixed_samples[aux].iono_l1_fixed_m for aux, w in weights.items()
            )
            # Non-dispersive troposphere + residual broadcast orbit
            if spatial_method == "ipp_idw2":
                # Use ENU idw2 for non-dispersive troposphere (not ionospheric IPP)
                t_weights, _, _ = compute_spatial_weights(
                    method="idw2",
                    anchor_ecef_m=anc_xyz,
                    target_ecef_m=target_ecef_m,
                    aux_ecef_by_station={
                        aux: reference_coords[aux] for aux in active_fixed_samples
                    },
                    max_weight_norm=max_weight_norm,
                )
                tw = t_weights or weights
            else:
                tw = weights
            delta_nondisp = sum(
                w * active_fixed_samples[aux].nondisp_tropo_orbit_fixed_m for aux, w in tw.items()
            )

            mha = niell_hydrostatic_mapping(geo.anchor_el_deg, lat_a, max(0.0, h_a), doy)
            mht = niell_hydrostatic_mapping(geo.target_el_deg, lat_t, max(0.0, h_t), doy)
            delta_hydro = mht * unb_target.zhd_m - mha * unb_a.zhd_m

            if (
                not math.isfinite(delta_iono_l1)
                or not math.isfinite(delta_nondisp)
                or abs(delta_iono_l1) > max_correction_m
                or abs(delta_nondisp + delta_hydro) > max_correction_m
            ):
                exclusions["excessive_fixed_atmospheric_correction"] += 1
                continue

            # Explicit continuity / topology-transition slip flagging (never silent jumps!)
            aux_tuple = tuple(sorted(weights))
            group_tuple = tuple(fixed_samples[a].datum_group_id for a in aux_tuple)
            slip_flagged = False
            prev_st = prev_sat_state.get(sat)
            if handover_now:
                l1_lli |= 1
                l2_lli |= 1
                slip_flagged = True
            elif prev_st is not None:
                prev_aux, prev_grp, prev_iono = prev_st
                gf_step = abs((spec.gamma - 1.0) * (delta_iono_l1 - prev_iono))
                if (prev_aux != aux_tuple or prev_grp != group_tuple) and gf_step > max_gf_step_m:
                    l1_lli |= 1
                    l2_lli |= 1
                    slip_flagged = True
                    continuity["topology_step_slips_flagged"] += 1
                elif prev_grp != group_tuple:
                    l1_lli |= 1
                    l2_lli |= 1
                    slip_flagged = True
                    continuity["datum_group_resets_flagged"] += 1
            prev_sat_state[sat] = (aux_tuple, group_tuple, delta_iono_l1)

            # Physically signed, integer-preserving observation synthesis:
            # Code: +geom + sv_clk + hydro + nondisp_fixed + iono_fixed
            # Phase: +(geom + sv_clk + hydro + nondisp_fixed - iono_fixed) / lambda
            common_nondisp = geo.delta_rho_m + geo.delta_sv_clk_m + delta_hydro + delta_nondisp
            p1_vrs = p1a + common_nondisp + delta_iono_l1
            p2_vrs = p2a + common_nondisp + spec.gamma * delta_iono_l1
            l1_vrs = l1a + (common_nondisp - delta_iono_l1) / spec.wavelength1_m
            l2_vrs = l2a + (common_nondisp - spec.gamma * delta_iono_l1) / spec.wavelength2_m

            loop_ok = all(fixed_samples[aux].loop_closure_verified for aux in aux_tuple)
            synth.append(
                FixedVrsObs(
                    epoch_iso=ep,
                    satellite_id=sat,
                    constellation=spec.constellation,
                    band1_name=spec.band1_name,
                    band2_name=spec.band2_name,
                    freq1_hz=spec.freq1_hz,
                    freq2_hz=spec.freq2_hz,
                    anchor_station=active_anchor,
                    fixed_aux_stations=aux_tuple,
                    weight_norm=w_norm,
                    elevation_deg=geo.target_el_deg,
                    azimuth_deg=geo.target_az_deg,
                    geometric_delta_m=geo.delta_rho_m,
                    satellite_clock_delta_m=geo.delta_sv_clk_m,
                    tropo_hydro_delta_m=delta_hydro,
                    tropo_nondisp_fixed_m=delta_nondisp,
                    iono_l1_fixed_m=delta_iono_l1,
                    p1_m=p1_vrs,
                    p2_m=p2_vrs,
                    l1_cycles=l1_vrs,
                    l2_cycles=l2_vrs,
                    s1_dbhz=s1a,
                    s2_dbhz=s2a,
                    l1_lli=l1_lli,
                    l2_lli=l2_lli,
                    continuity_slip_flagged=slip_flagged,
                    anchor_handover_flagged=handover_now,
                    loop_closure_verified=loop_ok,
                )
            )

    if not synth:
        return _fail(
            FixedVrsStatus.FLOAT_ONLY_NETWORK_UNFIXED,
            ("NO_OBSERVATIONS_SURVIVED_FIXED_VRS_GATES",),
            target_rec=target_rec,
            anchor=primary_anchor,
            inside=inside_hull,
        )

    reasons: list[str] = []
    if not inside_hull:
        reasons.append("EXPERIMENTAL_EXTRAPOLATION_WARNING")
    return FixedVrsResult(
        experiment_id=experiment_id,
        virtual_station_id=virtual_id,
        status=FixedVrsStatus.FIXED_VRS_SYNTHESIZED,
        maturity=VrsMaturity.EXPERIMENTAL_OBSERVATION_VRS,
        operational_approved=False,
        reason_codes=tuple(reasons),
        target_coordinate=target_rec,
        anchor_station=primary_anchor,
        reference_stations=refs_sorted,
        constellations=(spec.constellation,),
        spatial_method=spatial_method,
        inside_convex_hull=inside_hull,
        observations=tuple(synth),
        network_iar_summary=network_field.summary_dict(),
        exclusions=dict(sorted(exclusions.items())),
        continuity_stats=dict(sorted(continuity.items())),
        provenance={
            "algorithm_version": FIXED_VRS_VERSION,
            "coordinate_provenance": coordinate_provenance,
            "reference_frame": reference_frame,
            "coordinate_epoch": coordinate_epoch,
            "anchor_baseline_km": round(
                baseline_length_m(reference_coords[primary_anchor], target_ecef_m) / 1000.0, 3
            ),
            "held_out_target_observations_used_in_synthesis": False,
            "ambiguity_policy": "NETWORK_IAR_FIXED_INTEGER_PRESERVING",
        },
    )


def synthesize_glonass_fdma_vrs_obs(
    *,
    epoch_iso: str,
    satellite_id: str,
    anchor_station: str,
    anchor_obs: SatObs,
    fcn: int | None,
    ifpb: GlonassIfpbCalibration | None,
    delta_rho_m: float,
    delta_sv_clk_m: float,
    delta_hydro_m: float,
    delta_nondisp_m: float,
    delta_iono_g1_m: float,
    elevation_deg: float,
    azimuth_deg: float,
    fixed_aux_stations: tuple[str, ...],
    weight_norm: float,
) -> tuple[FixedVrsObs | None, str]:
    """Explicitly handle GLONASS FDMA frequency-channel wavelengths and IFPB calibration.

    Fails closed (returns ``(None, reason)``) whenever FCN or calibrated IFPB is missing
    so GLONASS FDMA is never falsely treated as CDMA GPS.
    """
    if not satellite_id.startswith("R"):
        return None, "not_glonass_satellite"
    if fcn is None or not (-7 <= fcn <= 6):
        return None, "missing_or_invalid_glonass_fcn"
    if ifpb is None:
        return None, "missing_glonass_ifpb_calibration_fail_closed"

    spec = get_constellation_signal_spec(satellite_id, glonass_fcn=fcn)
    ex = _extract_dual_freq_obs(anchor_obs, spec)
    if ex is None:
        return None, "missing_glonass_dual_freq_observables"
    p1a, p2a, l1a, l2a, l1_lli, l2_lli, s1a, s2a = ex

    # Remove calibrated receiver IFPB differential relative to FCN k=0 so DD phase aligns
    # to integer wavelengths lambda_{1,k}, lambda_{2,k}.
    ifpb_l1 = ifpb.phase_ifpb_m(fcn, 1)
    ifpb_l2 = ifpb.phase_ifpb_m(fcn, 2)
    ifpb_p1 = ifpb.code_ifpb_m(fcn, 1)
    ifpb_p2 = ifpb.code_ifpb_m(fcn, 2)

    common_nondisp = delta_rho_m + delta_sv_clk_m + delta_hydro_m + delta_nondisp_m
    p1_v = p1a + common_nondisp + delta_iono_g1_m - ifpb_p1
    p2_v = p2a + common_nondisp + spec.gamma * delta_iono_g1_m - ifpb_p2
    l1_v = l1a + (common_nondisp - delta_iono_g1_m - ifpb_l1) / spec.wavelength1_m
    l2_v = l2a + (common_nondisp - spec.gamma * delta_iono_g1_m - ifpb_l2) / spec.wavelength2_m

    return (
        FixedVrsObs(
            epoch_iso=epoch_iso,
            satellite_id=satellite_id,
            constellation="R",
            band1_name="G1",
            band2_name="G2",
            freq1_hz=spec.freq1_hz,
            freq2_hz=spec.freq2_hz,
            anchor_station=anchor_station,
            fixed_aux_stations=fixed_aux_stations,
            weight_norm=weight_norm,
            elevation_deg=elevation_deg,
            azimuth_deg=azimuth_deg,
            geometric_delta_m=delta_rho_m,
            satellite_clock_delta_m=delta_sv_clk_m,
            tropo_hydro_delta_m=delta_hydro_m,
            tropo_nondisp_fixed_m=delta_nondisp_m,
            iono_l1_fixed_m=delta_iono_g1_m,
            p1_m=p1_v,
            p2_m=p2_v,
            l1_cycles=l1_v,
            l2_cycles=l2_v,
            s1_dbhz=s1a,
            s2_dbhz=s2a,
            l1_lli=l1_lli,
            l2_lli=l2_lli,
            ambiguity_policy="GLONASS_FDMA_IFPB_CALIBRATED_FIXED",
            glonass_fcn=fcn,
        ),
        "OK",
    )


def verify_integer_preservation(
    *,
    vrs: FixedVrsResult,
    withheld_rover_dataset: StationDataset,
    rover_truth_ecef_m: tuple[float, float, float],
    nav_records: Mapping[str, Sequence[BroadcastEphemeris]],
    doy: int,
    effective_interval_s: float = 30.0,
) -> dict[str, Any]:
    """Independently measure DD fractional-cycle offsets, MW invariance, and continuity.

    Compares synthesized Fixed-VRS observations against withheld rover observations using
    known truth coordinates (evaluation only; never used in synthesis!).
    """
    if vrs.status != FixedVrsStatus.FIXED_VRS_SYNTHESIZED or vrs.target_coordinate is None:
        return {"status": "BLOCKED", "reason": str(vrs.status)}

    vrs_xyz = vrs.target_coordinate.ecef_xyz_m
    unb_u = unb3m_zenith_delays(
        rover_truth_ecef_m, doy, station_id=withheld_rover_dataset.station_id
    )
    unb_v = unb3m_zenith_delays(vrs_xyz, doy, station_id=vrs.virtual_station_id)
    lat_u, _, h_u = ecef_to_geodetic(rover_truth_ecef_m)
    lat_v, _, h_v = ecef_to_geodetic(vrs_xyz)

    by_epoch: dict[str, list[FixedVrsObs]] = defaultdict(list)
    for o in vrs.observations:
        by_epoch[o.epoch_iso].append(o)

    dd_n1_fracs: list[float] = []
    dd_n2_fracs: list[float] = []
    dd_wl_fracs: list[float] = []
    dd_if_n1_fracs: list[float] = []
    dd_mw_fracs: list[float] = []
    dd_iono_res_m: list[float] = []
    dd_if_res_m: list[float] = []
    unflagged_gf_slips_5cm = 0
    flagged_slips = 0
    prev_sd_gf: dict[str, tuple[float, float]] = {}

    for ep in sorted(by_epoch):
        rov_ep = withheld_rover_dataset.data.get(ep)
        if not rov_ep:
            continue
        dt_obj = datetime.fromisoformat(ep)
        t_s = dt_obj.timestamp()
        week, tow = gps_datetime_to_tow(dt_obj)

        per_sat: dict[str, dict[str, float]] = {}
        for vo in by_epoch[ep]:
            ro = rov_ep.get(vo.satellite_id)
            if ro is None:
                continue
            spec = get_constellation_signal_spec(
                vo.satellite_id,
                galileo_band2=vo.band2_name if vo.constellation == "E" else "E5a",
                glonass_fcn=vo.glonass_fcn,
            )
            ex_u = _extract_dual_freq_obs(ro, spec)
            if ex_u is None:
                continue
            p1u, p2u, l1u, l2u, lli1u, lli2u, _, _ = ex_u
            eph = select_ephemeris(list(nav_records.get(vo.satellite_id, ())), week, tow)
            if eph is None:
                continue
            rng_v, clk_v_m, el_v, _az_v = _station_range_clk_azel(
                eph=eph, week=week, tow_rx=tow, station_ecef_m=vrs_xyz, station_pr_m=vo.p1_m
            )
            rng_u, clk_u_m, el_u, _az_u = _station_range_clk_azel(
                eph=eph,
                week=week,
                tow_rx=tow,
                station_ecef_m=rover_truth_ecef_m,
                station_pr_m=p1u,
            )
            mhu = niell_hydrostatic_mapping(el_u, lat_u, max(0.0, h_u), doy)
            mhv = niell_hydrostatic_mapping(el_v, lat_v, max(0.0, h_v), doy)
            d_hydro = mhu * unb_u.zhd_m - mhv * unb_v.zhd_m
            sd_geom = (rng_u - rng_v) - (clk_u_m - clk_v_m) + d_hydro

            sd_gf = (l1u - vo.l1_cycles) * spec.wavelength1_m - (
                l2u - vo.l2_cycles
            ) * spec.wavelength2_m
            is_flagged = bool((vo.l1_lli & 1) or (vo.l2_lli & 1) or (lli1u & 1) or (lli2u & 1))
            if is_flagged:
                flagged_slips += 1
            if vo.satellite_id in prev_sd_gf and not is_flagged:
                pt, pgf = prev_sd_gf[vo.satellite_id]
                if abs((t_s - pt) - effective_interval_s) <= 1.0 and abs(sd_gf - pgf) > 0.05:
                    unflagged_gf_slips_5cm += 1
            prev_sd_gf[vo.satellite_id] = (t_s, sd_gf)

            mw_u = melbourne_wubbena_cycles(
                l1_cycles=l1u, l2_cycles=l2u, p1_m=p1u, p2_m=p2u, spec=spec
            )
            mw_v = melbourne_wubbena_cycles(
                l1_cycles=vo.l1_cycles,
                l2_cycles=vo.l2_cycles,
                p1_m=vo.p1_m,
                p2_m=vo.p2_m,
                spec=spec,
            )
            sd_l1_cyc = (l1u - vo.l1_cycles) - sd_geom / spec.wavelength1_m
            sd_l2_cyc = (l2u - vo.l2_cycles) - sd_geom / spec.wavelength2_m
            sd_p1_res = (p1u - vo.p1_m) - sd_geom
            sd_p2_res = (p2u - vo.p2_m) - sd_geom
            sd_if_res = (
                spec.alpha1 * (l1u - vo.l1_cycles) * spec.wavelength1_m
                - spec.alpha2 * (l2u - vo.l2_cycles) * spec.wavelength2_m
                - sd_geom
            )
            per_sat[vo.satellite_id] = {
                "el": el_u,
                "sd_l1_cyc": sd_l1_cyc,
                "sd_l2_cyc": sd_l2_cyc,
                "sd_mw_cyc": mw_u - mw_v,
                "sd_iono_code_m": (sd_p2_res - sd_p1_res) / (spec.gamma - 1.0),
                "sd_if_res_m": sd_if_res,
                "if_wl_coeff_m": spec.alpha2 * spec.wavelength2_m,
                "lambda_nl_m": spec.wavelength_nl_m,
            }

        if len(per_sat) >= 2:
            piv = max(per_sat, key=lambda s: per_sat[s]["el"])
            for sat, d in per_sat.items():
                if sat == piv:
                    continue
                dd_l1 = d["sd_l1_cyc"] - per_sat[piv]["sd_l1_cyc"]
                dd_l2 = d["sd_l2_cyc"] - per_sat[piv]["sd_l2_cyc"]
                dd_wl = dd_l1 - dd_l2
                dd_if = d["sd_if_res_m"] - per_sat[piv]["sd_if_res_m"]
                dd_mw = d["sd_mw_cyc"] - per_sat[piv]["sd_mw_cyc"]
                n_wl = round(dd_wl)
                dd_n1_if = (
                    dd_if - d["if_wl_coeff_m"] * n_wl
                ) / d["lambda_nl_m"]
                dd_n1_fracs.append(abs(dd_l1 - round(dd_l1)))
                dd_n2_fracs.append(abs(dd_l2 - round(dd_l2)))
                dd_wl_fracs.append(abs(dd_wl - n_wl))
                dd_if_n1_fracs.append(abs(dd_n1_if - round(dd_n1_if)))
                dd_mw_fracs.append(abs(dd_mw - round(dd_mw)))
                dd_iono_res_m.append(d["sd_iono_code_m"] - per_sat[piv]["sd_iono_code_m"])
                dd_if_res_m.append(dd_if)

    s_n1 = sorted(dd_n1_fracs)
    p95_n1 = s_n1[int(0.95 * (len(s_n1) - 1))] if s_n1 else None
    return {
        "status": "COMPLETE" if dd_n1_fracs else "INSUFFICIENT_MATCHED_EPOCHS",
        "dd_samples": len(dd_n1_fracs),
        "dd_l1_frac_median_cyc": round(median(dd_n1_fracs), 4) if dd_n1_fracs else None,
        "dd_l1_frac_p95_cyc": round(p95_n1, 4) if p95_n1 is not None else None,
        "dd_l1_frac_max_cyc": round(max(dd_n1_fracs), 4) if dd_n1_fracs else None,
        "dd_l2_frac_median_cyc": round(median(dd_n2_fracs), 4) if dd_n2_fracs else None,
        "dd_wl_frac_median_cyc": round(median(dd_wl_fracs), 4) if dd_wl_fracs else None,
        "dd_if_n1_frac_median_cyc": (
            round(median(dd_if_n1_fracs), 4) if dd_if_n1_fracs else None
        ),
        "dd_mw_frac_median_cyc": round(median(dd_mw_fracs), 4) if dd_mw_fracs else None,
        "dd_code_iono_rms_m": (
            round(math.sqrt(fmean(x * x for x in dd_iono_res_m)), 4) if dd_iono_res_m else None
        ),
        "unflagged_gf_slips_gt_5cm": unflagged_gf_slips_5cm,
        "explicitly_flagged_slips": flagged_slips,
    }


@dataclass(frozen=True, slots=True)
class FixedVrsRtcmBundle:
    """Multi-GNSS RTCM 3.x stream bundle encoded from a FixedVrsResult."""

    experiment_id: str
    virtual_station_id: str
    rtcm_station_id: int
    classification: OutputClassification
    operational_approved: bool
    frames: tuple[GeneratedCorrectionFrame, ...]
    artifact: CorrectionStreamArtifact
    stream_bytes: bytes
    stream_sha256: str
    integer_arc_offsets: tuple[IntegerArcOffset, ...]
    excluded_cells: dict[str, int] = field(default_factory=dict)
    provenance: dict[str, Any] = field(default_factory=dict)

    def summary_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "virtual_station_id": self.virtual_station_id,
            "rtcm_station_id": self.rtcm_station_id,
            "classification": str(self.classification),
            "operational_approved": self.operational_approved,
            "frame_count": len(self.frames),
            "message_numbers": sorted({f.message_number for f in self.frames}),
            "stream_bytes_len": len(self.stream_bytes),
            "stream_sha256": self.stream_sha256,
            "integer_arc_offset_count": len(self.integer_arc_offsets),
            "excluded_cells": dict(self.excluded_cells),
            "artifact": self.artifact.as_dict(),
            "provenance": dict(self.provenance),
        }


def _wrap_fixed_frame(
    *, payload: bytes, message_family: str, message_number: int, request_fp: str
) -> GeneratedCorrectionFrame:
    raw = encode_payload_frame(payload)
    return GeneratedCorrectionFrame(
        message_family=message_family,
        message_number=message_number,
        payload_length=len(payload),
        frame_length=len(raw),
        crc_hex=raw[-3:].hex(),
        frame_sha256=hashlib.sha256(raw).hexdigest(),
        raw_bytes=raw,
        request_fingerprint=request_fp,
        encoder_version=f"{FIXED_VRS_VERSION}+phase11-b06-messages",
        input_status="EXPERIMENTAL_FIXED_VRS_RESEARCH",
        classification=OutputClassification.RESEARCH_VALIDATION,
        scientific_status="EXPERIMENTAL_FIXED_VRS_NOT_OPERATIONALLY_APPROVED",
    )


def _sanitized_cnr(val: float | None) -> float:
    if val is None or val < 0.0:
        return 0.0
    return min(63.0, float(val))


def encode_fixed_vrs_to_rtcm(
    vrs: FixedVrsResult,
    *,
    rtcm_station_id: int = 2077,
    itrf_realization_year: int = 0,
    antenna_height_m: float | None = None,
    effective_interval_s: float = 30.0,
    max_epochs: int | None = None,
    glonass_ephemerides: Sequence[GlonassEphemeris1020] = (),
    glonass_bias_1230: GlonassCodePhaseBias1230 | None = None,
) -> FixedVrsRtcmBundle:
    """Encode a ``FixedVrsResult`` into RTCM 1005/1006 + MSM4 (1074/1084/1094) frames.

    Reuses Phase 11 / B-06 bit-level encoders and Phase 9 CRC-24Q framing strictly.
    Applies exact integer-cycle arc rebasing ``delta_n in Z`` per continuous arc and
    propagates any ``LLI & 1`` slip flag to ``lock_time_s = 0.0`` so downstream rovers
    receive unambiguous continuity signaling.
    """
    if vrs.operational_approved:
        raise VrsRtcmBridgeError("operational VRS encoding is strictly forbidden")
    if vrs.status != FixedVrsStatus.FIXED_VRS_SYNTHESIZED:
        raise VrsRtcmBridgeError(f"cannot encode Fixed-VRS with status={vrs.status}")
    if vrs.target_coordinate is None or not vrs.observations:
        raise VrsRtcmBridgeError("Fixed-VRS has no validated coordinate or observations")
    if not 0 <= rtcm_station_id <= 4095:
        raise VrsRtcmBridgeError(f"rtcm_station_id {rtcm_station_id} outside [0, 4095]")

    by_epoch: dict[str, list[FixedVrsObs]] = defaultdict(list)
    present_constellations: set[str] = set()
    for obs in vrs.observations:
        by_epoch[obs.epoch_iso].append(obs)
        present_constellations.add(obs.constellation)
    epochs = sorted(by_epoch)
    if max_epochs is not None and max_epochs > 0:
        epochs = epochs[:max_epochs]

    has_gps = "G" in present_constellations
    has_glo = "R" in present_constellations
    has_gal = "E" in present_constellations
    if has_glo and not glonass_ephemerides:
        raise VrsRtcmBridgeError(
            "GLONASS MSM4 (1084) requires accompanying RTCM 1020 ephemeris/FCN messages"
        )

    prov_payload: dict[str, Any] = {
        "algorithm_version": FIXED_VRS_VERSION,
        "experiment_id": vrs.experiment_id,
        "virtual_station_id": vrs.virtual_station_id,
        "rtcm_station_id": rtcm_station_id,
        "anchor_station": vrs.anchor_station,
        "spatial_method": vrs.spatial_method,
        "constellations": sorted(present_constellations),
        "epochs_encoded": len(epochs),
    }
    req_fp = fingerprint(prov_payload)

    frames: list[GeneratedCorrectionFrame] = []
    families_used: list[str] = []

    if antenna_height_m is not None:
        m1006 = ReferenceStation1006(
            station_id=rtcm_station_id,
            itrf_realization_year=itrf_realization_year,
            gps_indicator=has_gps,
            glonass_indicator=has_glo,
            galileo_indicator=has_gal,
            reference_station_indicator=True,
            ecef_x_m=vrs.target_coordinate.ecef_xyz_m[0],
            ecef_y_m=vrs.target_coordinate.ecef_xyz_m[1],
            ecef_z_m=vrs.target_coordinate.ecef_xyz_m[2],
            oscillator_indicator=True,
            quarter_cycle_indicator=0,
            antenna_height_m=antenna_height_m,
        )
        frames.append(
            _wrap_fixed_frame(
                payload=m1006.encode(),
                message_family="REFERENCE_STATION_1006",
                message_number=1006,
                request_fp=req_fp,
            )
        )
        families_used.append("REFERENCE_STATION_1006")
    else:
        m1005 = ReferenceStation1005(
            station_id=rtcm_station_id,
            itrf_realization_year=itrf_realization_year,
            gps_indicator=has_gps,
            glonass_indicator=has_glo,
            galileo_indicator=has_gal,
            reference_station_indicator=True,
            ecef_x_m=vrs.target_coordinate.ecef_xyz_m[0],
            ecef_y_m=vrs.target_coordinate.ecef_xyz_m[1],
            ecef_z_m=vrs.target_coordinate.ecef_xyz_m[2],
            oscillator_indicator=True,
            quarter_cycle_indicator=0,
        )
        frames.append(
            _wrap_fixed_frame(
                payload=m1005.encode(),
                message_family="REFERENCE_STATION_1005",
                message_number=1005,
                request_fp=req_fp,
            )
        )
        families_used.append("REFERENCE_STATION_1005")

    if has_glo:
        for eph1020 in glonass_ephemerides:
            frames.append(
                _wrap_fixed_frame(
                    payload=eph1020.encode(),
                    message_family="GLONASS_EPHEMERIS_1020",
                    message_number=1020,
                    request_fp=req_fp,
                )
            )
        families_used.append("GLONASS_EPHEMERIS_1020")
        if glonass_bias_1230 is not None:
            frames.append(
                _wrap_fixed_frame(
                    payload=glonass_bias_1230.encode(),
                    message_family="GLONASS_CODE_PHASE_BIAS_1230",
                    message_number=1230,
                    request_fp=req_fp,
                )
            )
            families_used.append("GLONASS_CODE_PHASE_BIAS_1230")

    arc_state: dict[tuple[str, str], tuple[int, datetime, float]] = {}
    arc_records: list[IntegerArcOffset] = []
    excluded: dict[str, int] = defaultdict(int)

    for ep_iso in epochs:
        moment = datetime.fromisoformat(ep_iso)
        _week, tow_s = gps_datetime_to_tow(moment)
        gps_epoch_ms = int(round(tow_s * 1000.0)) % 604_800_000
        # GLONASS epoch field: 3-bit day-of-week + 27-bit UTC+3 ms of day (modulo 86_400_000)
        dow = int(tow_s // 86_400.0) % 7
        tod_ms = int(round(((tow_s % 86_400.0) + 10_800.0 - 18.0) % 86_400.0 * 1000.0))
        glo_epoch_raw = (dow << 27) | (tod_ms & 0x07FFFFFF)

        cells_by_sys: dict[str, list[Msm4Cell]] = defaultdict(list)
        for obs in sorted(by_epoch[ep_iso], key=lambda o: o.satellite_id):
            if abs(obs.p2_m - obs.p1_m) > _MAX_CODE_SPREAD_M:
                excluded["code_spread_exceeded"] += 1
                continue
            prn = int(obs.satellite_id[1:])
            wl1 = SPEED_OF_LIGHT_M_S / obs.freq1_hz
            wl2 = SPEED_OF_LIGHT_M_S / obs.freq2_hz
            if obs.constellation == "G":
                sig1, sig2 = GPS_SIGNAL_1C, GPS_SIGNAL_2P
                code1, code2 = "1C", "2P"
            elif obs.constellation == "E":
                sig1 = GALILEO_SIGNAL_1C
                sig2 = GALILEO_SIGNAL_5Q if obs.band2_name == "E5a" else GALILEO_SIGNAL_7Q
                code1, code2 = "1C", ("5Q" if obs.band2_name == "E5a" else "7Q")
            elif obs.constellation == "R":
                sig1, sig2 = GLONASS_SIGNAL_1C, GLONASS_SIGNAL_2C
                code1, code2 = "1C", "2C"
            else:
                excluded["unsupported_constellation"] += 1
                continue

            for sig_code, sig_id, pr_m, ph_cyc, wl_m, lli, cnr in (
                (code1, sig1, obs.p1_m, obs.l1_cycles, wl1, obs.l1_lli, obs.s1_dbhz),
                (code2, sig2, obs.p2_m, obs.l2_cycles, wl2, obs.l2_lli, obs.s2_dbhz),
            ):
                key = (obs.satellite_id, sig_code)
                prev = arc_state.get(key)
                slip = bool(lli & 1)
                if prev is not None and not slip:
                    delta_n, prev_dt, prev_lock = prev
                    dt_s = (moment - prev_dt).total_seconds()
                    if 0.0 < dt_s <= max(effective_interval_s * 2.5, 90.0):
                        phase_m = (ph_cyc + delta_n) * wl_m
                        if abs(phase_m - pr_m) <= MAX_FINE_PHASE_REBASE_M:
                            lock_s = prev_lock + dt_s
                            arc_state[key] = (delta_n, moment, lock_s)
                            cells_by_sys[obs.constellation].append(
                                Msm4Cell(
                                    satellite_id=prn,
                                    signal_id=sig_id,
                                    pseudorange_m=pr_m,
                                    phase_range_m=phase_m,
                                    lock_time_s=lock_s,
                                    half_cycle_ambiguity=False,
                                    cnr_dbhz=_sanitized_cnr(cnr),
                                )
                            )
                            continue
                # Start new continuous arc with exact integer cycle offset delta_n in Z
                delta_n = round((pr_m - ph_cyc * wl_m) / wl_m)
                phase_m = (ph_cyc + delta_n) * wl_m
                arc_state[key] = (delta_n, moment, 0.0)
                arc_records.append(
                    IntegerArcOffset(
                        satellite_id=obs.satellite_id,
                        signal_code=sig_code,
                        arc_start_epoch=ep_iso,
                        delta_cycles=delta_n,
                    )
                )
                cells_by_sys[obs.constellation].append(
                    Msm4Cell(
                        satellite_id=prn,
                        signal_id=sig_id,
                        pseudorange_m=pr_m,
                        phase_range_m=phase_m,
                        lock_time_s=0.0,
                        half_cycle_ambiguity=False,
                        cnr_dbhz=_sanitized_cnr(cnr),
                    )
                )

        active_sys = [s for s in ("G", "R", "E") if cells_by_sys.get(s)]
        for idx_s, sys_code in enumerate(active_sys):
            is_multi = idx_s < len(active_sys) - 1
            if sys_code == "G":
                msm_sys, msg_no, fam, ep_val = MsmSystem.GPS, 1074, "MSM4_GPS_1074", gps_epoch_ms
            elif sys_code == "R":
                msm_sys, msg_no, fam, ep_val = (
                    MsmSystem.GLONASS,
                    1084,
                    "MSM4_GLONASS_1084",
                    glo_epoch_raw,
                )
            else:
                msm_sys, msg_no, fam, ep_val = (
                    MsmSystem.GALILEO,
                    1094,
                    "MSM4_GALILEO_1094",
                    gps_epoch_ms,
                )
            msg = Msm4Message(
                system=msm_sys,
                station_id=rtcm_station_id,
                epoch=ep_val,
                multiple_message=is_multi,
                iod=0,
                clock_steering=0,
                external_clock=0,
                smoothing=False,
                smoothing_interval=0,
                cells=tuple(cells_by_sys[sys_code]),
            )
            frames.append(
                _wrap_fixed_frame(
                    payload=msg.encode(),
                    message_family=fam,
                    message_number=msg_no,
                    request_fp=req_fp,
                )
            )
            if fam not in families_used:
                families_used.append(fam)

    if len(frames) < 2:
        raise VrsRtcmBridgeError("no MSM4 epochs survived Fixed-VRS RTCM encoding")

    stream_bytes = b"".join(f.raw_bytes for f in frames)
    stream_sha = hashlib.sha256(stream_bytes).hexdigest()
    prov_payload["frame_count"] = len(frames)
    prov_payload["stream_sha256"] = stream_sha
    prov_payload["integer_arc_offset_count"] = len(arc_records)
    prov_fp = fingerprint(prov_payload)

    artifact = CorrectionStreamArtifact(
        schema_version="nlgcp.correction_stream.v1",
        stream_id=f"vrs-fix-{vrs.experiment_id}-{stream_sha[:12]}",
        decision_id=f"fixed-vrs-{vrs.experiment_id}",
        mode="VRS_EXPERIMENTAL_FIXED",
        station_id=vrs.anchor_station,
        virtual_station_id=vrs.virtual_station_id,
        message_families=tuple(families_used),
        generation_status=str(GenerationStatus.ENCODED),
        frame_source=f"phase7:{FIXED_VRS_VERSION}",
        validity_start=epochs[0],
        validity_end=epochs[-1],
        classification=str(OutputClassification.RESEARCH_VALIDATION),
        provenance_fingerprint=prov_fp,
    )
    return FixedVrsRtcmBundle(
        experiment_id=vrs.experiment_id,
        virtual_station_id=vrs.virtual_station_id,
        rtcm_station_id=rtcm_station_id,
        classification=OutputClassification.RESEARCH_VALIDATION,
        operational_approved=False,
        frames=tuple(frames),
        artifact=artifact,
        stream_bytes=stream_bytes,
        stream_sha256=stream_sha,
        integer_arc_offsets=tuple(arc_records),
        excluded_cells=dict(sorted(excluded.items())),
        provenance=prov_payload,
    )


__all__ = [
    "FIXED_VRS_VERSION",
    "FIXED_VRS_WATERMARK",
    "ConstellationSignalSpec",
    "ExactVrsGeometry",
    "FixedAtmosphericSample",
    "FixedVrsObs",
    "FixedVrsResult",
    "FixedVrsRtcmBundle",
    "FixedVrsStatus",
    "GlonassIfpbCalibration",
    "NetworkBaselineWindowSolution",
    "NetworkFixedCorrectionField",
    "compute_exact_vrs_geometry",
    "compute_spatial_weights",
    "encode_fixed_vrs_to_rtcm",
    "get_constellation_signal_spec",
    "melbourne_wubbena_cycles",
    "resolve_reference_network_iar",
    "synthesize_fixed_vrs_from_network_field",
    "synthesize_glonass_fdma_vrs_obs",
    "verify_integer_preservation",
]
