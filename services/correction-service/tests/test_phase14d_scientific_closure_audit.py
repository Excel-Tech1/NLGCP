"""Targeted tests for the Phase 14D Scientific Closure Audit.

Covers Section 14 requirements:
- Independent .pos parsing and deterministic metric recalculation.
- Exact FIX availability denominator behavior when epochs are missing.
- Missing and unmatched epoch handling.
- Reproducible RTKLIB cycle-slip trace identification and MSM4 quantization constants.
- Non-destructive synthetic diagnostic patching (original files remain immutable).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "scripts"))

from nlgcp_single_base.coordinates import EcefCoordinate  # noqa: E402
from run_phase14d_scientific_closure_audit import (  # noqa: E402
    LAM1,
    LAM2,
    MSM4_FINE_PH_RES_M,
    MSM4_FINE_PR_RES_M,
    _parse_trace_slips,
    _patch_rinex2_g04_epochs,
    compare_two_runs_independent,
    compute_independent_run_audit,
)


def _write_synthetic_pos(path: Path, rows: list[tuple[str, int, float, int]]) -> None:
    """Write a minimal SYNTHETIC TEST DATA RTKLIB .pos file."""
    header = [
        "% program   : rnx2rtkp ver.2.4.2",
        (
            "%  GPST                  latitude(deg) longitude(deg)  height(m)   Q  ns"
            "   sdn(m)   sde(m)   sdu(m)  sdne(m)  sdeu(m)  sdun(m) age(s)  ratio"
        ),
    ]
    # Truth ECEF -> lat=4.799425673, lon=6.978852492, h=45.6512 m
    body = [
        (
            f"2024/01/26 {hms}.000   4.799425673    6.978852492    45.6512   {q}  {ns:2d}"
            f"   0.0100   0.0100   0.0200   0.0000   0.0000   0.0000   0.00   {ratio:5.1f}"
        )
        for hms, q, ratio, ns in rows
    ]
    path.write_text("\n".join(header + body) + "\n", encoding="utf-8")


def test_independent_audit_determinism_missing_epochs_and_fix_denominator(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — verify FIX denominator uses expected 2,880 grid vs valid epochs."""
    truth = EcefCoordinate(6308877.98392, 772269.10256, 530087.60603)
    # 6 valid epochs (5 consecutive Q=1 with ratio=12.0, 1 Q=2 FLOAT) out of 2,880 expected
    pos_a = tmp_path / "a.pos"
    pos_b = tmp_path / "b.pos"
    rows_a = [
        ("00:00:00", 2, 1.1, 8),
        ("00:00:30", 1, 12.0, 8),
        ("00:01:00", 1, 12.0, 8),
        ("00:01:30", 1, 12.0, 8),
        ("00:02:00", 1, 12.0, 8),
        ("00:02:30", 1, 12.0, 8),
    ]
    # pos_b omits 00:02:30 -> tests unmatched epoch detection + persistence rejection (4 < 5)
    rows_b = rows_a[:-1]
    _write_synthetic_pos(pos_a, rows_a)
    _write_synthetic_pos(pos_b, rows_b)

    res_a1 = compute_independent_run_audit(
        pos_path=pos_a,
        truth_ecef=truth,
        obs_date="2024-01-26",
        baseline_km=105.553,
        ionosphere_corrected=True,
    )
    res_a2 = compute_independent_run_audit(
        pos_path=pos_a,
        truth_ecef=truth,
        obs_date="2024-01-26",
        baseline_km=105.553,
        ionosphere_corrected=True,
    )
    res_b = compute_independent_run_audit(
        pos_path=pos_b,
        truth_ecef=truth,
        obs_date="2024-01-26",
        baseline_km=105.553,
        ionosphere_corrected=True,
    )

    assert res_a1["metrics"] == res_a2["metrics"]
    assert res_a1["availability"]["expected_epochs"] == 2880
    assert res_a1["availability"]["valid_position_epochs"] == 6
    assert res_a1["availability"]["missing_epochs"] == 2874
    assert res_a1["availability"]["position_availability_pct_of_expected"] == pytest.approx(
        100.0 * 6 / 2880, abs=1e-4
    )
    # 5 persistent Q=1 epochs accepted -> distinct denominators over 2,880 vs 6
    assert res_a1["fix_audit"]["guard_accepted_fix_epochs"] == 5
    assert res_a1["fix_audit"]["guard_fix_availability_pct_of_expected"] == pytest.approx(
        100.0 * 5 / 2880, abs=1e-3
    )
    assert res_a1["fix_audit"]["guard_fix_availability_pct_of_valid"] == pytest.approx(
        100.0 * 5 / 6, abs=1e-3
    )
    # pos_b has only 4 consecutive Q=1 -> rejected by min_persistence_epochs=5
    assert res_b["fix_audit"]["guard_accepted_fix_epochs"] == 0
    assert res_b["fix_audit"]["guard_rejected_fix_epochs"] == 4
    assert res_b["fix_audit"]["guard_rejection_reasons"] == {"insufficient_persistence": 4}

    cmp = compare_two_runs_independent(res_a1, res_b)
    assert cmp["common_epochs"] == 5
    assert cmp["direct_only_epochs"] == 1
    assert cmp["rtcm_only_epochs"] == 0
    assert cmp["unmatched_epochs"] == 1


def test_cycle_slip_trace_parser_and_msm4_exact_resolutions(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — verify GF/LLI slip trace parsing and exact RTCM MSM4 LSB constants."""
    assert pytest.approx(0.0005584069677, rel=1e-9) == MSM4_FINE_PH_RES_M
    assert pytest.approx(0.0178690229654, rel=1e-9) == MSM4_FINE_PR_RES_M
    assert pytest.approx(0.1902936728, rel=1e-9) == LAM1
    assert pytest.approx(0.2442102134, rel=1e-9) == LAM2

    trace_path = tmp_path / "synthetic.trace"
    trace_path.write_text(
        "\n".join(
            [
                "2 01:06:00.00: slip detected (sat= 4 GF_L1_L2=-11.412 -11.362)",
                "2 01:06:30.00: slip detected (sat= 9 GF_L1_L2=-6.869 -6.815)",
                "2 01:05:00.00: slip detected (sat= 7 rcv=1 LLI1=1)",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    parsed = _parse_trace_slips(trace_path)
    assert parsed["gf_slip_count"] == 2
    assert parsed["lli_slip_count"] == 1
    assert parsed["gf_slips"][0]["sat"] == "G04"
    assert parsed["gf_slips"][0]["time_hms"] == "01:06:00.00"
    assert parsed["gf_slips"][0]["delta_gf_m"] == pytest.approx(0.050, abs=1e-6)


def test_synthetic_diagnostic_rinex_patch_does_not_mutate_source(tmp_path: Path) -> None:
    """SYNTHETIC TEST DATA — verify sensitivity patching writes an isolated copy only."""
    src = tmp_path / "source.24O"
    dst = tmp_path / "SYNTHETIC_DIAGNOSTIC_patched.24O"
    src.write_text(
        "\n".join(
            [
                "     2.11           OBSERVATION DATA    M (MIXED)           RINEX VERSION / TYPE",
                "     4    C1    L1    L2    P2                              # / TYPES OF OBSERV ",
                "                                                            END OF HEADER       ",
                " 24  1 26  1  6  0.0000000  0  1G04",
                "  20791371.379 7 109259570.331 7  85137434.841 5  20791372.976 5",
                "",
            ]
        ),
        encoding="ascii",
    )
    src_sha_before = hashlib.sha256(src.read_bytes()).hexdigest()
    _patch_rinex2_g04_epochs(
        src_rinex2=src,
        dst_rinex2=dst,
        replacements={"24 01 26 01 06 00": (109259570.333, 85137434.840)},
    )
    assert hashlib.sha256(src.read_bytes()).hexdigest() == src_sha_before
    dst_text = dst.read_text(encoding="ascii")
    assert "109259570.333 7" in dst_text
    assert "85137434.840 5" in dst_text


def test_preserved_audit_artifact_zero_discrepancies_when_available() -> None:
    """Verify preserved Phase 14D closure audit artifact confirms bit-exact repro & 0 diffs."""
    audit_json = Path(
        "/home/excellence/nlgcp-data/processed/phase14d-scientific-closure-audit/"
        "phase14d_scientific_closure_audit_summary.json"
    )
    if not audit_json.is_file():
        pytest.skip("External Phase 14D scientific closure audit artifact unavailable")
    data = json.loads(audit_json.read_text(encoding="utf-8"))
    assert len(data["part_c_summary_json_discrepancies"]) == 0
    assert all(v["bit_exact_pos_match"] for v in data["part_a_reproduction"].values())
    assert (
        data["part_a_isolated_diagnostics"]["static"]["config_c_isolated_g04_msm4_quantization"][
            "g04_0106_gf_slip_triggered"
        ]
        is False
    )
    assert (
        data["part_a_isolated_diagnostics"]["static"]["config_d2_synthetic_g04_above_threshold"][
            "g04_0106_gf_slip_triggered"
        ]
        is True
    )
