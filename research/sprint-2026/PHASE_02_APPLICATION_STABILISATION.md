# Phase 02 — Application Stabilisation (Workstream 2)

**Date:** 2026-12-12 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed/pushed)
**Predecessor:** `PHASE_00D_WORKTREE_PRESERVATION_AND_BASELINE_FREEZE.md` (WS1 exit criteria met)
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN` throughout. Loopback-only publication in lab; staging stack bound to `127.0.0.1` with dummy secrets for verification only, torn down after.

**Exit verdict: WORKSTREAM 2 COMPLETE.** API + frontend + ingestor build reproducibly from pinned bases; minimal (api+web) and full lab topologies start predictably; staging standalone stack verified end-to-end via NGINX; health/readiness semantics truthful; full test matrix green or explicitly documented. WS3 (backend attachment) is next — not started here.

---

## 1. Objective and initial state

Objective (Master Prompt §5): reproducible API/frontend runtime locally and in Compose; Docker image self-contained; predictable startup/shutdown; meaningful health/readiness; reproducible tests incl. the flaky `rtkrcv` loopback test. WS1 carried into WS2: reproduce Master-session claims, ≥10× rtkrcv soak, staging-override fixes, `.gitignore` template hygiene, digest pinning/scanner decision.

Initial state was the WS1-frozen dirty worktree (28 modified + untracked, HEAD `8669f22`). Known defects entering WS2: staging `!override []` ports ineffective on Compose v2.5.0; staging Redis healthcheck unauthenticated; web Dockerfile ignored the `NEXT_PUBLIC_NLGCP_API_URL` build arg; all base images tag-only; `.env.deploy.example` git-ignored; opt-in container test still asserting 15 paths.

## 2. Files inspected

`compose.yml`, `infrastructure/deployment/compose.deploy.yml` + `nginx.conf` + `scripts/deploy.sh`, `runbooks/CONTABO_DEPLOYMENT.md`, `apps/api/Dockerfile`, `apps/web/Dockerfile`, `services/gnss-ingestor/Dockerfile`, `apps/web/lib/api/config.ts`, `apps/api/src/nlgcp_api/{main,config,infrastructure,v1_router}.py`, `.github/workflows/ci.yml`, `tests/container/test_api_container.py`, prior reports (00D, 01, 02A, 02B, Master Execution, MC-01/02). `.env` never read.

## 3. Failures found and root-cause fixes (in order)

### 3.1 API Docker build broken by upstream drift — FIXED
First WS2 build failed in the builder stage: isolated `pip wheel` build-env resolution of `hatchling>=1.27` collapsed (`ResolutionImpossible` via `trove-classifiers` across hatchling 1.27–1.33). Root cause: **unpinned build backend** — build worked when authored, broke as upstream metadata moved. Fix in `apps/api/Dockerfile`: install pinned `hatchling==1.28.0` in the builder (verified installable standalone in `python:3.12-slim`) and build with `--no-build-isolation`. No dependency/runtime change; lockfile untouched.

### 3.2 Staging ports override ineffective — FIXED structurally
WS1 render-proof confirmed `!override []`/`ports: []` merge away on Compose v2.5.0 (tested minimal variants: empty-list and override both retain published ports; `!reset` forms error). Fix: rewrote `infrastructure/deployment/compose.deploy.yml` as a **standalone** staging stack (no base merge, no inherited ports), used alone (`docker compose -f infrastructure/deployment/compose.deploy.yml …`). `deploy.sh` (3 command lines) and runbook layout row updated to match. Render-verified: only `nginx` publishes (`127.0.0.1:18080` in test), all data services `ports=None`.

### 3.3 Staging Redis healthcheck + API probe auth — FIXED
Override set `--requirepass` but inherited unauthenticated `redis-cli ping` (never healthy), and the API Redis probe sent bare `PING` (NOAUTH → `UNAVAILABLE` in staging). Fixes: staging Redis now starts via `sh -c` with container-env password and authenticates its healthcheck (`redis-cli -a "$$REDIS_PASSWORD" ping | grep -q PONG`); `probe_redis()` in `infrastructure.py` now sends `AUTH` when the URL carries a password (password never returned/logged; CR/LF rejected). Verified live: staging redis healthy, unauthenticated `PING` → `NOAUTH`, API probe → `CONNECTED`.

### 3.4 Frontend build-arg silently ignored — FIXED
`apps/web/Dockerfile` never declared `ARG NEXT_PUBLIC_NLGCP_API_URL`, so the staging same-origin build arg was dropped and the bundle fell back to `127.0.0.1:8000`. Added `ARG`+`ENV` in the build stage. Lab behaviour unchanged (default `""` → existing fallback logic in `config.ts`).

### 3.5 Container contract test drift — FIXED (test only, guard preserved)
Opt-in `tests/container/test_api_container.py` failed twice: (a) asserted 15 OpenAPI paths (now 24 after Master-programme endpoints — API-suite tests were updated by that session, this opt-in test was missed because it skips by default); (b) leak-guard forbade `CHANGE_ME` in *all* bodies, but new `/security/findings` legitimately quotes SEC-06's summary. Fixes: path count 15→24 with enumeration comment; leak guard now exempts only the security-findings body (it describes findings; every other endpoint remains guarded for paths/passwords/secrets). Re-run: **1 passed**.

### 3.6 Minor hygiene — FIXED / documented
- `.gitignore`: added `!infrastructure/deployment/.env.deploy.example` (template was swallowed by `.env.*`).
- `apps/web/tsconfig.tsbuildinfo` churn from frontend runs restored to HEAD (generated file; no content change intended).

## 4. Digest pinning (SEC-10 partial) and scanner decision

All base images now digest-pinned (tag retained for readability):
`python:3.12-slim@sha256:5b5fe805…`, `node:20-alpine@sha256:fb4cd12c…`, `golang:1.24-alpine@sha256:8bee1901…`, `alpine:3.22@sha256:49340b34…`, `postgis:17-3.5@sha256:01a6a70e…`, `nats:2.11-alpine@sha256:e4bf19f…`, `redis:8-alpine@sha256:5af8010…`, `nginx:1.27-alpine@sha256:65645c7b…` (digests recorded from actual pulls/builds this session; full digests in Dockerfiles/compose files).

**Scanner:** no trivy/grype/syft/`docker scout` available in this environment (checked); network is intermittently flaky (observed npm failure §6). No unverified CI scanner job was added. SEC-10 therefore remains **OPEN** in the register (correctly untouched); pinning is the completed partial mitigation. WS6 owns scanner adoption + register evidence.

## 5. Tests executed (actually run in WS2, freshly)

| Suite | Command / scope | Result |
|---|---|---|
| Go | `go vet ./...`, `go test ./...`, `gofmt -l` (ingestor) | **PASS** (vet clean, all packages ok, gofmt clean) |
| Python API | `pytest apps/api/tests -q` | **51 passed** |
| rtkrcv/str2str soak | singled loopback test ×10 (`RTKLIB_SOURCE=/home/excellence/RTKLIB`) | **10/10 passed** (~5 s each) — PTY fix holds; no test weakened |
| Frontend | `npm run lint`, `npm run typecheck`, `npm run test` | **lint clean, tsc clean, Vitest 13 files / 68 tests PASS** |
| Frontend prod build | inside web Docker build (`npm run build`, 25 routes static) | **PASS** (image built) |
| Python full suite | `RTKLIB_SOURCE=… pytest -q -rs` | **959 passed, 1 skipped** (opt-in container test), 298.6 s — reproduces/exceeds Master-session 958+contract-fix claim |
| Ruff / mypy | repo-wide | **clean** (mypy strict, 313 files) |
| C++ | cmake build (in `/tmp`) + `ctest` + `--status` | **1/1 PASS**; status JSON honest `STUB` |
| Container contract (opt-in) | `NLGCP_API_CONTAINER_TEST=1` vs built image | **1 passed** after §3.5 fixes |
| Docker builds | `compose build api web gnss-ingestor` (tag-fixed Dockerfiles) | **PASS** — api 243 MB, web 295 MB, ingestor 21.4 MB |

## 6. Runtime verification (Compose matrix)

Project `nlgcp-ws2`, isolated data root `/tmp/opencode/ws1-data`, empty env file (`.env` untouched):

1. **Minimal topology (api+web only) — restored by WS1 fix, re-verified:** both healthy; OpenAPI **24 paths, all GET 200** (enumerated sweep), unknown station 404, stations count 13 with `BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS`. No postgres/nats/redis/ingestor required. ✅
2. **Full lab stack:** postgres/nats/redis/ingestor healthy; probes: nats `CONNECTED` (INFO handshake, server 2.11.17), redis `CONNECTED` (+PONG), ingestor `CONNECTED`, postgres `TCP_REACHABLE_DRIVER_UNAVAILABLE` (expected: no psycopg in API image; honest, not fabricated). Ingestor `/ready` → **503 `NOT_READY`** when unconfigured (fixed semantics confirmed live); `/health` 200. ✅
3. **Frontend routes:** 17 routes HTTP 200 (`/`, 14 dashboard incl. 6 new workspaces, `/portal`, `/login`). **Real Chromium headless** (`chrome-headless-shell`): dashboard DOM contains Mission Control title, `OPERATIONAL APPROVAL: FORBIDDEN`, Reference Stations, live station IDs (ABUZ/EKAK), and no offline state — browser→API integration with the monochrome theme verified at DOM level. (Full CDP screenshot QA from Phase 02B not repeated; dump-dom is the lesser evidence, recorded honestly.)
4. **Restart/failure:** `restart api web` recovers; `kill api` → exited 137 (`restart: no`, documented), web stays healthy/200; manual `up -d api` recovers to `/health ok`. Predictable, unchanged lab stance. ✅
5. **Staging standalone stack (dummy secrets, `/tmp` env, torn down after):** all 7 services healthy (redis authenticated healthcheck passes); NGINX `127.0.0.1:18080` proxies `/health` → API `{"status":"ok"}`, `/api/v1/stations` → count 13, `/dashboard` → 200; host publishes **only** 18080 (compose ps shows internal ports elsewhere); unauthenticated Redis PING → `NOAUTH`, authenticated → `PONG`; API probes via NGINX: nats/redis/ingestor `CONNECTED`, postgres driver-unavailable (expected). First staging web build hit a transient npm network error (exit 146); retry succeeded — recorded, not a code defect. Stack torn down (`down -v`, dummy volumes removed); lab volumes untouched. ✅

Shutdown behaviour: builds/stacks above all shut down cleanly (`compose down` exit 0 paths); no orphan WS2 containers remain (verified by name/port sweep at close).

## 7. Files modified in WS2 (complete list)

- `apps/api/Dockerfile` — pinned bases; pinned hatchling + `--no-build-isolation` (§3.1)
- `apps/web/Dockerfile` — pinned node; declared `NEXT_PUBLIC_NLGCP_API_URL` ARG/ENV (§3.4)
- `services/gnss-ingestor/Dockerfile` — pinned golang/alpine
- `compose.yml` — pinned postgres/nats/redis digests (WS1 `depends_on` removal retained)
- `infrastructure/deployment/compose.deploy.yml` — standalone rewrite: unpublished data services, required secrets, authenticated Redis + healthcheck, pinned images incl. nginx, relative paths `../..` (§3.2/§3.3)
- `infrastructure/deployment/scripts/deploy.sh` — standalone `-f` invocation
- `runbooks/CONTABO_DEPLOYMENT.md` — layout row updated to standalone description
- `.gitignore` — `!.env.deploy.example` exception
- `apps/api/src/nlgcp_api/infrastructure.py` — Redis AUTH in probe (§3.3) (file itself remains untracked concurrent work)
- `tests/container/test_api_container.py` — 24-path contract + security-findings leak-guard exemption (§3.5)
- This report + handoff prepends (`CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md`)
- Scratch only under `/tmp/opencode/ws2-*` (logs, dummy envs/data roots, C++ build dir). `tsconfig.tsbuildinfo` churn restored.

No staged/committed/pushed changes. No protected file touched.

## 8. Architecture decisions recorded

1. **Staging = standalone compose file**, not a merge override (toolchain-proof unpublishing; duplication accepted with sync warning in file header).
2. **Lab API stays dependency-free at startup** (WS1); probes inform status, never gate serving.
3. **Pinned tags+digests everywhere**; bump procedure = pull, record new digest, rebuild + full smoke (WS2 evidence is the template).
4. **Same-origin staging API path** (`NEXT_PUBLIC="."` + NGINX proxy) is the only sanctioned non-loopback topology shape; base lab keeps browser-loopback fallback (documented wart, WS6/ADR territory).
5. **Scanner deferred to WS6** (no tool available here) — pinning only; SEC-10 stays OPEN.

## 9. Limitations and security implications

- Postgres probe in-container remains `TCP_REACHABLE_DRIVER_UNAVAILABLE` (no psycopg by design in 02A image). WS3 decides DB wiring; until then catalogue truth = packaged assets.
- Base lab compose still defaults `POSTGRES_PASSWORD:-CHANGE_ME` (SEC-06 OPEN, loopback-only lab); staging requires real secrets. No auth/TLS on API/caster changed in WS2 (WS6). Staging stack verified only on loopback with dummy secrets — **not** a deployment authorisation; ADR + SEC-01/02/06 remediation still required (runbook prerequisites unchanged in substance).
- Browser evidence = headless dump-dom + route sweep (no screenshots); Phase 02B CDP method remains the stronger prior record for the old theme.
- Network flakiness observed (npm registry) can break cold web builds; layer/cache mitigates on retry. Build reproducibility now depends on pinned bases + lockfiles, not on mutable tags.
- `restart: no` retained (kill stays down until manual start) — deliberate lab stance, documented in 02B/WS2.

## 10. Exit-criteria evaluation (Master Prompt §5)

| Criterion | Met | Evidence |
|---|---|---|
| API builds/starts reproducibly | ✅ | §3.1 fix + §5/§6 builds & sweeps |
| Frontend builds/starts reproducibly | ✅ | lint/tsc/68 tests + Docker prod build + route sweep + Chromium DOM |
| Frontend↔API via intended topology | ✅ lab (browser loopback) + ✅ staging (same-origin NGINX, arg now honoured) | §6.1/6.3/6.5 |
| Compose startup/shutdown predictable | ✅ | minimal + full + staging matrices, restart/kill, clean downs |
| Health/readiness meaningful | ✅ | ingestor `/ready` 503-when-disabled live; probes honest incl. postgres driver state |
| Tests pass or failures documented | ✅ | §5 table (959+51+68+Go+CTest+container+soak); transient npm failure documented |
| No unintended external exposure | ✅ | loopback-only lab; staging loopback-default NGINX only; dummy secrets torn down |

**Next: Workstream 3 (Backend Integration)** — supervised attachment of replay/processing/caster managers. Start only from this frozen WS2 baseline; the §3.1 build fix and pinned bases must be in the tree it builds on (they are, uncommitted — owner commit decision still pending per §13.2 discipline).

---

*Evidence artefacts (session scratch, not committed): build/route/browser/probe logs under `/tmp/opencode/ws2-logs/` during the session. Git state re-verified at WS2 close (see handoffs).*
