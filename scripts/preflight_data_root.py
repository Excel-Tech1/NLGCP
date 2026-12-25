#!/usr/bin/env python3
"""Deployment data-root preflight (AUD-14).

Validates that the configured NLGCP data root exists, contains the
required vault subdirectories, contains no symlink subdirectories, keeps
every subdirectory inside the root, and is accessible as required. The
problem codes mirror ``preflight_data_root`` in
``apps/api/src/nlgcp_api/config.py`` but this script is stdlib-only so it
can run on a bare deployment host before any image exists.

Two identities (D05)
--------------------
On the deployment host the writable subdirectories
(``manifests/working/processed/validation``) are intentionally owned by
the API container user UID/GID 65532 with mode 700. The operator account
therefore legitimately has *no* access to them, and a single-identity
operator check would report false ``NOT_WRITABLE`` failures. Deployment
preflight hence uses two distinct validations:

A. Operator identity (``--operator-check``): data-root and
   subdirectory existence, types, symlink and containment checks, plus
   read+execute on the read-only subdirectories. No access check is
   applied to the writable subdirectories by this identity.
B. API identity UID/GID 65532 (``--api-write-check``): write+execute on
   the four writable subdirectories only. This mode never reads an env
   file and never creates anything, so UID 65532 never needs to read
   ``.env.deploy`` or traverse the operator's home directory; locally it
   is run with this script supplied on stdin, e.g.::

       sudo setpriv --reuid=65532 --regid=65532 --clear-groups \
         python3 - --data-root /srv/nlgcp-data --api-write-check \
         < scripts/preflight_data_root.py

``--two-identity`` runs A then B (spawning B via a fixed-argv
``sudo -n setpriv`` invocation with this script fed on stdin) and fails
closed if either phase fails or cannot run. ``deploy.sh`` uses
``--two-identity``. The default with no mode flag keeps the legacy
single-identity behaviour for single-user lab/restore use, where the
checking identity is the owner of every directory. Inside the API
container ``config.preflight_data_root`` remains the correct check:
that process already runs as UID 65532.

This preflight never changes ownership or permissions. Creation is
explicit: without ``--create`` the operator check is read-only and a
missing root is a failure. ``deploy.sh`` passes ``--create`` together
with ``--two-identity`` — that is the one auditable place where
deployment directories are created. A writable subdirectory newly
created by the operator is owned by the operator, so the API-identity
phase correctly fails until it is ``chown``ed to 65532 as documented in
the runbook; this script never performs that ``chown`` itself. Existing
data is never deleted or overwritten.

Usage:
    preflight_data_root.py [--env-file .env.deploy] [--data-root PATH]
                           [--create] [--operator-check]
                           [--two-identity]
    preflight_data_root.py --data-root PATH --api-write-check   # as UID 65532

Exit 0 with an OK summary, or exit 1 listing problem codes
(subdirectory names only — no secret values are read beyond
NLGCP_DATA_ROOT itself, and that only by the operator identity).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REQUIRED_DIRECTORIES = (
    "00-deliveries",
    "raw",
    "metadata",
    "external-products",
    "manifests",
    "quarantine",
    "working",
    "processed",
    "validation",
)
WRITABLE_DIRECTORIES = ("manifests", "working", "processed", "validation")

API_UID = 65532
API_GID = 65532
API_CHECK_TIMEOUT_SECONDS = 30
_PROBLEM_PREFIXES = (
    "DATA_ROOT_",
    "MISSING_DIRECTORY:",
    "NOT_WRITABLE:",
    "NOT_READABLE:",
    "NOT_DIRECTORY:",
    "NOT_CREATABLE:",
    "SYMLINK:",
    "ESCAPES_ROOT:",
)


def _current_ids() -> tuple[int, int]:
    geteuid = getattr(os, "geteuid", None)
    getegid = getattr(os, "getegid", None)
    return (
        geteuid() if geteuid is not None else -1,
        getegid() if getegid is not None else -1,
    )


def preflight_data_root(
    root: Path,
    *,
    create: bool = False,
    check_writable_access: bool = True,
    writable_only: bool = False,
) -> list[str]:
    """Validate ``root``; problem codes match ``config.preflight_data_root``.

    ``check_writable_access=False`` is the operator phase: writable
    subdirectories are validated structurally but their access is
    assessed by the API identity instead. ``writable_only=True`` is the
    API-identity phase: only the writable subdirectories are assessed
    (write+execute for the current identity) and nothing is created.
    """
    problems: list[str] = []
    if root.is_symlink():
        return ["DATA_ROOT_SYMLINK"]
    if not root.exists():
        if not create or writable_only:
            return ["DATA_ROOT_MISSING"]
        try:
            root.mkdir(parents=True, exist_ok=True)
        except OSError:
            return ["DATA_ROOT_NOT_CREATABLE"]
    if not root.is_dir():
        return ["DATA_ROOT_NOT_DIRECTORY"]

    resolved_root = root.resolve()
    names = WRITABLE_DIRECTORIES if writable_only else REQUIRED_DIRECTORIES
    for name in names:
        subdir = root / name
        if subdir.is_symlink():
            problems.append(f"SYMLINK:{name}")
            continue
        if not subdir.exists():
            if create and not writable_only:
                try:
                    subdir.mkdir(parents=True, exist_ok=True)
                except OSError:
                    problems.append(f"NOT_CREATABLE:{name}")
                    continue
            else:
                problems.append(f"MISSING_DIRECTORY:{name}")
                continue
        if not subdir.is_dir():
            problems.append(f"NOT_DIRECTORY:{name}")
            continue
        if subdir.resolve().parent != resolved_root:
            problems.append(f"ESCAPES_ROOT:{name}")
            continue
        if name in WRITABLE_DIRECTORIES:
            if check_writable_access and not os.access(subdir, os.W_OK | os.X_OK):
                problems.append(f"NOT_WRITABLE:{name}")
        elif not os.access(subdir, os.R_OK | os.X_OK):
            problems.append(f"NOT_READABLE:{name}")
    return problems


def _extract_problem_codes(text: str) -> list[str]:
    codes: list[str] = []
    for line in text.splitlines():
        token = line.strip().lstrip("-").strip()
        token = token.split()[0] if token else ""
        if token.startswith(_PROBLEM_PREFIXES) and token not in codes:
            codes.append(token)
    return codes


def _run_api_identity_check(root: Path) -> list[str]:
    """Run the API-identity (UID/GID 65532) writable check for ``root``.

    When the current identity already is 65532 the check runs in-process.
    Otherwise this script re-invokes itself as UID/GID 65532 via a
    fixed-argv ``sudo -n setpriv`` command, feeding its own source on
    stdin so the unprivileged identity never opens the script file, an
    env file, or anything under the operator's home. Any failure to run
    the check fails closed as ``API_IDENTITY_CHECK_UNAVAILABLE``.
    """
    if _current_ids() == (API_UID, API_GID):
        return preflight_data_root(root, writable_only=True)

    sudo = shutil.which("sudo")
    setpriv = shutil.which("setpriv")
    script_file = globals().get("__file__")
    if sudo is None or setpriv is None or not script_file:
        return ["API_IDENTITY_CHECK_UNAVAILABLE"]
    try:
        source = Path(script_file).read_text(encoding="utf-8")
    except OSError:
        return ["API_IDENTITY_CHECK_UNAVAILABLE"]

    command = [
        sudo,
        "-n",
        setpriv,
        f"--reuid={API_UID}",
        f"--regid={API_GID}",
        "--clear-groups",
        sys.executable or "python3",
        "-",
        f"--data-root={root.resolve()}",
        "--api-write-check",
    ]
    try:
        proc = subprocess.run(
            command,
            input=source,
            capture_output=True,
            text=True,
            timeout=API_CHECK_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ["API_IDENTITY_CHECK_UNAVAILABLE"]
    if proc.returncode == 0:
        return []
    codes = _extract_problem_codes(proc.stdout)
    return codes or ["API_IDENTITY_CHECK_UNAVAILABLE"]


def data_root_from_env_file(env_file: Path) -> str | None:
    """Read only NLGCP_DATA_ROOT from an env file (values never printed)."""
    try:
        lines = env_file.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("NLGCP_DATA_ROOT="):
            value = stripped.split("=", 1)[1].strip()
            if len(value) >= 2 and value[-1] == value[0] and value[0] in "\"'":
                value = value[1:-1]
            return value or None
    return None


def _fail(problems: list[str]) -> int:
    print("DATA-ROOT PREFLIGHT FAILED:")
    for problem in problems:
        print(f"  {problem}")
    print("Refusing to continue: fix the data root (see runbook) and re-run.")
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", default=None, help="data root path (overrides env)")
    parser.add_argument("--env-file", default=None, help="env file to read NLGCP_DATA_ROOT from")
    parser.add_argument(
        "--create",
        action="store_true",
        help="create the data root and any missing required subdirectories (operator only)",
    )
    parser.add_argument(
        "--operator-check",
        action="store_true",
        help="operator phase only: structure + read checks, no writable-access check",
    )
    parser.add_argument(
        "--api-write-check",
        action="store_true",
        help="API-identity phase only (run as UID/GID 65532): writable write+execute",
    )
    parser.add_argument(
        "--two-identity",
        action="store_true",
        help="operator phase, then API-identity writable check; fail closed if either fails",
    )
    args = parser.parse_args(argv)

    modes = sum(
        bool(flag) for flag in (args.operator_check, args.api_write_check, args.two_identity)
    )
    if modes > 1:
        parser.error(
            "--operator-check, --api-write-check and --two-identity are mutually exclusive"
        )
    if args.api_write_check and args.create:
        parser.error("--api-write-check never creates directories; remove --create")
    if args.api_write_check and args.env_file is not None:
        parser.error(
            "--api-write-check does not read env files (UID 65532 must never read "
            ".env.deploy); pass --data-root explicitly"
        )

    raw_root = args.data_root
    if raw_root is None and args.env_file is not None:
        raw_root = data_root_from_env_file(Path(args.env_file))
    if raw_root is None:
        raw_root = os.environ.get("NLGCP_DATA_ROOT") or None
    if raw_root is None:
        print("DATA-ROOT PREFLIGHT FAILED: DATA_ROOT_NOT_CONFIGURED")
        return 1

    root = Path(raw_root).expanduser()

    if args.api_write_check:
        problems = preflight_data_root(root, writable_only=True)
        if problems:
            return _fail(problems)
        print(
            f"DATA-ROOT PREFLIGHT OK ({len(WRITABLE_DIRECTORIES)} writable directories "
            f"checked as uid/gid {API_UID})"
        )
        return 0

    if args.operator_check or args.two_identity:
        problems = preflight_data_root(root, create=args.create, check_writable_access=False)
        if problems:
            return _fail(problems)
        if args.operator_check:
            print(
                f"DATA-ROOT PREFLIGHT OK ({len(REQUIRED_DIRECTORIES)} required directories checked)"
            )
            return 0
        api_problems = _run_api_identity_check(root)
        if api_problems:
            print("DATA-ROOT PREFLIGHT FAILED:")
            for problem in api_problems:
                print(f"  {problem}")
            if "API_IDENTITY_CHECK_UNAVAILABLE" in api_problems:
                print(
                    "API-identity check could not run: sudo/setpriv unavailable or "
                    "unusable non-interactively. Run --api-write-check standalone via "
                    "sudo setpriv (see script docstring) or fix sudo for the operator."
                )
            else:
                print(
                    f"API identity (uid/gid {API_UID}) writable check failed; writable "
                    "subdirectories must be owned by UID/GID 65532 (see runbook)."
                )
            print("Refusing to continue: fix the data root (see runbook) and re-run.")
            return 1
        print(
            f"DATA-ROOT PREFLIGHT OK ({len(REQUIRED_DIRECTORIES)} required directories checked"
            "; operator structure + API uid 65532 writable check passed)"
        )
        return 0

    problems = preflight_data_root(root, create=args.create)
    if problems:
        return _fail(problems)
    print(f"DATA-ROOT PREFLIGHT OK ({len(REQUIRED_DIRECTORIES)} required directories checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
