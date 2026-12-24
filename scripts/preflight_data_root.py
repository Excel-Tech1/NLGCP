#!/usr/bin/env python3
"""Deployment data-root preflight (AUD-14).

Validates that the configured NLGCP data root exists, contains the
required vault subdirectories, contains no symlink subdirectories, keeps
every subdirectory inside the root, and is readable/writable as the
current process requires. Mirrors ``preflight_data_root`` in
``apps/api/src/nlgcp_api/config.py`` (same problem codes) but is
stdlib-only so it can run on a bare deployment host before any image
exists.

Creation is explicit: without ``--create`` the check is read-only and a
missing root is a failure. ``deploy.sh`` passes ``--create`` — that is
the one auditable place where deployment directories are created.
Existing data is never deleted or overwritten.

Usage:
    preflight_data_root.py [--env-file .env.deploy] [--data-root PATH] [--create]

Exit 0 with an OK summary, or exit 1 listing problem codes (subdirectory
names only — no secret values are read beyond NLGCP_DATA_ROOT itself).
"""

from __future__ import annotations

import argparse
import os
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


def preflight_data_root(root: Path, *, create: bool = False) -> list[str]:
    """Same checks/codes as apps/api config.preflight_data_root."""
    problems: list[str] = []
    if root.is_symlink():
        return ["DATA_ROOT_SYMLINK"]
    if not root.exists():
        if not create:
            return ["DATA_ROOT_MISSING"]
        try:
            root.mkdir(parents=True, exist_ok=True)
        except OSError:
            return ["DATA_ROOT_NOT_CREATABLE"]
    if not root.is_dir():
        return ["DATA_ROOT_NOT_DIRECTORY"]

    resolved_root = root.resolve()
    for name in REQUIRED_DIRECTORIES:
        subdir = root / name
        if subdir.is_symlink():
            problems.append(f"SYMLINK:{name}")
            continue
        if not subdir.exists():
            if create:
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
            if not os.access(subdir, os.W_OK | os.X_OK):
                problems.append(f"NOT_WRITABLE:{name}")
        elif not os.access(subdir, os.R_OK | os.X_OK):
            problems.append(f"NOT_READABLE:{name}")
    return problems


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
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value or None
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", default=None, help="data root path (overrides env)")
    parser.add_argument("--env-file", default=None, help="env file to read NLGCP_DATA_ROOT from")
    parser.add_argument(
        "--create",
        action="store_true",
        help="create the data root and any missing required subdirectories",
    )
    args = parser.parse_args(argv)

    raw_root = args.data_root
    if raw_root is None and args.env_file is not None:
        raw_root = data_root_from_env_file(Path(args.env_file))
    if raw_root is None:
        raw_root = os.environ.get("NLGCP_DATA_ROOT") or None
    if raw_root is None:
        print("DATA-ROOT PREFLIGHT FAILED: DATA_ROOT_NOT_CONFIGURED")
        return 1

    root = Path(raw_root).expanduser()
    problems = preflight_data_root(root, create=args.create)
    if problems:
        print("DATA-ROOT PREFLIGHT FAILED:")
        for problem in problems:
            print(f"  {problem}")
        print("Refusing to continue: fix the data root (see runbook) and re-run.")
        return 1
    print(f"DATA-ROOT PREFLIGHT OK ({len(REQUIRED_DIRECTORIES)} required directories checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
