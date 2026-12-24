# Phase 5E — Node 22 Migration & Deployment Readiness Report

**Date:** 2026-12-24 · **Branch/HEAD:** `phase14/multignss-realtime-ntrip-validation` @ `870994b` (unchanged; all Phase 5E work uncommitted) · **Deployment:** NOT AUTHORISED / not performed. `OPERATIONAL_APPROVED = FORBIDDEN`.

## 1. Executive Summary

The approved Node 22 runtime migration is implemented and validated: the rebuilt Web image runs Node **v22.24.0** with npm/Corepack/Yarn absent, passes the full 17-check live boundary matrix, and rescans at **Trivy 0 findings / Grype 0 matches** — the Node 20 Critical and all npm-bundle Criticals are gone. The API residual-risk register is complete and explicitly **PENDING OWNER ACCEPTANCE**; the consolidated Azure gate (`FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md`) stands at **CONDITIONAL** overall, with deployment-day checks (VM start by owner, NSG/SSH verification, host preflight, live backup drill) and the AUD-17 benchmark as the remaining path to a deployment authorisation decision. No Azure resource was contacted or altered (VM remains deallocated per portal evidence).

## 2. Preservation Verification

HEAD/branch unchanged; nothing staged/committed; Phase 1–5 reports intact; original Phase 5 package hash re-verified (`7e11528c…`); Phase 5C package tarball intact (`1c8577b3…`, source tree refreshed only in `/tmp` staging copies); previous Web image (`5220c084…`) retained locally for rollback; API/Ingestor Dockerfiles and images untouched this sprint except the approved Ingestor runtime layer from Phase 5D (image `72e60cf9…` unchanged since).

## 3. Exact Node 22 Dockerfile Change

`apps/web/Dockerfile` runtime stage only (line 13): `node:20-alpine@sha256:fb4cd12c…293` → `node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400`. SHA-256 of file: `8975d172…` → `5fa88b39…`. Build stage (Node 20), Next 16.4.5, lockfile, Phase 5D runtime layer (apk upgrades + npm removal) all preserved verbatim — verified by `git diff` (single FROM-line change on top of the 5D diff).

## 4. Verified Base-Image Digest

`node:22-alpine` pulled and inspected this sprint: Node v22.24.0, Alpine 3.25.1, RepoDigest `sha256:83d923b3…400` matches the approved plan exactly; amd64 manifest present. No floating tags used.

## 5. Build Results

`docker build --build-arg NEXT_PUBLIC_NLGCP_API_URL=/control-api -t nlgcp-web-aud02-check -f apps/web/Dockerfile .` → **PASS**, image `sha256:5936b7581f92…` (345 MB). Runtime verification inside the image: `node --version` = v22.24.0; Alpine 3.25.1; `which npm corepack yarn` → absent; `/usr/local/lib/node_modules/` empty of npm/corepack; `sharp` (present in standalone trace) **loads OK under Node 22** (`require` exercised successfully — native-compat stop condition not triggered).

## 6. Runtime Compatibility

Cold start clean (`Ready`, no startup errors); `/health` 200 `{"status":"ok"}`; `/` and `/dashboard` 307 unauthenticated; `/supervisor-login` 200; login flow functional through NGINX; no permission errors (runs as `node` user as before); Next 16.4.5 standalone output unchanged (build stage identical).

## 7. Web Route Checks

| Route | Expected | Observed |
|---|---|---|
| `/health` (web container) | 200 | 200 `{"status":"ok"}` |
| `/` unauthenticated | 307 → login | 307 `/supervisor-login?next=%2F` |
| `/dashboard` unauthenticated | 307 | 307 |
| `/supervisor-login` | 200 | 200 |

## 8. Regression Results

Vitest full suite **129/129** (19 files) · `tsc --noEmit` clean · ESLint clean (touched files) · API targeted suites (s2 tokens, supervisor workflow, runtime control, data-root preflight) **37 passed** without rebuilding the API · Go suites already green at 5D (ingestor code unchanged).

## 9. Security-Boundary Results

17/17 live checks on the rebuilt Web image (API+NGINX containers, repo configs): NGINX `/health` 200 minimal; unauth `/`+`/dashboard` 307; direct `/api/v1/stations` 404; unauth proxy GET/health 401; wrong password 303 no cookie; correct login 303+httpOnly; authenticated stations/health/runs 200; `.rtcm3` download byte-identical (SHA match); invalid download 404; POST replay/pause → 409 app-state (auth passed); POST processing/run → 400 validation (auth passed); auth dashboard 200. All test containers torn down.

## 10. Trivy Results

Web image `5936b758…`: **0 Critical / 0 High / 0 Medium / 0 Low** (DB downloaded 2026-12-24, disk-backed cache; `--skip-db-update` thereafter). Phase 5D comparison: was 2C/57H. API/Ingestor unchanged from 5D (API 0C/53H no-fix; Ingestor 0 all severities).

## 11. Grype Results

Web image: **0 matches** (was 46, all Node 20.20.2 binary — now 22.24.0 ≥ every fix threshold incl. CVE-2026-111497 Critical). DB built 2026-12-24T06:22:58Z. Scanner disagreement from 5D is thereby resolved for Web (both scanners now zero); API perl-base disagreement (Grype Critical ×2 vs Trivy High, no fix either way) remains documented in the register.

## 12. Gitleaks Results

Package-content scan (redacted): 2 findings, both pre-existing prose false positives (`generic-api-key`, 8-char matches in documentation); Dockerfile change introduces none; lab literals absent. No genuine secrets.

## 13. SBOM References

Syft 1.58.0 CycloneDX: `/tmp/nlgcp-sec10/sbom5e-web.json` (266 KB, SHA-256 `9ae66ef4…`) regenerated for the Node 22 image; 5D SBOMs for API/Ingestor/package preserved untouched alongside (`sbom5d-*.json`).

## 14. API Residual-Risk Position

Register completed and bannered **PENDING OWNER ACCEPTANCE** (`API_RESIDUAL_RISK_ACCEPTANCE_REGISTER.md`): 21 HIGH packages + perl-base, all no-fix-available, reachability/compensating-controls documented per package, recommended disposition = accept-and-monitor at each base refresh. API image unchanged (`be4d5b46…`); no suppression, no silent acceptance.

## 15. Deployment Gate Register Summary

See `FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md` (D01 PASS · D02 CONDITIONAL · D03 BLOCKED · D04 PASS(config) · D05 NOT YET VERIFIED · D06 CONDITIONAL · D07 PASS · D08 CONDITIONAL · D09 CONDITIONAL · D10 CONDITIONAL · D11 PASS · D12 CONDITIONAL · D13 CONDITIONAL · D14 OWNER DECISION REQUIRED). Roll-up: **CONDITIONAL** — deployment-day verifications on an owner-started VM plus recorded residual-risk acceptance are the remaining path.

## 16. Runbook Reference

`AZURE_PRIVATE_DEPLOYMENT_EXECUTION_RUNBOOK.md` — 17 steps classified RO/L/R/D; no step executed this sprint.

## 17. Outstanding Owner Decisions

(1) Approve deployment-day execution per the runbook (starts VM, transfers package, generates secrets on-host). (2) Sign the API residual-risk register (or direct a base-refresh-only deferral). (3) AUD-17: commission the full-day benchmark on the VM or formally continue short-run-only scope. (4) Note AUD-04/06/07 residuals accepted for tunnel-only research use or schedule their sprint.

## 18. Final Recommendation

**Local remediation and validation are complete; the project is ready for a separate deployment-authorisation decision — deployment itself remains NOT AUTHORISED.** The shortest safe path: owner starts the VM → host/NSG verification → package regeneration from this tree → preflight → secrets → startup → boundary matrix through tunnel → backup drill → supervisor access. Nothing further is required from code before that decision, except the owner's recorded acceptance of the API residuals in §14.
