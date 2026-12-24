# Phase 5B — Initial Environment Report (Stage 0) + Stage 1 Installation Proposal

**Date:** 2026-12-24 · **Status: STOPPED at the Stage 1 installation authorisation gate.** No tools have been installed, no scans run, no files in the repository modified by this sprint so far (this report is the only new file). `OPERATIONAL_APPROVED = FORBIDDEN` unchanged.

## Stage 0 — Initial State and Environment Inventory

### Repository
- Path `/home/excel/Projects/NLGCP`, branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994ba2371f82c9d0186af9022b2f2902321a9`, in sync with origin. Nothing staged.
- Working tree vs Phase 5 gate: unchanged in substance — Phase 1 + Phase 3 sprint modifications (26 tracked files incl. preserved `apps/web/tsconfig.tsbuildinfo` modification) and untracked sprint artifacts (new routes/modules/tests, Phase 1–5 reports incl. `PHASE_5_SEC_10_SECURITY_SCANNING_REPORT.md`, preserved original audit). No code changed between the Phase 4 verification and this inventory except report files.
- Package spot-check: `/tmp/opencode/phase5-package/` present; tarball SHA-256 recomputed = `7e11528cef80ab009a3d5a1a52ec490002235a6c9280f259e49123b1d0de8d03` — **matches** the Phase 5 gate record. Full manifest re-verification is Stage 2 (post-gate).

### Machine
Ubuntu 26.04.1 LTS, kernel `7.0.0-48-generic`, x86_64, 4 CPUs, 7.1 GiB RAM (806 MiB available at inventory — run scanners sequentially), root disk 233 GB / 116 GB available, `/tmp` tmpfs 3.6 GB (scan outputs must go to disk-backed `/tmp/opencode/…` or repo-adjacent `/tmp/nlgcp-sec10/` on the root filesystem, **not** the 3.6 GB tmpfs — note: prior Phase 5 package lives under `/tmp/opencode` which is on the root fs; `/tmp/nlgcp-sec10` must be checked against the same).
Toolchain: Docker 29.1.3, Compose 2.40.3, Python 3.14.4 (system + project venv), Node v22.24.0, npm 10.9.9.

### Connectivity (single attempts, short timeouts, 2026-12-24)
DNS resolves for `github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org`, `ghcr.io`, `objects.githubusercontent.com`. HTTPS: `github.com` 200, `registry.npmjs.org` 200, `pypi.org` 200, `ghcr.io` 405 on HEAD `/` (reachable; token endpoint semantics). Conclusion: scanner downloads, Trivy DB (GHCR), pip-audit PyPI advisory queries, and npm audit are network-feasible from this host — contrary to the earlier SEC-10 sprint's failures (which were endpoint/timeout-specific). No endpoint was retried repeatedly.

### Existing tools
`trivy`, `gitleaks`, `grype`, `syft`, `pip-audit`, `gh`, `codeql`: **all unavailable** (not installed; `python -m pip_audit` module absent). Docker Scout plugin absent. No scanner images present locally.

## Stage 1 — Installation Proposal (awaiting explicit approval)

All installs are **isolated** (no sudo, no project-environment changes, no dependency changes, no system package changes):

| Tool | Purpose | Official source | Method (isolated) | Approx size / needs |
|---|---|---|---|---|
| Trivy | FS + config + image vuln scans (Stage 3.1–3.3) | `aquasecurity/trivy` GitHub releases | Download Linux tarball + `checksums.txt` to `/tmp/nlgcp-sec10/`, verify `sha256sum -c`, extract binary to `/tmp/nlgcp-sec10/bin/`; DB cache under `/tmp/nlgcp-sec10/.cache/trivy` | ~60 MB binary; first DB pull ~100–300 MB from GHCR; sequential scans (RAM) |
| Gitleaks | Secret scan of package contents (Stage 3.4) | `gitleaks/gitleaks` GitHub releases | Same checksum-verified tarball method into `/tmp/nlgcp-sec10/bin/` | ~15 MB binary; no DB |
| pip-audit | Python dependency audit vs PyPI advisories (Stage 3.5) | PyPI (`pypi.org`), installed into a **throwaway venv** `/tmp/nlgcp-sec10/venv` — explicitly *not* the project venv | `python3 -m venv` + `pip install pip-audit` (network to PyPI verified) | ~50 MB venv; queries PyPI JSON API at run time (fresh data) |
| Grype | Independent cross-check (Stage 3.7) | `anchore/grype` GitHub releases | Checksum-verified tarball method | ~50 MB binary + ~100 MB+ vuln DB on first run |
| Syft (optional) | SBOMs CycloneDX/SPDX (Stage 3.8) | `anchore/syft` GitHub releases | Checksum-verified tarball method | ~50 MB binary; no DB |

Rules: pin and record the exact version installed per tool; verify release `checksums.txt` before extraction (abort on mismatch); no `curl \| sh` install scripts; no sudo (all paths user-writable: `/tmp/nlgcp-sec10/bin`, `/tmp/nlgcp-sec10/venv`); nothing added to the project venv, Node environment, or lockfiles. Disk: ≤ ~1 GB total worst case vs 116 GB available. Network: GitHub Releases + GHCR (Trivy/Grype DBs) + PyPI — all confirmed reachable above; if any download/checksum fails, that tool is recorded BLOCKED and **not** substituted with an unverified source.

**STOPPED at this gate. No tool has been installed. Awaiting explicit approval to install the five tools above (or a subset you specify) into `/tmp/nlgcp-sec10/` before Stages 2–9 proceed.**
