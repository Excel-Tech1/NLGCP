"""Environment-backed API configuration."""

import hashlib
import hmac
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
