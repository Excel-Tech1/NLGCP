# Phase 5D — Final Security Clearance Report

**Date:** 2026-12-24 · **Scope executed:** the two approved Dockerfile changes only (Web npm removal + targeted Alpine upgrades; Ingestor targeted Alpine upgrades; API untouched), rebuilds, regression, live boundary re-validation, full rescans, SBOMs, package refresh. **No deployment. `OPERATIONAL_APPROVED = FORBIDDEN`.**

## Verdict: REMEDIATION PARTIAL — BLOCKERS REMAIN

## 1. Remaining CRITICAL/HIGH findings (post-remediation, exact new images)

| Image | Scanner | CRITICAL | HIGH | MEDIUM | LOW | Notes |
|---|---|---|---|---|---|---|
| Web `5220c084ca49` | Trivy | **0** | **0** | 0 | 0 | Was 2C/57H — npm bundles and upgraded Alpine pkgs gone |
| Web | Grype | 1 | 15 | 22 | 8 | **All 46 matches are the `node` 20.20.2 binary itself** (CVE-2026-111497 Critical + 15 High Node CVEs; fixes in Node 22.23.4+/24.x) |
| Ingestor `72e60cf96c56` | Trivy | **0** | **0** | 0 | 0 | Was 0C/13H |
| Ingestor | Grype | **0** | **0** | 0 | 0 | **0 matches** (was 68 incl. 2C) — apk upgrades + Go 1.26 cleared everything Grype tracks |
| API `be4d5b467afd` (unchanged) | Trivy (5C) | 0 | 53 | 79 | 69 (+19 UNKNOWN) | All HIGHs are no-fix Debian items |
| API | Grype (5C) | 2 | 64 | 85 | 14 (+55 Negligible) | `perl-base` Critical ×2, no fix published |

Filesystem/lockfile (Trivy FS on final package expected equivalent to 5C image results for app deps; npm audit final: Critical 2 = `tinypool`/`vitest` **dev-only, not in shipped image**, High 5 dev-chain; pip-audit clean 21/21; Gitleaks 2 prose false positives, **no genuine secrets**).

## 2. Fixable versus unfixable

**Fixed this sprint:** all npm-bundled packages (cross-spawn, tar, brace-expansion, glob, minimatch, pacote, sigstore, promzard, http-cache-semantics, ip-address) — eliminated with npm itself; Alpine busybox/ssl_client/libcrypto3/libssl3/musl/musl-utils/zlib on Web; busybox/ssl/libcrypto/zlib on Ingestor (Grype zlib Critical + Go stdlib Critical already cleared in 5C). **Unfixable now (documented residuals):** API Debian HIGHs (21 unique pkgs, zero fixed versions in DB), `perl-base` Criticals (no fix), Node 20 runtime CVEs (fix exists only on Node 22+ majors — **owner decision required**, out of approved scope), Alpine residuals if any emerge at next scan. Scanner disagreement (Trivy 0 vs Grype Node CVEs on Web) is retained verbatim — acceptance "zero CRITICAL in shipped images" is met *per Trivy* and **not** per Grype for the Web Node binary; this report does not suppress either.

## 3. Scanner disagreements

Trivy does not flag Node runtime binary CVEs the way Grype does (Trivy Web = 0; Grype Web = 46, all `node`). Conversely Grype's perl-base Criticals are Trivy HIGH/UNKNOWN-tier. Both datasets were current (Trivy DB downloaded 2026-12-24; Grype DB built 2026-12-24T06:22:58Z). Counts also differ by methodology (per-CVE vs per-package); image-rescan deltas are like-for-like within each scanner.

## 4. Exact Image IDs

Web `sha256:5220c084ca4969f24bc79db9bec935e9fc1b2909aba2b13a88e192163ed70744` (297 MB) · Ingestor `sha256:72e60cf96c56db62c12194d0fbda03d5a03ac54cebf11d301581cbad8bcc7ecb` (32 MB) · API unchanged `sha256:be4d5b467afdbdac23fe5870c1e0829e760700644e4b4127e18330d18c4c6577` (387 MB).

## 5. Regression Evidence

Vitest targeted (proxy/login/throttle/auth) 40 passed; Go vet/test PASS; Ingestor smoke (health 200 on rebuilt image); live boundary topology (rebuilt Web + API + NGINX containers): **17/17** — unauth `/` 307, login via NGINX 303+httpOnly, direct `/api/` 404, authenticated reads 200, downloads byte-identical, POSTs reaching app validation (409/400). Full API/Web suites were green at Phase 5C on identical application code (only Dockerfiles changed since; no source touched this sprint except the two Dockerfiles).

## 6. SBOMs

Syft 1.58.0 CycloneDX JSON regenerated: `sbom5d-api.json`, `sbom5d-web.json`, `sbom5d-ingestor.json`, `sbom5d-package.json` under `/tmp/nlgcp-sec10/` (with all raw scan JSONs).

## 7. Updated Deployment Gate Register (D01–D14)

| Gate | Status | Basis |
|---|---|---|
| D01 Phase 4 review | VERIFIED | Reports consumed; conclusions re-verified through 5B/5C/5D |
| D02 SEC-10 scanning | **BLOCKED (findings)** | Evidence now complete (5B+5C+5D scans); gate fails on residual CRITICAL/HIGH per §1 — owner decision on Node-major bump + no-fix residuals required |
| D03 Azure SSH/NSG | BLOCKED | VM deallocated; portal evidence only (Phase 5B §7) |
| D04 Loopback binding | VERIFIED (config) | Compose renders; live confirmation at deployment |
| D05 Azure disk | PENDING | VM deallocated |
| D06 Host preflight | PARTIALLY VERIFIED | Mechanism proven locally; host execution pending |
| D07 Package integrity | VERIFIED | Phase 5C package refreshed; manifest hash in CURRENT_WORK/report §12 of 5C + this sprint's manifest in `/tmp/opencode/phase5c-package/` |
| D08 Container images | VERIFIED (build) | All 3 current images build; Web/Ingestor rebuilt this sprint |
| D09 Production credentials | PENDING | Generation only at deployment (by design) |
| D10 Deployment configuration | VERIFIED | Renders + `nginx -t` + static tests (unchanged this sprint) |
| D11 Backup/restore | PARTIALLY VERIFIED | Isolated drill PASS (Phase 3); live-stack drill pending |
| D12 Workload restrictions | VERIFIED | Epoch bound + runbook scope (AUD-17 benchmark still outstanding) |
| D13 Owner risk acceptance | PENDING | This report's residuals require explicit owner decision |
| D14 Shutdown/cost controls | PARTIALLY VERIFIED | Documented; live cost/state pending VM start |

## 8. Package

Refreshed in place at `/tmp/opencode/phase5c-package/` (Dockerfiles updated in the staged tree before manifest generation): 982 files, manifest-verified, tarball `nlgcp-phase5c-package.tar.gz` SHA-256 `1c8577b35d46e356e6d562a21c1c85f635eebf0a1220d9de01d0b2d039fb965b`. Original Phase 5 package untouched (hash re-verified `7e11528c…`).

## 9. Recommendation

**STOP — do not deploy yet.** Next authorised step should be a small follow-up deciding the Node 22 bump for the Web runtime (closes the last Trivy-vs-Grype CRITICAL dispute), accepting/documenting the no-fix Debian residuals (API), and re-running this exact rescan set. After that, the remaining gates are deployment-day verifications (VM start by owner, NSG/preflight/backup drills, boundary matrix on the VM). This report does not authorise deployment.
