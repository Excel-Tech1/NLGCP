"""AUD-14 data-root preflight tests (config helper, CLI, runtime attach)."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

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


def _load_script_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("preflight_data_root_script", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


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


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits")
def test_operator_check_skips_writable_access_but_default_does_not(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    (root / "processed").chmod(0o500)
    try:
        default = _run_cli("--data-root", str(root))
        assert default.returncode == 1
        assert "NOT_WRITABLE:processed" in default.stdout

        operator = _run_cli("--data-root", str(root), "--operator-check")
        assert operator.returncode == 0
        assert "PREFLIGHT OK" in operator.stdout
    finally:
        (root / "processed").chmod(0o700)


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits")
def test_api_write_check_current_identity(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    ok = _run_cli("--data-root", str(root), "--api-write-check")
    assert ok.returncode == 0
    assert "4 writable directories checked" in ok.stdout

    (root / "processed").chmod(0o500)
    try:
        denied = _run_cli("--data-root", str(root), "--api-write-check")
        assert denied.returncode == 1
        assert "NOT_WRITABLE:processed" in denied.stdout
    finally:
        (root / "processed").chmod(0o700)

    (root / "validation").rmdir()
    missing = _run_cli("--data-root", str(root), "--api-write-check")
    assert missing.returncode == 1
    assert "MISSING_DIRECTORY:validation" in missing.stdout


def test_api_write_check_rejects_create_and_env_file(tmp_path: Path) -> None:
    root = _make_root(tmp_path / "vault")
    created = _run_cli("--data-root", str(root), "--api-write-check", "--create")
    assert created.returncode == 2

    env_file = tmp_path / "dummy.env"
    env_file.write_text(
        "SOME_SECRET_SHOULD_NOT_PRINT=do-not-print-this-value\n"
        f"NLGCP_DATA_ROOT={root}\n",
        encoding="utf-8",
    )
    via_env = _run_cli("--env-file", str(env_file), "--api-write-check")
    assert via_env.returncode == 2
    assert "do-not-print-this-value" not in via_env.stdout
    assert "do-not-print-this-value" not in via_env.stderr


def test_two_identity_passes_and_never_prints_secrets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_script_module()
    root = _make_root(tmp_path / "vault")
    env_file = tmp_path / "dummy.env"
    env_file.write_text(
        "SOME_SECRET_SHOULD_NOT_PRINT=do-not-print-this-value\n"
        f"NLGCP_DATA_ROOT={root}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(module, "_run_api_identity_check", lambda _root: [])
    assert module.main(["--env-file", str(env_file), "--two-identity"]) == 0
    out = capsys.readouterr()
    assert "PREFLIGHT OK" in out.out
    assert "API uid 65532 writable check passed" in out.out
    assert "do-not-print-this-value" not in out.out
    assert "do-not-print-this-value" not in out.err


def test_two_identity_fails_closed_on_api_problem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_script_module()
    root = _make_root(tmp_path / "vault")
    monkeypatch.setattr(
        module, "_run_api_identity_check", lambda _root: ["NOT_WRITABLE:processed"]
    )
    assert module.main(["--data-root", str(root), "--two-identity"]) == 1
    out = capsys.readouterr()
    assert "NOT_WRITABLE:processed" in out.out
    assert "uid/gid 65532" in out.out


def test_two_identity_fails_closed_when_api_check_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_script_module()
    root = _make_root(tmp_path / "vault")
    monkeypatch.setattr(
        module, "_run_api_identity_check", lambda _root: ["API_IDENTITY_CHECK_UNAVAILABLE"]
    )
    assert module.main(["--data-root", str(root), "--two-identity"]) == 1
    out = capsys.readouterr()
    assert "API_IDENTITY_CHECK_UNAVAILABLE" in out.out


def test_two_identity_operator_failure_short_circuits_api_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_script_module()
    root = _make_root(tmp_path / "vault")
    (root / "validation").rmdir()
    calls: list[Path] = []

    def _record(checked: Path) -> list[str]:
        calls.append(checked)
        return []

    monkeypatch.setattr(module, "_run_api_identity_check", _record)
    assert module.main(["--data-root", str(root), "--two-identity"]) == 1
    out = capsys.readouterr()
    assert "MISSING_DIRECTORY:validation" in out.out
    assert calls == []


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits")
def test_api_identity_check_runs_directly_as_65532(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = _load_script_module()
    root = _make_root(tmp_path / "vault")
    monkeypatch.setattr(module, "_current_ids", lambda: (65532, 65532))
    assert module._run_api_identity_check(root) == []
    (root / "processed").chmod(0o500)
    try:
        assert module._run_api_identity_check(root) == ["NOT_WRITABLE:processed"]
    finally:
        (root / "processed").chmod(0o700)
