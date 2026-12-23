"""Honest infrastructure probes for PostgreSQL, NATS, Redis and the Go ingestor.

Every probe fails closed: an unconfigured dependency reports ``NOT_CONFIGURED``,
an unreachable one reports ``UNAVAILABLE`` and a responding one reports
``CONNECTED`` with the measured latency. Credentials in configured URLs are
never returned in any payload (only scheme/host/port are reported).

Probes use only the standard library plus ``psycopg`` when it happens to be
installed (the local research venv); the container image deliberately does
not bundle a database driver, so in-container PostgreSQL reports
``DRIVER_UNAVAILABLE`` after a successful TCP reachability check rather than
fabricating a session. NATS and Redis are probed over their wire protocols
with raw sockets (INFO handshake / PING), which needs no third-party driver.
"""

from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlparse

from nlgcp_api.config import settings

_PROBE_TIMEOUT_S = 1.5


def _endpoint_label(url: str) -> str:
    parts = urlparse(url)
    host = parts.hostname or "?"
    port = f":{parts.port}" if parts.port else ""
    scheme = parts.scheme or "?"
    return f"{scheme}://{host}{port}"


def _result(
    name: str, status: str, detail: str, latency_ms: float | None = None, **extra: Any
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": name,
        "status": status,
        "detail": detail,
        "latency_ms": round(latency_ms, 3) if latency_ms is not None else None,
        "operational_approved": False,
    }
    out.update(extra)
    return out


def _tcp_probe(url: str, timeout: float = _PROBE_TIMEOUT_S) -> tuple[bool, float, str]:
    parts = urlparse(url)
    host = parts.hostname or "127.0.0.1"
    port = parts.port or (5432 if parts.scheme in ("postgres", "postgresql") else 6379)
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, (time.perf_counter() - t0) * 1000.0, ""
    except OSError as exc:
        return False, (time.perf_counter() - t0) * 1000.0, type(exc).__name__


def probe_postgres() -> dict[str, Any]:
    url = settings.database_url
    if not url:
        return _result("postgresql", "NOT_CONFIGURED", "NLGCP_DATABASE_URL is not set")
    label = _endpoint_label(url)
    reachable, latency, err = _tcp_probe(url)
    if not reachable:
        return _result(
            "postgresql", "UNAVAILABLE", f"TCP connect failed ({err})", latency, endpoint=label
        )
    try:
        import psycopg
    except ImportError:
        return _result(
            "postgresql",
            "TCP_REACHABLE_DRIVER_UNAVAILABLE",
            "PostgreSQL TCP endpoint reachable but no psycopg driver in this runtime",
            latency,
            endpoint=label,
        )
    try:
        with psycopg.connect(url, connect_timeout=2) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
            counts: dict[str, int] = {}
            for table in (
                "stations",
                "station_coordinates",
                "cors_providers",
                "correction_decisions",
            ):
                try:
                    cur.execute(f"SELECT count(*) FROM {table}")
                    row = cur.fetchone()
                    counts[table] = int(row[0]) if row else 0
                except Exception:
                    counts[table] = -1  # table absent on this database
                    conn.rollback()
    except Exception as exc:  # driver errors must never leak the DSN
        return _result(
            "postgresql",
            "UNAVAILABLE",
            f"session failed ({type(exc).__name__})",
            latency,
            endpoint=label,
        )
    return _result(
        "postgresql",
        "CONNECTED",
        "SELECT 1 succeeded",
        latency,
        endpoint=label,
        table_counts=counts,
    )


def probe_nats() -> dict[str, Any]:
    url = settings.nats_url
    if not url:
        return _result("nats", "NOT_CONFIGURED", "NLGCP_NATS_URL is not set")
    label = _endpoint_label(url)
    parts = urlparse(url)
    host, port = parts.hostname or "127.0.0.1", parts.port or 4222
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=_PROBE_TIMEOUT_S) as sock:
            sock.settimeout(_PROBE_TIMEOUT_S)
            raw = sock.recv(4096)
            latency = (time.perf_counter() - t0) * 1000.0
            info: dict[str, Any] = {}
            text = raw.decode("utf-8", errors="replace")
            if text.startswith("INFO "):
                try:
                    info = json.loads(text[5:].splitlines()[0])
                except ValueError:
                    info = {}
            server = str(info.get("server_name", "unknown")) if info else "unknown"
            version = str(info.get("version", "unknown")) if info else "unknown"
            return _result(
                "nats",
                "CONNECTED",
                "NATS INFO handshake received",
                latency,
                endpoint=label,
                server_name=server,
                server_version=version,
            )
    except OSError as exc:
        return _result(
            "nats",
            "UNAVAILABLE",
            f"TCP/INFO failed ({type(exc).__name__})",
            (time.perf_counter() - t0) * 1000.0,
            endpoint=label,
        )


def probe_redis() -> dict[str, Any]:
    url = settings.redis_url
    if not url:
        return _result("redis", "NOT_CONFIGURED", "NLGCP_REDIS_URL is not set")
    label = _endpoint_label(url)
    parts = urlparse(url)
    host, port = parts.hostname or "127.0.0.1", parts.port or 6379
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=_PROBE_TIMEOUT_S) as sock:
            sock.settimeout(_PROBE_TIMEOUT_S)
            # WS2: staging Redis requires AUTH (password in URL). Authenticate
            # when present; the password itself is never returned/logged here.
            password = parts.password or ""
            if password and "\r" not in password and "\n" not in password:
                sock.sendall(f"AUTH {password}\r\n".encode())
                auth_raw = sock.recv(1024)
                if not auth_raw.startswith(b"+OK"):
                    return _result("redis", "UNAVAILABLE", "AUTH rejected", None, endpoint=label)
            sock.sendall(b"PING\r\n")
            raw = sock.recv(1024)
            latency = (time.perf_counter() - t0) * 1000.0
            if raw.startswith(b"+PONG"):
                return _result("redis", "CONNECTED", "PING replied +PONG", latency, endpoint=label)
            return _result("redis", "UNAVAILABLE", "unexpected PING reply", latency, endpoint=label)
    except OSError as exc:
        return _result(
            "redis",
            "UNAVAILABLE",
            f"TCP/PING failed ({type(exc).__name__})",
            (time.perf_counter() - t0) * 1000.0,
            endpoint=label,
        )


def probe_ingestor() -> dict[str, Any]:
    url = settings.ingestor_url
    if not url:
        return _result("gnss-ingestor", "NOT_CONFIGURED", "NLGCP_INGESTOR_URL is not set")
    label = _endpoint_label(url)
    health_url = url.rstrip("/") + "/health"
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(health_url, timeout=_PROBE_TIMEOUT_S) as resp:  # noqa: S310 - operator-configured loopback/private URL
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
            latency = (time.perf_counter() - t0) * 1000.0
            return _result(
                "gnss-ingestor",
                "CONNECTED",
                "GET /health responded",
                latency,
                endpoint=label,
                service=str(payload.get("service", "unknown")),
            )
    except (OSError, urllib.error.URLError, ValueError) as exc:
        return _result(
            "gnss-ingestor",
            "UNAVAILABLE",
            f"GET /health failed ({type(exc).__name__})",
            (time.perf_counter() - t0) * 1000.0,
            endpoint=label,
        )


def infrastructure_status() -> dict[str, Any]:
    """Aggregate all dependency probes (each independently fail-closed)."""
    probes = [probe_postgres(), probe_nats(), probe_redis(), probe_ingestor()]
    connected = [p["name"] for p in probes if p["status"] == "CONNECTED"]
    return {
        "probes": probes,
        "connected": connected,
        "configured_count": sum(1 for p in probes if p["status"] != "NOT_CONFIGURED"),
        "note": (
            "Probes are read-only reachability/handshake checks. CONNECTED means the "
            "dependency answered; it does not imply scientific validity or operational approval."
        ),
        "operational_approved": False,
    }
