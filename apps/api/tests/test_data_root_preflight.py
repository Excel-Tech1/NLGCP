"""AUD-14 data-root preflight tests (config helper, CLI, runtime attach)."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from nlgcp_api import v1_router as router_module
from nlgcp_api.config import (
    REQUIRED_DATA_ROOT_DIRECTORIES,
    Settings,
    preflight_configured_data_root,
    preflight_data_root,
)
from nlgcp_api.runtime import supervisor

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / "scripts" / "preflight_data_root.py"


def _make_root(root: Path) -> Path:
    for name in REQUIRED_DATA_ROOT_DIRECTORIES:
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


@pytest.fixture(autouse=True)
def _preserve_runtime_state() -> Iterator[None]:
    state = router_module.control_plane_state
    saved_runtime = state.runtime_status
    saved_root = None
    from nlgcp_api.config import settings

    saved_root = settings.data_root
    yield
    supervisor.detach()
    state.runtime_status = saved_runtime
    settings.data_root = saved_root


def test_valid_existing_root_passes(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    assert preflight_data_root(root) == []


def test_missing_root_without_create_fails_closed(tmp_path: Path) -> None:
    assert preflight_data_root(tmp_path / "absent") == ["DATA_ROOT_MISSING"]


def test_creatable_root_is_created_only_with_explicit_create(tmp_path: Path) -> None:
    root = tmp_path / "new-vault"
    assert preflight_data_root(root, create=True) == []
    assert all((root / name).is_dir() for name in REQUIRED_DATA_ROOT_DIRECTORIES)


def test_missing_subdirectory_reported_and_creatable(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    (root / "processed").rmdir()
    assert preflight_data_root(root) == ["MISSING_DIRECTORY:processed"]
    assert preflight_data_root(root, create=True) == []
    assert (root / "processed").is_dir()


def test_file_instead_of_directory_rejected(tmp_path: Path) -> None:
    file_root = tmp_path / "a-file"
    file_root.write_text("x", encoding="utf-8")
    assert preflight_data_root(file_root) == ["DATA_ROOT_NOT_DIRECTORY"]

    root = _make_root(tmp_path / "vault")
    (root / "raw").rmdir()
    (root / "raw").write_text("x", encoding="utf-8")
    assert preflight_data_root(root) == ["NOT_DIRECTORY:raw"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits")
def test_unwritable_processed_directory_rejected(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    (root / "processed").chmod(0o500)
    try:
        assert preflight_data_root(root) == ["NOT_WRITABLE:processed"]
    finally:
        (root / "processed").chmod(0o700)


def test_symlink_subdirectory_rejected(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "processed").rmdir()
    (root / "processed").symlink_to(outside, target_is_directory=True)
    assert preflight_data_root(root) == ["SYMLINK:processed"]


def test_symlink_root_rejected(tmp_path: Path) -> None:
    real = _make_root(tmp_path / "real-vault")
    link = tmp_path / "linked-vault"
    link.symlink_to(real, target_is_directory=True)
    assert preflight_data_root(link) == ["DATA_ROOT_SYMLINK"]


def test_unconfigured_root_fails_closed() -> None:
    assert preflight_configured_data_root(Settings(data_root=None)) == [
        "DATA_ROOT_NOT_CONFIGURED"
    ]


def test_cli_missing_subdir_fails_then_create_passes(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    (root / "validation").rmdir()
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--data-root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    assert "MISSING_DIRECTORY:validation" in proc.stdout

    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--data-root", str(root), "--create"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "PREFLIGHT OK" in proc.stdout


def test_cli_env_file_reads_only_data_root(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    env_file = tmp_path / "dummy.env"
    env_file.write_text(
        "SOME_SECRET_SHOULD_NOT_PRINT=do-not-print-this-value\n"
        f"NLGCP_DATA_ROOT={root}\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--env-file", str(env_file)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "do-not-print-this-value" not in proc.stdout
    assert "do-not-print-this-value" not in proc.stderr


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits")
def test_runtime_attach_degrades_when_preflight_fails(tmp_path: Path) -> None:
    from nlgcp_api.config import settings

    root = _make_root(tmp_path / "vault")
    (root / "processed").chmod(0o500)
    settings.data_root = root
    try:
        status = supervisor.attach()
        assert status["state"] == "DEGRADED"
        assert status["data_root_preflight"] == "FAILED"
        assert status["data_root_problems"] == ["NOT_WRITABLE:processed"]
        # Nothing attached behind a failed preflight.
        assert router_module.control_plane_state.replay_orchestrator is None
    finally:
        (root / "processed").chmod(0o700)
        supervisor.detach()
