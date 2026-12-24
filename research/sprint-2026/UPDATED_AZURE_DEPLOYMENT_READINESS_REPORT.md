# NLGCP Updated Repository Audit and Azure Deployment Reassessment

**Branch:** `phase14/multignss-realtime-ntrip-validation`
**Commit:** `870994ba2371f82c9d0186af9022b2f2902321a9` (`870994b`)
**Audit date:** 2026-12-24
**Target:** Azure VM, Ubuntu 24.04, 2 vCPU, 8 GB RAM, 64 GB disk, 4 GB swap,
Docker + Compose installed. Initial access private via SSH tunnel only.
No service may be exposed publicly.
**Operational state (unchanged, verified throughout):**
`OPERATIONAL_APPROVED = FORBIDDEN`. Live CORS remains
`BLOCKED_EXTERNAL_ACCESS`; physical rover validation remains
`BLOCKED_HARDWARE_ACCESS`.

> Audit constraints honoured: read-only inspection, no source/config changes,
> no installs, no container start/stop, no deployment scripts executed, no
> secrets generated or read, no datasets modified, nothing committed/pushed.
> The pre-existing modification to `apps/web/tsconfig.tsbuildinfo` was
> preserved; `git status` at audit close shows only that file plus this
> report. Targeted non-destructive tests were run where dependencies already
> existed (see §2.3). Container end-to-end results dated 2026-12-23 are
> *recorded session evidence* from `CURRENT_WORK.md`/`EVIDENCE_INDEX.md`,
> not re-executed in this audit (containers were not started here), and are
> labelled as such wherever relied upon.

---

## 1. Executive summary

The three headline blockers from the previous assessment
(`research/sprint-2026/MISSION_CONTROL_FULL_PROJECT_REALITY_ASSESSMENT.md`,
2026-12-12, at HEAD `8669f22`) are now addressed in code and, per recorded
2026-12-23 session evidence, were exercised end-to-end in rebuilt containers:

1. **Supervisor authentication exists.** PBKDF2 password verification,
   HMAC-signed httpOnly 8-hour session cookie, Next proxy gate on
   `/dashboard/*` + `/control-api/*`, login/logout routes
   (`apps/web/lib/supervisor/session.ts`, `apps/web/proxy.ts`,
   `apps/web/app/api/supervisor/{login,logout}/route.ts`,
   `apps/web/app/control-api/[...path]/route.ts`). Required (`:?`) in the
   staging deploy compose; lab no-op when unconfigured by design.
2. **The deployed API now attaches its runtime.** FastAPI lifespan attaches
   loopback caster + replay orchestrator + (when `rnx2rtkp` is present)
   processing manager + network engine (`apps/api/src/nlgcp_api/runtime.py`,
   `main.py:46-69`), and exposes gated POST control for replay lifecycle,
   processing runs, software-rover runs, and network rover intake
   (`v1_router.py:1308-1565`). The browser never holds the control token; a
   server-side proxy attaches it.
3. **RTKLIB now runs in-container with accepted provenance.** ADR-014 is
   **Accepted** (2026-12-23) after a container-vs-host parity run reported at
   0.0 m RMS/max diff; the API image builds pinned RTKLIB v2.4.2-p13
   (`rnx2rtkp`, `convbin`, `str2str`, `rtkrcv`) and CRX2RNX 4.2.0 from source
   and records binary SHA-256s (`apps/api/Dockerfile:35-96`). Recorded
   container E2E: processing ATTACHED, a 2024 dataset run completed
   (`CORRECTION_GENERATION_COMPLETED`, 61 frames via in-image CRX2RNX), and a
   software-rover run completed (60 epochs / 0 FIX, container provenance).

What prevents an unconditional "ready" verdict is not missing architecture
but **incomplete gate coverage and unvalidated deployment preflight**:

- The supervisor gate does **not** cover the root `/` Mission Control page
  or the read API / run-file downloads served through NGINX (AUD-01, AUD-02).
  Control *actions* are double-gated (cookie + server token); control-plane
  *data* is not supervisor-authenticated in the deploy stack.
- Login has no rate limiting, CSRF/Origin checks, or login audit logging
  (AUD-03, AUD-04, AUD-07), and trusts client-supplied forwarded-host
  headers (AUD-05). The SSH-tunnel boundary mitigates these today; they must
  not be carried into any wider bind.
- Experiment configuration through the supervisor surface is narrow
  (canned datasets, station names, `max_epochs`, replay speed; AUD-09), the
  API software rover does **not** consume generated RTCM (AUD-13), and the
  ADR-013 secondary engine (demo5 b34k) is pinned on paper only — not built
  into any image or reachable from the API (AUD-11).
- Azure-specific preflight is unproven: data-root curation/permissions are
  manual (AUD-14), the 512 MB API cap is unvalidated for full-day runs
  (AUD-17), there are no restart policies (AUD-15), and backup scripts target
  the wrong Compose project and omit the data root (AUD-16).

**Verdict (see "Final verdict" at the end of this report):
CONDITIONALLY READY AFTER SPECIFIC REMEDIATIONS.** The P0 remediation list in
§15 is bounded config/code hardening plus a preflight validation run — no
redesign. Until P0 items AUD-01/02/14/17 are closed, the supportable claim
is read-only demonstration on a lab host only.

---

## 2. Updated repository state

### 2.1 Git state (verified in this audit)

| Item | Value |
|---|---|
| Branch | `phase14/multignss-realtime-ntrip-validation` |
| HEAD | `870994ba2371f82c9d0186af9022b2f2902321a9` |
| Working tree | 1 pre-existing modification: `apps/web/tsconfig.tsbuildinfo` (preserved) |
| Recent commits | `870994b` docs (ADR-013/014 acceptance, Phase 14F pre-registrations, handoff) ← `25e513c` feat(web) (MC fail-closed panels, Fluent tokens, supervisor login) ← `3f5af39` feat(backend) (supervisor workflow, security hardening, container RTKLIB/CRX2RNX provenance) ← `28a61d8` docs (WS1–WS7 reports, reality assessment) |

### 2.2 Handoff documents read

`CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md` (top entries),
ADR-013, ADR-014, Phase 14F gate/protocol/pre-registration documents under
`docs/research/phase14f-rover-integration-and-positioning-validation/`,
`research/archive/validation/security_findings_register.json`, deployment
configuration under `infrastructure/deployment/` and `runbooks/CONTABO_DEPLOYMENT.md`.

Documentation lag noted (AUD-19): the newest `CURRENT_WORK.md` entries still
say "HEAD `28a61d8` unchanged; nothing staged/committed" (`CURRENT_WORK.md:5,9,13`),
which was true when written but no longer describes HEAD `870994b`.
`phase14f_readiness_and_gate_review.md:102` still summarises "9 OPEN" security
findings while its own Gate 3 update (`:68`) and the register agree on 4 OPEN.
The runbook still describes a "read-only control plane only" staging stack
(`runbooks/CONTABO_DEPLOYMENT.md:5-6`) although the deploy compose now enables
gated control (`infrastructure/deployment/compose.deploy.yml:110-111`).

### 2.3 Tests run in this audit (safe, targeted; no containers)

| Command | Result |
|---|---|
| `.venv/bin/python -m pytest apps/api/tests/test_supervisor_workflow.py apps/api/tests/test_sprint_s2_tokens.py -q -p no:cacheprovider` | **8 passed** |
| `npx vitest run tests/supervisor-auth.test.ts tests/api-client.test.ts tests/fluent-design-tokens.test.ts` (in `apps/web`) | **24 passed** (8 supervisor-auth incl. PBKDF2 verify at 200k iterations) |

Recorded (not re-run here) 2026-12-23 session evidence relied upon below:
Vitest 88/88, API pytest 70 passed, Ruff/strict-mypy (326 files) clean,
ESLint/tsc/production build clean, base+deploy Compose renders PASS,
rebuilt-image container E2E PASS, container contract test 4 passed
(`CURRENT_WORK.md:13`, `EVIDENCE_INDEX.md:15-17`). These were produced against
the same commits now at HEAD (`3f5af39`/`25e513c`/`870994b`); the audit
verified the code they exercised, but did not rebuild images.

### 2.4 Which "previous assessment" is compared against

No standalone prior Azure/deployment-readiness report exists in the repo.
The comparison baseline is therefore
`MISSION_CONTROL_FULL_PROJECT_REALITY_ASSESSMENT.md` (2026-12-12, HEAD
`8669f22`, dirty worktree) plus `PHASE_06_DISTRIBUTION_AND_SECURITY.md`
prerequisites and `runbooks/CONTABO_DEPLOYMENT.md`. Every material claim from
that baseline was re-verified against current code rather than carried over.

---

## 3. Changes since the previous assessment

| # | Previous state (2026-12-12, `8669f22` + worktree) | Current state (`870994b`) | Evidence |
|---|---|---|---|
| C-1 | No authentication anywhere; dashboard open on loopback (SEC-02 CRITICAL OPEN) | Supervisor PBKDF2 login + HMAC session + proxy gate; required in deploy compose | `session.ts:47-50,53-79,89-134`; `proxy.ts:22-50`; `compose.deploy.yml:166-167` |
| C-2 | API GET-only; replay/processing managers attached only by scripts/tests; container always `NOT_ATTACHED` | Lifespan-supervised runtime; 7 gated POSTs (replay ×4, processing, rover, network observation) | `runtime.py:71-230,287-302`; `v1_router.py:1308-1565`; OpenAPI 35 paths (34 router ops + `/health`) |
| C-3 | No RTKLIB in API image; processing `DEGRADED` in-container (accepted limitation) | Source-pinned RTKLIB ×4 + CRX2RNX built in-image; ADR-014 Accepted after exact parity run | `apps/api/Dockerfile:35-96`; `ADR-014:68-113` |
| C-4 | Mission Control could not start/pause experiments; execution honestly "PENDING BACKEND INTEGRATION" | Working supervisor controls in `HistoricalReplayView` via server-side token proxy; persisted runs + downloads; archived-data labelling | `HistoricalReplayView.tsx:36-73,163-317,343-398`; `control-api/route.ts:29-36,44-104` |
| C-5 | Overview panels rendered HTTP-200 as HEALTHY (MC-03 P1 defects) | Fail-closed fix pass: 17-endpoint snapshot, subsystem-derived status, RuntimeNetworkPanel | `client.ts:337-471`; `CURRENT_WORK.md:21` |
| C-6 | Security register 6 OPEN (post-WS6 count) | 4 OPEN / 9 RESOLVED_VERIFIED / 1 VERIFIED_LAB_CONTROL (SEC-11, SEC-13 resolved in sprint S2) | Register recount in this audit: OPEN = SEC-01, SEC-02, SEC-06, SEC-10 |
| C-7 | Staging compose was a merge override whose `!override` ports silently failed on Compose v2.5.0 | Standalone `compose.deploy.yml`; only NGINX publishes, loopback default; authenticated Redis/NATS; required secrets | `compose.deploy.yml:1-21,43,55-58,174-184` |
| C-8 | ADR-013 merely proposed; no secondary engine | ADR-013 owner-approved + R2 pin (demo5 b34k) recorded; **still labelled Proposed**, builds outside repo, no code integration | `ADR-013:3-7,76-84,104-148`; AUD-11 |
| C-9 | Phase 14F `PLANNED / NOT STARTED` | Execution started: R2 pin, WUM downloads + PRIDE batches running in background on lab host; no evaluation run yet | `CURRENT_WORK.md:15-17`; `PROJECT_STATUS.md:10` |
| C-10 | Monochrome Mission Control tokens | Azure Fluent 2 token layer (design only; MC-03 behaviour untouched) | `CURRENT_WORK.md:3-5`; `style.css` |

Items from the previous assessment that **remain accurate**: no live CORS
(`BLOCKED_EXTERNAL_ACCESS`), no physical rover (`BLOCKED_HARDWARE_ACCESS`),
C++ `nrtk-engine` is a STUB, FKP/MAC unimplemented, operational VRS
`VRS_GEOMETRY_ONLY` / atmosphere `BEST = ZERO`, PostgreSQL/NATS/Redis are
probe-only (no application consumers; WS3 decisions recorded in
`runtime.py` header and `v1_router.py:891-923`), PRIDE PPP-AR is an offline
external truth process, not a service.

---

## 4. Supervisor authentication assessment

**Question:** can the supervisor securely authenticate? **Answer:** yes for a
single-supervisor, SSH-tunnel-bound deployment, with the gate-coverage and
hardening exceptions in AUD-01…AUD-07. The mechanism itself is sound:

- Password is PBKDF2-HMAC-SHA256 verified in constant time against a server
  hash; plaintext is never configured (`session.ts:9-14,53-79`). The generator
  enforces ≥12 characters, 200,000 iterations, 16-byte salt
  (`scripts/generate_supervisor_password_hash.py:20-31`).
- Session cookie is HMAC-SHA256-signed, `httpOnly`, `SameSite=Lax`,
  `Path=/`, 8 h TTL, `Secure` when the request is HTTPS
  (`session.ts:85-101`; `login/route.ts:73-83`). Verification is constant-time
  and fail-closed on tamper/expiry/malformed input (`session.ts:103-134`),
  unit-tested (8 tests, re-run PASS in this audit).
- Post-login `next` is restricted to internal `/dashboard` paths
  (`session.ts:156-166`); failures return a generic error with no oracle,
  and unconfigured deployments return an explicit 503 at the login endpoint
  (`login/route.ts:50-55,65-70`).
- Gate decision is shared by `proxy.ts` and defence-in-depth re-checked in
  the control proxy (`session.ts:176-189`; `control-api/route.ts:48-61`).
- Deploy compose *requires* both supervisor variables (`:?`), so the staging
  stack cannot silently run open (`compose.deploy.yml:164-167`); lab compose
  leaves them optional (`compose.yml:144-148`) — an operator deploying from
  lab compose would get an open dashboard, which must be called out in the
  Azure runbook.

Exceptions are detailed as findings AUD-01…AUD-07 in §11. Summary:
gate misses `/` and the NGINX `/api/` read path (AUD-01/02); no login rate
limiting/CPU-DoS protection (AUD-03); no CSRF/Origin tokens, mitigated
partially by `SameSite=Lax` + JSON fetch (AUD-04); forwarded-host trust
(AUD-05); stateless non-revocable 8 h sessions, no minimum secret strength
(AUD-06); no login audit trail (AUD-07). None of these is exploitable
beyond the SSH-tunnel boundary **provided** NGINX stays loopback-bound and
`BIND_ADDRESS` is never widened without closing SEC-01/Gate 3.

## 5. Experiment-control assessment

**Question:** can the supervisor browse datasets, configure/start/pause/
resume/stop replay, initiate processing, monitor progress, and review new
outputs? **Answer:** yes for the approved canned datasets, through one
workflow (`/dashboard/replay`, `HistoricalReplayView`), with the scope
limits in AUD-09/AUD-10. Verified by code path:

| Capability | Verdict | Evidence |
|---|---|---|
| Authenticate | YES (with AUD-01…07 exceptions) | §4 |
| Access Mission Control | YES at `/dashboard/*`; NO at `/` (AUD-01) | `proxy.ts:48-50`; `app/page.tsx:1-5` |
| Browse approved datasets | YES — 2 replay + 2 processing datasets, fixed allowlists with SHA-256/catalogue provenance | `v1_router.py:47-130,1058-1099`; `HistoricalReplayView.tsx:132-138` |
| Configure historical experiments | LIMITED — dataset, ref/secondary station, `max_epochs`, replay speed only (AUD-09) | `HistoricalReplayView.tsx:163-317`; `v1_router.py:1410-1419` |
| Start/pause/resume/stop replay | YES (gated POSTs via server-side proxy) | `v1_router.py:1308-1378`; `control-api/route.ts:29-36` |
| Initiate GNSS processing | YES — single worker thread, server-fixed output root, client `output_dir` ignored | `v1_router.py:1381-1446,1197-1206`; `runtime.py:261-284` |
| Initiate software-rover run | YES — requires explicit secondary station; direct RINEX baseline (AUD-13) | `v1_router.py:1402-1406,1449-1462`; `gnss_processing.py:1489-1498` |
| Monitor progress | PARTIAL — replay progress %, processing latest/recent runs, runtime attachment; no processing % and no cancel (AUD-10) | `v1_router.py:491-600,1289-1305`; `HistoricalReplayView.tsx:119-130,140-155` |
| Review newly generated outputs | YES — persisted run summaries survive restarts; allowlisted downloads (manifest, `.pos`, `.rtcm3`) with traversal protection | `v1_router.py:1209-1276,1465-1493` |
| Access positioning/rover results | YES as archived-data products, labelled ARCHIVED DATA — NOT LIVE per row | `HistoricalReplayView.tsx:320-398` |

Audit logging of accepted control actions exists (action + dataset +
timestamp, no credentials/paths) at `v1_router.py:1176-1194`, and every HTTP
≥400 rejection emits a structured `api_rejection` event
(`main.py:97-112`). Actor identity is "the deployment boundary" (the shared
server token), not an individual supervisor — correct for a single-operator
surface, insufficient for multi-operator accountability (AUD-07/08).

## 6. RTKLIB engine assessment

**Which engine is integrated?** Pinned RTKLIB **v2.4.2-p13** (commit
`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`), built from source in-container
under ADR-014. The secondary **demo5 b34k** engine (ADR-013 R2 pin) is **not**
integrated: no `demo5`/`rtklib_demo5` reference exists in `apps/`, `services/`,
or the single-base/rover-benchmark sources (grep verified in this audit);
its builds live outside the repo. Any Azure deployment today runs p13 only.

**Binaries in the API container (verified in `apps/api/Dockerfile`):**

| Binary | Build | Recorded |
|---|---|---|
| `rnx2rtkp`, `convbin`, `str2str`, `rtkrcv` | `git clone tomojitakasu/RTKLIB`, checkout pinned commit, stock gcc makefiles (`Dockerfile:37-46`) | SHA-256 → `/app/rtklib-binaries.sha256`, mode 0555 (`:87-96`) |
| `CRX2RNX` 4.2.0 | GSI tarball, SHA-256 verified at build (`9a452d29…bace`), `gcc -O2` (`:57-66`) | Same manifest; GSI licence + Hatanaka citation (`:48-56`) |
| `uncompress` (ncompress) | apt package in runtime stage (`:92-94`) | — (see AUD-12) |

Base images are digest-pinned (`python:3.12-slim@sha256:5b5fe805…`, `:2,35,57,68`).
Runtime sets `NLGCP_RTKLIB_CONTAINER_PROVENANCE=1` (`:73`); provenance
labelling (`rtklib_2.4.2_p13_pinned/_container/_unverified`) is implemented
and unit-tested (`rtklib.py:73-114`), and every baseline manifest records
`engine_id`, binary SHA-256, config SHA-256 (`gnss_processing.py:1175-1197`).
Str2str/rtkrcv are present where research scripts need them; the supervised
API runtime itself uses a Python loopback caster (ephemeral port/credentials,
`runtime.py:109-142`) and `rnx2rtkp` for the baseline diagnostic. Host runs
keep strict hash-equality; container runs are accepted under the ADR-014
provenance model and never presented as the host pin.

**Code integration vs tests vs end-to-end execution — kept distinct:**

- *Code integration:* complete for p13 container path (runtime attach gate is
  `shutil.which("rnx2rtkp")`, `runtime.py:155`).
- *Recorded execution:* container E2E 2026-12-23 (processing ATTACHED; 2024
  Hatanaka `.24D.Z` staged via in-image CRX2RNX; run
  `CORRECTION_GENERATION_COMPLETED`, 61 frames; rover 60 epochs/0 FIX) and
  ADR-014 parity run (static+kinematic full days, 0.0 m diffs). These are
  session records (`CURRENT_WORK.md:9,13`; `ADR-014:74-95`), with scratch
  evidence under `/tmp/opencode/` at the time — durable numbers are in the
  ADR; the scratch files are not in the repo (AUD-12).
- *Not executed anywhere:* demo5 evaluation runs (ADR-013:147-148 "No
  evaluation run has been executed under this pin yet"); any Track A arm.
- *Reproducibility:* p13 container path is reproducible from the Dockerfile +
  ADR-014 numbers, subject to AUD-12 (unpinned apt toolchain; parity must be
  re-run if the toolchain changes, per `ADR-014:104-107`). Demo5 is **not**
  reproducible from repo artefacts alone (AUD-11).

## 7. Software rover and replay assessment

- **Replay:** `HistoricalReplayOrchestrator` attached by the API lifespan;
  start/pause/resume/stop gated; status exposes progress frames/bytes,
  message-type counts, caster/bus counters (`v1_router.py:491-559`). Recorded
  container E2E (WS3 + 2026-12-23): 31/31 frames CRC-clean with
  pause/resume/stop cycle. Loopback-only by construction (caster binds
  `127.0.0.1`, ephemeral port, `runtime.py:110-119`).
- **Software rover via API (`POST /rover/run`):** runs the pinned RTKLIB
  single-base diagnostic on **staged RINEX observations directly**
  (`gnss_processing.py:1489-1498`: `base_obs=staged_ref_obs`,
  `rover_obs=staged_sec_obs`), in parallel with RTCM correction generation
  as a separate pipeline stage (`:1509-1533`). It does **not** consume the
  generated `.rtcm3` through `convbin`/caster/NTRIP, and `publish_to_caster`
  defaults False (`:422`) and is never set by the UI
  (`HistoricalReplayView.tsx:286-306`). RTCM-mediated rover consumption
  remains proven only in the Phase 14D/14E scripted validation (16 + 56
  full-day runs, 0 false-fix escapes, closure-audited) — see AUD-13.
- **Network rover intake (`POST /network/rover/observation`, `:1496-1565`):**
  token-gated API-only (deliberately absent from the browser proxy allowlist,
  `control-api/route.ts:29-36`); GGA checksum-validated or direct geodetic,
  fail-closed BLOCKED decisions. The WS5 engine is a decision/streaming layer
  (GEOMETRY_ONLY default; experimental Fixed-VRS via archived provider);
  the C++ `nrtk-engine` remains a STUB. No UI drives this endpoint.
- **Physical rover:** none. `BLOCKED_HARDWARE_ACCESS` in every payload
  (`v1_router.py:1117-1120`); WS7 readiness package only. Software-rover
  evidence must never be presented as field validation — the UI now labels
  it accordingly (`HistoricalReplayView.tsx:312-315,343-349`).

## 8. Mission Control capability matrix

| Function | UI | API | Notes / gaps |
|---|---|---|---|
| Dashboard overview (stations, health, runtime) | Implemented, fail-closed (MC-03) | 17-endpoint snapshot | Root `/` also renders it unauthenticated (AUD-01) |
| Dataset browsing | Implemented (replay + processing tables) | `/replay/datasets`, `/processing/datasets`, `/datasets` | Fixed allowlists: 2 + 2 datasets |
| Experiment creation | **Absent** — no experiment entity; actions start runs directly | No `POST /experiments` | Runs are the experiment record (manifests on disk) |
| Experiment configuration | Partial (AUD-09) | Partial — most `GnssProcessingConfig` fields unreachable via API | Strategy/constellations/mode/window are code/script-only |
| Replay execution + lifecycle | Implemented (start/pause/resume/stop) | Implemented, gated | Loopback, archived streams only |
| Processing execution | Implemented (`Run processing`) | Implemented, gated, single worker | No cancel button/endpoint (AUD-10) |
| Software-rover execution | Implemented (`Run software rover`) | Implemented, gated | Direct-RINEX baseline, not RTCM-mediated (AUD-13) |
| Progress monitoring | Implemented (polling panels; replay %; run lists) | Status endpoints | No processing %/ETA; telemetry poll 15 s |
| Cancellation | Replay stop only; **no processing cancel** | No processing-cancel POST | `runtime.py:247-251` abandon-after-5 s on detach only |
| Result inspection | Implemented (latest run, persisted runs table) | `/processing/runs`, `/processing/status` | ARCHIVED DATA labelling present |
| Evidence provenance | Implemented (manifests: config SHA, dataset, engine_id, binary SHA; per-row provenance) | Persisted on disk | Downloadable manifest per run |
| Report export | **Downloads only** (manifest/`.pos`/`.rtcm3` per run) | Allowlisted file download | No generated PDF/HTML/console report; no bulk export |
| Security findings view | Implemented, read-only, statuses never altered | `/security/findings` | Register as shipped in image assets |
| Customer portal | Prototype, local demo state, separate routes | No backend | Served by same web container in deploy (AUD-21) |

## 9. Docker and deployment assessment

Files inspected: `compose.yml`, `infrastructure/deployment/compose.deploy.yml`,
`infrastructure/deployment/.env.deploy.example`,
`infrastructure/deployment/nginx.conf`,
`infrastructure/deployment/nginx-tls.conf.example`, all three Dockerfiles
(`apps/api`, `apps/web`, `services/gnss-ingestor`), deployment scripts
(`deploy.sh`, `backup.sh`, `restore.sh`, `rollback.sh`),
`runbooks/CONTABO_DEPLOYMENT.md`.

**Strengths (verified):** standalone deploy compose (the WS1/WS2
`!override` failure is fixed and documented, `compose.deploy.yml:3-11`);
only NGINX publishes a host port, loopback by default (`:174-182`); required
secrets via `:?` with no `CHANGE_ME` defaults (`:28,43,55,102-104,111,163-167`);
all base images digest-pinned in both compose files and Dockerfiles;
authenticated Redis + NATS in deploy; API filesystem read-only with tmpfs
`/tmp` (`:140-142`); API runs as UID 65532, web as `node`, ingestor as
`nlgcp` (Dockerfiles); `.env.deploy` and certs git-ignored (`.gitignore:4-5,52-54`);
NGINX security headers present (`nginx.conf:12-14`); NGINX log rotation
10m×3 (`compose.deploy.yml:182-184`); healthchecks on every service.

**Weaknesses:** AUD-02 (NGINX `/api/` unauthenticated), AUD-05 (forwarded
headers), AUD-08 (plaintext token in two containers), AUD-14 (no data-root
preflight in `deploy.sh:5-15`), AUD-15 (no `restart:` policies anywhere),
AUD-16 (backup/restore use bare `docker compose` — wrong project for the
deploy stack — and cover PostgreSQL only), AUD-17 (only the API has a memory
limit), AUD-18 (full on-VM build). Additional notes: `rollback.sh:5-6` is a
manual re-tag listing, not an automated rollback; `deploy.sh:6` cites
`docs/CONTABO_DEPLOYMENT.md` while the runbook lives at
`runbooks/CONTABO_DEPLOYMENT.md` (cosmetic); the deploy NGINX mounts the
certs directory even for plain HTTP (`:181`) — harmless while the directory
exists in the repo; web and ingestor containers are not `read_only` and no
service sets `cap_drop`/`no-new-privileges` (acceptable single-host lab
posture; hardening opportunity, not a blocker).

## 10. Azure resource suitability

VM: 2 vCPU / 8 GB / 64 GB / 4 GB swap. No measurements were taken on the
target (audit constraint); assessments below are engineering judgements from
the recorded lab evidence, flagged where unproven.

| Workload | Suitable? | Basis |
|---|---|---|
| Idle deploy stack (7 containers: postgres, nats, redis, ingestor, api, web, nginx) | **Yes** | API serves asset catalogue without neighbours (`compose.yml:62-64` design retained); postgres/nats/redis are probe-only consumers, small idle footprints. Only the API is capped (512 MB, AUD-17) — neighbours unbounded but idle-light. |
| Dashboard + dataset browsing + replay streaming | **Yes** | Single-threaded Python orchestration + loopback caster; recorded CRC-clean replay E2E. |
| Short supervised runs (UI default `max_epochs=60`) | **Yes** | Exactly the recorded container E2E shape (60-epoch rover, short processing windows). |
| Full-day processing/rover runs (2,880 epochs) | **Unproven on target** | Host parity/E2E evidence exists on the lab host, not under the 512 MB cap or 2 vCPU. `rnx2rtkp` is single-threaded C; expect minutes-to-tens-of-minutes and slower wall-clock, sequential only (one worker). Must be smoke-tested before reliance (AUD-17). |
| Concurrent processing + PRIDE batches / research runners | **No** | Runbook already forbids co-scheduling heavy offline jobs (`CONTABO_DEPLOYMENT.md:12-14`); the single processing worker serialises API runs by design. PRIDE stays on the lab host. |
| On-VM image builds (`deploy.sh --build`) | **Marginal** | Next.js production build + pip wheels + gcc RTKLIB×4 + CRX + network fetches (git clone, GSI tarball, apt, npm) on 2 vCPU; swap helps. Builder layers retained consume disk. Prefer off-VM/CI builds shipped as images (AUD-18). |

**Disk (64 GB):** feasible **only with a curated data-root subset**, not a
copy of the full lab vault. The supervisor surface needs: the 9 required
top-level directories (`config.py:9-19`), the 2011 extracted station files
and 2024 Hatanaka files + BRDC nav referenced by the two dataset specs
(`gnss_processing.py:225-340` paths under `processed/b04-…` and
`raw/nignet/2024/…`), and the two replay `.rtcm3` streams
(`v1_router.py:95-130`). That subset is expected to be far smaller than the
full vault (which also holds 1,290 station-days, external products, and
Phase 14D/E processed outputs), but **its size was not measurable in this
audit** (no data root present in the audit environment) — `du -sh` on the
source host for the exact paths is a P0 preflight step (AUD-14). Budget
headroom for OS/Docker, image layers + build cache, postgres/nats/redis
volumes, NGINX/API logs (only NGINX has rotation configured), and
`processed/api-runs` growth from supervisor runs. Prune builder cache after
first build; add log limits to remaining services.

**Network:** NSG must deny all inbound except SSH (ideally source-IP
restricted) — NGINX loopback bind (`compose.deploy.yml:178`,
`.env.deploy.example:14`) plus SSH tunnel is the entire exposure model.
Nothing in the stack needs outbound access except image builds/package
fetches and (blocked, unused) live CORS.

## 11. Security findings

Register recount (this audit): **14 findings — 4 OPEN (SEC-01, SEC-02,
SEC-06, SEC-10; all `blocks_non_loopback_deployment: true`), 9
RESOLVED_VERIFIED, 1 VERIFIED_LAB_CONTROL.** SEC-01/02/06/10 remain OPEN
for the loopback-lab reasons recorded in the register
(`security_findings_register.json:11-33,106-111,183-191`); Gate 3 therefore
remains BLOCKED for any non-loopback activity
(`phase14f_readiness_and_gate_review.md:57-68`). The SSH-tunnel-to-loopback
model is the documented mitigation, not a closure.

### Findings register (AUD IDs are this audit's; SEC IDs are the project's)

---

#### AUD-01 — Supervisor gate does not cover the root Mission Control page
- **Severity:** High. **Blocking:** YES for any "supervisor-only access" claim; trivial fix.
- **Location:** `apps/web/app/page.tsx:1-5`; `apps/web/proxy.ts:48-50`.
- **Verified evidence:** `/` renders the full `OpsDashboard`; proxy matcher is only `["/dashboard/:path*", "/control-api/:path*"]`. Unauthenticated requests to `/` reach Mission Control (data then fetched browser-side via the API origin).
- **Impact:** The SEC-02 mitigation's protected surface is bypassable by changing `/dashboard` to `/`; audit E2E("unauthenticated /dashboard 307") gives false assurance.
- **Remediation:** Add `/` (and any non-dashboard Ops routes) to the matcher, or remove the root dashboard render; add a test asserting unauthenticated `/` → login redirect when configured.

#### AUD-02 — Read API and run downloads unauthenticated through NGINX in deploy stack
- **Severity:** High. **Blocking:** YES for supervisor-only deployment claim.
- **Location:** `apps/api/src/nlgcp_api/main.py:123-144`; `infrastructure/deployment/compose.deploy.yml:96-111` (no read-token env); `infrastructure/deployment/nginx.conf:30-35`; `apps/web/components/views/HistoricalReplayView.tsx:373-381`.
- **Verified evidence:** Read-token gate is opt-in and unset in deploy compose, so it is a no-op (`main.py:130-131`); NGINX proxies `/api/` to the API with no auth; download links point straight at the API base. Anyone who can reach the NGINX port (tunnel holder, local process) can list/read stations, datasets, security findings, run manifests, `.pos` and `.rtcm3` products without a supervisor session. Control POSTs remain token-gated, so impact is confidentiality/integrity-of-evidence, not unauthenticated control.
- **Remediation:** Serve browser GETs through the same server-side proxy pattern as `/control-api` (cookie-checked, token attached server-side), or require the read token end-to-end; add unauthenticated-GET 401 E2E. Until then, describe the deployment honestly as "SSH-tunnel-private", not "supervisor-authenticated reads".

#### AUD-03 — No login rate limiting; synchronous PBKDF2 enables CPU exhaustion
- **Severity:** Medium (High if ever bound beyond loopback). **Blocking:** NO under tunnel-only; YES before any wider bind.
- **Location:** `apps/web/app/api/supervisor/login/route.ts:47-70`; `apps/web/lib/supervisor/session.ts:71-78`; no `limit_req` in `nginx.conf`/`nginx-tls.conf.example`.
- **Verified evidence:** `verifySupervisorPassword` runs `pbkdf2Sync` (200k iterations in the generator format) on the Node event loop; this audit's test run measured the PBKDF2 tests at ~0.6–0.8 s per file batch. No throttling, delay, or lockout code exists in the login route or NGINX config (grep verified).
- **Impact:** Online password guessing against the single supervisor password, and trivial CPU DoS of the web container on a 2-vCPU VM.
- **Remediation:** NGINX `limit_req` on the login location + app-level exponential delay/lockout; consider async PBKDF2. Keep tunnel-only until done.

#### AUD-04 — No CSRF/Origin validation on login, logout, or control proxy
- **Severity:** Medium. **Blocking:** NO under tunnel-only single-operator; required before multi-user exposure.
- **Location:** `apps/web/app/supervisor-login/page.tsx:67` (form, no token); `apps/web/app/api/supervisor/logout/route.ts:12-36`; `apps/web/app/control-api/[...path]/route.ts:44-61`.
- **Verified evidence:** No Origin/Referer/CSRF check anywhere in the supervisor routes (grep verified). Mitigations present: cookie `SameSite=Lax` (`login/route.ts:78`), control fetch uses JSON content-type from same origin (`client.ts:505-511`) — these blunt classic cross-site POST CSRF in modern browsers but are not a stated control.
- **Impact:** Login CSRF, logout CSRF; defence-in-depth gap if cookie policy ever changes.
- **Remediation:** Origin allowlist middleware on all mutating web routes; CSRF token on the login/logout forms.

#### AUD-05 — Client-supplied X-Forwarded-Host/Proto trusted for redirects and cookie security
- **Severity:** Medium. **Blocking:** NO (tunnel); P0 cheap fix before deploy.
- **Location:** `apps/web/app/api/supervisor/login/route.ts:27-45`; `apps/web/app/api/supervisor/logout/route.ts:15-25`; `infrastructure/deployment/nginx.conf:23-43`.
- **Verified evidence:** `publicOrigin` prefers `X-Forwarded-Host`/`X-Forwarded-Proto`; plain NGINX sets `Host` but does not overwrite `X-Forwarded-Host`/`X-Forwarded-Proto` (only the inactive TLS template sets Proto, `nginx-tls.conf.example:26,34,44`). A client-supplied forwarded host therefore flows into post-login redirect origins.
- **Impact:** Host-header open-redirect after successful login (phishing); `Secure` cookie flag manipulation.
- **Remediation:** NGINX overwrites `X-Forwarded-Host $host` and `X-Forwarded-Proto $scheme` on every location (both configs); web trusts forwarded headers only behind NGINX.

#### AUD-06 — Stateless 8-hour sessions: no revocation, no idle timeout, no secret-strength floor
- **Severity:** Medium. **Blocking:** NO for single-operator tunnel use.
- **Location:** `apps/web/lib/supervisor/session.ts:29,38-50,89-134`; `apps/web/app/api/supervisor/logout/route.ts:30-35`.
- **Verified evidence:** Session is a self-contained HMAC token with absolute 8 h expiry; logout only clears the browser cookie — a copied token remains valid until `exp`. `supervisorConfigured` accepts any non-empty secret string.
- **Impact:** Stolen cookie usable for up to 8 h; a short `NLGCP_SUPERVISOR_SESSION_SECRET` would be offline-brute-forceable from a captured cookie.
- **Remediation:** Enforce ≥32-char secret at startup/config validation; document secret rotation as the revocation mechanism; consider shorter absolute + idle lifetimes.

#### AUD-07 — No audit logging of login/logout; control audit lacks actor/request linkage
- **Severity:** Medium. **Blocking:** NO; required for accountable operations.
- **Location:** `apps/web/app/api/supervisor/login/route.ts` and `logout/route.ts` (no logging calls — grep verified); `apps/api/src/nlgcp_api/v1_router.py:1176-1194`; `apps/api/src/nlgcp_api/main.py:97-112`.
- **Verified evidence:** Web supervisor routes emit no events. API control audit records action/dataset/timestamp only (no request_id, run_id, or actor); rejection audit is log-stream only with no persistent store (register SEC-11 residual risk).
- **Impact:** Failed/successful logins are invisible; control actions cannot be correlated to requests/runs after log rotation.
- **Remediation:** Structured `supervisor_login_success/failure`, `supervisor_logout` events; add request_id/run_id to `control_action`; ship logs off-container or to the data root.

#### AUD-08 — Shared plaintext control token held by web and API containers
- **Severity:** Medium. **Blocking:** NO for single-host private deployment (docker-group ≈ root already); YES for multi-tenant/internet designs (not planned).
- **Location:** `infrastructure/deployment/compose.deploy.yml:111,163`; `apps/web/app/control-api/[...path]/route.ts:67-91`; `apps/api/src/nlgcp_api/config.py:47-50,78-79`.
- **Verified evidence:** Deploy compose injects plaintext `NLGCP_CONTROL_TOKEN` into both containers. The API supports PBKDF2-hash verification with precedence, but the web proxy must create the Bearer header, so it necessarily holds the plaintext. Token is visible via `docker inspect` to anyone with docker access; no rotation scheduling exists (register SEC-02 residual).
- **Impact:** Web-tier compromise ⇒ full control POSTs; token valid until manual rotation.
- **Remediation:** Accept + document for the single-host model with a rotation runbook; long-term replace shared bearer with short-lived signed assertions or mTLS between web and API.

#### AUD-09 — Supervisor experiment configuration surface is narrow (canned datasets, few knobs)
- **Severity:** Medium. **Blocking:** NO for approved-dataset supervised runs; YES for the broader experiment programme.
- **Location:** `apps/api/src/nlgcp_api/v1_router.py:1409-1419`; `services/correction-service/src/nlgcp_correction_service/gnss_processing.py:402-456`; `apps/web/components/views/HistoricalReplayView.tsx:163-317`.
- **Verified evidence:** The API processing path constructs `GnssProcessingConfig` with only dataset/stations/`max_epochs`/`publish_to_caster` from the request — constellations (default `("G",)`), mode (static), frequencies, elevation mask, epoch stride, time window, RTCM station id, hull requirement all take code defaults unreachable from UI/API. Datasets are fixed allowlists (2 processing, 2 replay).
- **Impact:** Supervisor cannot configure new historical experiments (multi-GNSS, kinematic, windows, strategies) from Mission Control; Track A-style work remains script-driven on the lab host.
- **Remediation:** Expose validated config fields incrementally in API + UI with manifest recording; keep server-side allowlist validation (`gnss_processing.py:426-456`) as the gate.

#### AUD-10 — No processing-run cancellation; no progress percentage
- **Severity:** Medium. **Blocking:** NO.
- **Location:** `apps/api/src/nlgcp_api/runtime.py:261-284,247-258`; `apps/web/app/control-api/[...path]/route.ts:29-36`.
- **Verified evidence:** Single worker thread; no cancel endpoint in router or proxy allowlist; detach joins 5 s then abandons the daemon thread. Replay has pause/resume/stop; processing status exposes state/latest/recent runs but no percent-complete.
- **Impact:** A long run occupies the sole worker until completion or subprocess timeouts expire; operator must wait or restart the API.
- **Remediation:** Add gated `POST /processing/cancel` terminating the managed subprocess group; run-overall progress reporting from the manager.

#### AUD-11 — ADR-013 secondary engine (demo5 b34k) is document-pinned only; not deployable or reproducible from the repo
- **Severity:** Medium overall (High for Track A claims). **Blocking:** NO for p13 supervised deployment; YES for any demo5/Track-A-on-Azure claim.
- **Location:** `docs/technical-baseline/v1.0/adr/ADR-013-secondary-modern-rtklib-engine.md:3-7,104-148`; `apps/api/Dockerfile:35-46` (p13 only).
- **Verified evidence:** ADR status still reads "Proposed" despite owner approval (`:76-84`) and R2 pin (`:140-148`); candidate builds were made outside the repo (`:106-107`); demo5 sources were fetched individually via jsDelivr into an assembled subset whose manifest is not in the repo (`:117-124`); zero `demo5` references in application code (grep verified); no evaluation run executed (`:147-148`).
- **Impact:** Azure cannot reproduce or run the pinned secondary engine; Gate 1 paperwork and the gate-review doc (`phase14f_readiness_and_gate_review.md:40,100`) disagree on status.
- **Remediation:** Either vendor the demo5 source pin + build recipe (Dockerfile stage, hash-verified fetch as with CRX2RNX) and wire `engine_id` selection, or explicitly scope Azure to p13 and keep Track A lab-host-only.

#### AUD-12 — Container RTKLIB build reproducibility caveats (apt toolchain floats; parity scope narrow)
- **Severity:** Medium. **Blocking:** NO if hashes recorded + parity re-verified on the target build.
- **Location:** `apps/api/Dockerfile:39-46,61-66,92-96`; `ADR-014:104-107`.
- **Verified evidence:** Source commits/tarballs are pinned and the CRX2RNX tarball hash is verified at build, but `apt-get install` packages (gcc, libc6-dev, ncompress) are unpinned distro floats; binary hashes are recorded in-image (detectable drift), while equivalence was demonstrated only for the recorded build (`ADR-014:104-107` requires parity re-run on toolchain change). No CI parity gate exists in `.github/workflows/security.yml` (scanning only; and its push trigger is `main` only).
- **Impact:** An Azure rebuild may produce a different `rnx2rtkp` binary than the parity-validated `6609020b…`; claiming ADR-014 equivalence for it without re-running parity would be unsupported.
- **Remediation:** Ship the parity-validated image (digest-addressed) or rebuild on Azure, record new hashes, and re-run the ADR-014 parity numbers before claiming equivalence; consider pinning the builder toolchain.

#### AUD-13 — API software rover does not consume generated corrections
- **Severity:** Medium. **Blocking:** NO for research replay/processing; YES for any "rover consumes generated RTCM via Mission Control" claim.
- **Location:** `services/correction-service/src/nlgcp_correction_service/gnss_processing.py:1481-1498,1509-1533,422`; `apps/web/components/views/HistoricalReplayView.tsx:280-310`.
- **Verified evidence:** `POST /rover/run` → baseline diagnostic on staged RINEX obs (`staged_ref_obs`/`staged_sec_obs`); RTCM generation is a separate stage; `publish_to_caster` defaults False and the UI never sends it. RTCM-mediated consumption (`convbin` reconstruction → rover) exists only in Phase 14D/E scripts.
- **Impact:** The supervisor workflow's final link (generated corrections → rover) is not demonstrated through the web/API path; easy to over-claim from the UI labels.
- **Remediation:** Either wire an RTCM-mediated mode (generate → publish to loopback caster → convbin/rtkrcv consume → score) behind the rover endpoint, or label the button precisely as "direct-RINEX RTKLIB baseline (archived)".

#### AUD-14 — Data-root preflight (directories, UID-65532 permissions, curated dataset inventory) is manual and unscripted
- **Severity:** Medium. **Blocking:** YES operationally — must be completed by checklist before first `up`; failure mode is honest DEGRADED, not corruption.
- **Location:** `apps/api/src/nlgcp_api/config.py:9-19,83-120`; `apps/api/src/nlgcp_api/runtime.py:82-90`; `infrastructure/deployment/compose.deploy.yml:113-139`; `infrastructure/deployment/scripts/deploy.sh:5-15`; `apps/api/Dockerfile:107`.
- **Verified evidence:** Runtime requires 9 existing data-root directories or replay/processing stay DEGRADED; API runs as UID 65532 and must write `processed/` (server-fixed `processed/api-runs`, `v1_router.py:1197-1206`) plus `manifests/working/validation` sub-mounts; `deploy.sh` checks only confirmation/placeholders/compose-render — it creates nothing, checks no permissions, inventories no dataset files, and measures no disk.
- **Impact:** First deploy on Azure fails soft (catalogue serves, experiments dead) unless the operator pre-creates dirs, chowns only the RW subdirs to 65532, and stages the curated dataset subset with hashes.
- **Remediation:** Add a preflight step (script or runbook checklist): create dirs, set ownership on RW submounts only (raw stays read-only), `du -sh` + SHA-256 inventory of curated files, free-space check ≥ agreed headroom.

#### AUD-15 — No container restart policies; VM reboot leaves the stack down
- **Severity:** Medium. **Blocking:** NO.
- **Location:** `compose.yml`; `infrastructure/deployment/compose.deploy.yml` (no `restart:` key — grep verified).
- **Verified evidence:** Neither compose file sets `restart:` for any service; `deploy.sh:14` is the only start path.
- **Impact:** Azure reboot/patch cycle or a crashed container stays down until manual SSH + `up`. Acceptable for a supervised research VM; must be an explicit operator expectation.
- **Remediation:** `restart: unless-stopped` in the deploy stack (assess per-service), or a documented manual-start step in the runbook.

#### AUD-16 — Backup/restore scripts target the wrong Compose project and omit the data root
- **Severity:** Medium. **Blocking:** NO if the lab host retains the authoritative data-root copy; YES if Azure becomes the sole copy.
- **Location:** `infrastructure/deployment/scripts/backup.sh:6`; `restore.sh:8`; `rollback.sh:5-6`.
- **Verified evidence:** Both scripts run bare `docker compose exec` (defaults to `compose.yml` from cwd — not the `nlgcp-staging` deploy project, no `--env-file`); backup is `pg_dump` only — no `processed/api-runs`, data root, volumes, or `.env.deploy`.
- **Impact:** A "successful" backup drill would not contain the experiment evidence the deployment exists to produce; restore to the staging stack is untested.
- **Remediation:** Fix `-f`/`--env-file`/project name in both scripts; add data-root + runs archive step; perform and record one restore drill on a scratch target.

#### AUD-17 — Resource limits incomplete; 512 MB API cap unvalidated for full-day runs
- **Severity:** Medium. **Blocking:** YES — validate on target-sized host before relying on full-day runs.
- **Location:** `infrastructure/deployment/compose.deploy.yml:143-146` (API `memory: 512M`, the only limit in either compose file).
- **Verified evidence:** No limits on postgres/web/nginx/nats/redis/ingestor; the cap covers the Python pipelines *and* the `rnx2rtkp` child. Recorded E2E evidence is short-window (60-epoch rover; processing run epochs unspecified in the handoff), not a capped full-day run (`CURRENT_WORK.md:13`).
- **Impact:** Mid-run OOM-kill on Azure, or host pressure from unbounded neighbours during builds/processing on 8 GB.
- **Remediation:** Smoke-test a full-day (2,880-epoch) run under cgroup limits matching the VM (or raise the API limit with headroom analysis); set memory limits for the remaining services; confirm 2-vCPU wall-clock acceptability.

#### AUD-18 — On-VM image build cost unmeasured (2 vCPU first build)
- **Severity:** Low-Medium. **Blocking:** NO.
- **Location:** `infrastructure/deployment/scripts/deploy.sh:14` (`up -d --build`); `apps/api/Dockerfile:39-66`; `apps/web/Dockerfile:9-11`.
- **Verified evidence:** First build compiles RTKLIB×4 + CRX2RNX, builds Python wheels, runs `npm ci` + Next production build, and fetches from GitHub/GSI/apt/npm — all on the target VM, duration never measured at this size.
- **Impact:** Long first-deploy window; builder cache retained on a 64 GB disk; build-time OOM risk without swap discipline (4 GB swap is present).
- **Remediation:** Prefer CI/lab-built images transferred by digest (`docker save/load` or a private registry); if building on-VM, schedule it as a maintenance window and `docker builder prune` afterwards.

#### AUD-19 — Documentation lag across handoff, gate, and runbook texts
- **Severity:** Low. **Blocking:** NO.
- **Location:** `CURRENT_WORK.md:5,9,13`; `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_readiness_and_gate_review.md:40,68,100-104`; `runbooks/CONTABO_DEPLOYMENT.md:5-6,10,40-41`.
- **Verified evidence:** HEAD references stale by three commits; Gate 1 "PENDING APPROVAL" vs ADR-013 approval record; "9 OPEN" summary vs 4 OPEN register; runbook target spec 160 GB vs Azure 64 GB; runbook "read-only API mount" vs current RW sub-mounts; "read-only control plane only" vs enabled gated control.
- **Impact:** Operator confusion precisely where the runbook will be followed step-by-step on Azure.
- **Remediation:** One docs-alignment pass (separate authorised task; not done in this audit): refresh handoff HEAD lines, Gate 1/3 summaries, and the CONTABO runbook into an Azure runbook.

#### AUD-20 — Security register: SEC-01/02/06/10 OPEN block non-loopback use (by design)
- **Severity:** High for non-loopback; Informational for loopback+tunnel. **Blocking:** YES for any non-loopback bind; NO for the tunnel model with recorded risk acceptance.
- **Location:** `research/archive/validation/security_findings_register.json:8-33,102-111,180-191`; `phase14f_readiness_and_gate_review.md:57-68`.
- **Verified evidence:** SEC-01 (no mandatory TLS on NTRIP/HTTP auth paths), SEC-02 (residuals: lab-default open GETs, plaintext token source, no rotation scheduling, customer-portal demo auth), SEC-06 (lab compose `CHANGE_ME` defaults remain), SEC-10 (scanner wiring exists in CI but no clean executed run is recorded; correction-service still has no standalone Dockerfile). All four carry `blocks_non_loopback_deployment: true`.
- **Impact:** Gate 3 correctly stays BLOCKED; the Azure deployment must remain loopback-behind-SSH-tunnel, which is fully compatible with the objectives.
- **Remediation:** Record explicit risk acceptance for loopback+tunnel private research use; close items only via the Phase 15 evidence path, never by editing statuses in the UI/register cosmetically.

#### AUD-21 — Customer-portal prototype routes served from the same web container in staging
- **Severity:** Low. **Blocking:** NO.
- **Location:** `apps/web/app/(customer)/login/page.tsx` et al. (9 portal/auth routes); `infrastructure/deployment/compose.deploy.yml:153-172` (no exclusion).
- **Verified evidence:** Portal uses local demo state with an explicit prototype boundary (`PROJECT_STATUS.md:59`); routes are unauthenticated by design and share the origin with the supervisor surface.
- **Impact:** Confusion/phishing-lookalike risk on the supervisor origin; reviewers may mistake demo auth for the real gate.
- **Remediation:** Exclude portal routes from the staging build or banner them unambiguously; never accept real credentials there.

#### AUD-22 — NGINX plain config: no rate limiting, no forwarded-proto, short /api read timeout
- **Severity:** Low. **Blocking:** NO.
- **Location:** `infrastructure/deployment/nginx.conf:23-43`; `nginx-tls.conf.example:22-45` (inactive template).
- **Verified evidence:** No `limit_req_zone`; `proxy_read_timeout 10s` on `/api/` (`:34`) and 30 s on `/control-api/` (`:27`) — adequate for async start endpoints and streaming-file reads, tight for any future synchronous long operation; no explicit `client_max_body_size` (1 MB default suits current JSON/form posts).
- **Impact:** Minor; folds into AUD-03/AUD-05 remediations.
- **Remediation:** Add rate-limit zone for login; set forwarded headers (AUD-05); revisit timeouts if synchronous endpoints are added.

---

## 12. Data and storage requirements

- **Layout contract:** `${NLGCP_DATA_ROOT}` must contain `00-deliveries, raw,
  metadata, external-products, manifests, quarantine, working, processed,
  validation` (`config.py:9-19`). In deploy compose the root bind is
  read-only with `manifests/working/processed/validation` re-mounted
  read-write (`compose.deploy.yml:113-139`); raw archives are never written
  by the API.
- **Curated subset (minimum for the supervisor surface):** 2011 extracted
  station RINEX + BRDC under `processed/b04-coordinate-verification/…` and
  2024 `.24D.Z` + BRDC under `raw/nignet/2024/…` per the two dataset specs
  (`gnss_processing.py:225-340`), plus the two replay `.rtcm3` streams
  (`v1_router.py:95-130` expected SHA-256s recorded there). Stage with a
  SHA-256 inventory; do not copy PRIDE external-product trees or Phase 14D/E
  processed outputs unless a specific experiment needs them (AUD-14).
- **Growth:** each supervisor run writes under `processed/api-runs/<run_id>/`
  (manifest, intermediate RTKLIB tree, corrections) — bounded by `max_epochs`
  and operator behaviour; short runs are small, full-day runs larger
  (unmeasured on target). Docker volumes: postgres/nats/redis named volumes;
  NGINX logs capped (10m×3), other services' json-file logs uncapped by
  default — set limits.
- **64 GB budget:** OS + Docker + images/build cache + volumes + curated
  subset + run growth must leave agreed headroom (recommend ≥15 GB free
  after first deploy). The full lab vault must **not** be rsynced blindly;
  measure first (AUD-14).
- **Integrity:** raw data immutable (ADR-009); dataset expected hashes are
  enforced for replay streams (`v1_router.py:100,118`); archive verify tooling
  exists (`nlgcp archive verify` records PASS in Phase 14E closure).

## 13. Deployment blockers (consolidated)

| # | Blocker | Finding | Gate |
|---|---|---|---|
| B-1 | Supervisor gate bypass at `/` | AUD-01 | Blocks "supervisor-only" claim |
| B-2 | Unauthenticated read API/downloads via NGINX | AUD-02 | Blocks "supervisor-only" claim |
| B-3 | Data-root preflight (dirs/permissions/curated inventory/free space) | AUD-14 | Blocks first successful experiment run |
| B-4 | Full-day run under 512 MB / 2 vCPU unvalidated | AUD-17 | Blocks reliance on full-day runs |
| B-5 | Non-loopback exposure of any kind (SEC-01/02/06/10 OPEN, Gate 3) | AUD-20 | Permanent for this deployment shape — tunnel only |

Non-blocking but required-before-trusting-the-deployment: AUD-03/04/05
(login hardening), AUD-15/16 (restart/backup correctness), AUD-12 (image
provenance on target build). Explicitly **not** blockers for this deployment:
demo5/Track A (AUD-11), RTCM-mediated rover consumption (AUD-13), FKP/MAC,
live CORS, physical rover, operational NRTK — all out of scope and honestly
labelled FORBIDDEN/BLOCKED.

## 14. Recommended architecture

Retain the built architecture; change only the gating/preflight items above:

```
Operator browser
  └─ SSH tunnel ──► Azure VM 127.0.0.1:8080 (NGINX, loopback bind only)
                      ├─ /            → web (Next.js)          [AUD-01: gate or remove]
                      ├─ /dashboard/* → web, supervisor cookie gate (proxy.ts)
                      ├─ /control-api/* → web server route → attaches control token
                      │                   └─► api:8000 (unpublished)   [AUD-02: gate reads likewise]
                      └─ /api/        → api:8000 (unpublished) [AUD-02]
api (UID 65532, read-only fs) ──► lifespan runtime (loopback caster, ephemeral)
                      ├─ replay orchestrator ──► curated data root (ro)
                      ├─ processing worker (1) ─► rnx2rtkp/CRX2RNX (in-image, SHA-recorded)
                      │                           └► processed/api-runs (rw sub-mount)
                      └─ probes only ─► postgres / nats / redis / gnss-ingestor
Azure NSG: inbound deny-all except SSH (source-restricted). No public ports.
```

Deployment shape: `compose.deploy.yml` standalone stack (7 services), images
built off-VM and loaded by digest where possible, `.env.deploy` (0600, outside
git) with generated secrets, curated data root at `/srv/nlgcp-data`,
`BIND_ADDRESS=127.0.0.1`. PRIDE PPP-AR and all Track A research execution stay
on the lab host; Azure hosts supervised historical replay/processing of the
approved datasets only. `OPERATIONAL_APPROVED = FORBIDDEN` remains displayed
in every payload/UI surface.

## 15. Prioritized implementation roadmap

**P0 — before first Azure `up` (gate honesty + preflight):**
1. Close AUD-01 (gate `/`) and AUD-02 (authenticated reads/downloads);
   add unauthenticated-access tests for both.
2. Close AUD-05 (NGINX overwrites forwarded headers) and add AUD-03 login
   rate limiting at NGINX (cheap, same edit).
3. Data-root preflight checklist/script (AUD-14): dirs, 65532 ownership on RW
   subdirs only, curated-file SHA-256 inventory, `du`/free-space measurement.
4. Target-fit smoke (AUD-17): one full-day processing + one full-day rover
   run under VM-equivalent limits; record wall-clock/memory; adjust the
   512 MB cap (and set limits for other services) from evidence.
5. Record loopback+tunnel risk acceptance for SEC-01/02/06/10 (AUD-20) in the
   Azure runbook; NSG deny-all except source-restricted SSH.

**P1 — first operating weeks:**
6. Login audit events + request/run linkage (AUD-07); CSRF/Origin checks (AUD-04);
   session-secret strength floor (AUD-06).
7. `restart: unless-stopped` per service (AUD-15); fix backup/restore project
   + data-root coverage and drill once (AUD-16); log rotation for all services.
8. Ship images by digest from CI/lab builds; prune builder cache (AUD-18);
   pin/verify build hashes against ADR-014 or re-run parity (AUD-12).

**P2 — research-programme completeness (not deployment gates):**
9. Processing cancel + progress (AUD-10); wider validated experiment config
   (AUD-09); RTCM-mediated rover mode or precise labelling (AUD-13).
10. Decide demo5 vendoring vs lab-only scoping; align ADR-013 status and
    Phase 14F gate documents (AUD-11, AUD-19); exclude/banner portal routes
    in staging (AUD-21). Token-rotation runbook / assertion-based web→API auth
    (AUD-08) only if the threat model ever widens.

## 16. Exact next actions

1. **Assign P0 fixes** (AUD-01, AUD-02, AUD-03-NGINX, AUD-05) as a single
   hardening change with tests: unauthenticated `/`, unauthenticated
   `/api/v1/*` GET, and unauthenticated run-file download must all fail
   closed when supervisor auth is configured; authenticated matrix must pass.
2. **Measure the source data root** for the exact curated paths
   (`gnss_processing.py:225-340`, `v1_router.py:95-130`): `du -sh` per tree,
   SHA-256 inventory file, confirm total + headroom fits 64 GB with ≥15 GB spare.
3. **Write the Azure preflight** (AUD-14): create the 9 directories, `chown
   65532` only `manifests/working/processed/validation` (raw stays read-only),
   stage curated subset, verify `resolve_data_root` passes (runtime ATTACHED).
4. **Generate deployment secrets offline** (never in git): supervisor hash via
   `scripts/generate_supervisor_password_hash.py` (≥12-char password), session
   secret ≥32 random chars, control token, postgres/redis/NATS passwords →
   `.env.deploy` mode 0600 on the VM. Decide plaintext-token acceptance (AUD-08).
5. **Build/ship images** with recorded digests + `/app/rtklib-binaries.sha256`;
   if rebuilt on the VM, compare hashes to ADR-014 and re-run parity numbers
   before claiming equivalence (AUD-12). Render
   `docker compose -f infrastructure/deployment/compose.deploy.yml --env-file .env.deploy config`
   and verify only NGINX publishes, on `127.0.0.1:8080`.
6. **Lock the network:** Azure NSG deny inbound except SSH from the operator
   address; `BIND_ADDRESS=127.0.0.1`; verify with an external port scan that
   8080/3000/8000/5432/4222/6379/8081 are unreachable.
7. **Tunnel acceptance matrix** (record evidence): unauth `/dashboard` → 307
   login; unauth `/` → login (after AUD-01 fix); wrong password → 303+error,
   no cookie; correct → dashboard; forged cookie → login; unauth control POST
   → 401; replay start/pause/resume/stop; processing (60 ep) completes;
   rover (60 ep) completes; persisted-run downloads succeed authenticated
   and fail unauthenticated (after AUD-02 fix); logout → gated again.
8. **Target-fit smoke** (AUD-17): full-day processing + rover run on the VM
   (or equivalent cgroup limits locally); record duration/peak memory;
   set final memory limits from the result.
9. **Operability pass** (AUD-15/16): restart policies, corrected backup
   (deploy project + data root + env) with one restore drill; then update
   handoff documents (`CURRENT_WORK.md`, `PROJECT_STATUS.md`,
   `EVIDENCE_INDEX.md`) under a separate authorised task — this audit made
   no such updates per its no-modification constraint.
10. **Do not** widen `BIND_ADDRESS`, enable the TLS NGINX template, publish
    the caster, or connect any live CORS source under this verdict;
    SEC-01/02/06/10 and Gate 3/4/5 remain prohibitions, and
    `OPERATIONAL_APPROVED = FORBIDDEN` stands.

---

## Final verdict

> ## CONDITIONALLY READY AFTER SPECIFIC REMEDIATIONS

**Evidence for:** the previous assessment's decisive blockers — no supervisor
authentication, GET-only API with unattached managers, and no RTKLIB in the
container — are resolved in code at `870994b` and were demonstrated in
rebuilt containers on 2026-12-23 (supervisor login matrix PASS; processing
ATTACHED with a completed 2024 in-container run; software-rover run with
container provenance; ADR-014 parity at 0.0 m). The deploy stack is
standalone, loopback-only, secret-required, and digest-pinned; the
supervisor can authenticate, browse approved datasets, run/pause/resume/stop
replay, initiate processing and software-rover runs, monitor them, and
review persisted, provenance-labelled outputs. This audit re-ran the
supervisor-auth and API supervisor-workflow test subsets green (8 + 24 tests).

**Why conditional, not unconditional:** supervisor-only access is not yet
true at the edges an operator will actually hit — the root `/` page and the
NGINX-served read/download API bypass the gate (AUD-01, AUD-02) — and
target-fit essentials (data-root preflight/permissions, full-day runs under
the 512 MB cap on 2 vCPU, restart/backup correctness) are unvalidated or
manual (AUD-14…17). Claiming "READY FOR PRIVATE RESEARCH DEPLOYMENT" today
would certify statements the code does not yet support.

**Why not weaker:** the remaining items are bounded hardening and preflight
work (P0 list in §15), not missing subsystems; no redesign is required, the
research-integrity boundaries are intact everywhere checked
(`OPERATIONAL_APPROVED = FORBIDDEN`, archived-data labelling, loopback-only
correction plane), and the SSH-tunnel model keeps the OPEN security findings
(SEC-01/02/06/10) outside their blocking scope. Until P0 closes, the
supportable interim claim is **read-only demonstration on a lab host**.
