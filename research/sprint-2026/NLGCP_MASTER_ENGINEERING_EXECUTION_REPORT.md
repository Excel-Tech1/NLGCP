# NLGCP Master Engineering Execution Report (2026-12-12)

One continuous session over the 13-phase programme plus the Mission Control
2.0 redevelopment directive received mid-session. Baseline verified:
branch `phase14/multignss-realtime-ntrip-validation`, HEAD
`8669f2268bf0567f00115d82ffaade1ef0ba3267` (matches the preservation HEAD);
Phase 02A/02B uncommitted work was present and preserved. Final HEAD/branch
unchanged; nothing staged, committed, or pushed. `OPERATIONAL_APPROVED =
FORBIDDEN` throughout.

## 1. Executive summary

The platform advanced from “read-only asset API + disconnected services” to
genuinely integrated (where safe) read-only control plane: live PostgreSQL/
NATS/Redis/ingestor probes, station-health classification, experiment/dataset
catalogues from the B-00 archive, an architecture inventory endpoint, rover
evidence ledger, and a security-findings endpoint — all wired into a
redesigned monochrome Mission Control 2.0 with seven workspaces. Three
pre-existing defects were fixed at root cause (Go ingestor readiness
semantics, the nondeterministic `rtkrcv` loopback test, sourcetable
auth-by-default + error accounting). Scientific boundaries are unchanged:
no operational VRS/NRTK/FKP/MAC, no live CORS, no physical-rover claim, no
public deployment. Contabo staging artefacts are prepared but not deployed.

## 2. Phase completion table

| Phase | Name | Status | Main accomplishment | Outstanding issue |
|---|---|---|---|---|
| 1 | Repository audit & baseline | COMPLETE | Verified HEAD/branch/worktrees; capability inventory in `PHASE_01` + MC-01 audit | None material |
| 2 | Backend & API | COMPLETE | Logging/request-id/security headers/exception handler/CORS config; 9 new GET endpoints (24 total); Query-validated limits | No POST/execution API by design |
| 3 | Database & data | PARTIALLY COMPLETE | Real psycopg probe (SELECT 1 + table counts) verified CONNECTED; migrations reused, no duplicate tables | API catalogue still asset-backed by default; DB is opt-in via `NLGCP_DATABASE_URL` (no psycopg in container image) |
| 4 | GNSS processing | PARTIALLY COMPLETE | Existing RTKLIB/PRIDE/research engines integrated as-is; `nrtk-engine` now reports honest STUB status JSON | Production NRTK engine does not exist; FKP/MAC absent |
| 5 | RTCM & NTRIP | COMPLETE (loopback scope) | Pre-auth semaphore/header deadline verified; sourcetable auth-by-default (SEC-08), sourcetable error accounting (SEC-12); rtkrcv PTY fix makes loopback lifecycle deterministic | No TLS/public caster (by design) |
| 6 | Stations & monitoring | COMPLETE (archive scope) | `/stations/health` + `services/station-monitor/monitor.py`; honest HISTORICAL_ARCHIVE_OFFLINE classification | No live feeds exist to monitor |
| 7 | Mission Control | COMPLETE | MC-2.0 monochrome redesign, 7 workspaces, platform-status/capability panels | Browser screenshot QA not performed |
| 8 | Architecture Explorer | COMPLETE | `/architecture` (20 components + flows) + live probes + flow-chain UI | NATS event bus remains in-process |
| 9 | Historical replay | PARTIALLY COMPLETE | Dataset explorer (replay + raw), config panel, results/logs panels | Execution POST pending backend (read-only API) |
| 10 | Experiment Centre | COMPLETE | `/experiments` (17) + `/datasets` (21) catalogues; Phase 14E panel with limitations | No new experiment execution from UI |
| 11 | Software rover | COMPLETE (software scope) | `/validation/rover/status` ledger; flaky rtkrcv loopback fixed (PTY, 3/3) | Physical validation BLOCKED_HARDWARE_ACCESS |
| 12 | Security | PARTIALLY COMPLETE | SEC-08 default flipped; SEC-12 fixed; API headers; findings endpoint (register untouched); Go readiness semantics | SEC-01/02/06 etc. remain OPEN by record; non-loopback still blocked |
| 13 | Contabo preparation | PARTIALLY COMPLETE | `infrastructure/deployment/` (NGINX, deploy compose override, guarded scripts), `runbooks/CONTABO_DEPLOYMENT.md`; compose configs validated | Not deployed (by instruction); TLS certs/secrets/host absent; ADR still required |

## 3. Major engineering improvements

- **API:** structured request logging + `X-Request-Id`, security headers,
  generic 500 handler (no path/DSN leakage), env-driven CORS origins and
  dependency URLs (credentials never returned; tested).
- **Infrastructure probes:** PostgreSQL (TCP + optional psycopg session),
  NATS wire INFO handshake, Redis PING, ingestor `/health` — verified
  CONNECTED against live Compose services this session.
- **Go ingestor:** `/ready` now returns 503 `NOT_READY` when ingestion is
  disabled (was misleadingly READY); tests updated.
- **rtkrcv determinism:** root-caused to missing controlling TTY
  (`console device open error: /dev/tty`); fixed with a PTY spawn in
  `realtime_streaming.py` plus bounded polling — 3/3 consecutive passes.
- **Caster:** `allow_unauthenticated_sourcetable` now defaults to `False`;
  `fetch_sourcetable()` records malformed-response errors (SEC-12).
- **Station monitor:** standalone classifier script + API endpoint sharing
  the same honest classification.
- **Frontend:** monochrome token system, Source/IBM Plex stacks, 7-workspace
  nav with legacy-route mapping, lazy `useEndpoint` hook, two new
  workspaces (Infrastructure, Security), Phase 14E finally wired into UI.

## 4. Integration results

Now genuinely communicating: Mission Control ↔ FastAPI (19+ endpoints);
API ↔ PostgreSQL/NATS/Redis/ingestor (probes); API ↔ B-00 archive assets
(experiments/datasets/security register, packaged into the container);
Go ingestor health boundary ↔ Compose healthchecks; correction-service
loopback caster ↔ RTKLIB `str2str`/`rtkrcv` (deterministic now).
Still disconnected by design/evidence: live CORS ingestion (no authorised
credentials), NATS as application bus (in-process `BoundedEventBus` +
contracts/probe only), Redis consumer (none), production NRTK engine
(C++ shell), Customer Portal backend (prototype).

## 5. GNSS scientific validation

No new scientific claims. The rover ledger restates archived Phase 14D/14E
evidence (56 full-day runs, 24,750 guard-accepted FIX epochs, 0 escapes,
Phase 14D parity 2.52/5.31 mm) labelled research-only. Operational VRS
remains `VRS_GEOMETRY_ONLY`; atmospheric operational default `BEST = ZERO`;
FKP/MAC not implemented. Synthetic fixtures remain labelled test data.

## 6. Security

Fixed in code: SEC-08 (auth-by-default sourcetable), SEC-12 (error
accounting), plus API response headers and Go readiness semantics.
Verified already-implemented in code (register **not** modified this
session, per MC directive): SEC-03 pre-auth semaphore, SEC-04 source
semaphore + mount lock, SEC-05 Go timeouts, SEC-07 header deadline,
SEC-09 `repr=False`. Remaining OPEN by record: SEC-01 (no TLS), SEC-02
(no hashed/rotating credentials, API has no auth), SEC-06 (base compose
`CHANGE_ME` default — deploy override requires secrets), SEC-10 (no image
scanner/digest pinning), SEC-11 partially (fault events exist on covered
paths), SEC-13 (drop-vs-evict). Register stands at 14 findings, 13 OPEN,
SEC-14 `VERIFIED_LAB_CONTROL`; non-loopback deployment remains blocked.

## 7. Testing (actually executed)

- Full Python suite (`RTKLIB_SOURCE`): **958 passed, 1 skipped, 1 failed**
  in 442 s — the one failure was the intentional 15→24 OpenAPI path-count
  contract, updated and re-passing (15/15 in the API test files).
- Ruff: clean repo-wide. Strict mypy: clean (313 files).
- Frontend: Vitest **13 files / 68 tests PASS**; ESLint clean; `tsc` clean;
  Next.js build PASS (25 routes); standalone SSR smoke 200 on all workspace
  routes; live API smoke on new endpoints.
- Go: `go test ./...` PASS (incl. updated readiness test). C++:
  `nrtk-engine --status` honest JSON; CTest 1/1 PASS.
- Live probes: PostgreSQL/NATS/Redis `CONNECTED` (containers started
  loopback for the probe, stopped afterwards; volumes untouched).
- Compose: base + deploy override `config --quiet` PASS; deploy script
  refuses without confirmation/secrets (rc=2 verified).

## 8. Deployment readiness

Prepared: NGINX same-origin proxy (TLS-ready, commented), staging compose
override (required secrets, unpublished data services, read-only API,
memory limit, log rotation), `.env.deploy.example`, guarded
deploy/backup/restore/rollback scripts, `runbooks/CONTABO_DEPLOYMENT.md`.
Remaining before any private deployment: superseding ADR + SEC-01/02/06
remediation, TLS certificates, real secrets, host provisioning, firewall
rules. Nothing was deployed; no DNS; no public exposure.

## 9. Outstanding work (priority order)

1. ADR + security remediation required for any non-loopback staging.
2. Execution POST API if UI-driven replay jobs are ever authorised
   (currently read-only by design).
3. psycopg in API image (or accept TCP-only probe) if DB-backed catalogue
   becomes the default; NATS JetStream publishing from the event bus.
4. Live CORS credentials + ingestion loop in the Go ingestor.
5. Image digest pinning + vulnerability scanning (SEC-10).
6. Browser visual QA of MC-2.0; bundled font files if licensed copies
   become available.
7. Physical rover field validation (Phase 16) — hardware blocked.

## 10. Git and preservation

Initial HEAD = final HEAD = `8669f2268bf0567f00115d82ffaade1ef0ba3267`;
branch unchanged. No staging/commit/push/reset/clean/stash/rebase; no
protected refs, Phase 14D/E records, manuscripts, security register, raw
data, or `.env` modified/read for secrets. The pre-existing uncommitted
Phase 02A/02B work and untracked artifacts were preserved. Temporary
PostgreSQL/NATS/Redis containers started for probe verification were
stopped again; their volumes were not deleted.

## 11. Overall platform assessment

- Software implementation maturity: **Moderate–High** for the research/control-plane scope (tested, typed, linted); low for operational correction delivery (absent by design).
- Integration maturity: **Moderate** — control plane genuinely integrated read-only; data plane loopback-proven; live plane absent.
- Scientific validation maturity: **Moderate for archived single/multi-GNSS research** (independently audited Phase 14D/E); **none** for operational VRS/NRTK accuracy.
- Security maturity: **Lab-strong, deployment-weak** — loopback invariants verified; TLS/auth/secrets for non-loopback absent (13 OPEN findings).
- Deployment readiness: **Private-staging preparation complete; deployment NOT authorised or executed.**
- Operational readiness: **None — `OPERATIONAL_APPROVED = FORBIDDEN`.**

See also `MC_01_MISSION_CONTROL_AUDIT.md` and
`MC_02_MISSION_CONTROL_REDEVELOPMENT_REPORT.md` in this directory.
