"""AUD-02 static NGINX boundary assertions (no Docker required).

The deploy NGINX config must not expose FastAPI read routes directly:
browser API traffic goes through the authenticated Next.js /control-api
proxy, while the web app's own /api/supervisor/* routes (login/logout)
must still reach the web container. These assertions pin that boundary
in both the plain and TLS-template configs so a future edit cannot
silently re-open direct /api/ proxying. Live behaviour is covered by the
opt-in deploy E2E in the sprint report, not by this static test.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIGS = [
    REPO_ROOT / "infrastructure/deployment/nginx.conf",
    REPO_ROOT / "infrastructure/deployment/nginx-tls.conf.example",
]


def _location_block(text: str, header: str) -> str:
    """Return the brace-balanced body of ``location <header> { ... }``."""
    match = re.search(re.escape(header) + r"\s*\{", text)
    assert match is not None, f"missing location block: {header}"
    depth = 0
    start = match.end() - 1
    for idx in range(start, len(text)):
        if text[idx] == "{":
            depth += 1
        elif text[idx] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : idx]
    raise AssertionError(f"unbalanced location block: {header}")


@pytest.mark.parametrize("config_path", CONFIGS, ids=lambda p: p.name)
def test_api_supervisor_routes_reach_web(config_path: Path) -> None:
    text = config_path.read_text(encoding="utf-8")
    block = _location_block(text, "location /api/supervisor/")
    assert "proxy_pass http://nlgcp_web" in block


@pytest.mark.parametrize("config_path", CONFIGS, ids=lambda p: p.name)
def test_api_prefix_is_denied_not_proxied(config_path: Path) -> None:
    text = config_path.read_text(encoding="utf-8")
    block = _location_block(text, "location /api/")
    assert "return 404" in block
    assert "proxy_pass" not in block


@pytest.mark.parametrize("config_path", CONFIGS, ids=lambda p: p.name)
def test_supervisor_carveout_precedes_api_deny(config_path: Path) -> None:
    # Longest-prefix matching only protects /api/supervisor/* if NGINX
    # evaluates it as its own location; pin its presence in the file so a
    # refactor cannot merge it back under the denied /api/ prefix.
    text = config_path.read_text(encoding="utf-8")
    assert text.index("location /api/supervisor/") < text.index("location /api/ {")


def test_dockerignore_includes_ingestor_but_keeps_secret_exclusions() -> None:
    # AUD-23: the ingestor image builds from the repo-root context; its
    # sources must be re-included while secret/cache exclusions survive.
    lines = [
        line.strip()
        for line in (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines()
    ]
    assert "!services/gnss-ingestor/" in lines
    assert "!services/gnss-ingestor/**" in lines
    for required_exclusion in (".env", "**/node_modules", "tests", ".git"):
        assert required_exclusion in lines


@pytest.mark.parametrize("config_path", CONFIGS, ids=lambda p: p.name)
def test_forwarded_headers_are_overwritten_not_appended(config_path: Path) -> None:
    # AUD-05: NGINX is the only trusted proxy and must overwrite, never
    # append to or pass through, client-supplied forwarded headers.
    text = config_path.read_text(encoding="utf-8")
    assert "$proxy_add_x_forwarded_for" not in text
    assert text.count("proxy_set_header X-Forwarded-For $remote_addr;") == 3
    assert text.count("proxy_set_header X-Forwarded-Host $host;") == 3
    if config_path.name == "nginx.conf":
        assert text.count("proxy_set_header X-Forwarded-Proto $scheme;") == 3
    else:
        assert text.count("proxy_set_header X-Forwarded-Proto https;") == 3


@pytest.mark.parametrize("config_path", CONFIGS, ids=lambda p: p.name)
def test_control_api_and_health_routing_unchanged(config_path: Path) -> None:
    text = config_path.read_text(encoding="utf-8")
    control = _location_block(text, "location /control-api/")
    assert "proxy_pass http://nlgcp_web" in control
    health = _location_block(text, "location = /health")
    assert "proxy_pass http://nlgcp_api" in health
    root = _location_block(text, "location /")
    assert "proxy_pass http://nlgcp_web" in root
    # The only proxy to the API upstream anywhere in the file is /health.
    assert text.count("proxy_pass http://nlgcp_api") == 1
