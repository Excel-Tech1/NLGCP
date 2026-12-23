#!/usr/bin/env python3
"""Generate a supervisor password hash for the Mission Control web gate.

Prints a ``pbkdf2-sha256$<iterations>$<salt_hex>$<hash_hex>`` string for
``NLGCP_SUPERVISOR_PASSWORD_HASH`` (the format shared by the caster
CredentialStore, the API control-token hash, and the web supervisor
login). The password is read twice via getpass and never echoed or
stored; set the printed value plus a random
``NLGCP_SUPERVISOR_SESSION_SECRET`` in the deployment environment only.
"""

from __future__ import annotations

import getpass
import hashlib
import secrets
import sys

ITERATIONS = 200_000


def main() -> int:
    first = getpass.getpass("Supervisor password: ")
    second = getpass.getpass("Confirm password: ")
    if first != second:
        print("Passwords do not match; aborting.", file=sys.stderr)
        return 1
    if len(first) < 12:
        print("Refusing passwords shorter than 12 characters.", file=sys.stderr)
        return 1
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", first.encode("utf-8"), salt, ITERATIONS)
    print(f"pbkdf2-sha256${ITERATIONS}${salt.hex()}${derived.hex()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
