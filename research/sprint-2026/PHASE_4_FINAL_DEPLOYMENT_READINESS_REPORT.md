# NLGCP Phase 4 — Final Deployment Readiness Verification Report

**Date:** 2026-12-24 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `870994b` (unchanged; verification performed on the uncommitted Phase 1 + Phase 3 working tree)
**Mode:** verification only. No fixes implemented, no deployment performed, no Azure/Contabo contact. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

---

## 1. Executive Summary

**Final decision: CONDITIONAL GO** (§17) — a controlled private research deployment on the Azure VM may proceed **only after** the deployment-day conditions in §18 are satisfied and evidenced on the target host. No unresolved critical vulnerability exists within the intended tunnel-only scope: the AUD-01/AUD-02 boundary, two-token control authentication, forwarded-header trust, login throttling, data-root preflight, restart policies, and backup/restore have all been independently re-verified in current code and re-tested (§14), including a live as-images stack run (17/17 boundary checks). What prevents an unconditional GO is stated plainly: the full-day processing benchmark remains unexecuted (AUD-17, formally scoped out), several Medium findings remain open by design/tunnel mitigation (AUD-04/06/07/08, SEC-01/02/06/10 register items), and every live-VM property (NSG, SSH source restriction, host preflight, image build on the VM) is by definition **MUST VERIFY ON AZURE** (§15).

Counts (24 register entries AUD-01…AUD-24): **RESOLVED 8 · PARTIALLY RESOLVED 5 · OPEN 11 · BLOCKED 0** (AUD-17's benchmark component is blocked; the finding itself is partially resolved via enforced restriction). Plus SEC register: 4 OPEN (SEC-01/02/06/10), 9 RESOLVED_VERIFIED, 1 VERIFIED_LAB_CONTROL — unchanged, spot-reverified.

## 2. Scope and Methodology

Independent verification, not reliance on prior reports: Phase 1/2/3 reports read, then every material claim re-checked against current source (sprint diffs are the working tree itself), followed by fresh test execution (§14), fresh Compose/NGINX validation, fresh builds of all three images, and a live as-images E2E run (API+web+NGINX from `compose.deploy.yml`, synthetic `/tmp` credentials, fixture data root). Nothing was fixed, weakened, or reconfigured to obtain results. Limitations: no live Azure access (by design), no authentic dataset in this sandbox (AUD-17 benchmark therefore not re-run), no vulnerability scanners available offline (`trivy`/`gitleaks` absent, installs prohibited) — dependency vulnerability status is NOT VERIFIED (§13).

## 3. Initial Git State

Verified at audit start: `/home/excel/Projects/NLGCP`, branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994ba2371f82c9d0186af9022b2f2902321a9`, in sync with origin. Working tree: Phase 1 + Phase 3 sprint modifications (18 tracked files incl. pre-existing `apps/web/tsconfig.tsbuildinfo`), untracked Phase 1/2/3 reports, preserved `UPDATED_AZURE_DEPLOYMENT_READINESS_REPORT.md`, new AUD test files. Nothing staged. This state is the audit subject; §19 records the final state (identical plus this report).

## 4. Phase 1 Verification

**AUD-01 — RESOLVED (independently verified).** `apps/web/proxy.ts:50` matcher `["/", "/dashboard/:path*", "/control-api/:path*"]`; `/` and `/dashboard` render the identical `OpsDashboard` (`app/page.tsx`, `app/dashboard/page.tsx`), so root gating is complete. Session verification fail-closed (`session.ts:103-134`); login page, `/api/supervisor/*`, static assets, web `/health`, and portal routes remain outside the matcher (by design). Tests re-run green (`supervisor-proxy` 7, `supervisor-auth` 8); live: unauthenticated `/` and `/dashboard` → 307, authenticated → 200. **AUD-02 — RESOLVED (independently verified).** NGINX denies `/api/` (404) with `/api/supervisor/` carve-out and exact `= /health` (static tests + `nginx -t` + live 404/200); browser GETs traverse the authenticated `/control-api` proxy with read token; POSTs present read (`Authorization`) + distinct control (`X-NLGCP-Control-Token`) with strict precedence and absent-only legacy fallback (`runtime.py:307-313`; direct-API live matrix in §14 confirms each layer's rejection detail); browser-supplied credentials are discarded (fresh header construction, tested); health exception is exact-path (`health` only), session-gated, credential-free, and does not leak to `api/v1/health/summary` or any other route (tested); downloads allowlist + streaming byte-equality verified live (SHA-256 match). No regression from Phase 3 changes was found; all Phase 1 suites pass unmodified.

## 5. Phase 2 Findings Reassessment (complete register)

| ID | Sev (orig→cur) | Status | Evidence (source + test) | Acceptance / remaining risk | Blocker |
|---|---|---|---|---|---|
| AUD-01 | High→— | **RESOLVED** | `proxy.ts:50`; 15 unit tests + live 307/200 | Satisfied | No |
| AUD-02 | High→— | **RESOLVED** | NGINX deny/carve-out; `route.ts` GET/POST; `main.py:144`; `runtime.py:290-313`; 19 proxy tests + 17/17 live E2E | Satisfied (deployment image E2E now also done, §14) | No |
| AUD-03 | Medium→Medium | **RESOLVED** | `lib/supervisor/login-throttle.ts`; login route wiring; 8 unit + route tests; live 1/2/4/8/16s→429 | Satisfied for single-instance deployment; in-memory limitation documented | No |
| AUD-04 | Medium→Medium | **OPEN** | No Origin/CSRF checks (grep); SameSite=Lax mitigation only | CSRF-token/Origin work remains | No (tunnel-only) |
| AUD-05 | Medium→Low | **RESOLVED** | NGINX overwrites XFF/XFH/XFP all locations; Host-first login/logout; forged-header tests; `nginx -t` | Satisfied; XFF is single-hop `$remote_addr` by design | No |
| AUD-06 | Medium→Medium | **OPEN** | `session.ts:29,47-50` (no secret floor, 8 h absolute, no revocation) | Session-lifecycle hardening remains | No |
| AUD-07 | Medium→Medium | **OPEN** | No web login audit (grep); API audit lacks actor/linkage | Login audit + linkage remains | No |
| AUD-08 | Medium→Medium | **PARTIALLY RESOLVED** | Read token hash-only at API ✔; control plaintext in web+API env (`compose.deploy.yml`) | Rotation/brokered-credential design remains; accepted single-host residual | No |
| AUD-09 | Medium→Medium | **OPEN** | `v1_router.py:1428-1437` limited config surface | Experiment-config breadth remains (operational, not vuln) | No |
| AUD-10 | Medium→Medium | **OPEN** | No cancel endpoint (grep); single worker `runtime.py:261-284` | Cancellation/progress remains | No |
| AUD-11 | Medium→Medium | **OPEN** | Zero `demo5` in code (grep); ADR-013 builds outside repo | Secondary-engine vendoring remains | No (p13 scope) |
| AUD-12 | Medium→Medium | **OPEN** | Digest pins ✔; apt floats; parity scoped to recorded build (`ADR-014:104-107`) | Target-build parity/hash verification at deployment | **Yes** (verify at deploy, §18) |
| AUD-13 | Medium→Medium | **OPEN** | `gnss_processing.py:1491` direct-RINEX rover; honest labelling | RTCM-mediated mode remains | No |
| AUD-14 | Medium→Low | **RESOLVED** | `config.py` preflight + `runtime.py` DEGRADED wiring + `scripts/preflight_data_root.py` + `deploy.sh`; 12 tests; live DEGRADED→OK observed | Satisfied; host execution is deployment-day step | No |
| AUD-15 | Medium→Low | **RESOLVED** | `restart: unless-stopped` ×7 deploy services; static tests; renders | Satisfied in config; host reboot behaviour is deployment-day check | No |
| AUD-16 | Medium→Low | **RESOLVED** | Rewritten backup/restore scripts; Phase 3 isolated drill PASS (rows + hashes identical), scripts re-inspected | Satisfied; deployment-day drill against real stack still required (§18) | No |
| AUD-17 | Medium→Medium | **PARTIALLY RESOLVED** | API epoch bound 1..2880 enforced + runbook scope; **no full-day benchmark exists** | Short-run scope satisfied; full-day **BLOCKED** pending benchmark | **Yes** for full-day reliance |
| AUD-18 | Low-Med→Low-Med | **OPEN** | `up --build` on host; cache retained | Off-VM image shipping operationalisation remains | No |
| AUD-19 | Low→Low | **PARTIALLY RESOLVED** | Handoffs + runbook verification/preflight/workload updated ✔; stale Contabo spec lines (160 GB, gate doc) remain | Residual doc alignment | No |
| AUD-20 | High→High* | **OPEN** | Register SEC-01/02/06/10 block non-loopback (`blocks_non_loopback_deployment=true`); binds verified loopback-only | *High only if scope widened; tunnel scope is the documented mitigation | **Yes** for non-loopback (prohibited) |
| AUD-21 | Low→Low | **OPEN** | Portal = client-only demo, zero API calls (grep); same-origin label risk | Exclude/banner decision remains | No |
| AUD-22 | Low→Low | **PARTIALLY RESOLVED** | NGINX boundary fixed under AUD-02 ✔; rate-limit/timeout items live under AUD-03 (fixed) — residual: no `limit_req` at NGINX layer itself | Largely subsumed by AUD-03 fix | No |
| AUD-23 | —→High | **RESOLVED** | `.dockerignore` ingestor exceptions; **all three images built in this audit** (ingestor 21.5 MB, API 387 MB, web 296 MB) | Satisfied; contexts verified to exclude `.env`/caches by successful builds + static test | No |
| AUD-24 | —→Low | **PARTIALLY RESOLVED** | `$$`-escaping documented in `.env.deploy.example`; renders PASS with escaped hashes | Runtime enforcement still operator-dependent | No |

SEC register (spot-reverified, statuses unchanged): SEC-01 OPEN (Critical, non-loopback), SEC-02 OPEN (Critical; residuals: lab-open defaults, plaintext control env, rotation — mitigations noted per item), SEC-06 OPEN (High; deploy stack fixed, lab default remains labelled), SEC-10 OPEN (Medium; CI wiring exists — push trigger `main` + weekly cron — but no executed-clean scan evidence; scanners unavailable offline here ⇒ NOT VERIFIED for this commit), 9× RESOLVED_VERIFIED + SEC-14 LAB_CONTROL re-counted (14 total). No regression found in previously resolved SEC items (their code paths untouched except where noted).

## 6. Phase 3 Remediation Verification

- **AUD-23:** verified — `.dockerignore` allowlist correct and minimal; all Dockerfiles' COPY paths satisfiable (three successful builds this audit, §14); secret exclusions intact (`.env`, caches, node_modules still ignored; static test pins them).
- **AUD-14:** verified — code, CLI, `deploy.sh` wiring, 12 tests, and live DEGRADED→OK behaviour all confirmed; `/health` semantics unchanged (liveness), readiness truth carried by `/runtime/status.data_root_preflight`.
- **AUD-15:** verified — all 7 deploy services `unless-stopped`; no one-shot workloads exist in the stack; healthchecks intact; renders pass. (Reboot survival itself is a deployment-day check.)
- **AUD-16:** verified — scripts inspected; Phase 3 drill evidence (disposable pg1→backup→pg2+fresh root, rows + SHA-256 identical) is consistent with the implemented scripts; destination-conflict and archive-safety guards present; secrets excluded by design; retention documented (≥3 generations/30 days, manual pruning).
- **AUD-20/SEC-01/SEC-02:** verified as *bounded*: binds loopback-only (deploy) / loopback-only lab, credential separation enforced, tunnel model documented as the deployment precondition. Register items remain OPEN for non-loopback — correctly not claimed closed.
- **AUD-17:** verified as *formally restricted*: epoch bound enforced at API layer (8 reject tests, fake manager never invoked), scope declared in runbook; full-day benchmark **not** performed (no authentic dataset here) — no support inferred from short tests.
- **AUD-05:** verified — overwrites in both NGINX configs, Host-first derivation, forged-header tests, `nginx -t` both.
- **Login throttling:** verified — unit (injected clock) + route (seeded hard-reject, success-below-threshold) + Phase 3 live NGINX curve; code unchanged since.

## 7. Authentication and Authorization

Supervisor: PBKDF2 (generator ≥12 chars/200k) → HMAC session (httpOnly, SameSite=Lax, Secure behind HTTPS/overwritten XFP) → edge gate → route re-check → read/control tokens. Generic errors, no enumeration oracle. Customer portal: no server auth, no data, no API calls — isolation by absence (AUD-21 labelling risk only). Object-level authz: single-operator surface; per-object checks are shape/allowlist based (run-id regex, filename allowlist, resolved-path containment) at both proxy and backend. No IDOR/privesc path found: run IDs are unguessable-shaped but *enumerable* via the authorised runs list — acceptable because listing itself is session+read-gated. Logout clears cookie (stateless token remains technically valid until expiry — AUD-06 residual). CSRF: SameSite=Lax + JSON-content-type fetch + same-origin proxy mitigate; no token/Origin check (AUD-04 open).

## 8. Docker and Container Security

All base images digest-pinned (api python×4 stages, web node×2, ingestor golang+alpine, compose postgres/nats/redis/nginx). Users non-root (65532 / node / nlgcp); API read-only rootfs in deploy; no `cap_drop`/`security_opt` (hardening note, low). Build reproducibility: source-commit/tarball pins + in-image binary hash manifest for RTKLIB/CRX2RNX; apt floats and parity scope remain AUD-12. Build contexts verified by three successful builds; `.env`/caches excluded. No unnecessary published ports in deploy (only NGINX loopback). Image sizes reasonable (api 387 MB incl. RTKLIB suite, web 296 MB, ingestor 21.5 MB).

## 9. Compose and Network Security

Deploy: only NGINX publishes (`127.0.0.1:${NGINX_PORT:-8080}`), data services unpublished, internal Docker network only, caster pinned to container-loopback ephemeral port (unpublished). Lab: every published port `127.0.0.1`-bound (static test). No `depends_on` coupling for API (honest probes). Restart policies §6. Resource limits: only API 512 MB (AUD-17). Secrets: `:?`-required in deploy (fail-closed render), hash `$`-escaping documented (AUD-24). Networks: default bridge per project; no custom internal network declared (isolation relies on unpublished ports + loopback binds — adequate for single-host tunnel model, noted for Phase 4 checklist).

## 10. Storage and Backup/Restore

Data root bind-mounted (survives recreation), RW only where needed, raw side read-only; preflight (AUD-14) guards readiness. Backup/restore verified (§6 AUD-16): logical pg_dump + processed/manifests/validation archive + checksums + no-secrets scope + retention guidance; restore verifies integrity, archive safety, and preflight before touching targets. Remaining: run a drill against the *deployed* stack at deployment day; `api-runs` retention is manual (disk-growth monitoring in checklist).

## 11. GNSS Processing Security

No upload endpoint (server-side dataset allowlists only — upload attack class absent). Subprocesses list-form argv, no shell; `uncompress`/`rnx2rtkp` timeouts present; inputs staged read-only with SHA-256 checks; outputs confined to server-fixed `processed/api-runs/<run_id>/…`; client `output_dir` ignored. Downloads traversal-proof at two layers. Manifests record config/dataset/engine/binary provenance. Residuals: no job cancellation (AUD-10), no overall job timeout, epoch bound is the only workload governor (AUD-17). Software rover ≠ physical rover; no operational claim anywhere (`OPERATIONAL_APPROVED: FORBIDDEN` in payloads).

## 12. Resource and Reliability Validation

Single-worker serial processing is concurrency-safe; restart policies (AUD-15) + preflight (AUD-14) + healthchecks give coherent recovery semantics; interrupted runs leave honest persisted manifests (no auto-resume ⇒ no duplicate jobs). **Not validated:** full-day processing memory/CPU/wall-clock under the 512 MB cap (AUD-17 BLOCKED benchmark), host-level behaviour during VM reboot, disk growth rate of `api-runs`. Formally scoped in the meantime (short runs; 1..2880 epoch sanity bound).

## 13. Dependency and Supply-Chain Status

Lockfiles: `apps/api/requirements.lock` (pinned, offline wheel build ✔), `apps/web/package-lock.json`, Go stdlib-only (no `go.sum` required ✔). All base images digest-pinned. CI security workflow exists (CodeQL/Trivy/gitleaks) with push trigger `main` + weekly cron. **NOT VERIFIED:** no scanner was executed in this audit (tools unavailable offline; installs prohibited) — dependency vulnerability status for this tree is unestablished and must be evidenced from CI or a networked host before deployment sign-off (SEC-10). No confirmed vulnerabilities are asserted either way.

## 14. Test Evidence

| Command | Exit | Passed | Failed | Skipped | Blocked | Establishes |
|---|---|---|---|---|---|---|
| `pytest apps/api/tests tests/container/test_deploy_nginx_routes.py tests/container/test_deployment_compose.py -q -p no:cacheprovider` | 0 | 108 | 0 | 0 | 0 | API auth gates, preflight, epoch bound, downloads, NGINX/compose statics |
| `vitest run` (apps/web) | 0 | 129 / 19 files | 0 | 0 | 0 | Session, matcher, proxy, throttle, UI |
| `tsc --noEmit --incremental false` | 0 | — | 0 | — | — | Types |
| `eslint` (all sprint-touched web files) | 0 | — | 0 | — | — | Lint |
| `ruff check` (api, scripts, container tests) | 0 | — | 0 | — | — | Python lint |
| `mypy` (project) | 0 | 330 files clean | 0 | — | — | Strict typing |
| `go vet ./... && go test ./...` | 0 | PASS (3 pkgs) | 0 | — | — | Ingestor |
| Compose renders ×2 (dummy env) | 0 | OK | — | — | — | Config validity + env separation |
| `nginx -t` ×2 configs | 0 | PASS | — | — | — | NGINX syntax incl. overwrites |
| `docker build` ×3 images | 0 | PASS ×3 | — | — | — | AUD-23 closed (web incl.) |
| Container contract test (opt-in, new API image) | 0 | 1 passed | 0 | — | — | Lab-mode image contract |
| Live as-images E2E (compose api+web+nginx, repo NGINX) | 0 | **17/17** | 0 | — | — | Boundary end-to-end (login, deny, reads, byte-identical downloads, POST state codes) |
| Direct-API layer checks (in-container) | 0 | 6/6 correct layers | — | — | — | Read≠control non-substitution live |
| Full-day processing benchmark | — | — | — | — | **BLOCKED** (no authentic dataset) | AUD-17 open item |
| Scanner runs (trivy/gitleaks/pip-audit) | — | — | — | — | **BLOCKED** (unavailable offline) | SEC-10 evidence outstanding |

## 15. Azure Deployment-Day Checklist

| # | Item | Mark |
|---|---|---|
| I1 | VM `nlgcp-research-vm` available, Ubuntu 24.04, Docker+Compose present | MUST VERIFY ON AZURE |
| I2 | SSH key-only, source-IP-restricted; NSG deny-all inbound except SSH from approved source | MUST VERIFY ON AZURE |
| I3 | Disk ≥ agreed headroom (measure curated data root with `du`; 64 GB total) | MUST VERIFY ON AZURE |
| I4 | Data-root preflight (`deploy.sh` step) passes; RW submounts owned by uid 65532 | MUST VERIFY ON AZURE (mechanism VERIFIED LOCALLY) |
| S1 | Secrets independently generated; read≠control (proxy enforces); hashes `$`-escaped (`$$`) in `.env.deploy` (0600) | MUST VERIFY ON AZURE |
| S2 | Supervisor login via tunnel; unauth `/`→307; wrong password rejected | MUST VERIFY ON AZURE (code VERIFIED LOCALLY) |
| S3 | Direct `:8080/api/v1/…`→404; proxy reads 200; health 200 | MUST VERIFY ON AZURE (VERIFIED LOCALLY as-images) |
| S4 | No public ports except restricted SSH (external scan) | MUST VERIFY ON AZURE |
| S5 | TLS only if bind ever widened (currently prohibited; template syntax VERIFIED LOCALLY) | NOT APPLICABLE (tunnel-only scope) |
| A1 | All 3 images build on networked host; digests recorded | MUST VERIFY ON AZURE (VERIFIED LOCALLY) |
| A2 | Compose renders; services healthy (incl. `/health` endpoints) | MUST VERIFY ON AZURE (VERIFIED LOCALLY) |
| A3 | Dashboard loads; stations/telemetry render via proxy | MUST VERIFY ON AZURE (VERIFIED LOCALLY) |
| D1 | Dataset upload validation | NOT APPLICABLE (no upload surface exists) |
| D2 | Dataset/output persistence across container recreation (bind mount) | MUST VERIFY ON AZURE (config VERIFIED LOCALLY) |
| D3 | Backup created via new script against deployed stack; checksums OK | MUST VERIFY ON AZURE (drill VERIFIED LOCALLY-isolated) |
| D4 | Restore drill against deployed stack (scratch DB/root) | MUST VERIFY ON AZURE (procedure VERIFIED LOCALLY-isolated) |
| O1 | Logs reviewed (NGINX + container); no secrets present | MUST VERIFY ON AZURE |
| O2 | Resource monitoring in place; `api-runs` disk growth watched | MUST VERIFY ON AZURE |
| O3 | Restart behaviour spot-check (compose restart / reboot) | MUST VERIFY ON AZURE (policy VERIFIED LOCALLY) |
| O4 | Shutdown + Azure cost check procedure understood | MUST VERIFY ON AZURE |
| G1 | Full-day processing benchmark (AUD-17) before relying on full-day runs | BLOCKED (dataset + target host) |

## 16. Remaining Risks and Limitations

Medium residuals accepted for tunnel-only scope: CSRF tokens (AUD-04), session revocation/secret floor (AUD-06), login audit trail (AUD-07), control-token plaintext/rotation (AUD-08), job cancellation (AUD-10). Operational/research limits: config breadth (AUD-09), demo5 (AUD-11), toolchain parity on target build (AUD-12), RTCM-mediated rover (AUD-13), workload scope (AUD-17). Unverified here: live Azure posture, TLS behaviour, dependency vulnerabilities (no scanner evidence), full-day processing, physical rover/field performance, long-run disk growth. None of these is hidden by a passing test suite.

## 17. Final Go/No-Go Decision

**CONDITIONAL GO** — for a controlled private research deployment on `nlgcp-research-vm` via SSH tunnel, **conditioned on §18**. Rationale: no unresolved critical vulnerability exists within the intended scope (AUD-01/02 resolved and live-verified; SEC-01/02 residuals are bounded by loopback+tunnel enforcement verified in configuration); all three images now build; storage preflight, restart, backup/restore, forwarded-header trust, and throttling are implemented and evidenced. An unconditional GO is not supportable while deployment-day verifications (§15 MUST VERIFY items), the AUD-17 benchmark-or-scope decision, and scanner evidence remain outstanding; a NO-GO is not warranted because every remaining item is bounded, documented, and closable at deployment without redesign.

## 18. Conditions for Deployment Authorisation

All must be evidenced on the target before supervisor access is granted: (1) NSG deny-except-source-restricted-SSH confirmed; `BIND_ADDRESS=127.0.0.1` confirmed (external port check clean). (2) Images built on a networked host from this tree; digests recorded; AUD-12 parity/hash spot-check vs ADR-014 recorded binary hashes for the API image. (3) `deploy.sh` preflight passes on the real data root (ownership uid 65532 on RW submounts; curated inventory hashed; ≥ agreed free space). (4) Secrets generated independently (read≠control), `$$`-escaped hashes, `.env.deploy` mode 0600, never committed. (5) Boundary matrix re-run through the tunnel (login, 404 deny, proxy reads, downloads, health) — expected results per runbook. (6) Backup created with the new script against the deployed stack + one restore drill to scratch targets. (7) Workload scope enforced: short supervised runs only until the AUD-17 benchmark is executed and recorded; full-day processing explicitly not yet authorised as validated. (8) Restart spot-check (container restart returns healthy; supervisor state honest). (9) Owner-recorded risk acceptance for SEC-01/02/06 tunnel scope and AUD-04/06/07 residuals.

## 19. Final Git State

Branch `phase14/multignss-realtime-ntrip-validation`; HEAD `870994b` unchanged; **nothing staged, no commits, no pushes**; no deployment performed. Working tree: Phase 1 + Phase 3 sprint changes (uncommitted, as audited) + preserved `tsconfig.tsbuildinfo` modification + preserved untracked audit report; the only file added by this verification sprint is this report. All test containers/networks/servers torn down; no volumes were deleted (the E2E subset created none); image builds produced only local Docker cache/images.
