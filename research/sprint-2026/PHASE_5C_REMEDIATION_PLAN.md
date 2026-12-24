# Phase 5C — Remediation Plan (Stage 0 baseline + Stage 1 proposal)

**Status: STOPPED at the authorisation gate. Nothing in §3 has been implemented.** Baseline verified 2026-12-24 on branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994b`, working tree = Phase 1+3 sprint state (26 modified tracked + untracked sprint files, nothing staged) plus reports. `OPERATIONAL_APPROVED = FORBIDDEN` unchanged.

## 1. Baseline (Stage 0, verified this sprint)

- Package `/tmp/opencode/phase5-package/` intact; tarball SHA-256 still `7e11528c…d03`. (Full manifest re-verification was completed in SEC-10 sprint: 976/976.)
- Images present with Phase 5 IDs: API `d773b8f7…` (387 MB), Web `9f99e215…` (296 MB), Ingestor `4b4ed103…` (21.5 MB).
- Scanners installed and checksum-verified under `/tmp/nlgcp-sec10/`: Trivy 0.77.0, Gitleaks 8.30.1, Grype 0.124.0, Syft 1.58.0, pip-audit 2.10.1 (isolated venv). DBs fresh 2026-12-24.
- Lockfiles: `apps/web/package.json` pins `next` **16.3.2** (exact); lockfile has `cross-spawn` 7.0.6 (eslint devDep, `^7.0.6`) and **no `tar` package**; Python `requirements.lock` 21 pinned deps (pip-audit clean); Go stdlib-only.
- An unrelated untracked `docs/design/` directory exists in the working tree — preserved, untouched, out of scope.

## 2. Finding-to-remediation mapping (Stage 1)

| Finding | Affected (verified) | Advisories | In shipped image? | Patched version | Recommended change | Direct/transitive | Files |
|---|---|---|---|---|---|---|---|
| SEC10-01 `next` | `next` 16.3.2 (`package.json:14`) | 19 (5C/5H/6M… full list in Trivy FS JSON): max fixed-version threshold **16.4.5** (CVE-2026-119346/47/48/49/51, CVE-2026-119790); Criticals fixed by 16.3.3–16.4.1 | **Yes** — runtime framework in web image | ≥16.4.5 fixes **all** identified | **`next` 16.3.2 → 16.4.5** (exact pin, current style). Latest 16.5.3 exists but is a larger jump — not recommended under smallest-safe | Direct | `apps/web/package.json`, `package-lock.json` |
| SEC10-02 `cross-spawn`/`tar` | Bundled copies inside `next/dist/compiled/{cross-spawn,tar}` in web image (Trivy: cross-spawn 7.0.3, tar 6.2.1) | CVE-2026-137199 (fix 7.1.0), CVE-2026-59873 (fix 7.5.19) | **Yes** — as compiled bundles, **not** lockfile packages (lock has eslint's cross-spawn 7.0.6, dev-only, not in runtime image) | Fixed by the Next upgrade's rebundled copies (verify post-build by rescan + bundled `package.json` inspection) | No separate `tar` change possible/needed; `cross-spawn` lock entry updated only if lockfile refresh within existing ranges does so | Transitive (compiled) | Via `next` bump only |
| SEC10-03 OS packages | Debian 13.8 (api), Alpine 3.23.4 (web), Alpine 3.22.8 (ingestor) | API H64/M107, Web H62, Ingestor H40 (Trivy) | Yes (base OS) | Base-digest refreshes (below) | Refresh `python:3.12-slim` digest; keep `node:20-alpine` + `alpine:3.22` digests (already current — verified via registry today); rescan quantifies residual no-fix-yet items | Base | `apps/api/Dockerfile`, `services/gnss-ingestor/Dockerfile` (builder line, see SEC10-05) |
| SEC10-04 `perl-base` (Grype-only Critical ×2) | Debian perl-base 5.40.1-6 in API image | CVE-2026-151128/151129, **no fix published** | Yes (base system lib; Trivy rates ≤HIGH) | None available | Python slim digest refresh may clear; if remains → documented accepted residual (no command execution of perl in API runtime identified) | Base | Via SEC10-03 refresh |
| SEC10-05 npm audit devDeps | `brace-expansion`, `js-yaml`, `parse5`, `minimatch`, `semver`, typescript-eslint chain (lockfile) | 20 pkgs (4C/7H/9M per-package) | Mostly **dev/build-time** (not in standalone runtime image; Trivy image scan is authoritative for shipped content) | Range-internal updates where possible | After `next` bump: `npm audit` re-run; apply lockfile-only updates **within existing semver ranges** (`npm update` scoped); no major-range forcing, no `overrides` hacks without separate approval; document residuals with dev-only justification | Transitive | `apps/web/package-lock.json` only |
| SEC10-03b Go stdlib | `go1.24.13` binary in ingestor | GO-2026-6612 Critical: fix 1.26.9/1.27.3 (Grype); `golang:1.24-alpine` tip digest unchanged (`8bee1901…` = pinned) | Yes (compiled ingestor) | 1.26 line | Builder `golang:1.24-alpine` → **`golang:1.26-alpine`** (digest below); `go.mod` (`go 1.24`) compiles unchanged; runtime `alpine:3.22` digest unchanged (already current) | Builder only | `services/gnss-ingestor/Dockerfile:1` |
| SEC10-F1 lab literals | 4 literals: `scripts/run_phase7_vrs_sprint.py:310,614`, `scripts/run_e2e_system_validation.py:1227,1245` | Manual scan (Phase 5B) | **No** — `scripts/` copied into no image (verified vs all Dockerfiles); each literal occurs exactly 2× per script (caster registration + client) | N/A | Per script: one module-level `LAB_CASTER_PASSWORD = os.environ.get("NLGCP_LAB_CASTER_PASSWORD") or secrets.token_urlsafe(18)`; replace both occurrences; never printed. Preserves script function (pairing intact) | n/a | 2 script files |
| DS-0026 (prior, optional) | Web/ingestor Dockerfile HEALTHCHECK | Trivy config LOW ×2 | n/a | n/a | **Excluded from this fast-track** (not in priorities 1–4; Compose healthchecks already effective) | — | — (deferred) |

**Base-image digests (verified today via registry manifest for current tags):**
- `python:3.12-slim`: pinned `5b5fe805…` → **current `sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76`** (all 4 API stages).
- `node:20-alpine`: pinned `fb4cd12c…` **== current** (no change; web OS findings mostly ride the Next fix + residual Alpine items documented).
- `golang:1.24-alpine`: pinned `8bee1901…` == current 1.24 digest (unchanged line) → replaced by **`golang:1.26-alpine@sha256:4d2cf55d41880773be5cf6ad35fbdd53d3555d44e476a7892594482eac973bbe`** (builder stage only).
- `alpine:3.22`: pinned `49340b34…` **== current** (no change; busybox/libcrypto HIGHs persist until Alpine publishes — residual documented if rescan confirms).

## 3. Exact proposed changes (post-approval only)

1. `apps/web/package.json`: `"next": "16.3.2"` → `"16.4.5"`; regenerate `package-lock.json` via `npm install` (network to registry verified available this sprint; lockfile churn expected beyond next — review diff, no unrelated direct-dep bumps without noting them).
2. `apps/api/Dockerfile`: python digest `5b5fe805…` → `df5f432e…` ×4 stages.
3. `services/gnss-ingestor/Dockerfile`: builder `golang:1.24-alpine@8bee1901…` → `golang:1.26-alpine@4d2cf55d…`; runtime alpine unchanged.
4. `scripts/run_phase7_vrs_sprint.py`, `scripts/run_e2e_system_validation.py`: ephemeral lab-password variable substitution (values never printed; scripts remain runnable loopback-only).
5. **No other files.** No Compose/NGINX/auth changes (Phase 1 boundaries untouched).

## 4. Compatibility risks

- `next` 16.3.2→16.4.5 (minor bump): possible behaviour changes in routing/standalone output — mitigated by full Vitest + typecheck + production build + live boundary spot-checks on rebuilt web image; rollback = revert the two package files + rebuild (prior lockfile preserved in git object store via diff).
- Python slim digest bump: patch-level Debian/Python base refresh; API suite + container contract gate it.
- Go 1.26 builder: toolchain-only; ingestor binary go-version embedded changes (expected); `go vet/test` + image run smoke gate it.
- Lockfile refresh may pull unrelated transitive patches — diff reviewed before build; anything beyond next/cross-spawn/tar-range fixes reported, not silently kept.

## 5. Test, rebuild and rescan plan (post-approval)

Sequential, RAM-aware: (1) `npm install` web + `vitest run` + `tsc` + `eslint` (touched files) + host `npm run build` smoke; (2) rebuild all 3 images (record IDs/sizes); (3) Python suites (api 108-run incl. preflight/workflow) + ruff/mypy + Go vet/test; (4) Compose renders + `nginx -t` (unchanged files, sanity); (5) rescan: Trivy FS+config+images, Grype images, Gitleaks package, pip-audit, npm audit vs new lockfile, Syft SBOMs ×3+package; (6) live boundary spot-check on rebuilt api+web+nginx topology (Phase 4 script, 17 checks) if time/resources permit; (7) new Phase 5C package (unique name, never overwriting Phase 5 package) + manifest + hashes. Acceptance: zero CRITICAL in shipped images; zero HIGH-with-fix remaining; residuals (perl-base if persistent, no-fix OS items, dev-only npm items) individually documented.

## 6. Unfixable / residual expectations

`perl-base` Criticals have no published fix (Grype-only; Trivy ≤HIGH) — base refresh may clear, otherwise documented accepted residual for owner decision. Alpine busybox/openssl HIGHs depend on Alpine publishing updated packages into the pinned tags (digests already current today). Dev-only npm-audit items (typescript-eslint chain, jsdom) are not in the runtime image — reported separately, not counted as shipped-image vulns.

**STOPPED at the Stage 1 gate. No files have been modified by this plan. Awaiting explicit approval of §2–§3 (next 16.4.5 + python digest refresh + golang 1.26 builder + lab-credential substitution) before any implementation.**
