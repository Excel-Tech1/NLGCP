"""WS7 field-scorer tests (sprint S3).

SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS
The ``.pos`` fixtures below are hand-built rows at a known geodetic
coordinate purely to exercise the scorer arithmetic and fail-closed
behaviour. They are not observations and carry no scientific meaning.
Real-evidence dry-run parity is recorded in the sprint report
(2026-12-14 Phase 14D file reproduced: H RMS 0.02654 m, 1065 guard FIX).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from nlgcp_correction_service.field_scoring import score_pos_against_truth
from nlgcp_single_base.coordinates import GeodeticCoordinate, geodetic_to_ecef

LAT, LON, H = 4.638406410, 7.916622433, 43.5689
HEADER = (
    "% program   : synthetic-test-fixture\n"
    "% (lat/lon/height=WGS84/ellipsoidal,Q=1:fix,2:float,3:sbas,4:dgps,"
    "5:single,6:ppp,ns=# of satellites)\n"
    "%  GPST                  latitude(deg) longitude(deg)  height(m)   Q  ns   "
    "sdn(m)   sde(m)   sdu(m)  sdne(m)  sdeu(m)  sdun(m) age(s)  ratio\n"
)


def _row(sec: int, *, lat: float = LAT, q: int = 2, age: float = 1.0, ratio: float = 6.0) -> str:
    return (
        f"2024/01/26 00:{sec // 60:02d}:{sec % 60:02d}.000   {lat:.9f}   {LON:.9f}    "
        f"{H:.4f}   {q}   9   0.0100   0.0100   0.0200   0.0000   0.0000   0.0000 "
        f"  {age:.2f}    {ratio:.1f}\n"
    )


def _truth_xyz() -> tuple[float, float, float]:
    ecef = geodetic_to_ecef(GeodeticCoordinate(LAT, LON, H))
    return (ecef.x_m, ecef.y_m, ecef.z_m)


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "synthetic.pos"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_scorer_exact_truth_gives_zero_error_and_ttff(tmp_path: Path) -> None:
    body = "".join(_row(s, q=(1 if s >= 60 else 2), age=2.0) for s in range(0, 120, 30))
    result = score_pos_against_truth(
        _write(tmp_path, body),
        truth_ecef_xyz_m=_truth_xyz(),
        truth_source="synthetic-test-control",
        expected_epochs=4,
    )
    assert result["metrics"]["horizontal"]["rms_m"] < 1e-4
    assert result["metrics"]["valid_epochs"] == 4
    assert result["ttff_s"] == 60.0
    assert result["correction_age_s"]["mean"] == 2.0
    assert result["pdop"] == "UNAVAILABLE_FROM_POS"
    assert result["truth"]["source"] == "synthetic-test-control"


def test_scorer_detects_known_offset(tmp_path: Path) -> None:
    # +0.00001 deg latitude ~ +1.11 m north error, must show up in RMS.
    body = "".join(_row(s, lat=LAT + 0.00001) for s in range(0, 90, 30))
    result = score_pos_against_truth(
        _write(tmp_path, body),
        truth_ecef_xyz_m=_truth_xyz(),
        truth_source="synthetic-test-control",
        expected_epochs=3,
    )
    assert result["metrics"]["horizontal"]["rms_m"] > 1.0


def test_scorer_fails_closed(tmp_path: Path) -> None:
    good = _write(tmp_path, _row(0))
    with pytest.raises(ValueError, match="truth_source"):
        score_pos_against_truth(
            good, truth_ecef_xyz_m=_truth_xyz(), truth_source="  "
        )
    with pytest.raises(ValueError, match="terrestrial"):
        score_pos_against_truth(
            good, truth_ecef_xyz_m=(1.0, 2.0, 3.0), truth_source="synthetic-test-control"
        )
    with pytest.raises(ValueError, match="not found"):
        score_pos_against_truth(
            tmp_path / "missing.pos",
            truth_ecef_xyz_m=_truth_xyz(),
            truth_source="synthetic-test-control",
        )
    empty = tmp_path / "empty.pos"
    empty.write_text(HEADER, encoding="utf-8")
    with pytest.raises(ValueError, match="no valid solution epochs"):
        score_pos_against_truth(
            empty, truth_ecef_xyz_m=_truth_xyz(), truth_source="synthetic-test-control"
        )
