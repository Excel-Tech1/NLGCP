# Phase 00D — Worktree Preservation and Baseline Freeze (Workstream 1)

**Programme:** NLGCP Master Engineering Execution (7 workstreams, sequential)
**This phase:** Workstream 1 only — preservation and baseline stabilisation. No Workstream 2+ implementation was started.
**Date:** 2026-12-12 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f2268bf0567f00115d82ffaade1ef0ba3267` (unchanged)
**Mode:** Inspect-first, minimally invasive. One justified configuration correction (base Compose, §5). No staging/commit/push/reset/clean/stash/rebase/amend. `.env` not read. No protected research, Phase 14D/E, manuscript, claim-register, or security-register file modified.
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

**Exit verdict: WORKSTREAM 1 COMPLETE — repository accounted for, concurrent work preserved, base-Compose regression fixed at root cause, two staging-override flaws formally documented as Workstream 2/6 blockers. Safe to proceed to Workstream 2 (application stabilisation) — not to later workstreams.**

---

## 1. Objective and scope

Protect existing repository state, preserve all uncommitted engineering work (including a concurrent same-day engineering session), investigate the previously flagged Compose regression, and freeze a reproducible baseline (working / broken / test status / security / blockers) before any further implementation. Deliverable mandated by the Master Prompt §4: this report plus preservation-respecting handoff updates.

Out of scope for WS1 (explicitly not done): API/frontend code changes beyond the §5 Compose fix, backend attachment (WS3), Go client wiring (WS4), containers build/run verification (WS2), security-register changes (WS6), any science.

## 2. Initial state (re-inspected 2026-12-12, not assumed from prior audit)

### 2.1 Git topology

| Check | Observed |
|---|---|
| Branch / HEAD | `phase14/multignss-realtime-ntrip-validation` @ `8669f22` |
| Upstream | `origin/phase14/multignss-realtime-ntrip-validation` (`https://github.com/Excel-Tech1/NLGCP.git`) |
| Ahead/behind | **6 ahead / 0 behind** (`git rev-list --left-right --count`, not pushed) |
| Staged changes | **None** |
| Merge/rebase/cherry-pick state | None (no `MERGE_HEAD`, `rebase-*`, `CHERRY_PICK_HEAD`) |
| Stashes | None |
| Worktrees | 13 total: this one (`NLGCP`) + `NLGCP-main`, `-phase3`, `-phase4`, `-phase5`, `-phase6`, `-phase67-review`, `-phase7`, `-phase8`, `-phase9`, `-phase10`, `-pre-cors`, `-scientific-expansion` — all pre-existing, untouched |
| Protected refs | Historical phase branches present (`phase14/generated-rtcm-positioning-validation` 9950878, `phase14/gnss-processing-integration` 5e2f5c4, `phase14/historical-replay-runtime` 21c1bc9, `phase14d/scientific-closure-audit` 27fb3b7, `integration/main-consolidation-pre-phase14` 51ef8e1, `main` 5b5217a) — untouched |
| `git diff --check` | exit 0 (before and after WS1 edits) |

Last 10 commits are the Phase 00 → Workstream A/B documentation chain (`5045afb` … `8669f22`) on top of `a7330a2` (origin tip). No new commits during WS1.

### 2.2 Tracked modifications at WS1 start — 28 files

`git diff --stat` at inspection: 28 files, 1,276 insertions / 228 deletions. Grouped (all preserved; WS1 changed only `compose.yml` within this set, §5):

- **Deployment/CI hygiene:** `.dockerignore` (API build-context allowlist), `.gitignore` (+`.env.deploy`, certs, `backups/`), `.github/workflows/ci.yml` (+`api-container` job), `pyproject.toml`
- **API (Phase 02A + Master session):** `apps/api/Dockerfile`, `src/nlgcp_api/{config,main,v1_router}.py` (v1_router HEAD 639 → ~950 lines)
- **Web (Mission Control 2.0):** `apps/web/app/{layout.tsx,ops-dashboard.tsx,style.css}`, `components/shell/{MissionControlShell,NavIcon,nav-config}.tsx/ts`, `components/views/CorrectionsView.tsx`, `lib/api/{config,types}.ts`, `tests/navigation-and-shell.test.tsx`
- **Services:** `correction-service/{client,config,realtime_streaming}.py` (incl. rtkrcv PTY fix, §4), `nrtk-engine/src/main.cpp` (honest STUB status only), `gnss-ingestor/internal/health/{health,health_test}.go` (readiness semantics)
- **Handoff docs:** `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md`

### 2.3 Untracked files at WS1 start — complete inventory (`git status --porcelain --untracked-files=all`)

Nothing untracked was deleted, moved, or ignored-away by WS1. `rtkrcv.nav` / `rtkrcv_202612121624.trace` are **not** covered by `.gitignore` (verified `git check-ignore` matches only `.env`) — hygiene recommendation for WS2 (add ignore rules; preserve files until owner confirms).

| Group | Paths |
|---|---|
| API packaging (02A) | `apps/api/pyproject.toml`, `requirements.lock`, `src/nlgcp_api/{assets,infrastructure}.py`, `tests/{test_assets,test_container_contract,test_master_programme_api}.py`, `tests/container/test_api_container.py` |
| Mission Control 2.0 | `apps/web/app/dashboard/{architecture,experiments,infrastructure,replay,rover,security}/page.tsx`, `components/overview/{CapabilityOverviewPanel,PlatformStatusPanel}.tsx`, `components/views/{Architecture,Experiments,HistoricalReplay,Infrastructure,Security,SoftwareRover}View.tsx`, `lib/api/useEndpoint.ts`, `tests/master-programme-views.test.tsx` |
| Deployment prep (concurrent, §4) | `infrastructure/deployment/{compose.deploy.yml,nginx.conf,certs/.gitkeep,scripts/{deploy,backup,restore,rollback}.sh}`, `runbooks/CONTABO_DEPLOYMENT.md` (plus on-disk `.env.deploy.example`, currently swallowed by `.gitignore:2 .env.*` — §4.3) |
| Sprint reports | `research/sprint-2026/{PHASE_00C…,PHASE_01…,PHASE_02A…,PHASE_02B…,MC_01…,MC_02…,NLGCP_MASTER_ENGINEERING_EXECUTION_REPORT,MISSION_CONTROL_FULL_PROJECT_REALITY_ASSESSMENT}.md` |
| Services/tests | `services/station-monitor/monitor.py`, `tests/container/` |
| Artefacts to preserve | `rtkrcv.nav`, `rtkrcv_202612121624.trace`, 2× LibreOffice `*.~lock.*#` |

### 2.4 Ignore-rule audit

- `.gitignore`: `.env` (line 1) + `.env.*` (line 2) — the latter also ignores the intended template `infrastructure/deployment/.env.deploy.example` (verified). WS2 hygiene: add `!.env.deploy.example` exception or rename template.
- `.dockerignore` (worktree): allowlist now includes only `rtcm_generation`, `rtcm_replay`, archive asset JSONs, security register, and station CSVs from research/docs — consistent with Phase 02A packaging intent. No `.env` in context. (Duplicated allowlist lines present — harmless, WS2 tidy candidate.)

## 3. Files inspected in WS1

Git state/logs/diffs (above); `AGENTS.md`, `CURRENT_WORK.md` (head + Master-session entry), `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md` (heads); prior baseline reports `PHASE_01_REPOSITORY_AUDIT.md`, `PHASE_02A…`, `PHASE_02B…`, `PHASE_00C…`; `MISSION_CONTROL_FULL_PROJECT_REALITY_ASSESSMENT.md` (independent audit, same day); concurrent-session reports `NLGCP_MASTER_ENGINEERING_EXECUTION_REPORT.md`, `MC_01…`, `MC_02…`; `compose.yml` (current + HEAD), `infrastructure/deployment/{compose.deploy.yml,nginx.conf}`, `runbooks/CONTABO_DEPLOYMENT.md`, `.gitignore`, `.dockerignore` diffs; attachment/wiring greps (§6). No `.env` read; no secrets printed (dummy values used only for Compose render in `/tmp`).

## 4. Concurrent-change reconciliation

A separate engineering session ran earlier the same day (file mtimes 17:35–17:57; my independent audit report landed 17:49 within it; WS1 inspection at ~18:38 found no writes since 17:57). Its outputs are the `NLGCP_MASTER_ENGINEERING_EXECUTION_REPORT.md` (13-phase programme) + `MC_01/MC_02` reports. Reconciliation:

| Concurrent change | Relation to WS1 scope | Disposition |
|---|---|---|
| 9 new GET API routes (24 paths total), `infrastructure.py` probes, assets packaging | Builds on Phase 02A; probes are the *reason* the Compose `depends_on` regression was introduced (§5) | **Preserved.** Probes genuinely work when stack is up (session-verified CONNECTED, §6); WS1 fix keeps probe URLs, removes only forced dependency |
| Mission Control 2.0 monochrome redesign + 6 new views/routes | Independent frontend track; honestly labels replay execution “PENDING BACKEND INTEGRATION”, FKP/MAC “Coming Soon” | **Preserved.** No fake controls introduced by that session (verified in MC-02 §3/§6) |
| Defect fixes: Go `/ready` 503 semantics; `rtkrcv` PTY determinism (`realtime_streaming.py`); caster sourcetable auth-by-default (SEC-08) + error accounting (SEC-12) | Repairs, not scope conflicts | **Preserved.** Treated as previously-verified evidence (§6); WS2 must re-verify in clean runs |
| `infrastructure/deployment/` + `runbooks/CONTABO_DEPLOYMENT.md` | Private-staging *preparation* (NGINX same-origin proxy, guarded scripts, required-secrets override). Explicitly not deployed; no VPS/DNS/exposure | **Preserved untouched by WS1.** Two flaws found in WS1 render-check (§5.3) — formally documented, fix assigned to WS2/WS6, not silently rewritten here |
| `.gitignore` additions (`.env.deploy`, certs, `backups/`) | Correct hygiene for deployment prep | **Preserved.** One side-effect: template `.env.deploy.example` is ignored (§2.4) — WS2 hygiene fix |
| Handoff docs (`CURRENT_WORK` Master entry 17:57, etc.) | Record of that session | **Preserved; WS1 appends below them without rewriting** |

No conflicts requiring a stop were found: the concurrent session did not touch raw data, Phase 14D/E records, manuscripts, claim/security registers, protected refs, or `.env`. Its claim “nothing staged/committed/pushed” is consistent with current Git state.

## 5. Compose regression investigation (WS1.3)

### 5.1 Comparison

| Aspect | HEAD (`8669f22`) | Phase 02B-verified topology (2026-12-11, dirty tree then) | Worktree at WS1 start | After WS1 fix |
|---|---|---|---|---|
| `api.depends_on` | none | none — api+web alone healthy without postgres/nats/redis/ingestor | `service_healthy` on all four (§5.2) | **none (restored)** |
| `api` env | `NLGCP_DATA_ROOT` only | same | + probe URLs (`DATABASE/NATS/REDIS/INGESTOR`) incl. `POSTGRES_PASSWORD:-CHANGE_ME` interpolation | probe URLs kept |
| Ports | all `127.0.0.1` | loopback only | loopback only (base) | loopback only |
| Bind mounts | data-root subdirs, `create_host_path: false` | same | same (+ ingestor `raw/rtcm-captures`) | same |

### 5.2 Root cause (base-compose regression)

The worktree added, directly under a comment stating *“it never requires these services to serve the asset-backed catalogue”* (`compose.yml:54-56`):

```yaml
depends_on:
  postgres:        {condition: service_healthy}
  nats:            {condition: service_healthy}
  redis:           {condition: service_healthy}
  gnss-ingestor:   {condition: service_healthy}
```

**Cause:** probe integration (same session) conflated “probes should find dependencies up when the full stack runs” with “API must wait for them”. **Effect:** `docker compose up api web` — the Phase 02B-verified minimal topology — now requires four healthy neighbours; any one failing (slow PostGIS init, missing `raw/rtcm-captures` bind source with `create_host_path: false`, ingestor build/health failure) blocks the asset-backed API that needs none of them. Directly contradicts the adjacent comment and breaks reproducibility of the verified baseline.

**WS1 correction (only code/config change of WS1):** removed the `depends_on` block from base `compose.yml`, replaced with an explanatory comment. Probe env URLs retained — `infrastructure.py` already fails closed (`NOT_CONFIGURED`/`UNAVAILABLE`) when neighbours are down, so honesty is preserved without coupling startup. Verified: `docker compose config --quiet` exit 0 with isolated dummy data root + empty env file (no `.env` read); rendered merged config shows `api.depends_on = None`.

Residual base-compose notes for WS2 (documented, not fixed here): `POSTGRES_PASSWORD:-CHANGE_ME` default (SEC-06) — consistent locally between postgres and API URL but must become required-secret in any staging path (deploy override already does this); data-root subdir binds require pre-existing directories (documented in 02B); `restart:` unset (=`no`) — deliberate lab stance, WS2 to confirm decide.

### 5.3 Staging-override flaws (formally documented; fix in WS2/WS6 — concurrent files preserved)

Rendered with dummy secrets (render-only, nothing started) under the local toolchain **Docker Compose v2.5.0**:

1. **`ports: !override []` is ineffective on Compose v2.5.0.** Rendered staging config still publishes postgres `15432`, nats `4222/8222`, redis `16379`, ingestor `8081`, api `8000`, web `3000` on loopback — the override’s “unpublished data services” claim (Master report §8) fails on this toolchain. (Newer Compose on a target host may honour `!override`; unverified.) **WS2:** replace with a toolchain-compatible mechanism (separate staging compose file without inherited ports, or verified `!reset` on pinned newer Compose) and re-render as acceptance evidence. Loopback binding limits blast radius meanwhile; do not deploy staging on the current override.
2. **Redis healthcheck breaks under staging password.** Override sets `redis-server --requirepass …` but inherits base healthcheck `redis-cli ping` (no auth) → `NOAUTH` → never healthy. Harmless to base topology after §5.2 fix (api no longer waits), but staging Redis will report unhealthy forever. **WS2:** override healthcheck with authenticated ping (`REDISCLI_AUTH`).
3. Minor: `nginx` correctly uses short `depends_on: [api, web]`; TLS block is commented (certs absent) — staging reachable only via loopback/SSH tunnel by design. `NEXT_PUBLIC_NLGCP_API_URL="."` + NGINX `/api` proxy is the correct same-origin pattern for staging (fixes the browser-loopback wart *for staging only*); WS2 should adopt/verify it.

Both renders nonetheless pass `config --quiet` (syntax valid; semantics above are the defects). Deploy scripts themselves were not executed (guarded, confirmation-gated; session-verified `rc=2` refusal previously).

## 6. Baseline freeze

Evidence tags: **[C]** inspected/render-verified in WS1 · **[P]** previously verified (Phase 01/02A/02B, closure audits, or same-day Master session suite) — not re-executed in WS1 because full suites/builds write caches and belong to WS2's reproducible-testing mandate; WS1 ran only non-destructive `compose config` renders.

### 6.1 Working services

| Service | State | Evidence |
|---|---|---|
| FastAPI (source + worktree container packaging) | Working, read-only, 24 GET paths + `/health`, asset-backed, fail-closed 503 on missing assets | 02A/02B + Master smokes [P]; AST/structure [C]; container at HEAD still broken, worktree image fixed [P] |
| Frontend / Mission Control (HEAD dark + worktree monochrome) | Builds + serves (25 routes claimed); telemetry polling real; offline states honest | 02B browser CDP [P, old theme]; Master build/SSR [P]; worktree theme visual QA **not performed** [P-admitted] |
| Customer Portal | Frontend prototype only (local state) | [C] by design |
| Go gnss-ingestor | Health boundary works; `/ready` semantics fixed (503 when disabled) | Master Go tests [P]; `main.go` timeouts [C] |
| PostgreSQL/NATS/Redis containers | Start + healthcheck (loopback lab) | Master live probes CONNECTED then stopped [P]; images defined [C] |
| Correction-service loopback (caster/replay/processing scripts) | Works script-hosted; `rtkrcv` PTY determinism fix (3/3) | Phase 14B/C/E + Master [P] |
| Offline GNSS science chain | Archived workflow (§16 of Reality Assessment) reproducible from scripts | Phase 14D/E closure audits [P] |
| C++ nrtk-engine | Honest STUB status binary only | `main.cpp` [C]; CTest 1/1 [P] |

### 6.2 Broken / disconnected (unchanged by WS1 except §5.2)

- **Deployed API ↔ engines:** `main.py` attaches no replay/processing/caster managers (grep re-verified [C]); endpoints return `NOT_ATTACHED` fallbacks in Docker. → WS3.
- **Go ingestor runtime:** NTRIP client library never started from `main.go` (grep [C]). → WS4.
- **Postgres app wiring:** DDL complete; API catalogue asset-backed; probe can count tables only with psycopg (absent in image → `DRIVER_UNAVAILABLE`). → WS2/WS3 decision.
- **NATS app bus:** in-process `BoundedEventBus` only; no JetStream publisher. **Redis:** no consumers. → WS3 decision.
- **Correction-service packaging:** no Dockerfile/Compose service. → WS2/WS3.
- **HEAD api image:** broken at import (worktree fixes it; baseline = worktree, pending WS2 clean-tree verification + eventual commit decision).
- **Staging override:** §5.3 flaws. **Browser-loopback API URL** in base topology. **No digest pinning/scanner; `restart: no`.**

### 6.3 Test status (baseline record)

| Suite | Last recorded result | Tag |
|---|---|---|
| Python full (`RTKLIB_SOURCE`) | 958 passed / 1 skipped / 1 failed → sole failure was intentional 15→24 path-count contract, updated + passing; Ruff clean; strict mypy clean (313 files) | [P] Master session 2026-12-12. Supersedes Phase 01 flake/`945` non-reproduction for that tree; WS2 must reproduce from frozen baseline |
| `rtkrcv/str2str` loopback test | Root-caused (missing controlling TTY) + PTY fix, 3/3 consecutive | [P] Master session — WS2 to soak (≥10 runs) |
| API tests | 44 passed (02A); master-programme additions untracked | [P]/[C] |
| Frontend | Vitest 13 files/68 PASS; ESLint+tsc clean; Next build PASS (25 routes); SSR smokes 200 | [P] |
| Go / C++ | `go test ./...` PASS; CTest 1/1 PASS | [P] |
| Compose | base + deploy `config --quiet` PASS (WS1 re-render [C]); runtime 02B [P, pre-regression tree] | WS2: full startup/restart matrix |
| Browser visual QA (new theme) | **Not performed** | Open — WS2 |

### 6.4 Security baseline (unchanged by WS1)

Register `security_findings_register.json`: **14 findings, 13 OPEN, SEC-14 `VERIFIED_LAB_CONTROL`** [C]. Lab mitigations verified in code for SEC-03/04/05/07/09 (semaphores/timeouts/`repr=False`), SEC-08 auth-by-default + SEC-12 error accounting fixed this session [P] — register formally **not** updated, correctly remains OPEN pending WS6 retest evidence. Blocking non-loopback: SEC-01 (no TLS), SEC-02 (no hashed/rotating creds, API no auth), SEC-06 (`CHANGE_ME` base default), SEC-10 (no scanner/pinning). **Private loopback lab: permitted. Staging/public: forbidden** (§5.3 + ADR still required). `OPERATIONAL_APPROVED = FORBIDDEN`.

### 6.5 Remaining blockers (programme-level)

Live CORS `BLOCKED_EXTERNAL_ACCESS` (no authorised source) → WS4 gate. Physical rover `BLOCKED_HARDWARE_ACCESS` → WS7. Real-time NRTK engine service absent (C++ stub; Python batch only) → WS5. Multi-day/short-baseline field evidence absent → WS5/WS7. Staging flaws §5.3 + SEC items → WS6. Worktree is **entirely uncommitted** (28 modified + ~45 untracked paths) — the single largest preservation risk; commit decisions belong to the repository owner (WS1 stages nothing per §13.2 of the Master Prompt).

## 7. WS1 changes made (complete list)

1. `compose.yml` — removed base `api.depends_on: service_healthy` block (postgres/nats/redis/gnss-ingestor), added explanatory comment. Rationale §5.2. No other concurrent content touched.
2. This report: `research/sprint-2026/PHASE_00D_WORKTREE_PRESERVATION_AND_BASELINE_FREEZE.md` (new).
3. Handoff appends (prepend-only, history preserved): `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md`.
4. Scratch only: `/tmp/opencode/ws1-data/*`, `/tmp/opencode/ws1-empty.env` (dummy, render-only; no secrets).

Everything else in the worktree is byte-identical to WS1-start inspection except concurrent-session files already present at inspection time.

## 8. Exit-criteria evaluation

| WS1 exit criterion (Master Prompt §4) | Met? | Evidence |
|---|---|---|
| Existing uncommitted work accounted for | ✅ | §2.2–2.3 complete inventory (28 modified, all untracked groups listed) |
| Concurrent changes preserved | ✅ | §4 reconciliation; no concurrent file overwritten (sole edit: documented base-Compose fix) |
| Compose regression understood and addressed or formally documented | ✅ addressed (base) + documented (staging) | §5.2 fix + render proof; §5.3 two flaws with owners |
| No protected research data altered | ✅ | Git diff limited to §7 items; HEAD/refs/data untouched |
| Reproducible baseline documented | ✅ | §6 freeze (working/broken/tests/security/blockers) |
| Repository safe for next phase | ✅ — for WS2 only | WS2 mandate: clean-tree rebuild/retest, `.gitignore` hygiene, staging-override fix |

## 9. Recommendation — next phase

**Proceed to Workstream 2 (Application Stabilisation)** with these WS1-carried tasks in order: (1) reproduce Master-session test claims from the frozen worktree (incl. ≥10× `rtkrcv` soak, full Compose startup/restart matrix, browser visual QA of monochrome MC); (2) fix staging override (§5.3: ports mechanism for pinned Compose version + authenticated Redis healthcheck) and `.env.*` template exception; (3) decide/commit strategy for the uncommitted baseline with the owner (WS1 deliberately staged nothing); (4) image digest pinning + scanner (SEC-10 partial). **Do not start WS3 attachment until WS2 exit criteria pass** — sequential discipline per Master Prompt §15.

---

*Preservation statement: WS1 inspected 28 modified + all untracked paths, 13 worktrees, 0 stashes, no merge state. No file was deleted or overwritten except the single documented `compose.yml` hunk. Final `git status`/`diff --check` re-verified at WS1 close (see handoff entries).*
