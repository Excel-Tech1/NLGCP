"""Opt-in Docker smoke test for the self-contained API image."""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("NLGCP_API_CONTAINER_TEST") != "1",
    reason="set NLGCP_API_CONTAINER_TEST=1 to run the Docker container smoke test",
)

IMAGE = os.environ.get("NLGCP_API_IMAGE", "nlgcp-api-phase02a-local")


def _docker(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", *args],
        check=check,
        capture_output=True,
        text=True,
    )


def _request(url: str, method: str = "GET") -> tuple[int, str]:
    request = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def _json(url: str, method: str = "GET") -> dict[str, Any]:
    status, body = _request(url, method=method)
    assert status == 200, (url, status, body)
    payload = json.loads(body)
    assert isinstance(payload, dict)
    return payload


def _container_url(container: str) -> str:
    mapping = _docker("port", container, "8000/tcp").stdout.strip().splitlines()[0]
    host, port = mapping.rsplit(":", 1)
    assert host == "127.0.0.1"
    return f"http://{host}:{port}"


def _wait_for_health(base_url: str, container: str) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            status, _ = _request(f"{base_url}/health")
        except OSError:
            status = 0
        if status == 200:
            return
        time.sleep(0.5)
    logs = _docker("logs", container, check=False).stdout
    pytest.fail(f"API container did not become healthy within 30s\n{logs}")


def test_api_container_build_contract() -> None:
    container = f"nlgcp-api-smoke-{uuid.uuid4().hex[:10]}"
    _docker(
        "run",
        "--rm",
        "-d",
        "--name",
        container,
        "-p",
        "127.0.0.1::8000",
        "--read-only",
        "--tmpfs",
        "/tmp",
        IMAGE,
    )
    try:
        base_url = _container_url(container)
        _wait_for_health(base_url, container)

        openapi = _json(f"{base_url}/openapi.json")
        paths = openapi["paths"]
        # 35 = 32 (WS5 + S5 rover observation) + supervisor-workflow
        # POST /rover/run and GETs /processing/runs[/files] (matches
        # apps/api/tests/test_container_contract.py).
        assert len(paths) == 35

        bodies: list[str] = []
        for path, methods in paths.items():
            if "get" not in methods:
                continue
            target = path.replace("{station_id}", "OSGF")
            if "{run_id}" in target:
                # Persisted-run download: this smoke container has no
                # data root/runs, so an unknown run must 404 honestly
                # (traversal-resistant), not 200.
                target = target.replace("{run_id}", "nonexistent-run").replace(
                    "{filename}", "processing_manifest.json"
                )
                status, _ = _request(f"{base_url}{target}")
                assert status == 404, (target, status)
                continue
            if target == "/api/v1/diagnostics/errors":
                target += "?limit=10"
            status, body = _request(f"{base_url}{target}")
            assert status == 200, (target, status, body)
            # WS2: /security/findings legitimately quotes register summaries
            # (e.g. SEC-06 "CHANGE_ME" default) — exempt that one body from
            # the leak guard below; every other endpoint remains guarded.
            if not target.startswith("/api/v1/security/findings"):
                bodies.append(body)

        unknown_status, _ = _request(f"{base_url}/api/v1/stations/NONEXISTENT99")
        post_status, _ = _request(f"{base_url}/api/v1/replay/status", method="POST")
        assert unknown_status == 404
        assert post_status == 405

        stations = _json(f"{base_url}/api/v1/stations")
        diagnostics = _json(f"{base_url}/api/v1/diagnostics")
        readiness = _json(f"{base_url}/api/v1/readiness/scientific")
        assert stations["count"] == 13
        assert diagnostics["security_findings_summary"] == {
            "total": 14,
            "open": 4,
        }  # Sprint S2 register update
        assert readiness["operational_approved"] is False
        assert readiness["operational_classification"] == "FORBIDDEN"
        assert readiness["gates"]["phase7_operational_vrs_mode"] == "VRS_GEOMETRY_ONLY"
        assert readiness["gates"]["phase12_network_boundary"] == "127.0.0.1_LOOPBACK_ONLY"

        for endpoint in (
            "/api/v1/health/summary",
            "/api/v1/correction/engine/status",
            "/api/v1/correction/rtcm/stats",
            "/api/v1/caster/status",
            "/api/v1/readiness/scientific",
            "/api/v1/replay/status",
            "/api/v1/processing/status",
            "/api/v1/validation/phase14e/status",
        ):
            assert _json(f"{base_url}{endpoint}")["operational_approved"] is False

        combined = "\n".join(bodies)
        for forbidden in ("/home/", "/Users/", "C:\\Users", "CHANGE_ME", "password", "secret"):
            assert forbidden not in combined
    except BaseException as exc:
        logs = _docker("logs", container, check=False)
        raise AssertionError(
            f"container smoke test failed: {exc}\n--- stdout ---\n{logs.stdout}"
            f"\n--- stderr ---\n{logs.stderr}"
        ) from exc
    finally:
        _docker("rm", "-f", container, check=False)
