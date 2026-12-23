# NLGCP Master Engineering Programme — WS1–WS7 Consolidated Report

**Repository:** `/home/excellence/NLGCP` · **Branch:** `phase14/multignss-realtime-ntrip-validation`
**HEAD:** `8669f2268bf0567f00115d82ffaade1ef0ba3267` (unchanged throughout; 6 ahead / 0 behind origin; **nothing staged, committed, or pushed** — entire programme is in the preserved worktree)
**Dates:** 2026-12-12 (WS1–WS2) – 2026-12-14 (WS3–WS7, final regression)
**Governing state throughout:** `OPERATIONAL_APPROVED = FORBIDDEN`; live CORS `BLOCKED_EXTERNAL_ACCESS`; physical hardware `BLOCKED_HARDWARE_ACCESS` (WS7); operational VRS `VRS_GEOMETRY_ONLY`; atmospheric operational default `BEST = ZERO`.

**Programme verdict:** WS1–WS6 **Complete** at lab/archived scope. WS7 **Blocked** (readiness complete, field validation not performed — no hardware/control exists). NLGCP is now a research platform with an *integrated, supervised, secured-lab* offline/loopback prototype — still **not** a pre-operational or operational correction service. Final regression: Python **984 passed / 1 skipped** (+ opt-in container test **1 passed**), Go PASS, Vitest **68/68**, Ruff clean, strict mypy clean (320 files), Compose renders PASS, `git diff --check` exit 0.

| WS | Phase report | Verdict |
|---|---|---|
| WS1 Preservation & baseline | `PHASE_00D_WORKTREE_PRESERVATION_AND_BASELINE_FREEZE.md` (196 lines) | Complete |
| WS2 Application stabilisation | `PHASE_02_APPLICATION_STABILISATION.md` (125 lines) | Complete |
| WS3 Backend integration | `PHASE_03_BACKEND_INTEGRATION.md` (80 lines) | Complete |
| WS4 GNSS ingestion | `PHASE_04_GNSS_INGESTION.md` (53 lines) | Complete (recorded scope) |
| WS5 Network RTK engine | `PHASE_05_NETWORK_RTK_ENGINE.md` (86 lines) | Complete (engine layer) |
| WS6 Distribution & security | `PHASE_06_DISTRIBUTION_AND_SECURITY.md` (77 lines) | Complete (lab scope) |
| WS7 Physical rover validation | `PHASE_07_PHYSICAL_ROVER_VALIDATION.md` (60 lines) + `runbooks/PHYSICAL_ROVER_VALIDATION.md` | **Blocked** |

---

## WS1 — Preservation and Baseline Stabilisation

**Objective:** account for every uncommitted change (incl. concurrent sessions), resolve the Compose regression risk, freeze a reproducible baseline. No WS2 work started.

- **Git/preservation audit:** HEAD `8669f22`, 6 ahead/0 behind, 0 staged, 0 stashes, no merge/rebase state, 13 worktrees intact, protected refs untouched. 28 tracked modifications + all untracked groups inventoried (Phase 02A/B packaging, Mission Control 2.0, same-day Master-session deployment prep at 17:35–17:57, sprint reports, `rtkrcv` artefacts/locks) — everything preserved, nothing deleted.
- **Concurrent reconciliation:** the same-day Master session (MC-01/02 reports, probe endpoints, Go/rtkrcv fixes, `infrastructure/deployment/`, Contabo runbook) was preserved untouched except the single Compose fix below. No protected records (raw data, Phase 14D/E, manuscripts, registers) altered; `.env` never read.
- **Compose regression — root cause & fix:** worktree `compose.yml` had gained `api.depends_on: service_healthy` (postgres/nats/redis/ingestor) directly contradicting its own *"never requires these services"* comment and breaking the Phase 02B-verified api+web-alone topology. **Removed the block** (probe URLs retained, fail-closed); verified `compose config --quiet` exit 0, rendered `api.depends_on=None`.
- **Documented, not hidden:** staging `!override []` ports ineffective on Compose v2.5.0; staging Redis `--requirepass` vs unauthenticated healthcheck; `.env.*` swallowing `.env.deploy.example` — all assigned to WS2 with evidence.
- **Baseline frozen:** working (asset API, web, Go health, loopback scripts, offline science) vs broken/disconnected (manager attachment, Go client start, DB/NATS/Redis app wiring, correction-service packaging); test baseline [P] pending WS2 reproduction; security 14 findings/13 OPEN at that time.

## WS2 — Application Stabilisation

**Objective:** reproducible API/frontend/Compose runtime; fresh test reproduction incl. flaky-test investigation.

- **API build was actually broken (found by reproduction):** unpinned `hatchling` build backend collapsed (`ResolutionImpossible` via trove-classifiers) as upstream drifted. Fixed: pinned `hatchling==1.28.0` + `--no-build-isolation` (`apps/api/Dockerfile`). All base images digest-pinned (python/node/golang/alpine + postgis/nats/redis/nginx). Scanner unavailable locally → SEC-10 stays OPEN (deferred WS6).
- **Frontend:** Dockerfile now declares `ARG NEXT_PUBLIC_NLGCP_API_URL` (staging arg was silently ignored). Lint/typecheck clean, Vitest **68/68**, Docker prod build PASS (25 routes).
- **Staging override fixed structurally:** `!override []` proved ineffective on Compose v2.5.0 (all variants tested) → `compose.deploy.yml` rewritten **standalone** (only NGINX publishes, loopback-default; required secrets; authenticated Redis healthcheck). Render + live verification.
- **Runtime matrix:** minimal api+web healthy without dependencies (24/24 GETs 200 at that stage, unknown station 404); full-stack probes CONNECTED (postgres driver-unavailable honestly); ingestor `/ready` 503-when-disabled confirmed live; headless-Chromium dashboard DOM with live stations/safety banner; restart recovers, kill stays 137 (`restart: no`), manual up recovers. Staging stack verified via NGINX loopback then torn down (one transient npm failure, retry passed — documented).
- **Tests (fresh):** full Python 959 passed/1 skipped, API 51, **rtkrcv soak 10/10** (PTY fix holds), Go vet/test/gofmt clean, CTest 1/1, Ruff/mypy(313) clean. Opt-in container test needed path-count + leak-guard updates (see WS3 for final 30/31 counts evolution).

## WS3 — Backend Integration

**Objective:** attach replay/processing/caster through a supervised lifecycle; recorded-stream milestone before any live source.

- **Initial defect:** deployed API attached *nothing* (`main.py` never assigned managers; assignments existed only in scripts/tests) — container always reported `NOT_ATTACHED`.
- **Implementation:** new `apps/api/src/nlgcp_api/runtime.py` (`RuntimeSupervisor`): lifespan attach of `BoundedEventBus` + loopback caster (ephemeral port/credentials) + `HistoricalReplayOrchestrator`; `GnssProcessingManager` attached only when `rnx2rtkp` present, else honest DEGRADED. Idempotent detach. API image extended with the correction-service closure (+ `numpy==2.5.3`, found missing in-container) via pyproject/Dockerfile/`.dockerignore`; host editable `.pth` repaired. Control POSTs (`/replay/{start,pause,resume,stop}`, `/processing/run`) gated: **disabled by default**, bearer token (constant-time) required when enabled → tested 403/401/409 matrix. `GET /runtime/status` added. Mission Control replay panel shows live runtime state (no browser token, no fake buttons).
- **Infrastructure decisions recorded:** PostgreSQL **deferred** (asset catalogue remains single truth; DB probe-only), NATS JetStream **deferred** (in-process `BoundedEventBus` is the actual bus), Redis **no consumer** (probe-only). Job state = live snapshots + on-disk manifests.
- **Verification:** API tests 57 passed (new `test_runtime_control.py`). **Container E2E:** attached (processing DEGRADED — no RTKLIB binary in slim image), 401 unauthenticated, token start → COMPLETED **31/31 frames, CRC 0**, pause/resume/stop cycle correct. **Host E2E:** runtime AVAILABLE, gated processing run → `CORRECTION_GENERATION_COMPLETED` with manifest + 16-frame RTCM bundle.

## WS4 — GNSS Ingestion

**Objective:** wire the Go ingestor (recorded first); epoch sync; station monitoring; live only if authorised (it is not).

- **Go session wiring (the core gap):** `main.go` previously hosted only the health boundary and never started the NTRIP client library. New `internal/ntrip/session.go` `SessionRunner`: **recorded mode** (`.rtcm3` file through the existing framer, optional pacing) and **live mode** (dial/TLS options, handshake validation, idle-stall detection, bounded reconnect, terminal auth/not-found never reconnects, context-cancel shutdown). Config gains recorded-mode validation (host requirements skipped, common checks retained); health `/status` gains an `ingestion` metrics block; compose pass-through env added.
- **Epoch synchronisation + monitoring (Python):** new `epoch_sync.py` — per-station monotonic tracking with explicit ACCEPTED/DUPLICATE/OUT_OF_ORDER/GAP/CLOCK_DISCONTINUITY events, missing-epoch accounting, completeness; `common_epochs` intersection (never invented); `StationMonitor` connected-vs-usable freshness semantics, constellation `UNKNOWN` honesty.
- **Verification:** Go vet/test PASS incl. 3 new session tests (recorded counting, live fake-caster, terminal-auth single-attempt — one initial failure was a test type bug, fixed properly); Python sync tests 3 passed, Ruff/mypy clean. **Live binary E2E** on authentic 2024 PHRI recording: `COMPLETED, 31/31 CRC-ok {1005:1, 1074:30}`, `/ready` 200, SIGTERM exit 0. **No live source contacted** — mechanism ready, authorisation absent.

## WS5 — Network RTK Engine

**Objective:** convert offline algorithms into a rover-aware streaming service without rewriting the science or promoting unvalidated models.

- **Delivered (`network_engine.py`, algorithms untouched):** rover intake (direct + checksum-validated NMEA GGA; bad fix/checksum rejected, no stale fallback), usable-station selection via WS4 monitor, shared-ENU convex-hull containment, fail-closed decisions — `GEOMETRY_ONLY` lock by default, `FIXED_VRS_EXPERIMENTAL` only with explicit opt-in, single-base as *candidate decision only*. Streaming batches re-decide per batch: freshness gate (stale → nothing generated), station loss → blocked events. Provider protocol wraps validated synthesis; `ArchivedFixedVrsProvider` (2011-12-05 quad, cached IAR field) encodes **only** on `FIXED_VRS_SYNTHESIZED`.
- **Supervised wiring:** runtime attaches engine (13 truth-ready catalogue stations); `GET /network/status`; C++ `services/nrtk-engine` remains an honest STUB (Python layer chosen deliberately — no fake C++ engine built).
- **Validation (no new accuracy claims):** decision tests on verified B-04 geometry (interior OSGF eligible-with-opt-in / locked by default; exterior blocked; GGA flow; stale/station-loss gates) — 8 tests PASS. Archived provider on real data at small windows correctly returned `FLOAT_ONLY_NETWORK_UNFIXED`, frames=0 — fail-closed pass-through verified. Full-window FIX evidence remains the Fixed-VRS sprint/Phase 14E at original scope. Short-baseline/multi-day/field validation explicitly unresolved (no datasets invented).
- **Gates:** Ruff clean, strict mypy clean; API suite 65 passed at WS5 close. FKP/MAC: no code path, documented unsupported.

## WS6 — Distribution and Security

**Objective:** secure authenticated delivery; evidence-based register disposition; interop testing. No deployment.

- **TLS:** caster TLS termination (≥TLS 1.2, cert-pair fail-closed at startup, handshake failures fault-evented, `tls_enabled` in snapshot) + Python client TLS (verified-by-default, CA support, explicit-only insecure diagnostic). Plain client to TLS port receives 0 frames (tested). Per-user mountpoint ACLs enforced fail-closed (403).
- **Hashed credentials:** `CredentialStore` rewritten — PBKDF2-HMAC-SHA256 (200k iterations, per-user salt), plaintext never retained, pre-hashed entries accepted, atomic `rotate()`. Config `repr=False` hygiene retained; logger redaction fed from operator config.
- **Tests (8 new, all PASS):** hashing/rotation/pre-hashed; ACL allow/deny; concurrent clients 3/3+3/3; TLS loopback 3/3 + plain-rejected; SEC-03 pre-auth exhaustion 503; SEC-08 sourcetable 401-by-default; SEC-12 malformed recorded. Existing caster/B-08/Day6 suites re-pass (42 combined). Interop loopback scope: RTKLIB str2str/rtkrcv (WS2 soak), Python TLS/plain, concurrent delivery, CRC counters — **WAN unmeasured**; Go-TLS↔Python-TLS E2E not run (recorded limitation).
- **Register (evidence-based):** SEC-03/04/05/07/08/09/12 → **`RESOLVED_VERIFIED`** (code + executed test + residual risk each); SEC-01/02/06/10/11 mitigations updated to current truth, SEC-13 unchanged; SEC-14 unchanged. Now **6 OPEN / 7 RESOLVED / 1 LAB_CONTROL**. Downstream counts propagated (diagnostics `{14, 6}`), tests updated. Deployment still gated: superseding ADR + SEC-01/02/06/10/11/13 closure-or-risk-acceptance + real secrets/certs/host. Nothing was deployed or exposed.

## WS7 — Physical Rover Validation: BLOCKED

- **Verified absence:** no receiver/rover logs in repo or data root; all rover evidence is RTKLIB software-rover vs PRIDE truth (archived scope); Phase 16 Not Started; payloads `BLOCKED_HARDWARE_ACCESS`; catalogue station receivers are third-party station kit, not rover stock; no control occupied, no field directory exists.
- **Delivered readiness package** (`runbooks/PHYSICAL_ROVER_VALIDATION.md`): hardware inventory tied to WS3–WS6 streams (multi-frequency RTCM-MSM/NTRIP/logging/ARP documentation), independent-control procedure (verified catalogues with ARP transfer or new PRIDE PPP-AR occupations; never self-truth), experiment matrix (1–5 / 10–50 / 50–150+ km × static/kinematic × repeats incl. post-sunset), evidence layout with hashing, pre-flight checklist (lab decode test, scorer dry-run on 14D/E files), abort criteria.
- **Exit: NOT MET** — equipment connected ✗, rover corrections ✗, field control ✗, field accuracy ✗ (archived reproducibility stands). Unblock conditions: procured rover+antenna+survey kit, permitted surveyed control, reference-side decision (physical base or explicitly-labelled replay-via-caster), scorer ready, scheduled window. No field result was fabricated.

## Final regression & programme position

- Python full suite: **984 passed, 1 skipped** (298–438 s runs; WS2 959 → WS3–WS6 added 25 tests) · opt-in container contract vs rebuilt image: **1 passed** · Go vet/test PASS · Vitest **68/68** + lint/tsc clean · Ruff clean · strict mypy clean (**320 files**) · C++ CTest 1/1 (honest STUB) · base + staging Compose renders PASS · no leftover containers/ports · `git diff --check` exit 0.
- Success blocks (Master Prompt §16): **A** reliable application ✅ · **B** integrated backend ✅ · **C** functional ingestion (recorded) ✅ · **D** integrated NRTK (decision/streaming layer + reused synthesis) ✅ lab scope · **E** secure distribution (lab scope; register updated) ✅ · **F** physical validation ❌ blocked · **G** Mission Control (truthful runtime/network/security states) ✅.
- **What remains before any staging:** owner commit decision for the entire uncommitted programme; superseding ADR for the loopback boundary; SEC-01/02/06/10/11/13 closure or risk acceptance; RTKLIB-in-container provisioning decision (processing is host-only today); live CORS authorisation (WS4 gate); physical hardware + control (WS7). Until then: **research platform with an integrated, supervised offline/loopback prototype core. Operational approval FORBIDDEN.**
