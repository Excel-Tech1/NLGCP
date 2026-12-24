"""Deployment Compose static assertions (AUD-15/AUD-20, no Docker required).

Pins the private-deployment invariants in `compose.deploy.yml`:
every long-running service restarts unless explicitly stopped, only
NGINX publishes a host port (loopback by default), the read-token
plaintext never reaches the API container, and the web image is built
against the authenticated /control-api proxy. Lab compose ports must
all stay loopback-bound. Live-network proof is deployment-day work;
these tests pin the repository configuration that produces it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]  # PyYAML ships no stubs; test-only use

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "infrastructure/deployment/compose.deploy.yml"
LAB = REPO_ROOT / "compose.yml"


def _load(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict) and isinstance(data.get("services"), dict)
    return data


def test_deploy_services_all_restart_unless_stopped() -> None:
    services = _load(DEPLOY)["services"]
    assert set(services) >= {
        "postgres",
        "nats",
        "redis",
        "gnss-ingestor",
        "api",
        "web",
        "nginx",
    }
    for name, spec in services.items():
        assert spec.get("restart") == "unless-stopped", f"{name} missing restart policy"


def test_deploy_only_nginx_publishes_loopback() -> None:
    services = _load(DEPLOY)["services"]
    for name, spec in services.items():
        if name == "nginx":
            ports = spec.get("ports") or []
            assert len(ports) == 1
            assert "127.0.0.1" in str(ports[0])
        else:
            assert not spec.get("ports"), f"{name} must not publish host ports"


def test_deploy_credential_separation_and_build_arg() -> None:
    services = _load(DEPLOY)["services"]
    api_env = services["api"].get("environment") or {}
    web_env = services["web"].get("environment") or {}
    # Read token: hash only in API, plaintext only in web.
    assert "NLGCP_API_READ_TOKEN_HASH" in api_env
    assert "NLGCP_API_READ_TOKEN" not in api_env
    assert "NLGCP_API_READ_TOKEN" in web_env
    # Control token stays separate and present on both tiers (status quo).
    assert "NLGCP_CONTROL_TOKEN" in api_env
    assert "NLGCP_CONTROL_TOKEN" in web_env
    assert "NLGCP_CONTROL_ENABLED" in api_env
    args = (services["web"].get("build") or {}).get("args") or {}
    assert args.get("NEXT_PUBLIC_NLGCP_API_URL") == "/control-api"


def test_lab_ports_all_loopback_bound() -> None:
    services = _load(LAB)["services"]
    published = 0
    for name, spec in services.items():
        for port in spec.get("ports") or []:
            published += 1
            assert str(port).startswith("127.0.0.1:"), (
                f"lab service {name} publishes a non-loopback port: {port}"
            )
    assert published > 0, "expected loopback port bindings in lab compose"
