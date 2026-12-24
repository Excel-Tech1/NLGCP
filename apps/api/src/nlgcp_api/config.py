"""Environment-backed API configuration."""

from __future__ import annotations

import hashlib
import hmac
import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REQUIRED_DATA_ROOT_DIRECTORIES = (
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

# Subdirectories the API runtime writes to (processing outputs, replay
# working state, manifests, validation artefacts). These match the
# read-write submounts in both Compose files; every other required
# directory is treated as read-only (immutable raw archive side).
WRITABLE_DATA_ROOT_DIRECTORIES = ("manifests", "working", "processed", "validation")


def preflight_data_root(root: Path, *, create: bool = False) -> list[str]:
    """Validate a data root for safe runtime use (AUD-14).

    Returns a list of stable problem codes (empty means OK). Codes carry
    only required-subdirectory names — never host paths or secrets — so
    they are safe to surface in status payloads and logs.

    Checks: root configured/existing directory (created only when
    ``create`` is explicitly permitted), no symlink root or subdirectories,
    every required subdirectory present (created only with ``create``),
    every subdirectory resolving inside the root, and access rights
    (write+execute for writable subdirectories, read+execute for the
    rest) for the *current* process identity — which, in the deployment
    container, is the unprivileged runtime user, so a pass here is a real
    guarantee rather than a host-side guess.
    """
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
    for name in REQUIRED_DATA_ROOT_DIRECTORIES:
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
        if name in WRITABLE_DATA_ROOT_DIRECTORIES:
            if not os.access(subdir, os.W_OK | os.X_OK):
                problems.append(f"NOT_WRITABLE:{name}")
        elif not os.access(subdir, os.R_OK | os.X_OK):
            problems.append(f"NOT_READABLE:{name}")
    return problems


def preflight_configured_data_root(settings: Settings, *, create: bool = False) -> list[str]:
    """Preflight for the settings-configured data root (see above)."""
    if settings.data_root is None:
        return ["DATA_ROOT_NOT_CONFIGURED"]
    try:
        return preflight_data_root(settings.data_root.expanduser(), create=create)
    except OSError:
        return ["DATA_ROOT_INACCESSIBLE"]


class Settings(BaseSettings):
    """Non-secret service settings."""

    model_config = SettingsConfigDict(
        env_prefix="NLGCP_",
        env_file=".env",
        extra="ignore",
    )

    service_name: str = "nlgcp-api"
    data_root: Path | None = None
    api_assets_root: Path | None = None
    # Dependency URLs (may contain credentials; never returned by the API).
    database_url: str | None = None
    nats_url: str | None = None
    redis_url: str | None = None
    ingestor_url: str | None = None
    # Comma-separated extra CORS origins for a private staging deployment
    # behind a reverse proxy. Loopback dashboard origins are always allowed.
    cors_origins: str | None = None
    log_level: str = "INFO"
    # WS3 supervised-runtime control gate (lab only; hardened in WS6).
    # Control POSTs require BOTH enabled=true AND a bearer token.
    control_enabled: bool = False
    control_token: str | None = None
    # SEC-02 (sprint S2): PBKDF2 hash of the control token, preferred over
    # plaintext when set. Format: pbkdf2-sha256$<iter>$<salt_hex>$<hash_hex>
    # (same format as the caster CredentialStore).
    control_token_hash: str | None = None
    # SEC-02 optional read-token for /api/v1 GETs. Unset = lab behaviour
    # (unauthenticated loopback GETs); set = Bearer required on v1 routes.
    api_read_token: str | None = None
    api_read_token_hash: str | None = None
    replay_speed: float = 100.0


def verify_bearer_token(
    supplied: str, *, plaintext: str | None, pbkdf2_hash: str | None
) -> bool:
    """Constant-time bearer verification; hashed form takes precedence.

    Returns False when no credential is configured (fail closed) or the
    supplied token is empty/mismatched/malformed.
    """
    if not supplied:
        return False
    if pbkdf2_hash:
        try:
            _, iterations_s, salt_hex, hash_hex = pbkdf2_hash.split("$", 3)
            iterations = int(iterations_s)
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
        except (ValueError, TypeError):
            return False
        actual = hashlib.pbkdf2_hmac("sha256", supplied.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    if plaintext:
        return hmac.compare_digest(supplied, plaintext)
    return False


def resolve_data_root(settings: Settings) -> Path:
    """Return the validated external scientific data root.

    Scientific workflows fail closed when the data root is not configured,
    does not exist, is not a directory, or lacks the required Phase 2
    vault structure.
    """

    if settings.data_root is None:
        raise RuntimeError(
            "NLGCP_DATA_ROOT is required for scientific data operations"
        )

    root = settings.data_root.expanduser().resolve()

    if not root.exists():
        raise RuntimeError(
            f"NLGCP_DATA_ROOT does not exist: {root}"
        )

    if not root.is_dir():
        raise RuntimeError(
            f"NLGCP_DATA_ROOT is not a directory: {root}"
        )

    missing = [
        name
        for name in REQUIRED_DATA_ROOT_DIRECTORIES
        if not (root / name).is_dir()
    ]

    if missing:
        raise RuntimeError(
            "NLGCP_DATA_ROOT is missing required directories: "
            + ", ".join(missing)
        )

    return root


settings = Settings()
