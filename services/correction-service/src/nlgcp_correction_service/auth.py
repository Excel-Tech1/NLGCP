"""Authentication and credential redaction for the Phase 12 local caster.

Uses constant-time comparisons (``hmac.compare_digest``) and reuses Phase 10
Basic-auth and redaction helpers so credentials are never logged or leaked.

SECURITY NOTE:
HTTP Basic authentication transmits base64-encoded credentials in plaintext
and is ONLY acceptable on the isolated loopback interface (127.0.0.1) during
Phase 12 laboratory integration.  It is NOT suitable for untrusted networks
without TLS transport protection and Phase 15 production identity controls.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import os
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass

from nlgcp_ntrip_ingest.auth import (
    basic_auth_header,
    redact_headers,
    redact_text,
)

__all__ = [
    "AuthResult",
    "CredentialStore",
    "basic_auth_header",
    "parse_basic_authorization",
    "redact_headers",
    "redact_text",
]


@dataclass(frozen=True, slots=True)
class AuthResult:
    authenticated: bool
    username: str | None
    reason: str


def parse_basic_authorization(header_value: str | None) -> tuple[str, str] | None:
    """Decode an ``Authorization: Basic <b64>`` value without raising on malformed input."""
    if not header_value:
        return None
    parts = header_value.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "basic":
        return None
    token = parts[1].strip()
    if not token:
        return None
    try:
        decoded = base64.b64decode(token.encode("ascii"), validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None
    if ":" not in decoded:
        return None
    username, password = decoded.split(":", 1)
    if not username:
        return None
    return username, password


class CredentialStore:
    """Hashed in-memory credential verifier (WS6 hardening of SEC-02).

    Plaintext passwords are hashed at construction with PBKDF2-HMAC-SHA256
    (per-user random salt) and never retained. Pre-hashed entries in the
    ``pbkdf2-sha256$<iterations>$<salt_hex>$<hash_hex>`` format are accepted
    as-is (so deployments can store only hashes in env/config). ``rotate``
    atomically replaces the whole credential set (manual rotation; the old
    set stops verifying immediately). Timing: verify iterates all accounts.
    """

    _PREFIX = "pbkdf2-sha256"
    _ITERATIONS = 200_000

    def __init__(
        self,
        credentials: Mapping[str, str],
        *,
        expires_at: Mapping[str, float] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._hashes: dict[str, str] = {
            user: self._hash(password) for user, password in credentials.items()
        }
        # Optional per-user expiry (epoch seconds). Users absent from the
        # mapping never expire; expired users fail verification closed.
        self._expires_at: dict[str, float] = dict(expires_at or {})

    @staticmethod
    def _is_expired(expires_at: Mapping[str, float], user: str) -> bool:
        deadline = expires_at.get(user)
        return deadline is not None and time.time() >= deadline

    @classmethod
    def _hash(cls, password: str) -> str:
        if password.startswith(cls._PREFIX + "$"):
            return password
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, cls._ITERATIONS
        )
        return f"{cls._PREFIX}${cls._ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def _verify_hash(stored: str, provided_password: str) -> bool:
        try:
            _, iterations_s, salt_hex, hash_hex = stored.split("$", 3)
            iterations = int(iterations_s)
            salt = bytes.fromhex(salt_hex)
            expected = bytes.fromhex(hash_hex)
        except (ValueError, TypeError):
            return False
        actual = hashlib.pbkdf2_hmac(
            "sha256", provided_password.encode("utf-8"), salt, iterations
        )
        return hmac.compare_digest(actual, expected)

    def rotate(
        self,
        credentials: Mapping[str, str],
        *,
        expires_at: Mapping[str, float] | None = None,
    ) -> None:
        """Atomically replace all credentials (old passwords stop working)."""
        new_hashes = {
            user: self._hash(password) for user, password in credentials.items()
        }
        with self._lock:
            self._hashes = new_hashes
            self._expires_at = dict(expires_at or {})

    def _snapshot(self) -> tuple[dict[str, str], dict[str, float]]:
        with self._lock:
            return dict(self._hashes), dict(self._expires_at)

    def verify_basic(self, authorization_header: str | None) -> AuthResult:
        """Verify an HTTP Basic Authorization header using constant-time comparison."""
        parsed = parse_basic_authorization(authorization_header)
        if parsed is None:
            return AuthResult(False, None, "missing_or_malformed_basic_auth")
        provided_user, provided_pass = parsed
        matched_user: str | None = None
        matched_pass = False
        hashes, expiries = self._snapshot()
        for candidate_user, stored in hashes.items():
            user_ok = hmac.compare_digest(
                provided_user.encode("utf-8"), candidate_user.encode("utf-8")
            )
            pass_ok = self._verify_hash(stored, provided_pass)
            if user_ok and pass_ok:
                matched_user = candidate_user
                matched_pass = True
        if matched_pass and matched_user is not None:
            if self._is_expired(expiries, matched_user):
                return AuthResult(False, None, "credentials_expired")
            return AuthResult(True, matched_user, "authenticated")
        return AuthResult(False, None, "invalid_credentials")

    def verify_v1_source_password(self, password: str) -> AuthResult:
        """Verify an NTRIP v1 ``SOURCE <password> /<mount>`` password."""
        if not password:
            return AuthResult(False, None, "missing_source_password")
        matched_user: str | None = None
        matched = False
        hashes, expiries = self._snapshot()
        for candidate_user, stored in hashes.items():
            if self._verify_hash(stored, password):
                matched_user = candidate_user
                matched = True
        if matched and matched_user is not None:
            if self._is_expired(expiries, matched_user):
                return AuthResult(False, None, "credentials_expired")
            return AuthResult(True, matched_user, "source_authenticated")
        return AuthResult(False, None, "invalid_source_password")

    def secrets_tuple(self) -> tuple[str, ...]:
        """No plaintext secrets are retained; hashes are not log secrets.

        Callers needing log redaction must pass the operator-supplied
        plaintexts they already hold (caster logger does this from config).
        """
        return ()
