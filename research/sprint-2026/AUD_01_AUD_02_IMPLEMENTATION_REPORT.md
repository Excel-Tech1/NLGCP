# AUD-01 / AUD-02 Implementation Report — Supervisor Route Protection and Authenticated API Boundary

**Sprint date:** 2026-12-24 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **Baseline HEAD:** `870994b` (unchanged; nothing staged or committed)
**Authorisation:** owner-approved implementation sprint S1–S5 (local/research validation only; **no Azure/Contabo deployment**)
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN` throughout. This sprint changes authentication routing only; it makes no operational Network RTK claim.

---

## 1. Executive summary

AUD-01 (root `/` bypassing the supervisor gate) and AUD-02 (unauthenticated browser API reads/downloads through NGINX) are **implemented and locally validated**, pending deployment verification on the target host. The browser now reaches FastAPI only through the authenticated Next.js `/control-api` proxy: session cookie re-checked server-side on every request, read token presented in `Authorization` on every v1 GET and POST, distinct control token presented in `X-NLGCP-Control-Token` on POSTs only, identical read/control tokens rejected fail-closed (503) before forwarding, and NGINX no longer proxies `/api/` to the API at all (404), with the web's own `/api/supervisor/*` login routes carved out. The special `/control-api/health` route requires a session but forwards neither credential.

Two pre-existing, sprint-external build blockers were found and are **not** fixed here (recorded in §11): (1) the root `.dockerignore` allowlist excludes `services/gnss-ingestor/`, so the ingestor image cannot build from the repo-root context at HEAD; (2) in this sandbox, build containers cannot reach `registry.npmjs.org`, so the web image build fails fetching the musl SWC binary. S5 therefore used a substituted topology (built API container + NGINX container running the repo config + host-built standalone web server) which exercised the identical NGINX config, proxy code, and FastAPI code over real HTTP: **17/17 boundary checks passed**, plus 6/6 direct-API two-token layer checks. Full-stack-as-images E2E remains **BLOCKED** on those two items.

## 2. Original findings and implemented remediations

| Finding | Remediation implemented |
|---|---|
| AUD-01 — `/` renders `OpsDashboard` but sat outside the proxy matcher (`proxy.ts` matched only `/dashboard/*`, `/control-api/*`) | Matcher gains exact `"/"`; unauthenticated `/` → 307 supervisor login; authenticated `/`, login/logout, static assets, portal, and lab-unconfigured behaviour preserved; new minimal web `/health` route so container healthchecks no longer depend on the gated root |
| AUD-02 — NGINX `location /api/` proxied browser reads/downloads straight to FastAPI with no credential; deploy compose never enabled the existing read-token gate; POST proxy would have broken if it had (dependency is method-agnostic) | NGINX `/api/` deny (404) + `/api/supervisor/`→web carve-out; browser base baked to `/control-api`; Next proxy gains allowlisted streaming GET + two-header POST; FastAPI control gate accepts `X-NLGCP-Control-Token` with strict precedence; deploy compose enables read-token hash (API) with plaintext read token web-only |

## 3. S1–S5 implementation results

**S1 — AUD-01.** `apps/web/proxy.ts:49` matcher → `["/", "/dashboard/:path*", "/control-api/:path*"]` (header comment updated). New `apps/web/app/health/route.ts` returns fixed `{"status":"ok"}`. Web healthchecks in `compose.yml` and `compose.deploy.yml` now probe `/health`. Tests: new `supervisor-proxy.test.ts` (7 tests: matcher pin, unauth `/` 307, auth `/` pass, dashboard gating, tampered/expired rejection, control-api 401-JSON, lab no-op) + `safeSupervisorNextPath("/")` pin in `supervisor-auth.test.ts`. **Result: PASS (15 tests).**

**S2 — FastAPI two-token control authentication.** `runtime.py` `control_gate()` gained `supplied_control_token`: present (including empty/whitespace-only) ⇒ that stripped value is authoritative and `Authorization` is never consulted; absent (`None`) ⇒ legacy Bearer parsing (lab/direct callers and every pre-existing test preserved unmodified). `v1_router.py`: `_control_gate_or_403` forwards both values; `Header(alias="X-NLGCP-Control-Token")` added to replay start/pause/resume/stop, processing run, rover run (via `_start_supervised_processing`), and network rover observation. `main.py` untouched — the router-level read-token dependency (`:144`) remains method-agnostic and now correctly covers POSTs. Tests: 3 new cases in `test_sprint_s2_tokens.py` (full both-token matrix with layer-distinguishing detail strings, precedence/no-fallback incl. empty-header unit case, processing/rover/network continuation to 409 state checks). **Result: PASS (22 targeted tests; all pre-existing lab suites pass unmodified).**

**S3 — Next.js authenticated proxy.** `app/control-api/[...path]/route.ts` rewritten: shared session re-check; GET handler with 24-path exact allowlist (incl. special `health`) + strict `stations/{id}` and run-file patterns mirroring backend (`v1_router.py:1209,1221`), segment validation (empty/`.`/`..`/separators/`%`/backslashes rejected), query validation (`limit` only, single, 1–200; everything else 400), unbuffered streaming with response-header allowlist, upstream errors verbatim; POST handler retains its six-path allowlist and JSON behaviour, now forwarding read token in `Authorization` (when configured) and control token in `X-NLGCP-Control-Token`. Credential helper (`resolveProxyCredentials`) enforces: configured mode ⇒ read required on all non-health routes, control additionally required on POST (missing ⇒ 503, no upstream contact); whenever both configured, SHA-256 digest `timingSafeEqual` distinctness check on GET/POST/health alike (identical ⇒ `503 TOKEN_CONFIGURATION_INVALID` pre-upstream, no values logged/returned). Tests: new `control-api-proxy.test.ts` (19 tests) + `api-client.test.ts` deploy-base case. **Result: PASS (targeted web 46 tests; `tsc` clean; ESLint clean).**

**S4 — NGINX / Compose / docs.** Both NGINX configs: `/api/supervisor/`→web (longest-prefix, before deny — fixes login-through-NGINX, which was previously shadowed into the API container and 404ed), `/api/`→`return 404`, `= /health`→api and `/control-api/`→web unchanged. Deploy compose: build arg `"/control-api"`, API-only `NLGCP_API_READ_TOKEN_HASH:?`, web-only `NLGCP_API_READ_TOKEN:?`, healthcheck `/health`. `.env.deploy.example`: both variables documented (independent generation; **`$` must be escaped as `$$` in hash values** — discovered during validation, see §10). Runbook verification rewritten (no unauthenticated direct-API curls). Also fixed during validation: a missing `}` in the two new compose `${VAR:?…}` templates, caught by compose render. **Result: PASS (static NGINX tests 8/8; both Compose renders OK; `nginx -t` OK for both configs).**

**S5 — Container/host E2E.** API image built successfully (`nlgcp-api-aud02-check`). Web image build **BLOCKED** (sandbox build containers cannot reach `registry.npmjs.org`; musl SWC fetch ETIMEDOUT — reproduced twice) and ingestor image build **BLOCKED** by the pre-existing `.dockerignore` exclusion (§11). Substituted topology — built API container + NGINX container (repo `nginx.conf`, published `127.0.0.1:18080`) + host standalone web server (production build with `NEXT_PUBLIC_NLGCP_API_URL=/control-api`, port 3000) — passed **17/17** scripted boundary checks (§8), 6/6 direct-API layer checks, and the pre-existing opt-in container contract test (1 passed) against the new API image. All containers, network, and the web server were torn down afterward. **Result: PASS on the substituted topology; full-stack-as-built-images E2E BLOCKED (recorded, §11).**

## 4. Exact files changed

Modified (tracked): `apps/web/proxy.ts`, `apps/web/lib/api/config.ts` (comment only), `apps/web/app/control-api/[...path]/route.ts`, `apps/web/tests/supervisor-auth.test.ts`, `apps/web/tests/api-client.test.ts`, `apps/api/src/nlgcp_api/runtime.py`, `apps/api/src/nlgcp_api/v1_router.py`, `apps/api/tests/test_sprint_s2_tokens.py`, `compose.yml`, `infrastructure/deployment/compose.deploy.yml`, `infrastructure/deployment/nginx.conf`, `infrastructure/deployment/nginx-tls.conf.example`, `infrastructure/deployment/.env.deploy.example`, `runbooks/CONTABO_DEPLOYMENT.md`, plus handoff records `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md`.

New: `apps/web/app/health/route.ts`, `apps/web/tests/supervisor-proxy.test.ts`, `apps/web/tests/control-api-proxy.test.ts`, `tests/container/test_deploy_nginx_routes.py`, and this report.

Untouched as required: `apps/web/tsconfig.tsbuildinfo` (pre-existing modification preserved, unstaged), `research/sprint-2026/UPDATED_AZURE_DEPLOYMENT_READINESS_REPORT.md` (pre-existing untracked file preserved), all other files.

## 5. Security design and credential flow

Browser → NGINX (loopback bind only) → Next.js (`proxy.ts` session gate; `/control-api` route session re-check + allowlists + credential helper) → FastAPI (`_require_read_token` on every v1 method, then per-endpoint control gate on POSTs) → supervised runtime. Secrets: supervisor password hash + session secret (web only); read token plaintext (web server env only), its PBKDF2 hash (API env only); control token (web + API server envs, status quo). Transports: read token always in `Authorization`; control token only in `X-NLGCP-Control-Token` on POSTs; browser sends neither (fresh server-side headers; browser-supplied copies discarded — tested). Failure layering is observable by design: session ⇒ proxy 401; missing/identical token config ⇒ proxy 503 pre-upstream; bad read ⇒ FastAPI `401 "Unauthorized"`; bad/absent control (read valid) ⇒ `401 "UNAUTHORIZED"` / `403` config states; auth-pass ⇒ endpoint state/validation (409/400) exactly as before.

## 6. Health endpoint exception

Three distinct health paths, no conflicts: FastAPI `GET /health` (token-exempt by existing design, minimal payload; reached via NGINX exact `= /health` and via proxy); browser `GET /control-api/health` (session required, **neither token required, neither forwarded**, upstream `/health`, no query params — exact `health` joined-path match only, so `api/v1/health/summary` remains an ordinary read-token route); web-container `GET /health` on the web server itself (unmatched by the supervisor proxy, used only by Docker healthchecks — NGINX exact-match still routes external `/health` to the API). Distinctness still applies to the health proxy route when both tokens are configured (identical ⇒ 503 pre-upstream).

## 7. Test commands executed and actual results

| Command | Result |
|---|---|
| Baseline: `pytest test_sprint_s2_tokens + test_runtime_control + test_supervisor_workflow` | 14 passed |
| Baseline: `vitest supervisor-auth + api-client` | 19 passed |
| S1: `vitest supervisor-proxy + supervisor-auth` | 15 passed |
| S2: `pytest test_sprint_s2_tokens + test_runtime_control + test_supervisor_workflow + test_network_rover_intake` | 22 passed (19 pre-existing unmodified + 3 new) |
| S3: `vitest control-api-proxy + api-client + supervisor-auth + supervisor-proxy` | 46 passed; `tsc --noEmit` clean; ESLint clean on all touched web files |
| Broad: `pytest apps/api/tests` | **73 passed** |
| Broad: `vitest run` (web, all files) | **115 passed / 17 files** |
| `ruff check` (changed Python) · project `mypy` | Clean · `Success: no issues found in 328 source files` |
| `pytest tests/container/test_deploy_nginx_routes.py` | 8 passed |
| Compose renders (deploy + lab, dummy `/tmp` env file) | PASS (after `}` fix; hash `$$`-escaping required — §10) |
| `nginx -t` (plain; TLS with throwaway cert) | PASS / PASS |
| `NLGCP_API_CONTAINER_TEST=1 NLGCP_API_IMAGE=nlgcp-api-aud02-check pytest tests/container/test_api_container.py` | 1 passed |
| Host web production build (`NEXT_PUBLIC_NLGCP_API_URL=/control-api npm run build`) | PASS (routes incl. `/health`, Proxy middleware) |
| E2E matrix script (substituted topology, §8) | **17/17 passed** (+ 6/6 direct-API layer checks) |
| `docker build` web image | **FAIL/BLOCKED** — npm registry unreachable from build container (SWC ETIMEDOUT), reproduced×2 |
| `docker build` ingestor (via compose) | **FAIL/BLOCKED** — pre-existing `.dockerignore` exclusion (§11) |
| API image `docker build` | PASS (`nlgcp-api-aud02-check`) |

No test was skipped silently: the only skips are the container contract test's own opt-in gate in ordinary runs (run explicitly above, passed) and the two blocked image builds recorded here.

## 8. Unit, integration, and container/E2E evidence

- **Unit:** proxy matcher/session (15), FastAPI both-token matrix + precedence (in 22-run), proxy handler with mocked upstream (19: distinct/missing/identical credential matrix, health exception H1–H6 equivalents, traversal/query rejects, binary streaming byte-equality, lab mode).
- **Integration:** full Vitest (115) and API (73) suites green with all pre-existing expectations unmodified except additive tests.
- **Container/E2E:** API container (new image) behind NGINX container (repo config) with host standalone web: unauth `/`→307 login; wrong password→303+no cookie; correct login via NGINX→303+httpOnly cookie; direct `/api/v1/stations`→404; unauth proxy GET/health→401; auth stations/runs/health→200; downloads byte-identical; replay pause→409 state (auth passed); processing run→400 validation (auth passed); auth dashboard→200. Direct-API checks: no-token GET→401 `Unauthorized`; read-token GET→200 (13 stations); control-only POST→401 `Unauthorized`; read-only POST→401 `UNAUTHORIZED`; both-headers POST→409; swapped→401 `Unauthorized`. Teardown verified: containers/network/web server removed, no `nlgcp-staging` project containers remain.

## 9. Binary download integrity evidence

Proxy unit test asserts exact byte equality and preserved `content-type`/`content-disposition`/`content-length` for a `.rtcm3` payload through the streaming handler. Live E2E: seeded run fixture downloaded through NGINX→proxy→API with SHA-256 matching the on-disk fixture (`f174ad08…` for `.rtcm3`; `.pos` content verified), and an invalid download filename returned backend 404. Backend-level byte-exact tests pre-exist (`test_supervisor_workflow.py`). The handler streams `upstream.body` unbuffered with a response-header allowlist; hop-by-hop/credential headers are never copied.

## 10. NGINX and Compose validation

Both NGINX configs pass `nginx -t` (TLS variant tested with a throwaway `/tmp` self-signed cert). Static tests pin: `/api/supervisor/`→web present before `/api/` deny, `/api/` returns 404 with no proxy_pass, `/control-api/`→web, `= /health`→api as the file's only API proxy. Both Compose files render (`config --quiet`). Two validation discoveries, both fixed/documented: (1) missing `}` in the two new `${VAR:?…}` templates (loud render failure, fixed); (2) **PBKDF2 hash values in `.env.deploy` must escape `$` as `$$`** — Compose interpolates env-file values, so an unescaped hash (iterations segment `$200000$…`) is corrupted or rejected. This pre-exists for the supervisor hash; the template now documents it for both hashes. Rendered deploy config verified programmatically: build arg `/control-api`, API env contains read hash (intact `pbkdf2-sha256$…`) and **not** plaintext read token, web env contains both tokens + supervisor vars, only NGINX publishes (loopback).

## 11. Failures, skipped tests, and outstanding blockers

1. **BLOCKED — web image build in this sandbox:** `npm ci`/Next build cannot reach `registry.npmjs.org` from build containers (SWC musl binary fetch ETIMEDOUT; reproduced on retry). Host build with pre-installed `node_modules` passes. Deployment on a networked host is unaffected in principle, but a fresh-environment image build must be re-verified there. This blocks full-stack-as-images E2E and the containerised lab-web check; substituted topology evidence (§8) covers the same code paths.
2. **BLOCKED (pre-existing, out of scope) — ingestor image build:** root `.dockerignore` (`services/*` with only `correction-service` exceptions) excludes `services/gnss-ingestor/` from the repo-root build context, so `COPY services/gnss-ingestor/…` fails at HEAD independent of this sprint (verified by direct `docker build`). The API does not depend on the ingestor (probe-only), so S5 used api+web+nginx. Fixing the allowlist is a separate, one-block change requiring its own approval — **not** done here.
3. No test failures remain open. No AUD-05/14/17/21 work was touched.

## 12. Rollback instructions

Per-stage revert of the uncommitted diff (no commit exists to revert): S1 (matcher/health) alone is behaviour-safe to revert; S2 alone is lab-neutral (absent-header fallback); S3 alone degrades to the previous POST-only proxy behaviour in lab but would break deployment-mode POSTs if the read hash remains enabled — therefore roll back in reverse order **S4 → S3 → S2 → S1**: first remove `NLGCP_API_READ_TOKEN_HASH` from the API env (dependency no-ops; use previous images/env), then revert proxy/compose/NGINX. Partial env rollback (e.g. removing only the web read token) intentionally surfaces as 503s, never silent downgrade. NGINX `/api/` deny rollback reopens AUD-02 — emergency only. Data: no migrations, no data-root changes; seeded `/tmp` fixture only.

## 13. Remaining security limitations

Single-operator shared-secret model unchanged (AUD-07/08 residuals: no per-user identity in API audit, plaintext control token in both containers' env, no rotation scheduling); login rate limiting / CSRF tokens / session revocation (AUD-03/04/06) untouched; customer-portal prototype remains unauthenticated by design (AUD-21); lab compose remains loopback-dev only (its direct-API fallback is not a deployment boundary); TLS template remains inactive (SEC-01/Gate 3 unchanged — deployment must stay loopback + SSH tunnel). The legacy `Authorization` control fallback exists only for absent custom header and cannot bypass the read layer in deployment (§5).

## 14. Updated AUD-01/AUD-02 acceptance status

| Criterion | Status | Evidence |
|---|---|---|
| Unauthenticated `/` and `/dashboard/*` redirect to login; authenticated access works; invalid/expired/tampered rejected | **PASS** | Unit (S1) + live E2E 307/200 |
| Login/logout, static assets, portal, lab mode preserved | **PASS** | Unit + E2E login matrix; lab suites unmodified |
| Browser reads/downloads only via authenticated `/control-api`; direct NGINX `/api/` yields nothing | **PASS** | E2E 404/401/200 matrix; static NGINX tests |
| GET: session + read token, no control required; POST: both distinct tokens on designated headers | **PASS** | Proxy integration (C-matrix) + live direct-API checks |
| Identical tokens rejected pre-upstream (GET/POST/health); missing tokens fail closed per §5 | **PASS** | Proxy tests (upstream-call assertions) |
| Health: session required, neither token required/forwarded | **PASS** | Proxy tests H1–H6 + E2E |
| Custom-header precedence: present-invalid never falls back; absent ⇒ legacy | **PASS** | FastAPI unit + HTTP tests |
| Binary downloads byte-identical with headers preserved | **PASS** | Unit streaming test + live SHA-256 match |
| Full deploy stack **as built images** E2E (web/ingestor images) | **BLOCKED** | §11 items 1–2 (sandbox egress; pre-existing `.dockerignore`) — substituted topology PASS above |
| Compose/NGINX validation | **PASS** | Renders + `nginx -t` both configs |

**AUD-01: implemented and locally validated. AUD-02: implemented and locally validated (substituted topology), pending deployment verification on a networked host where the web image can build.**

## 15. Final Git state

Branch `phase14/multignss-realtime-ntrip-validation`, HEAD still `870994b`. **Nothing staged, committed, pushed, or branched.** `git status --short` shows the fifteen sprint-modified tracked files (§4, including handoff records; excluding the pre-existing `apps/web/tsconfig.tsbuildinfo` modification, preserved unstaged), five new untracked sprint files (`apps/web/app/health/route.ts`, `apps/web/tests/supervisor-proxy.test.ts`, `apps/web/tests/control-api-proxy.test.ts`, `tests/container/test_deploy_nginx_routes.py`, this report), and the pre-existing untracked audit report. No deployment occurred; all E2E containers/processes torn down.
