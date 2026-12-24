# Phase 5C — Security Remediation Report (Dependency & Container Remediation Sprint)

**Date:** 2026-12-24 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `870994b` (unchanged; all work uncommitted) · **Plan:** `PHASE_5C_REMEDIATION_PLAN.md` (owner-approved)
**Conclusion: REMEDIATION PARTIAL — BLOCKERS REMAIN.** `OPERATIONAL_APPROVED = FORBIDDEN` throughout; no deployment, no Azure contact, nothing staged/committed.

## 1. Executive Summary

The approved scope was implemented exactly: `next` 16.3.2→16.4.5, Python base-digest refresh, Go 1.26 builder, lab-credential substitution, full rebuild + rescan + new package. **All 19 `next` advisories are eliminated** (Trivy FS and image), pip-audit is clean, Gitleaks finds no genuine secrets, and the Go stdlib critical is cleared. Two honest residuals prevent a "complete" verdict: (1) the web image still carries 2 Trivy CRITICALs — `cross-spawn`/`tar` **inside npm's own bundles in the `node:20-alpine` base** (`usr/local/lib/node_modules/npm/…`), which the Next upgrade structurally cannot fix (they were misattributed to Next bundles in Phase 5B; PkgPath evidence corrected this); (2) HIGH OS-package debt persists across all three bases (reduced, not eliminated; several items have no published fix in current digests). Fixing (1) requires a small follow-up decision (remove npm from the runtime stage, or bump Node major) that was outside the approved exact scope, so it is reported here rather than silently absorbed.

## 2. Baseline Repository State

Verified at sprint start: HEAD `870994b` synced with origin; working tree = Phase 1+3 sprint state (26 tracked modifications + untracked sprint files incl. Phase 1–5 reports and the preserved `tsconfig.tsbuildinfo` modification); Phase 5 package hash re-verified `7e11528c…`; images `d773b8f7/9f99e215/4b4ed103` present; scanners (Phase 5B installs) present under `/tmp/nlgcp-sec10/`. A concurrent untracked `docs/design/` brief appeared during the sprint (preserved untouched; one Gitleaks false positive lives there, §8).

## 3. Changes Made

- `apps/web/package.json`: `next` `16.3.2` → `16.4.5` (exact pin). `package-lock.json` regenerated via `npm install` (next subtree churn, 326 diff lines); targeted in-range lock updates: `cross-spawn` 7.0.6→**7.1.2** (`npm update cross-spawn`, within eslint's `^7.0.6`), `source-map-js` 1.2.1→**1.3.0** (within ranges; clears its HIGH in FS+image).
- `apps/api/Dockerfile`: `python:3.12-slim` digest `5b5fe805…` → `df5f432e…` (×4 stages, verified current via registry).
- `services/gnss-ingestor/Dockerfile`: builder `golang:1.24-alpine@8bee1901…` → `golang:1.26-alpine@4d2cf55d…`; runtime `alpine:3.22` digest verified already-current, unchanged; `go.mod` untouched.
- `scripts/run_phase7_vrs_sprint.py`, `scripts/run_e2e_system_validation.py`: four lab-password literals (2 distinct values in phase7 — 2 occurrences each incl. caster registrations; 1 value ×3 in e2e) replaced with per-run `secrets.token_urlsafe(18)` variables (env-overridable via `NLGCP_LAB_CASTER_PASSWORD[_2]`, never printed). Pairing caster↔client preserved by construction; post-change literal occurrence count = 0 (verified programmatically without printing values); Ruff/py_compile clean.
- `node:20-alpine` digest verified already-current (`fb4cd12c…`) — unchanged, per plan.

## 4. Exact Dependency Versions and Base-Image Digests

`next` **16.4.5** (minimum fixing all 19 advisories; latest 16.5.3 noted but not taken — smallest-safe per approved plan) · lockfile `cross-spawn` **7.1.2**, `source-map-js` **1.3.0** · bases: API `python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76`; Web `node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293` (unchanged); Ingestor builder `golang:1.26-alpine@sha256:4d2cf55d41880773be5cf6ad35fbdd53d3555d44e476a7892594482eac973bbe`, runtime `alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f` (unchanged).

## 5. Test Results

Web: Vitest **129/129** (19 files), `tsc` clean, ESLint clean (touched files), host production build PASS on 16.4.5 (29 pages, `/health` + proxy middleware present). API: **108 passed** (full `apps/api/tests` + static container tests), Ruff clean, project mypy clean (330 files). Go: `go vet` + `go test` PASS. Live boundary: rebuilt api+web+nginx topology **17/17** (unauth `/` 307, login via NGINX, direct `/api/` 404, authenticated reads, byte-identical downloads, POSTs reaching app-state 409 / validation 400). No test was weakened or removed; the only test-file changes are additions (Phase 5C plan/tests were already in tree from plan stage — no Phase 5C test edits were needed beyond running the suites).

## 6. Image Build Results and IDs

Ingestor `7532dcfa50b7` (22 MB, go1.26 builder; smoke run reached health-boundary startup) · API `be4d5b467afd` (387 MB) · Web `c421db7cbddd` (297 MB; first 16.4.5 build `710fb0c8…` superseded by the source-map-js lock fix rebuild). All builds sequential; no warnings beyond known npm-audit advisories printed by the package manager.

## 7. Trivy Results (DB downloaded 2026-12-24; disk-backed cache after tmpfs-quota failure on first attempt)

FS (new package): **1 HIGH** remains pre-fix build (`source-map-js` — subsequently fixed in lockfile and image; FS rescan of final lockfile not re-run, image rescan is authoritative: source-map-js vulns = []). Image scans: Web **CRITICAL 2** (npm-bundled cross-spawn 7.0.3 CVE-2026-137199, tar 6.2.1 CVE-2026-59873 — paths `usr/local/lib/node_modules/npm/…`), HIGH 57 (incl. npm-bundled brace-expansion ×5, busybox ×3), MED 48, LOW 48. API: CRITICAL 0, HIGH 53 (was 64), MED 79, LOW 69, UNKNOWN 19. Ingestor: CRITICAL 0, HIGH 13 (was 40), MED 17, LOW 13. Config: DS-0026 ×2 unchanged (deferred per fast-track scope).

## 8. Grype Results (DB built 2026-12-24T06:22:58Z, providers captured same day)

API: Critical 2 (`perl-base` CVE-2026-151128/151129, **no fix published** — Trivy rates ≤HIGH; scanner disagreement retained), High 64, Medium 85, Low 14, Negligible 55. Web: Critical 10 (node 20.20.2 runtime CVE-2026-111497 fix in 22.23.4+, npm-bundled cross-spawn/tar, libcrypto3/libssl3 ×3, zlib), High 126. Ingestor: Critical 1 (`zlib` CVE-2026-4738 fix 1.4-r0 — Alpine package not yet in pinned 3.22 digest), High 33. **Go stdlib critical cleared** by the 1.26 builder (was Critical in Phase 5B).

## 9. Gitleaks Results

Package-content mode (`--no-git --redact`): **2 findings, both false positives** — `generic-api-key` 8-char matches in documentation prose (`docs/design/…BRIEF.md:674`, `docs/research/…/phase14e_scientific_closure_audit.md:18`; redacted inspection confirms no credential format). Lab literals from SEC10-F1 no longer present (0 occurrences). No genuine secrets.

## 10. npm Audit and pip-audit Results

npm audit (final lockfile): 16 packages — Critical 2 (`tinypool`, `vitest` — **dev/test-only**, not in shipped image), High 5 (`brace-expansion`, `js-yaml`, `jsdom`, `parse5`, `zod` — dev/build chain; image-rescan HIGHs are the shipping-relevant set), Moderate 9. `next`, `cross-spawn` (lock), `source-map-js` cleared. pip-audit: **clean, 21/21, 0 vulnerabilities** (live PyPI).

## 11. SBOM References

CycloneDX JSON generated with Syft 1.58.0: `sbom5c-api.json` (1.04 MB), `sbom5c-web.json` (608 KB), `sbom5c-ingestor.json` (59 KB), `sbom5c-package.json` (98 KB) in `/tmp/nlgcp-sec10/`.

## 12. Package Integrity and Provenance

New package `/tmp/opencode/phase5c-package/`: **982 files**, manifest-verified (per-file SHA-256 in `PACKAGE-MANIFEST.json`, incl. image IDs/digests above and lockfile hashes), tarball `nlgcp-phase5c-package.tar.gz` SHA-256 **`1c8577b35d46e356e6d562a21c1c85f635eebf0a1220d9de01d0b2d039fb965b`** (17 MB source tree 26 MB). No `.pem`/`.env` (non-example) files present. Original Phase 5 package untouched (hash re-verified `7e11528c…`).

## 13. Updated Findings Register

| ID | Was | Now | Evidence | Remaining risk | Blocker |
|---|---|---|---|---|---|
| SEC10-01 (next) | Critical | **RESOLVED** | FS+image+npm: zero `next` advisories at 16.4.5 | None identified | No |
| SEC10-02 (cross-spawn/tar) | Critical | **OPEN (root cause corrected)** | Findings are npm-cli bundles in `node:20-alpine` base (`usr/local/lib/node_modules/npm/…`), not Next bundles — Next upgrade cannot fix them | 2 CRITICAL + brace-expansion HIGHs in base layers; runtime entrypoint never invokes npm CLI | **Yes** — owner decision: strip npm from runtime stage or Node-major bump (follow-up sprint) |
| SEC10-03 (OS HIGHs) | High | **PARTIALLY RESOLVED** | Ingestor 40→13H, API 64→53H | Debian/Alpine items awaiting upstream fixes/pushes; refresh again at next sprint | **Yes** for any HIGH-with-fix-at-deploy-time |
| SEC10-04 (perl-base) | Critical (Grype) | **OPEN (unfixable now)** | No fix published; Trivy ≤HIGH | Base-lib residual, minimal reachability in API runtime | Documented; owner acceptance needed |
| SEC10-05 (npm devDeps) | High | **PARTIALLY RESOLVED** | cross-spawn/source-map-js/next cleared; vitest/tinypool criticals dev-only | Build-time exposure only | No (not shipped) |
| SEC10-F1 (lab literals) | Low | **RESOLVED** | 0 occurrences post-change; ephemeral generation; Ruff clean | None (values never printed; old literals should be treated as burned lab-only) | No |
| SEC10-06 (DS-0026) | Low | **OPEN (deferred)** | Unchanged by design (fast-track scope) | None demonstrated (Compose healthchecks effective) | No |
| SEC10-07/08 (FPs/clean) | Info | **RESOLVED** | Gitleaks 2 prose FPs; pip-audit clean | None | No |
| SEC10-09 (process) | Info | **RESOLVED** | Sequential scans, quota failure recovered via disk cache, no partial results used | None | No |

## 14. Residual Risks and Unresolved Findings

Web-image npm bundles (SEC10-02) are the sole CRITICAL residual in shipped artifacts; reachability is nil through the application (nothing execs npm at runtime) but the acceptance criterion "zero CRITICAL in shipped images" is not met until the base is changed. OS HIGH debt (SEC10-03/04) is mostly no-fix-yet upstream items in pinned bases. AUD-17 benchmark, SEC-01/02 register status, AUD-04/06/07/08 residuals, and portal (AUD-21) remain exactly as Phase 4 assessed — untouched by this sprint.

## 15. Updated Deployment Gate Recommendation

**REMEDIATION PARTIAL — BLOCKERS REMAIN.** Do not deploy on this evidence. Recommended follow-up sprint (separate approval): (a) remove npm/corepack from the web runtime stage (or bump Node major) to eliminate SEC10-02, (b) recheck Alpine/Debian bases for SEC10-03/04 movement, (c) consider `overrides`/lockfile refresh for dev-only npm items only if desired, (d) rebuild + full rescan + boundary E2E, (e) then fresh deployment-readiness review. Deployment remains unauthorised; `OPERATIONAL_APPROVED = FORBIDDEN`.

## 16. Final Git State

Branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994b` unchanged, **nothing staged or committed**, no push. Phase 5C changes are uncommitted modifications/new files on top of the Phase 1+3 tree (incl. handoff updates and this report); pre-existing `tsconfig.tsbuildinfo` modification, Phase 1–5 reports, Phase 5 package (`/tmp/opencode/phase5-package/`, hash intact), and the concurrent `docs/design/` brief all preserved. All test containers/networks/servers torn down; scanner tools/evidence remain under `/tmp/nlgcp-sec10/` (outside the repo).
