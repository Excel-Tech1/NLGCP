"""Phase 14E Multi-GNSS Single-Base RTCM 3.2 Generation & Reconstruction Audit.

Extends Phase 14C single-base RTCM 3.2 generation beyond GPS-only (`1005` + `1074`)
by reusing existing validated Phase 11 / B-06 encoders (`1005`, `1006`, `1020`,
`1230`, `1074`, `1084`, `1094`) and Phase 9 CRC-24Q framing (`encode_payload_frame`):

- Reference Station ARP: emits `1006` when verified non-zero antenna height is
  present and requested (`use_1006=True`), or `1005` otherwise (never invents height).
- GPS (`G`): RTCM `1074` (MSM4 `1C`/`2P`, L1/L2).
- GLONASS (`R`): RTCM `1020` (broadcast ephemeris transporting exact FCN `-7..+6`
  parsed from authentic RINEX 2 `.11g` or RINEX 3 `.rnx` navigation files) + RTCM
  `1084` (MSM4 `1C`/`2C` or `1C`/`2P`, exact FDMA wavelengths `c / (f0 + k*df)`,
  date-accurate GPS-UTC leap seconds for GLONASS UTC+3 epoch). Fails closed (skips
  GLONASS) if authentic FCN/ephemeris is absent.
- RTCM `1230` (GLONASS code-phase biases): emitted ONLY when explicit validated
  `GlonassCodePhaseBias1230` data is supplied; never fabricated.
- Galileo (`E`): RTCM `1094` (MSM4 E1 `1C` + E5a `5Q` [`C5`/`L5`] or E5b `7Q`
  [`C7`/`L7`]).

Preserves Phase 14C `encode_single_base_rinex_to_rtcm` completely untouched and
enforces `operational_approved = False`.
"""

from __future__ import annotations

import gzip
import hashlib
import math
import subprocess
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import Any

from nlgcp_atmospheric_model.constants import (
    GPS_L1_HZ,
    GPS_L2_HZ,
    SPEED_OF_LIGHT_M_S,
)
from nlgcp_atmospheric_model.observations import StationDataset
from nlgcp_atmospheric_model.satellite_geometry import gps_datetime_to_tow
from nlgcp_rtcm_generation.handoff import CorrectionStreamArtifact
from nlgcp_rtcm_generation.messages import (
    GlonassCodePhaseBias1230,
    GlonassEphemeris1020,
    MessageInputError,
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
from nlgcp_rtcm_generation.spec_decoder import decode_rtcm_stream_independent_spec
from nlgcp_rtcm_replay.framing import encode_payload_frame, parse_stream
from nlgcp_rtcm_replay.models import CRCStatus
from nlgcp_vrs.rtcm_bridge import (
    GPS_SIGNAL_1C,
    GPS_SIGNAL_2P,
    MAX_FINE_PHASE_REBASE_M,
    IntegerArcOffset,
)

from nlgcp_correction_service.gnss_processing import (
    MAX_P2_C1_SPREAD_M,
    VerifiedStationMeta,
    _filter_epochs,
    _sanitized_cnr,
)

GPS_L1_WAVELENGTH_M = SPEED_OF_LIGHT_M_S / GPS_L1_HZ
GPS_L2_WAVELENGTH_M = SPEED_OF_LIGHT_M_S / GPS_L2_HZ

PHASE14E_MULTIGNSS_ENCODER_VERSION = "phase14e-multignss-rtcm-v1.0"

# Exact physical carrier frequencies (Hz)
GLONASS_L1_BASE_HZ = 1_602_000_000.0
GLONASS_L1_STEP_HZ = 562_500.0
GLONASS_L2_BASE_HZ = 1_246_000_000.0
GLONASS_L2_STEP_HZ = 437_500.0

GALILEO_E1_HZ = 1_575_420_000.0
GALILEO_E5A_HZ = 1_176_450_000.0
GALILEO_E5B_HZ = 1_207_140_000.0

# 1-based RTCM MSM4 signal IDs (RTKLIB v2.4.2-p13 src/rtcm3.c)
GLONASS_SIGNAL_1C = 2
GLONASS_SIGNAL_2C = 8
GLONASS_SIGNAL_2P = 9
GALILEO_SIGNAL_1C = 2
GALILEO_SIGNAL_7Q = 15
GALILEO_SIGNAL_5Q = 23


class MultiGnssRtcmError(RuntimeError):
    """Raised when multi-GNSS RTCM encoding or ephemeris parsing fails closed."""


def gps_utc_leap_seconds(moment: datetime) -> int:
    """Return exact GPS-UTC leap seconds for historical dates (2009–present)."""
    dt = moment.astimezone(UTC) if moment.tzinfo is not None else moment.replace(tzinfo=UTC)
    if dt >= datetime(2017, 1, 1, tzinfo=UTC):
        return 18
    if dt >= datetime(2015, 7, 1, tzinfo=UTC):
        return 17
    if dt >= datetime(2012, 7, 1, tzinfo=UTC):
        return 16
    return 15


def glonass_wavelengths_m(fcn: int) -> tuple[float, float]:
    """Return exact GLONASS FDMA (lambda_L1_m, lambda_L2_m) for channel k in [-7, +6]."""
    if not -7 <= fcn <= 6:
        raise MultiGnssRtcmError(f"GLONASS FCN {fcn} outside valid range [-7, +6]")
    f1 = GLONASS_L1_BASE_HZ + fcn * GLONASS_L1_STEP_HZ
    f2 = GLONASS_L2_BASE_HZ + fcn * GLONASS_L2_STEP_HZ
    return SPEED_OF_LIGHT_M_S / f1, SPEED_OF_LIGHT_M_S / f2


def _parse_fortran_float(field: str) -> float:
    txt = field.strip().replace("D", "E").replace("d", "e")
    if not txt:
        return 0.0
    return float(txt)


def _read_nav_text(nav_path: Path) -> list[str]:
    """Read plain, .gz, or Unix .Z RINEX navigation text read-only."""
    if not nav_path.is_file():
        raise MultiGnssRtcmError(f"navigation file not found: {nav_path.name}")
    if nav_path.suffix == ".gz":
        with gzip.open(nav_path, "rt", encoding="ascii", errors="replace") as fh:
            return fh.read().splitlines()
    if nav_path.suffix == ".Z":
        proc = subprocess.run(
            ["gzip", "-dc", str(nav_path)],
            check=False,
            capture_output=True,
            timeout=30.0,
        )
        if proc.returncode != 0:
            raise MultiGnssRtcmError(f"failed to decompress {nav_path.name}")
        return proc.stdout.decode("ascii", errors="replace").splitlines()
    return nav_path.read_text(encoding="ascii", errors="replace").splitlines()


def parse_glonass_ephemerides_from_rinex(
    nav_path: Path,
) -> tuple[list[GlonassEphemeris1020], dict[int, int]]:
    """Parse authentic GLONASS broadcast ephemerides & FCN table from RINEX 2 (.11g) or 3 (.rnx).

    Returns ``(ephemerides_one_per_slot, fcn_by_slot)`` containing only healthy
    records that pass strict RTCM 1020 bitfield domain validation.
    """
    lines = _read_nav_text(nav_path)
    rinex_ver = 2.0
    hdr_end = 0
    for idx, ln in enumerate(lines):
        lbl = ln[60:].strip()
        if lbl == "RINEX VERSION / TYPE":
            try:
                rinex_ver = float(ln[:9].strip())
            except ValueError:
                rinex_ver = 2.0
        elif lbl == "END OF HEADER":
            hdr_end = idx
            break

    by_slot: dict[int, GlonassEphemeris1020] = {}
    fcn_by_slot: dict[int, int] = {}
    i = hdr_end + 1
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        is_r3 = rinex_ver >= 3.0
        if is_r3:
            if not ln.startswith("R"):
                # Skip non-GLONASS RINEX 3 nav records: S/R have 4 lines, G/E/C/J/I have 8 lines
                sys_ch = ln[0]
                i += 4 if sys_ch in ("R", "S") else 8
                continue
            if i + 3 >= len(lines):
                break
            try:
                slot = int(ln[1:3])
                yr, mo, dy = int(ln[4:8]), int(ln[9:11]), int(ln[12:14])
                hh, mm = int(ln[15:17]), int(ln[18:20])
                minus_tau_n = _parse_fortran_float(ln[23:42])
                gamma_n = _parse_fortran_float(ln[42:61])
                tk_s = _parse_fortran_float(ln[61:80])
                l2, l3, l4 = lines[i + 1], lines[i + 2], lines[i + 3]
                x_km = _parse_fortran_float(l2[4:23])
                vx_km = _parse_fortran_float(l2[23:42])
                ax_km = _parse_fortran_float(l2[42:61])
                svh = int(round(_parse_fortran_float(l2[61:80])))
                y_km = _parse_fortran_float(l3[4:23])
                vy_km = _parse_fortran_float(l3[23:42])
                ay_km = _parse_fortran_float(l3[42:61])
                fcn = int(round(_parse_fortran_float(l3[61:80])))
                z_km = _parse_fortran_float(l4[4:23])
                vz_km = _parse_fortran_float(l4[23:42])
                az_km = _parse_fortran_float(l4[42:61])
                age = int(round(_parse_fortran_float(l4[61:80])))
            except (ValueError, IndexError):
                i += 4
                continue
            i += 4
        else:
            # RINEX 2 GLONASS navigation file (.11g)
            if i + 3 >= len(lines):
                break
            try:
                slot = int(ln[0:2])
                yy = int(ln[3:5])
                yr = 2000 + yy if yy < 80 else 1900 + yy
                mo, dy = int(ln[6:8]), int(ln[9:11])
                hh, mm = int(ln[12:14]), int(ln[15:17])
                minus_tau_n = _parse_fortran_float(ln[22:41])
                gamma_n = _parse_fortran_float(ln[41:60])
                tk_s = _parse_fortran_float(ln[60:79])
                l2, l3, l4 = lines[i + 1], lines[i + 2], lines[i + 3]
                x_km = _parse_fortran_float(l2[3:22])
                vx_km = _parse_fortran_float(l2[22:41])
                ax_km = _parse_fortran_float(l2[41:60])
                svh = int(round(_parse_fortran_float(l2[60:79])))
                y_km = _parse_fortran_float(l3[3:22])
                vy_km = _parse_fortran_float(l3[22:41])
                ay_km = _parse_fortran_float(l3[41:60])
                fcn = int(round(_parse_fortran_float(l3[60:79])))
                z_km = _parse_fortran_float(l4[3:22])
                vz_km = _parse_fortran_float(l4[22:41])
                az_km = _parse_fortran_float(l4[41:60])
                age = int(round(_parse_fortran_float(l4[60:79])))
            except (ValueError, IndexError):
                i += 4
                continue
            i += 4

        if not (1 <= slot <= 24) or not (-7 <= fcn <= 6):
            continue
        fcn_by_slot.setdefault(slot, fcn)
        if slot in by_slot:
            continue
        # Convert UTC epoch to GLONASS UTC+3 tb (1..96 15-min intervals) & tk
        tb_min = ((hh + 3) % 24) * 60 + mm
        tb = max(1, min(96, tb_min // 15 if tb_min >= 15 else 96))
        tk_mod = int(round(tk_s)) % 86400
        tk_hr = (tk_mod // 3600) % 24
        tk_mn = (tk_mod % 3600) // 60
        tk_s30 = 1 if (tk_mod % 60) >= 30 else 0
        # Day number within 4-year leap cycle (1..1461)
        doy = (datetime(yr, mo, dy, tzinfo=UTC) - datetime(yr, 1, 1, tzinfo=UTC)).days + 1
        nt = max(1, min(1461, doy))
        try:
            eph = GlonassEphemeris1020(
                satellite_id=slot,
                fcn=fcn,
                tk_hour=tk_hr,
                tk_minute=tk_mn,
                tk_second_30s=tk_s30,
                svh=1 if svh != 0 else 0,
                tb=tb,
                pos_m=(x_km * 1000.0, y_km * 1000.0, z_km * 1000.0),
                vel_m_s=(vx_km * 1000.0, vy_km * 1000.0, vz_km * 1000.0),
                acc_m_s2=(ax_km * 1000.0, ay_km * 1000.0, az_km * 1000.0),
                gamma_n=gamma_n,
                tau_n=-minus_tau_n,
                dtau_n=0.0,
                age_days=max(0, min(31, age)),
                nt=nt,
            )
            eph.validate()
        except MessageInputError:
            continue
        by_slot[slot] = eph

    return [by_slot[s] for s in sorted(by_slot)], dict(sorted(fcn_by_slot.items()))


@dataclass(frozen=True, slots=True)
class MultiGnssRtcmBundle:
    """Generated multi-GNSS single-base RTCM 3.2 stream with provenance and accounting."""

    artifact: CorrectionStreamArtifact
    frames: tuple[GeneratedCorrectionFrame, ...]
    stream_bytes: bytes
    stream_sha256: str
    rtcm_station_id: int
    station_id: str
    reference_frame: str
    constellations_requested: tuple[str, ...]
    constellations_encoded: tuple[str, ...]
    message_counts: dict[str, int]
    first_epoch_utc: str
    last_epoch_utc: str
    epoch_count: int
    glonass_fcn_map: dict[int, int]
    integer_arc_offsets: tuple[IntegerArcOffset, ...]
    constellation_accounting: dict[str, dict[str, Any]]
    excluded_cells: dict[str, int]
    supported_signals_by_constellation: dict[str, tuple[str, str]]
    antenna_height_m: float | None
    classification: OutputClassification = OutputClassification.RESEARCH_VALIDATION
    operational_approved: bool = False


def _wrap_frame(
    *,
    payload: bytes,
    message_family: str,
    message_number: int,
    request_fp: str,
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
        encoder_version=PHASE14E_MULTIGNSS_ENCODER_VERSION,
        input_status="AUTHENTIC_HISTORICAL_RAW_RINEX",
        classification=OutputClassification.RESEARCH_VALIDATION,
        scientific_status="MULTIGNSS_GENERATED_RESEARCH_VALIDATION_NOT_OPERATIONAL",
    )


def encode_multignss_single_base_rinex_to_rtcm(
    *,
    run_id: str,
    station_dataset: StationDataset,
    station_meta: VerifiedStationMeta,
    constellations: Sequence[str] = ("G", "R", "E"),
    rtcm_station_id: int = 1001,
    use_1006: bool = True,
    glonass_ephemerides: Sequence[GlonassEphemeris1020] = (),
    glonass_fcn_map: dict[int, int] | None = None,
    glonass_bias_1230: GlonassCodePhaseBias1230 | None = None,
    galileo_band2: str = "E5a",  # "E5a" (C5/L5 -> 5Q) | "E5b" (C7/L7 -> 7Q)
    start_utc: str | None = None,
    end_utc: str | None = None,
    max_epochs: int | None = None,
    effective_interval_s: float = 30.0,
) -> MultiGnssRtcmBundle:
    """Encode raw multi-GNSS dual-frequency RINEX observations into RTCM 3.2 frames.

    Emits:
    - `1006` (when ``use_1006=True`` and verified ``station_meta.antenna_delta_h_m``
      is finite and non-negative) or `1005`;
    - `1020` GLONASS ephemerides (strictly when GLONASS requested & valid FCN/ephs supplied);
    - `1230` GLONASS code-phase biases (strictly when caller supplies validated bias object);
    - `1074` (GPS L1/L2), `1084` (GLONASS L1/L2 FDMA), `1094` (Galileo E1/E5a or E1/E5b).
    """
    if not station_meta.truth_ready:
        raise MultiGnssRtcmError(
            f"refusing RTCM generation from unverified station {station_meta.station_id!r}"
        )
    if not 0 <= rtcm_station_id <= 4095:
        raise MultiGnssRtcmError(f"rtcm_station_id {rtcm_station_id} outside [0, 4095]")
    req_sys = tuple(dict.fromkeys(c.upper() for c in constellations))
    unsupported = [c for c in req_sys if c not in ("G", "R", "E")]
    if unsupported:
        raise MultiGnssRtcmError(f"unsupported constellation(s): {unsupported!r}")
    if galileo_band2 not in ("E5a", "E5b"):
        raise MultiGnssRtcmError(f"galileo_band2 must be 'E5a' or 'E5b', got {galileo_band2!r}")

    epochs = _filter_epochs(
        station_dataset.epochs,
        start_utc=start_utc,
        end_utc=end_utc,
        max_epochs=max_epochs,
    )
    if not epochs:
        raise MultiGnssRtcmError(f"no epochs available for {station_meta.station_id!r}")

    fcn_map: dict[int, int] = dict(glonass_fcn_map or {})
    for eph in glonass_ephemerides:
        fcn_map.setdefault(eph.satellite_id, eph.fcn)

    # First pass: inspect actual encodable constellations & per-epoch cells
    arc_state: dict[tuple[str, str], tuple[int, datetime, float]] = {}
    arc_records: list[IntegerArcOffset] = []
    excluded: dict[str, int] = defaultdict(int)
    seen_expected_sats: dict[str, set[str]] = defaultdict(set)
    seen_encoded_sats: dict[str, set[str]] = defaultdict(set)
    obs_encoded_count: dict[str, int] = defaultdict(int)
    obs_rejected_count: dict[str, int] = defaultdict(int)
    valid_epochs_by_sys: dict[str, int] = defaultdict(int)
    epoch_msm_records: list[tuple[str, list[tuple[MsmSystem, int, str, int, list[Msm4Cell]]]]] = []
    supported_sigs: dict[str, tuple[str, str]] = {}

    for ep_iso in epochs:
        sat_map = station_dataset.data.get(ep_iso, {})
        moment = datetime.fromisoformat(ep_iso)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        _week, tow_s = gps_datetime_to_tow(moment)
        gps_epoch_ms = int(round(tow_s * 1000.0)) % 604_800_000
        leaps = gps_utc_leap_seconds(moment)
        # GLONASS epoch: 3-bit DOW (0=Sun..6=Sat in UTC+3) + 27-bit ms of day (UTC+3)
        glo_tow = (tow_s - float(leaps) + 10_800.0) % 604_800.0
        glo_dow = int(glo_tow // 86_400.0) % 7
        glo_tod_ms = int(round((glo_tow % 86_400.0) * 1000.0)) % 86_400_000
        glo_epoch_raw = (glo_dow << 27) | (glo_tod_ms & 0x07FFFFFF)

        cells_by_sys: dict[str, list[Msm4Cell]] = defaultdict(list)

        for sat_id in sorted(sat_map):
            sc = sat_id[0]
            if sc not in req_sys:
                excluded[f"unrequested_{sc}_skipped"] += 1
                continue
            seen_expected_sats[sc].add(sat_id)
            try:
                prn = int(sat_id[1:])
            except ValueError:
                excluded["invalid_prn_skipped"] += 1
                obs_rejected_count[sc] += 1
                continue

            obs = sat_map[sat_id]
            if sc == "G":
                if not (1 <= prn <= 32):
                    excluded["gps_prn_out_of_range"] += 1
                    obs_rejected_count[sc] += 1
                    continue
                p1_m = obs.values.get("C1")
                p2_m = (
                    obs.values.get("P2")
                    if obs.values.get("P2") is not None
                    else obs.values.get("C2")
                )
                l1_c = obs.values.get("L1")
                l2_c = obs.values.get("L2")
                s1, s2 = obs.values.get("S1"), obs.values.get("S2")
                lli1, lli2 = obs.lli.get("L1") or 0, obs.lli.get("L2") or 0
                wl1, wl2 = GPS_L1_WAVELENGTH_M, GPS_L2_WAVELENGTH_M
                sig1, sig2 = GPS_SIGNAL_1C, GPS_SIGNAL_2P
                code1, code2 = "1C", "2P"
            elif sc == "R":
                if not (1 <= prn <= 24):
                    excluded["glo_slot_out_of_range"] += 1
                    obs_rejected_count[sc] += 1
                    continue
                if prn not in fcn_map:
                    excluded["glo_missing_fcn_skipped"] += 1
                    obs_rejected_count[sc] += 1
                    continue
                p1_m = obs.values.get("C1")
                use_p2 = obs.values.get("P2") is not None
                p2_m = obs.values.get("P2") if use_p2 else obs.values.get("C2")
                l1_c = obs.values.get("L1")
                l2_c = obs.values.get("L2")
                s1, s2 = obs.values.get("S1"), obs.values.get("S2")
                lli1, lli2 = obs.lli.get("L1") or 0, obs.lli.get("L2") or 0
                wl1, wl2 = glonass_wavelengths_m(fcn_map[prn])
                sig1 = GLONASS_SIGNAL_1C
                sig2 = GLONASS_SIGNAL_2P if use_p2 else GLONASS_SIGNAL_2C
                code1, code2 = "1C", ("2P" if use_p2 else "2C")
            else:  # Galileo ("E")
                if not (1 <= prn <= 36):
                    excluded["gal_prn_out_of_range"] += 1
                    obs_rejected_count[sc] += 1
                    continue
                p1_m = obs.values.get("C1")
                l1_c = obs.values.get("L1")
                if galileo_band2 == "E5a":
                    p2_m, l2_c = obs.values.get("C5"), obs.values.get("L5")
                    lli2 = obs.lli.get("L5") or 0
                    s2 = obs.values.get("S5")
                    wl2 = SPEED_OF_LIGHT_M_S / GALILEO_E5A_HZ
                    sig2, code2 = GALILEO_SIGNAL_5Q, "5Q"
                else:
                    p2_m, l2_c = obs.values.get("C7"), obs.values.get("L7")
                    lli2 = obs.lli.get("L7") or 0
                    s2 = obs.values.get("S7")
                    wl2 = SPEED_OF_LIGHT_M_S / GALILEO_E5B_HZ
                    sig2, code2 = GALILEO_SIGNAL_7Q, "7Q"
                s1 = obs.values.get("S1")
                lli1 = obs.lli.get("L1") or 0
                wl1 = SPEED_OF_LIGHT_M_S / GALILEO_E1_HZ
                sig1, code1 = GALILEO_SIGNAL_1C, "1C"

            if p1_m is None or p2_m is None or l1_c is None or l2_c is None:
                excluded[f"{sc}_incomplete_dual_freq_skipped"] += 1
                obs_rejected_count[sc] += 1
                continue
            if abs(p2_m - p1_m) > MAX_P2_C1_SPREAD_M:
                excluded[f"{sc}_code_spread_exceeded"] += 1
                obs_rejected_count[sc] += 1
                continue

            # Keep MSM4 cell limit <= 64 (max 32 dual-freq satellites per constellation/epoch)
            if len(cells_by_sys[sc]) + 2 > 64:
                excluded[f"{sc}_msm4_cell_limit_skipped"] += 1
                obs_rejected_count[sc] += 1
                continue

            for sig_code, sig_id, pr_m, ph_cyc, wl_m, lli, cnr in (
                (code1, sig1, p1_m, l1_c, wl1, lli1, s1),
                (code2, sig2, p2_m, l2_c, wl2, lli2, s2),
            ):
                key = (sat_id, sig_code)
                prev = arc_state.get(key)
                slip = bool(lli & 1)
                if prev is not None and not slip:
                    delta_n, prev_dt, prev_lock = prev
                    dt_s = (moment - prev_dt).total_seconds()
                    if 0.0 < dt_s <= max(effective_interval_s * 2.5, 90.0):
                        phase_m = (ph_cyc + delta_n) * wl_m
                        if abs(phase_m - p1_m) <= MAX_FINE_PHASE_REBASE_M:
                            lock_s = prev_lock + dt_s
                            arc_state[key] = (delta_n, moment, lock_s)
                            cells_by_sys[sc].append(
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
                delta_n = round((pr_m - ph_cyc * wl_m) / wl_m)
                phase_m = (ph_cyc + delta_n) * wl_m
                arc_state[key] = (delta_n, moment, 0.0)
                arc_records.append(
                    IntegerArcOffset(
                        satellite_id=sat_id,
                        signal_code=sig_code,
                        arc_start_epoch=ep_iso,
                        delta_cycles=delta_n,
                    )
                )
                cells_by_sys[sc].append(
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

            seen_encoded_sats[sc].add(sat_id)
            obs_encoded_count[sc] += 1
            supported_sigs.setdefault(sc, (code1, code2))

        active_for_ep: list[tuple[MsmSystem, int, str, int, list[Msm4Cell]]] = []
        for sc in ("G", "R", "E"):
            if cells_by_sys.get(sc):
                valid_epochs_by_sys[sc] += 1
                if sc == "G":
                    active_for_ep.append(
                        (MsmSystem.GPS, 1074, "MSM4_GPS_1074", gps_epoch_ms, cells_by_sys[sc])
                    )
                elif sc == "R":
                    active_for_ep.append(
                        (
                            MsmSystem.GLONASS,
                            1084,
                            "MSM4_GLONASS_1084",
                            glo_epoch_raw,
                            cells_by_sys[sc],
                        )
                    )
                else:
                    active_for_ep.append(
                        (
                            MsmSystem.GALILEO,
                            1094,
                            "MSM4_GALILEO_1094",
                            gps_epoch_ms,
                            cells_by_sys[sc],
                        )
                    )
        if active_for_ep:
            epoch_msm_records.append((moment.isoformat().replace("+00:00", "Z"), active_for_ep))

    if not epoch_msm_records:
        raise MultiGnssRtcmError(
            f"no multi-GNSS dual-frequency epochs survived encoding for {station_meta.station_id!r}"
        )

    encoded_sys = tuple(sc for sc in ("G", "R", "E") if valid_epochs_by_sys.get(sc, 0) > 0)
    has_gps = "G" in encoded_sys
    has_glo = "R" in encoded_sys
    has_gal = "E" in encoded_sys

    ant_h: float | None = None
    if (
        use_1006
        and station_meta.antenna_delta_h_m is not None
        and math.isfinite(station_meta.antenna_delta_h_m)
        and 0.0 <= station_meta.antenna_delta_h_m <= 6.5535
    ):
        ant_h = float(station_meta.antenna_delta_h_m)

    prov_payload: dict[str, Any] = {
        "encoder_version": PHASE14E_MULTIGNSS_ENCODER_VERSION,
        "run_id": run_id,
        "station_id": station_meta.station_id,
        "rtcm_station_id": rtcm_station_id,
        "reference_frame": station_meta.reference_frame,
        "constellations_encoded": list(encoded_sys),
        "antenna_height_m": ant_h,
        "epochs_encoded": len(epoch_msm_records),
        "operational_approved": False,
    }
    req_fp = fingerprint(prov_payload)

    frames: list[GeneratedCorrectionFrame] = []
    families_used: list[str] = []

    if ant_h is not None:
        m1006 = ReferenceStation1006(
            station_id=rtcm_station_id,
            itrf_realization_year=0,
            gps_indicator=has_gps,
            glonass_indicator=has_glo,
            galileo_indicator=has_gal,
            reference_station_indicator=False,
            ecef_x_m=station_meta.ecef_xyz_m[0],
            ecef_y_m=station_meta.ecef_xyz_m[1],
            ecef_z_m=station_meta.ecef_xyz_m[2],
            oscillator_indicator=True,
            quarter_cycle_indicator=0,
            antenna_height_m=ant_h,
        )
        frames.append(
            _wrap_frame(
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
            itrf_realization_year=0,
            gps_indicator=has_gps,
            glonass_indicator=has_glo,
            galileo_indicator=has_gal,
            reference_station_indicator=False,
            ecef_x_m=station_meta.ecef_xyz_m[0],
            ecef_y_m=station_meta.ecef_xyz_m[1],
            ecef_z_m=station_meta.ecef_xyz_m[2],
            oscillator_indicator=True,
            quarter_cycle_indicator=0,
        )
        frames.append(
            _wrap_frame(
                payload=m1005.encode(),
                message_family="REFERENCE_STATION_1005",
                message_number=1005,
                request_fp=req_fp,
            )
        )
        families_used.append("REFERENCE_STATION_1005")

    if has_glo:
        glo_ephs_for_encoded = [
            e for e in glonass_ephemerides if f"R{e.satellite_id:02d}" in seen_encoded_sats["R"]
        ]
        if not glo_ephs_for_encoded:
            raise MultiGnssRtcmError(
                "GLONASS 1084 encoded without matching RTCM 1020 broadcast ephemerides"
            )
        for eph1020 in glo_ephs_for_encoded:
            frames.append(
                _wrap_frame(
                    payload=eph1020.encode(),
                    message_family="GLONASS_EPHEMERIS_1020",
                    message_number=1020,
                    request_fp=req_fp,
                )
            )
        families_used.append("GLONASS_EPHEMERIS_1020")
        if glonass_bias_1230 is not None:
            frames.append(
                _wrap_frame(
                    payload=glonass_bias_1230.encode(),
                    message_family="GLONASS_CODE_PHASE_BIAS_1230",
                    message_number=1230,
                    request_fp=req_fp,
                )
            )
            families_used.append("GLONASS_CODE_PHASE_BIAS_1230")

    for _ep_utc, active_for_ep in epoch_msm_records:
        for idx_s, (msm_sys, msg_no, fam, ep_val, cell_list) in enumerate(active_for_ep):
            is_multi = idx_s < len(active_for_ep) - 1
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
                cells=tuple(cell_list),
            )
            frames.append(
                _wrap_frame(
                    payload=msg.encode(),
                    message_family=fam,
                    message_number=msg_no,
                    request_fp=req_fp,
                )
            )
            if fam not in families_used:
                families_used.append(fam)

    stream_bytes = b"".join(f.raw_bytes for f in frames)
    stream_sha = hashlib.sha256(stream_bytes).hexdigest()
    msg_counts = dict(sorted(Counter(str(f.message_number) for f in frames).items()))

    accounting: dict[str, dict[str, Any]] = {}
    for sc in req_sys:
        exp_sats = sorted(seen_expected_sats.get(sc, set()))
        enc_sats = sorted(seen_encoded_sats.get(sc, set()))
        miss_sats = sorted(set(exp_sats) - set(enc_sats))
        accounting[sc] = {
            "expected_satellites": exp_sats,
            "expected_satellite_count": len(exp_sats),
            "encoded_satellites": enc_sats,
            "encoded_satellite_count": len(enc_sats),
            "missing_satellites": miss_sats,
            "encoded_sat_observations": obs_encoded_count.get(sc, 0),
            "rejected_sat_observations": obs_rejected_count.get(sc, 0),
            "valid_epochs": valid_epochs_by_sys.get(sc, 0),
            "epoch_completeness_pct": round(
                100.0 * valid_epochs_by_sys.get(sc, 0) / max(1, len(epochs)), 2
            ),
            "supported_signals": list(supported_sigs.get(sc, ())),
        }

    artifact = CorrectionStreamArtifact(
        schema_version="nlgcp.correction_stream.v1",
        stream_id=f"gen-mgnss-{station_meta.station_id.lower()}-{stream_sha[:12]}",
        decision_id=run_id,
        mode="SINGLE_BASE_MULTIGNSS_RESEARCH",
        station_id=station_meta.station_id,
        virtual_station_id=None,
        message_families=tuple(families_used),
        generation_status=str(GenerationStatus.ENCODED),
        frame_source=f"phase14e:{PHASE14E_MULTIGNSS_ENCODER_VERSION}",
        validity_start=epoch_msm_records[0][0],
        validity_end=epoch_msm_records[-1][0],
        classification=str(OutputClassification.RESEARCH_VALIDATION),
        provenance_fingerprint=fingerprint({**prov_payload, "stream_sha256": stream_sha}),
    )

    return MultiGnssRtcmBundle(
        artifact=artifact,
        frames=tuple(frames),
        stream_bytes=stream_bytes,
        stream_sha256=stream_sha,
        rtcm_station_id=rtcm_station_id,
        station_id=station_meta.station_id,
        reference_frame=station_meta.reference_frame,
        constellations_requested=req_sys,
        constellations_encoded=encoded_sys,
        message_counts=msg_counts,
        first_epoch_utc=epoch_msm_records[0][0],
        last_epoch_utc=epoch_msm_records[-1][0],
        epoch_count=len(epoch_msm_records),
        glonass_fcn_map=fcn_map,
        integer_arc_offsets=tuple(arc_records),
        constellation_accounting=accounting,
        excluded_cells=dict(sorted(excluded.items())),
        supported_signals_by_constellation=supported_sigs,
        antenna_height_m=ant_h,
    )


def audit_multignss_rtcm_and_reconstruction(
    *,
    stream_bytes: bytes,
    raw_station_dataset: StationDataset,
    reconstructed_rinex3_path: Path,
    expected_base_ecef_m: tuple[float, float, float],
    expected_antenna_height_m: float | None,
    glonass_fcn_map: dict[int, int] | None = None,
    galileo_band2: str = "E5a",
) -> dict[str, Any]:
    """Independently decode multi-GNSS RTCM & quantify RINEX 3.02 reconstruction errors."""
    parsed_p9 = parse_stream(stream_bytes)
    p9_crc_fails = sum(1 for f in parsed_p9.frames if f.record.crc_status != CRCStatus.PASS)
    spec_res = decode_rtcm_stream_independent_spec(stream_bytes)
    spec_summary = spec_res["summary"]

    arp_frame = next(
        (f for f in spec_res["frames"] if f.get("message_number") in (1005, 1006)), None
    )
    decoded_arp: tuple[float, float, float] | None = None
    decoded_hgt: float | None = None
    arp_err_m: float | None = None
    hgt_err_m: float | None = None
    if arp_frame and arp_frame.get("decoded"):
        af = arp_frame["fields"]
        decoded_arp = (float(af["ecef_x_m"]), float(af["ecef_y_m"]), float(af["ecef_z_m"]))
        arp_err_m = round(math.dist(expected_base_ecef_m, decoded_arp), 6)
        if "antenna_height_m" in af:
            decoded_hgt = float(af["antenna_height_m"])
            if expected_antenna_height_m is not None:
                hgt_err_m = round(abs(decoded_hgt - expected_antenna_height_m), 6)

    decoded_sats_by_sys: dict[str, set[str]] = defaultdict(set)
    decoded_1020_fcns: dict[int, int] = {}
    for fr in spec_res["frames"]:
        if not fr.get("decoded"):
            continue
        mno = fr["message_number"]
        fields = fr["fields"]
        if mno == 1020:
            decoded_1020_fcns[int(fields["satellite_id"])] = int(fields["fcn"])
        elif mno in (1074, 1084, 1094):
            sc = {1074: "G", 1084: "R", 1094: "E"}[mno]
            for sat_num in fields["satellites"]:
                decoded_sats_by_sys[sc].add(f"{sc}{int(sat_num):02d}")

    # Parse convbin-reconstructed RINEX 3.02 across GPS, GLONASS, Galileo
    lines = reconstructed_rinex3_path.read_text(encoding="ascii", errors="replace").splitlines()
    obs_types: dict[str, list[str]] = {}
    rinex_version: str | None = None
    approx_xyz: tuple[float, float, float] | None = None
    ant_hen: tuple[float, float, float] | None = None
    in_hdr = True
    i = 0
    rec_epochs: set[str] = set()
    rec_sats_by_sys: dict[str, set[str]] = defaultdict(set)
    pr_errs_m: dict[str, list[float]] = defaultdict(list)
    ph_frac_errs_mm: dict[str, list[float]] = defaultdict(list)
    fcn_lookup = glonass_fcn_map or decoded_1020_fcns

    while i < len(lines):
        ln = lines[i]
        if in_hdr:
            lbl = ln[60:].strip()
            if lbl == "RINEX VERSION / TYPE":
                rinex_version = ln[:9].strip()
            elif lbl == "APPROX POSITION XYZ":
                pts = ln[:60].split()
                if len(pts) == 3:
                    approx_xyz = (float(pts[0]), float(pts[1]), float(pts[2]))
            elif lbl == "ANTENNA: DELTA H/E/N":
                pts = ln[:60].split()
                if len(pts) == 3:
                    ant_hen = (float(pts[0]), float(pts[1]), float(pts[2]))
            elif lbl == "SYS / # / OBS TYPES" and ln[0].strip():
                obs_types[ln[0].strip()] = ln[7:60].split()
            elif lbl == "END OF HEADER":
                in_hdr = False
            i += 1
            continue

        if ln.startswith(">"):
            p = ln[1:].split()
            if len(p) >= 8:
                yr, mo, dy, hh, mm = (int(p[k]) for k in range(5))
                ss = int(round(float(p[5])))
                nsat = int(p[7])
                ep_key = f"{yr:04d}-{mo:02d}-{dy:02d}T{hh:02d}:{mm:02d}:{ss:02d}.000000"
                rec_epochs.add(ep_key)
                raw_ep = raw_station_dataset.data.get(ep_key, {})
                for j in range(1, nsat + 1):
                    if i + j >= len(lines):
                        break
                    sln = lines[i + j]
                    if len(sln) < 4:
                        continue
                    sc = sln[0]
                    if sc not in ("G", "R", "E"):
                        continue
                    try:
                        prn = int(sln[1:3])
                    except ValueError:
                        continue
                    sid = f"{sc}{prn:02d}"
                    rec_sats_by_sys[sc].add(sid)
                    sys_cols = obs_types.get(sc, [])
                    raw_o = raw_ep.get(sid)
                    if raw_o is None or not sys_cols:
                        continue
                    vals: dict[str, float] = {}
                    for cidx, cname in enumerate(sys_cols):
                        seg = sln[3 + cidx * 16 : 3 + cidx * 16 + 14].strip()
                        if seg:
                            try:
                                vals[cname] = float(seg)
                            except ValueError:
                                continue
                    # Compare band-1 & band-2 code and fractional carrier-phase residuals
                    if sc == "G":
                        pairs = [
                            ("C1C", "C1", "L1C", "L1", GPS_L1_WAVELENGTH_M),
                            ("C2P", "P2", "L2P", "L2", GPS_L2_WAVELENGTH_M),
                        ]
                    elif sc == "R" and prn in fcn_lookup:
                        wl1, wl2 = glonass_wavelengths_m(fcn_lookup[prn])
                        c2_col = "C2P" if "C2P" in vals else "C2C"
                        l2_col = "L2P" if "L2P" in vals else "L2C"
                        r2_raw = "P2" if raw_o.values.get("P2") is not None else "C2"
                        pairs = [
                            ("C1C", "C1", "L1C", "L1", wl1),
                            (c2_col, r2_raw, l2_col, "L2", wl2),
                        ]
                    elif sc == "E":
                        c2_col, r2_raw, l2_col, rl2_raw, f2 = (
                            ("C5Q", "C5", "L5Q", "L5", GALILEO_E5A_HZ)
                            if galileo_band2 == "E5a"
                            else ("C7Q", "C7", "L7Q", "L7", GALILEO_E5B_HZ)
                        )
                        pairs = [
                            ("C1C", "C1", "L1C", "L1", SPEED_OF_LIGHT_M_S / GALILEO_E1_HZ),
                            (c2_col, r2_raw, l2_col, rl2_raw, SPEED_OF_LIGHT_M_S / f2),
                        ]
                    else:
                        pairs = []
                    for rc, rraw, lc, lraw, wl in pairs:
                        raw_pr = raw_o.values.get(rraw)
                        if rc in vals and raw_pr is not None:
                            pr_errs_m[sc].append(vals[rc] - float(raw_pr))
                        raw_ph = raw_o.values.get(lraw)
                        if lc in vals and raw_ph is not None:
                            diff_cyc = vals[lc] - float(raw_ph)
                            frac_cyc = diff_cyc - round(diff_cyc)
                            ph_frac_errs_mm[sc].append(frac_cyc * wl * 1000.0)
                i += 1 + nsat
                continue
        i += 1

    recon_by_sys: dict[str, Any] = {}
    for sc in ("G", "R", "E"):
        if sc not in decoded_sats_by_sys and sc not in rec_sats_by_sys:
            continue
        pe = pr_errs_m.get(sc, [])
        fe = ph_frac_errs_mm.get(sc, [])
        recon_by_sys[sc] = {
            "spec_decoded_satellites": sorted(decoded_sats_by_sys.get(sc, set())),
            "convbin_reconstructed_satellites": sorted(rec_sats_by_sys.get(sc, set())),
            "obs_types_reconstructed": obs_types.get(sc, []),
            "pseudorange_samples": len(pe),
            "pseudorange_rms_err_m": (
                round(math.sqrt(fmean(x * x for x in pe)), 6) if pe else None
            ),
            "pseudorange_max_abs_err_m": round(max(abs(x) for x in pe), 6) if pe else None,
            "carrier_phase_samples": len(fe),
            "carrier_phase_rms_err_mm": (
                round(math.sqrt(fmean(x * x for x in fe)), 4) if fe else None
            ),
            "carrier_phase_max_abs_err_mm": round(max(abs(x) for x in fe), 4) if fe else None,
        }

    return {
        "phase9_framing": {
            "frames_parsed": len(parsed_p9.frames),
            "crc_failures": p9_crc_fails,
            "passed": p9_crc_fails == 0 and len(parsed_p9.findings) == 0,
        },
        "clean_room_spec_decoder": {
            "total_frames": spec_summary["frame_count"],
            "decoded_count": spec_summary["decoded_count"],
            "crc_fail_count": spec_summary["crc_fail_count"],
            "message_histogram": spec_summary["message_histogram"],
            "decoded_arp_ecef_m": list(decoded_arp) if decoded_arp else None,
            "decoded_antenna_height_m": decoded_hgt,
            "arp_ecef_error_m": arp_err_m,
            "antenna_height_error_m": hgt_err_m,
            "decoded_1020_fcn_count": len(decoded_1020_fcns),
            "passed": (
                spec_summary["crc_fail_count"] == 0
                and spec_summary["decoded_count"] == spec_summary["frame_count"]
                and arp_err_m is not None
                and arp_err_m < 0.001
            ),
        },
        "convbin_reconstruction": {
            "rinex_version": rinex_version,
            "reconstructed_epochs": len(rec_epochs),
            "header_approx_xyz_m": list(approx_xyz) if approx_xyz else None,
            "header_antenna_hen_m": list(ant_hen) if ant_hen else None,
            "obs_types_by_sys": obs_types,
            "by_constellation": recon_by_sys,
        },
    }
