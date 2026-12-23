"""ADR-014 engine labelling: pinned vs container vs unverified binaries."""

from __future__ import annotations

from pathlib import Path

import pytest
from nlgcp_single_base.rtklib import (
    RECORDED_RNX2RTKP_SHA256,
    RtklibProvenance,
    rtklib_engine_id,
)


def _prov(sha: str, matches: bool) -> RtklibProvenance:
    return RtklibProvenance(
        repository="https://github.com/tomojitakasu/RTKLIB",
        tag="v2.4.2-p13",
        commit="71db0ffa0d9735697c6adfd06fdf766d0e5ce807",
        binary_path=Path("/tmp/rnx2rtkp"),
        binary_sha256=sha,
        help_probe="",
        matches_recorded_phase1_binary=matches,
    )


def test_pinned_binary_gets_pinned_label() -> None:
    assert (
        rtklib_engine_id(_prov(RECORDED_RNX2RTKP_SHA256, True))
        == "rtklib_2.4.2_p13_pinned"
    )


def test_container_rebuild_gets_container_label(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("NLGCP_RTKLIB_CONTAINER_PROVENANCE", "1")
    assert (
        rtklib_engine_id(_prov("0" * 64, False))
        == "rtklib_2.4.2_p13_container"
    )


def test_unverified_binary_without_container_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("NLGCP_RTKLIB_CONTAINER_PROVENANCE", raising=False)
    assert rtklib_engine_id(_prov("0" * 64, False)) == "rtklib_2.4.2_p13_unverified"
