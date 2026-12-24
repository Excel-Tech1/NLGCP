# Phase 5E — Node 22 Migration Plan (Stage 3: approval gate)

**Status: STOPPED for approval. No files changed in Stages 0–3 except this plan and the API residual-risk register.** `OPERATIONAL_APPROVED = FORBIDDEN`.

## Stage 0 — Preservation verification (done this sprint)
Branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994b`, synced; tree = Phase 1+3+5C+5D uncommitted state (57 status lines incl. reports) + concurrent untracked `docs/design/` brief (preserved). Phase 1–5 reports intact. Images present: API `be4d5b467afd`, Web `5220c084ca49`, Ingestor `72e60cf96c56`. Packages: Phase 5 tarball hash `7e11528c…` ✔, Phase 5C package present. Web Dockerfile SHA-256 `8975d172…` (recorded pre-change).

## Stage 1 — Node 22 investigation findings
- **Patched version verified:** Grype fix ranges for the Node 20.20.2 binary CVEs start at 22.23.4 (Critical CVE-2026-111497) / 22.23.5 / 22.24.0 (High set). Registry today: latest 22.x = **v22.24.0** (2026-12-07, LTS Jod) — ≥ every fix threshold. `v22.23.4` confirmed published.
- **Official image verified:** `node:22-alpine` pulled today → **Node v22.24.0 on Alpine 3.25.1**, repo digest **`sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400`** (amd64 manifest present). Floating tag never to be used in the Dockerfile — pin this digest.
- **Compatibility:** `next@16.4.5` declares `engines.node >=20.9.0` ✔. Direct runtime deps are only `next`, `react`, `react-dom` (pure JS; no direct native addons). `sharp` 0.35.6 exists in the lockfile as Next's optional dependency — if traced into standalone on Node 22 a missing prebuild would fail the *build* loudly (stop condition), not silently. Standalone `node server.js`, `/health`, supervisor proxy, and auth flows are Node-version-agnostic (Phase 5D E2E topology reused for validation). Musl/Alpine continuity: 3.23.4 → 3.25.1 (minor OS bump inside the same node:22-alpine line — the 5D `apk upgrade` layer and npm-removal `RUN` are preserved verbatim and re-applied on the new base).
- **Scope:** runtime stage **only** (line 13). Build stage stays `node:20-alpine@fb4cd12c…` so the Next build toolchain/lockfile resolution is byte-identical to the validated Phase 5D build; only the shipped runtime changes. No lockfile, source, API, or Ingestor changes.

## Stage 3 — Exact proposed change (single line)

`apps/web/Dockerfile:13`:
```dockerfile
# FROM node:20-alpine@sha256:fb4cd12c85ee03686f6af5362a0b0d56d50c58a04632e6c0fb8363f609372293
FROM node:22-alpine@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400
```
Everything else in the file (Phase 5D `apk upgrade` + npm/corepack removal layer, ENV, USER, CMD) unchanged.

**Build:** `docker build --build-arg NEXT_PUBLIC_NLGCP_API_URL=/control-api -t nlgcp-web-aud02-check -f apps/web/Dockerfile .` (build stage cached; runtime layer re-based). Expected size ≈ current 309 MB ± few MB (Node 22 vs 20 + Alpine 3.25 deltas; npm already removed).

**Rollback:** revert the one digest line (previous runtime digest `fb4cd12c…` remains the documented fallback; prior image `5220c084…` remains in local cache).

**Regression commands (post-approval):** Vitest full suite; `tsc --noEmit`; ESLint touched files; route checks `/health`=200, `/`=307 unauth, `/dashboard`=307 unauth, `/supervisor-login`=200, login flow; 17-check boundary matrix on the rebuilt web image; verify npm/corepack/yarn remain absent and Node version in image is v22.24.0.

**Security scan commands:** Trivy image (new ID), Grype image (new ID), Syft SBOM — all with existing isolated tools and same-day DBs (`--skip-db-update` after Phase 5D downloads; record DB timestamps). Expected: Grype Node-binary matches → **0** (22.24.0 ≥ all fix thresholds); any new Alpine 3.25 findings enumerated honestly. Acceptance for the migration itself: Trivy stays 0; Grype Critical 0 and Grype Highs attributable to Node binary cleared; residual Medium/Low documented.

**Compatible-risk note:** if the rebuilt image fails to start or sharp/prebuild issues appear, STOP and report — do not change Next version or application code under this approval.

**STOPPED at the Stage 3 gate. Awaiting explicit approval to change the single runtime-stage line above.**
