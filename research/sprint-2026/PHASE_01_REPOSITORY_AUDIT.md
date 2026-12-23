# Phase 01 — Repository and Runtime Audit

**Date:** 2026-12-11  
**Repository:** `/home/excellence/NLGCP`  
**Branch:** `phase14/multignss-realtime-ntrip-validation`  
**Audited HEAD:** `8669f2268bf0567f00115d82ffaade1ef0ba3267`  
**Upstream:** `origin/phase14/multignss-realtime-ntrip-validation`  
**Divergence:** `0` behind / `6` ahead; **not pushed**  
**Audit mode:** Read-only repository, runtime, container, and test inspection  
**Overall result:** `AUDIT COMPLETE — NOT READY FOR CONTABO OR OPERATIONAL DEPLOYMENT`  
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`

---

## 1. Executive Summary

1. The repository contains substantial offline GNSS research code, a loopback-only NTRIP/RTCM lab, a read-only FastAPI control plane, a Next.js Operations Centre, and a Customer Portal frontend prototype. It is not a deployable operational system.
2. The FastAPI application runs correctly from source and exposes 15 OpenAPI paths: 14 read-only `/api/v1` routes plus `/health`. All are GET-only, unauthenticated, and independent of database, NATS, Redis, or live ingestion.
3. The API Docker image builds successfully but fails at startup with `ModuleNotFoundError: No module named 'nlgcp_rtcm_generation'`. The wheel installed into the image contains only `nlgcp_api`; the required research package and the repository-relative CSV/security assets are absent. The Compose `api` service is therefore not deployable.
4. The Go `gnss-ingestor` image builds and runs, but the process hosts only the HTTP health boundary. It does not connect to an NTRIP stream or publish to NATS. `/ready` returns HTTP `200` with `status: READY` even while `configured_stream: false` and `stream_state: DISCONNECTED`.
5. The correction service implements a functional loopback-only (`127.0.0.1`) NTRIP caster/client and RTCM research pipeline. It is not containerized, has no production TLS/auth/RBAC, and remains blocked for non-loopback use.
6. The Operations Centre web integration is real-API-backed but read-only. It omits `/api/v1/validation/phase14e/status` and defaults to `http://127.0.0.1:8000`; the web container bakes this fallback because no `NEXT_PUBLIC_NLGCP_API_URL` is supplied by Compose. The Customer Portal is a local demo without backend, authentication, persistence, payments, or NTRIP provisioning.
7. Security remains blocked. The machine-readable register contains 14 findings: 13 `OPEN` and 1 `VERIFIED_LAB_CONTROL`, comprising 2 CRITICAL, 4 HIGH, 4 MEDIUM, 3 LOW, and 1 INFORMATIONAL. Live external CORS and physical rover hardware are unavailable.
8. Code-quality gates are generally green: Ruff clean, strict mypy clean on 307 source files, Go formatting/vet/tests pass, CTest passes, and the frontend previously passed 12 test files / 66 tests plus lint/typecheck. The Python suite is not currently stable: the full run exceeded the 420-second tool timeout after 894/945 passes, and the remaining subset produced one failure in `test_str2str_and_rtkrcv_loopback_when_binaries_available`; isolated reruns produced one pass and three failures. The project status claim of `945/945` is not reproducible under current environment/load.
9. Contabo deployment is not ready. There are no infrastructure definitions beyond README placeholders, no reverse proxy/TLS/secrets/backup/monitoring deployment, no API container runtime, no live ingestion, no database/NATS/Redis integration, and no superseding ADR lifting the loopback-only boundary.
10. Phase 02 should be a deployment-hardening and reproducibility phase, not a public/live-service launch. The immediate P0 is a self-contained, smoke-tested API container and a reproducible container gate in CI.

---

## 2. Verified Repository State

### 2.1 Git State

| Check | Observed | Result |
|---|---|---|
| Branch | `phase14/multignss-realtime-ntrip-validation` | PASS |
| HEAD | `8669f2268bf0567f00115d82ffaade1ef0ba3267` | PASS |
| Upstream | `origin/phase14/multignss-realtime-ntrip-validation` | PASS |
| Divergence | `0` behind / `6` ahead | NOT PUSHED |
| In-progress Git operation | None | PASS |
| Stashes | None | PASS |
| Modified tracked files | None | PASS |
| Staged changes | None | PASS |
| `git diff --check` | Exit `0` | PASS |

The six commits above the previous baseline are:

1. `5045afb` `docs(audit): add Phase 00 Git preservation audit`
2. `300c7d8` `docs(reports): add 2026 technical development report, appendices, diagrams, and update records`
3. `9b9b61f` `docs(publications): add shared evidence and governance foundation`
4. `b431d83` `docs(publications): add Publication 1 architecture manuscript and evidence package`
5. `de4934b` `docs(publications): add Publication 2 experimental manuscript and evidence package`
6. `8669f22` `docs: record Workstream B publication suite in handoff, status, and evidence index`

### 2.2 Worktree and Preserved Artifacts

Before this report, the untracked entries were:

- `docs/reports/.~lock.NLGCP_Technical_Development_and_Implementation_Report_2026.docx#`
- `research/publications/publication-01-architecture/.~lock.manuscript.docx#`
- `research/sprint-2026/PHASE_00C_GIT_PRESERVATION_REPORT.md`
- `rtkrcv.nav` (`260 B`, ASCII starting `IONUTC,...`, timestamp `2026-12-10 11:59:51 +0100`, not ignored)

These were preserved and not modified. The two lock files appear stale but were not deleted. The `rtkrcv.nav` file appears to be an RTKLIB test artifact and is not to be silently removed during audit work.

This report is the only new deliverable added by the audit.

### 2.3 Toolchain Observed

| Tool | Observed version/state |
|---|---|
| Python | `3.12.3` in repository `.venv` |
| FastAPI (local venv) | `0.141.1` |
| FastAPI (API image build) | `0.167.0` |
| Node.js | `20.20.2` |
| npm | `10.8.2` |
| Go | `1.25.6` |
| CMake | `3.28.3` |
| GCC | `13.3.0` |
| Docker | `29.4.3` |
| Docker Compose | `2.5.0` |
| RTKLIB source | `/home/excellence/RTKLIB` |
| gLAB | `/opt/gLAB` |
| External data root | `/home/excellence/nlgcp-data` |
| `.env` | `265 B`, ignored, not read or printed |

### 2.4 Phase 00C Preservation

The preceding Phase 00C report records:

- `78` intended paths across six commits: `75` added, `3` modified.
- `20` binary files totaling `13,159,698 B`.
- No lock file, `.env`, secret, private key, or raw GNSS dataset committed.
- No Phase 14E path changed.
- Protected local and remote refs unchanged.
- The active branch advanced from `a7330a2` to `8669f22`.

---

## 3. Architecture Inventory

### 3.1 Documented Architecture

The authoritative baseline is `docs/technical-baseline/v1.0/`, dated 2026-08-21. It contains 24 design documents, 12 accepted ADRs, diagrams, schemas, and runbooks. It defines:

- NIGNET-anchored, source-independent station ingestion.
- Local/regional NRTK/VRS service cells.
- RTKLIB/custom C/C++ real-time GNSS core.
- PRIDE PPP-AR independent offline validation.
- Go ingestion, NATS JetStream, PostgreSQL/PostGIS, Redis, and S3/MinIO.
- FastAPI control plane and Next.js/TypeScript/MapLibre frontend.
- RTCM/NTRIP correction delivery separate from the web/API control plane.
- Docker Compose for research/pilot; Kubernetes only at justified production scale.

`docs/project/SYSTEM_ARCHITECTURE.md` describes four planes:

1. Immutable data and provenance plane.
2. Offline scientific research and validation plane.
3. Ingestion, encoding, and loopback distribution plane.
4. Control plane (`apps/api`, `apps/web`, `compose.yml`).

### 3.2 Repository Component Map

| Area | Path | Observed role |
|---|---|---|
| Control-plane API | `apps/api` | FastAPI read-only routes and station metadata code |
| Operations/Customer UI | `apps/web` | Next.js 16.3.2, React 19.2.8 |
| Correction service | `services/correction-service` | Loopback NTRIP caster/client, RTCM validation, replay, processing |
| Ingestion | `services/gnss-ingestor` | Go HTTP health boundary and NTRIP/NATS configuration package |
| NRTK engine | `services/nrtk-engine` | C++ Phase 1 shell |
| Station monitor | `services/station-monitor` | README placeholder only |
| Research modules | `research/*` | Offline GNSS QC, RTK, atmospheric, VRS, decision, replay, archive, benchmarks |
| Database | `database/` | Alembic migrations and PostGIS bootstrap |
| Infrastructure | `infrastructure/` | README only; `compose`, `docker`, `monitoring` directories contain no implementation files |
| Shared package | `packages/shared` | README only |
| Data directories | `data/`, `storage/` | Empty placeholders, not scientific data |
| External archive | `/home/excellence/nlgcp-data` | Required scientific data root; not in repository |
| Top-level deployment | `compose.yml` | Six services: PostgreSQL, NATS, Redis, API, ingestor, web |
| CI | `.github/workflows/ci.yml` | Python, Go, C++, web, Compose-config jobs |
| Security CI | `.github/workflows/security.yml` | Dependency review and CodeQL |

### 3.3 API Surface

Source: `apps/api/src/nlgcp_api/v1_router.py` and `apps/api/src/nlgcp_api/main.py`.

| Method | Path | Read-only behavior |
|---|---|---|
| GET | `/health` | Process liveness |
| GET | `/api/v1/health/summary` | Aggregated process health; dependency status defaults `UNKNOWN` |
| GET | `/api/v1/stations` | Historical station catalogue from CSV |
| GET | `/api/v1/stations/{station_id}` | Single station record |
| GET | `/api/v1/correction/engine/status` | Engine status and scientific gates |
| GET | `/api/v1/correction/rtcm/stats` | RTCM message-family registry |
| GET | `/api/v1/caster/status` | Optional attached caster status |
| GET | `/api/v1/caster/clients` | Optional attached caster clients |
| GET | `/api/v1/caster/mountpoints` | Optional attached caster mountpoints |
| GET | `/api/v1/diagnostics` | Diagnostics summary |
| GET | `/api/v1/diagnostics/errors` | Bounded error list |
| GET | `/api/v1/readiness/scientific` | Scientific/operational gates |
| GET | `/api/v1/replay/status` | Historical replay status |
| GET | `/api/v1/processing/status` | GNSS processing status |
| GET | `/api/v1/validation/phase14e/status` | Phase 14E validation summary |

Observed behavior:

- `app.openapi()["paths"]` = 15.
- `v1_router.routes` = 14.
- FastAPI `0.141.1` wraps the included router in an `_IncludedRouter`; `app.routes` alone shows only six entries and is not a reliable route count.
- All tested `GET` endpoints returned `200`; unknown station returned `404`; `POST` to read-only endpoints returned `405`.
- There is no authentication, `response_model`, lifespan, database session, NATS client, Redis client, or live ingestion attachment.
- `database_status`, `nats_status`, and `ingestor_status` default to `UNKNOWN`.
- CORS allows only loopback origins `127.0.0.1:3000`, `localhost:3000`, `127.0.0.1:13000`, and `localhost:13000`, with `GET` and `Accept` only.
- The `settings.data_root` and `resolve_data_root()` fail-closed helper exist, but the route handlers do not call `resolve_data_root()`; the mounted Compose data root is not an enforced runtime dependency of the API.

### 3.4 Frontend Surface

Source: `apps/web/app/**/page.tsx`.

- 20 page routes.
- 9 Operations routes: `/`, `/dashboard`, `/dashboard/administration`, `/dashboard/corrections`, `/dashboard/diagnostics`, `/dashboard/network`, `/dashboard/ntrip`, `/dashboard/rtcm`, `/dashboard/stations`.
- 11 Customer/auth routes: `/login`, `/register`, `/forgot-password`, `/portal`, `/portal/corrections`, `/portal/devices`, `/portal/ntrip`, `/portal/settings`, `/portal/subscriptions`, `/portal/support`, `/portal/usage`.
- 50 components and 9 library files.
- 12 Vitest test files.
- `next.config.ts` uses `output: "standalone"`.
- Operations UI consumes 14 API endpoints including `/health`; it does not consume `/api/v1/validation/phase14e/status`.
- The API client falls back to `http://127.0.0.1:8000` when `NEXT_PUBLIC_NLGCP_API_URL` is absent.
- The Customer Portal uses local typed demo state and has no backend, auth, session, payment, entitlement, or NTRIP provisioning.

### 3.5 Database and Event Boundaries

Alembic chain:

```text
8a8bd64d3102 (baseline, no schema)
  -> 45cf4a80f5ae (Phase 2 station registry)
  -> 5d50ff0e583d (provider metadata provenance)
  -> 9c4a7e2f1b08 (B-08 runtime control-plane tables)
```

- `database/migrations/001_enable_postgis.sql` enables PostGIS.
- `apps/api/src/nlgcp_api/station_metadata/repository.py` contains a psycopg-backed repository and transactional import logic.
- The repository is tested but is not called by the API runtime.
- `services/correction-service/src/nlgcp_correction_service/events.py` defines `nlgcp.events.v1`, a bounded in-process event bus, and a NATS loopback probe/config.
- No live NATS or Redis connection is established by the API or Go ingestor in the audited runtime.
- Compose starts NATS and Redis, but the API does not receive their URLs and the Go ingestor receives an empty `NLGCP_NATS_URL`.

### 3.6 Compose Topology

`docker compose config --services` reports:

```text
api
gnss-ingestor
nats
postgres
redis
web
```

Observed state before/during audit:

- Containers present: `nlgcp-postgres-1`, `nlgcp-redis-1`, `nlgcp-nats-1`, all `Exited (0)` approximately 13 days earlier.
- No API, web, or ingestor container was present.
- No host ports `8000`, `3000`, `15432`, `4222`, `8222`, `16379`, or `8081` were listening.
- All published ports bind `127.0.0.1`.
- PostgreSQL defaults to `${POSTGRES_PASSWORD:-CHANGE_ME}`.
- NATS and Redis have no authentication or TLS configuration.
- The API service receives only `NLGCP_DATA_ROOT=/data/nlgcp` and read-only data bind mounts.
- The web service receives no API base URL.
- The ingestor service receives NTRIP/NATS environment variables, but host, mountpoint, username, and NATS URL are empty by default.

---

## 4. Component Maturity Matrix

Classification key: `IMPLEMENTED`, `PARTIALLY IMPLEMENTED`, `STUB`, `NOT IMPLEMENTED`, `BLOCKED`, `NEEDS VALIDATION`.

| Component | Evidence | Classification | Operational note |
|---|---|---|---|
| Offline GNSS QC | `research/gnss_qc`, tests, Phase 4 reports | `IMPLEMENTED` | Research-calibrated; not operational |
| Single-base RTK | `research/single_base_rtk`, Phase 3 reports | `IMPLEMENTED` | Authentic offline FLOAT/DGPS; no genuine operational RTK FIX claim |
| Offline network RTK | `research/network_rtk`, Phase 5 reports | `PARTIALLY IMPLEMENTED` | Representative pilot only; nearest single reference won |
| Atmospheric/spatial model | `research/atmospheric_spatial_model` | `IMPLEMENTED` | Research; operational best model is `ZERO` |
| VRS generation | `research/vrs_generator`, fixed-VRS research | `PARTIALLY IMPLEMENTED` | Geometry-only/experimental; low FIX availability; not operational |
| Hybrid decision engine | `research/hybrid_decision_engine` | `IMPLEMENTED` | Fail-closed research routing |
| RTCM replay | `research/rtcm_replay`, historical replay | `IMPLEMENTED` | Historical/research replay, not live CORS |
| NTRIP ingestion | `research/ntrip_ingestion` | `PARTIALLY IMPLEMENTED` | Stage A recorded/loopback works; external live access blocked |
| RTCM generation | `research/rtcm_generation` | `IMPLEMENTED` | Synthetic and authentic research validation; registry still `SYNTHETICALLY_VALIDATED` for core families |
| Research archive | `research/research_archive` | `IMPLEMENTED` | Read-only verification and provenance |
| Rover benchmark | `research/rover_benchmark` | `IMPLEMENTED` | Offline benchmark; no field validation |
| Scientific expansion / southern audit | `research/scientific_expansion`, `research/southern_network_audit` | `IMPLEMENTED` | Research evidence only |
| Correction service | `services/correction-service` | `PARTIALLY IMPLEMENTED` | Loopback caster/client and RTCM pipeline; no TLS/production auth/container |
| GNSS ingestor | `services/gnss-ingestor` | `PARTIALLY IMPLEMENTED` | HTTP health boundary only; no stream ingestion loop; container works |
| NRTK engine | `services/nrtk-engine` | `STUB` | 17 source lines; prints “Phase 1 foundation only” |
| Station monitor | `services/station-monitor` | `NOT IMPLEMENTED` | README placeholder only |
| FastAPI application | `apps/api` | `PARTIALLY IMPLEMENTED` | Read-only source runtime works; container runtime `BLOCKED` |
| API container | `apps/api/Dockerfile`, image test | `BLOCKED` | Builds; crashes on missing `nlgcp_rtcm_generation`; assets absent |
| Go ingestor container | `services/gnss-ingestor/Dockerfile` | `IMPLEMENTED` | Builds and serves health endpoints; ingestion disabled |
| Operations Centre | `apps/web` ops routes | `PARTIALLY IMPLEMENTED` | Real read-only API integration; no auth/TLS |
| Customer Portal | `apps/web/(customer)` | `PARTIALLY IMPLEMENTED` | Frontend demo only; no backend/auth/payment/NTRIP |
| PostgreSQL/PostGIS schema | `database/` | `PARTIALLY IMPLEMENTED` | Migrations exist; no runtime API wiring |
| NATS JetStream | `events.py`, Compose | `PARTIALLY IMPLEMENTED` | Contracts/probe/Compose only; no live service connection |
| Redis | Compose | `PARTIALLY IMPLEMENTED` | Container specification only; no application integration |
| `packages/shared` | README | `NOT IMPLEMENTED` | Placeholder |
| `infrastructure/` | README-only | `NOT IMPLEMENTED` | No reverse proxy, TLS, secrets, backup, or monitoring definitions |
| Deployment topology | `compose.yml` | `BLOCKED` | Local loopback lab only; API broken; no production controls |
| Security | Register and docs | `BLOCKED` | 13 open findings; no non-loopback approval |
| Field validation | `docs/operations/FIELD_VALIDATION_STATUS.md` | `NOT IMPLEMENTED` | Phase 16 not started; hardware blocked |
| Python suite stability | Test run evidence | `NEEDS VALIDATION` | One nondeterministic RTKLIB loopback failure; full run exceeds timeout |

---

## 5. Runtime and Dependency Assessment

### 5.1 Local Python API

Local source execution was verified with:

```bash
PYTHONPATH=apps/api/src:research/rtcm_generation/src \
  .venv/bin/python -m uvicorn nlgcp_api.main:app --host 127.0.0.1 --port 18080
```

Observed:

- `/health` and all 14 `/api/v1` routes responded as expected.
- A nonexistent station returned `404`.
- `POST` requests returned `405`.
- OpenAPI reported 15 paths.
- No absolute filesystem paths, passwords, secrets, or tokens were observed in tested response payloads.
- `replay/status` and `processing/status` correctly classified historical replay and research processing and retained `operational_approved: false`.

Plain `.venv` import behavior:

- `nlgcp_api`, `nlgcp_rtcm_generation`, `nlgcp_gnss_qc`, `nlgcp_vrs`, and `nlgcp_research_archive` imported.
- `nlgcp_correction_service` failed in a plain interpreter because the distribution is not installed; pytest supplies `services/correction-service/src` through `pyproject.toml` `pythonpath`.

### 5.2 API Container

Build evidence:

```bash
docker build -f apps/api/Dockerfile -t nlgcp-api-phase01-audit .
```

Result: build exit `0`; wheel size approximately `34,962 B`.

Runtime evidence:

```text
ModuleNotFoundError: No module named 'nlgcp_rtcm_generation'
  at /usr/local/lib/python3.12/site-packages/nlgcp_api/v1_router.py:23
```

Image inspection confirmed:

- Final `/app` contains only `pyproject.toml`.
- Installed package contains only `nlgcp_api`.
- `nlgcp_rtcm_generation` is absent.
- `docs/research/b04_station_coordinate_catalogue.csv` is absent.
- `docs/research/igs20_2024_station_coordinate_catalogue.csv` is absent.
- `research/archive/validation/security_findings_register.json` is absent.
- `_REPO_ROOT = Path(__file__).resolve().parents[4]` resolves to a container path outside the repository and therefore cannot find those assets even if the import were fixed.

Root causes:

1. `apps/api/Dockerfile` copies only `pyproject.toml` and `apps/api/src`.
2. `.dockerignore` excludes `research`.
3. `pyproject.toml` wheel `packages` lists research and correction-service packages that are absent from the Docker build context. Hatchling silently produced a wheel containing only the packages that existed.
4. `v1_router.py` has a hard runtime import from `nlgcp_rtcm_generation`.
5. `v1_router.py` uses repository-relative asset paths that are not packaged or copied.
6. Dependency ranges are not pinned; the image installed FastAPI `0.167.0` while the local environment used `0.141.1`.

Consequence: `docker compose up -d --build` cannot produce a healthy API, so the web dashboard cannot obtain live control-plane data.

### 5.3 Go Ingestor

Go checks:

- `gofmt -l .`: no output.
- `go vet ./...`: pass.
- `go test ./...`: pass.
- Docker image built successfully.
- Container started and served `/health`, `/live`, `/ready`, and `/status` with HTTP `200`.

Observed runtime behavior with no stream configured:

```json
{
  "configured_stream": false,
  "reason_codes": ["INGESTION_DISABLED_NO_CASTER_CONFIGURED"],
  "status": "READY",
  "stream_state": "DISCONNECTED"
}
```

Interpretation:

- The process is alive and the health boundary is correct as a process-liveness endpoint.
- `/ready` currently returns `READY` for a service that is intentionally not ingesting. This may be acceptable for an optional boundary, but it is operationally misleading if used as an ingestion-readiness gate. It should be clarified or changed before deployment monitoring relies on it.
- `main.go` contains HTTP timeouts (`ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, `IdleTimeout`, `MaxHeaderBytes`), so `SEC-05` in the security register is stale relative to the current source.
- The process does not connect to an NTRIP source or NATS. A configured NATS URL is validated but not used by an ingestion loop.

### 5.4 C++ NRTK Engine

- `cmake -S services/nrtk-engine -B build/nrtk-engine`: pass.
- `cmake --build build/nrtk-engine`: pass.
- `ctest --test-dir build/nrtk-engine`: `1/1` passed.
- The engine is a Phase 1 shell: “Phase 1 foundation only; no GNSS processing is implemented.”

### 5.5 Web Application

- Frontend previously passed 12 Vitest files / 66 tests, ESLint, and TypeScript typecheck.
- `npm run typecheck` rewrites tracked `apps/web/tsconfig.tsbuildinfo`; it was restored to HEAD during the audit.
- The web Docker image built successfully and served `/`, `/portal`, and `/dashboard` with HTTP `200`.
- The built SSR payload includes `OPERATIONAL APPROVAL: FORBIDDEN`.
- The displayed API target remains `127.0.0.1:8000`; no deployment-time API base URL is configured by Compose.
- The `NEXT_PUBLIC_` prefix means the value is baked at build time; runtime container environment changes will not alter the browser bundle.
- The web image omits no required `public/` directory because no `apps/web/public` directory exists.
- No browser-based visual QA or mobile viewport verification was performed in this audit.

### 5.6 Docker Compose

The Compose file is a local loopback lab definition, not a deployment definition:

- All host bindings are `127.0.0.1`.
- PostgreSQL uses a default `CHANGE_ME` password.
- NATS and Redis are unauthenticated.
- No TLS termination or reverse proxy.
- No secrets management.
- No health dependency ordering; `depends_on` is absent.
- The API receives no database, NATS, or Redis URL.
- The web receives no API URL.
- The ingestor is configured with empty source/NATS values.
- The correction service is not in Compose.
- The `api` healthcheck would fail because the container crashes on import.
- No monitoring stack exists under `infrastructure/monitoring`.

### 5.7 Database, NATS, and Redis Integration

- Database migrations are present and form a valid chain, but no application process opens a PostgreSQL connection by default.
- The station metadata repository is tested in isolation.
- The API does not call the repository.
- The event bus is in-process by default.
- The NATS probe is read-only and optional.
- Redis has no application client wiring.
- The Compose data containers are currently stopped.

### 5.8 External Scientific Dependencies

- RTKLIB source: `/home/excellence/RTKLIB`.
- gLAB: `/opt/gLAB`.
- PRIDE PPP-AR: external; not invoked in this audit.
- Scientific data root: `/home/excellence/nlgcp-data`; raw data is external and immutable.
- RTKLIB-dependent tests require `RTKLIB_SOURCE` to avoid skips.
- The repository does not vendor these tools or their data.

### 5.9 Test and Quality Evidence

| Check | Result |
|---|---|
| Ruff `ruff check .` | PASS |
| Strict mypy | PASS, 307 source files |
| Go `gofmt` | PASS |
| Go `go vet` | PASS |
| Go `go test ./...` | PASS |
| CTest | PASS, `1/1` |
| Frontend Vitest | Prior audit: 12 files / 66 tests PASS |
| Frontend ESLint | Prior audit: PASS |
| Frontend TypeScript | Prior audit: PASS; tracked build-info restored |
| API source runtime | PASS, 15 OpenAPI paths |
| API container | FAIL, missing `nlgcp_rtcm_generation` |
| Go ingestor container | PASS, health endpoints |
| Web container | PASS, HTTP 200 on `/`, `/portal`, `/dashboard` |
| Python full suite | Incomplete/timed out; see below |

Python test details:

- `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -q` exceeded the 420-second tool timeout. The log ended after 894 dots with no `F` or `E`; collection was 945 tests in 25.28 seconds.
- The remaining test files were rerun: `52 passed, 1 failed` in 266.25 seconds.
- The failure was `services/correction-service/tests/test_phase14e_multignss_realtime.py::test_str2str_and_rtkrcv_loopback_when_binaries_available`, asserting `base_ntrip_connected is True` but observing `False`.
- The same test was then run in isolation: first run PASS in 13.15 seconds; three subsequent runs FAILED in 7.79–8.03 seconds.
- The implementation sleeps a fixed 2.5 seconds after launching `rtkrcv` and then samples caster state. This is a timing race, not evidence of a deterministic missing production feature.
- Net result: the suite is functionally close to green but is not reproducibly 945/945. `PROJECT_STATUS.md` currently claims `945/945`; that claim should be qualified until the flake is fixed.

No failing test was suppressed, skipped, or marked as passing by this audit.

---

## 6. Existing Functionality Assessment

### 6.1 Functionality That Works

- Offline GNSS quality control, single-base RTK research, network RTK pilots, atmospheric modeling, VRS research, hybrid decision logic, RTCM encoding, replay, and research archive verification.
- Loopback NTRIP v1/v2 caster/client behavior with Basic auth and fail-closed host enforcement.
- RTCM framing and CRC-24Q validation.
- Historical replay and GNSS processing status endpoints as read-only metadata.
- FastAPI source runtime with all read-only routes.
- Operations Centre UI reads the API and displays safety gates.
- Go ingestor health boundary and container.
- Web standalone container and static routes.
- Database migrations and station metadata unit tests.
- CI workflows for Python, Go, C++, web, Compose config, dependency review, and CodeQL.

### 6.2 Functionality That Is Partial

- API is read-only and unauthenticated; it exposes historical/static data but no live control actions.
- Go ingestor has transport/configuration building blocks but no live stream loop.
- NATS/Redis/database integration exists as contracts or Compose services but not as an end-to-end runtime.
- Customer Portal is a UI prototype with local state only.
- Correction service is a lab implementation, not a containerized daemon.
- Web deployment configuration is local-only and lacks an API URL contract.
- Security hardening is incomplete; the register remains authoritative.

### 6.3 Functionality That Is Absent or Blocked

- Live authorized Nigerian CORS ingestion.
- External network deployment, public access, TLS termination, production auth, RBAC, and secret management.
- NRTK/VRS production engine.
- Station monitor.
- Field receiver validation.
- Contabo-ready deployment manifests.
- Service monitoring, backups, HA/DR, and incident operations.
- Reproducible API container.
- A stable full-suite test result under load.

### 6.4 Scientific and Operational Status

- `OPERATIONAL_APPROVED = FORBIDDEN`.
- Phase 14E is closed as `ACCEPTED WITH DOCUMENTED LIMITATIONS`.
- Phase 14F is `PLANNED / NOT STARTED`.
- Live CORS: `BLOCKED_EXTERNAL_ACCESS`.
- Hardware: `BLOCKED_HARDWARE_ACCESS`.
- Core RTCM families remain `SYNTHETICALLY_VALIDATED`.
- No RTK accuracy or live-service claim is made by this audit.
- Synthetic fixtures, where present, remain test-only and are not valid scientific results.

---

## 7. Contabo Readiness Assessment

| Dimension | Verdict | Evidence |
|---|---|---|
| Repository reproducibility | `PARTIAL` | Git state clean; Python dependency ranges unpinned; image installed a different FastAPI version |
| API build | `PASS` | API image builds |
| API start | `BLOCKED` | `ModuleNotFoundError` for `nlgcp_rtcm_generation` |
| API assets | `BLOCKED` | Station CSVs and security register not in image; repository-relative paths invalid |
| Web build | `PASS` | Image builds |
| Web/API connectivity | `BLOCKED` | API container failed; baked fallback `127.0.0.1:8000` is not remote-safe |
| Ingestor build/start | `PASS` | Image serves health; ingestion disabled |
| Live ingestion | `BLOCKED` | No authorized CORS source; no runtime stream loop |
| Database integration | `NOT READY` | Migrations exist; no API connection |
| NATS/Redis integration | `NOT READY` | No live application wiring |
| Security | `BLOCKED` | 13 open findings; no non-loopback approval |
| TLS/auth/secret management | `NOT READY` | Absent |
| Reverse proxy/DNS | `NOT READY` | `infrastructure/` has no implementation |
| Monitoring/backups/HA/DR | `NOT READY` | No monitoring or backup definitions |
| Test gate | `NEEDS VALIDATION` | Flaky RTKLIB loopback test; full suite exceeds timeout |
| Scientific readiness | `BLOCKED` | Live CORS, hardware, and operational VRS remain blocked |

**Contabo deployment decision: DO NOT DEPLOY.** The current repository is suitable for local loopback research and controlled development only. A Contabo deployment would expose a broken API container, an unauthenticated read-only API, an ingestion service that does not ingest, and a web UI configured for a local API. It would also conflict with `DEPLOYMENT_STATUS.md`, which marks non-loopback and public deployment as blocked.

---

## 8. Prioritised Backlog

### P0 — Required Before Any Hosted Environment

| ID | Item | Acceptance evidence |
|---|---|---|
| P0-01 | Make the API image runtime-complete | Image starts, `/health` returns 200, all 15 paths load, and a container smoke test passes |
| P0-02 | Package or copy required API assets | Station catalogues and security register resolve inside the image; station/security counts match source |
| P0-03 | Add container build/run gates to CI | CI builds API, web, and ingestor and checks startup/health; failure blocks merge |
| P0-04 | Define deployment configuration contract | Explicit API base URL, same-origin/reverse-proxy decision, healthchecks, no `CHANGE_ME` defaults |
| P0-05 | Keep non-loopback deployment blocked | No Compose/Contabo deployment until security and ADR prerequisites are satisfied |

### P1 — Required Before Controlled Private Staging

| ID | Item | Acceptance evidence |
|---|---|---|
| P1-01 | Stabilize the RTKLIB `rtkrcv` loopback test | Replace fixed sleep with polling/timeout; repeated runs pass deterministically |
| P1-02 | Fix ingestor readiness semantics | `/ready` reports not-ready when ingestion is intentionally disabled, or document a separate liveness-only contract |
| P1-03 | Wire database, NATS, and Redis or remove unused mounts/claims | Live integration tests or explicit non-goals |
| P1-04 | Resolve web API URL/CORS for remote deployment | Build-time or same-origin configuration proven in a container E2E test |
| P1-05 | Remediate security register findings | SEC-01, SEC-02, SEC-03, SEC-04, SEC-06, SEC-07, SEC-09, SEC-10, and remaining findings closed or risk-accepted |
| P1-06 | Containerize correction service and add production-boundary tests | Non-loopback behavior remains forbidden until approved |
| P1-07 | Reconcile stale documentation | Security status, deployment status, architecture date, root README, and `PROJECT_STATUS` test claims |
| P1-08 | Add reverse proxy, TLS, secrets, backup, and monitoring definitions | Reproducible staging stack with no plaintext defaults |

### P2 — Required Before Operational Pilot

| ID | Item | Acceptance evidence |
|---|---|---|
| P2-01 | Customer Portal backend/auth/session/payment boundaries | Real API and persistence, or explicitly remain a prototype |
| P2-02 | Shared package and infrastructure implementation | Non-placeholder `packages/shared`, `infrastructure/` |
| P2-03 | Pin Python dependencies or provide a lockfile | Reproducible local and container environments |
| P2-04 | Add observability, SLOs, and runbook automation | Metrics, logs, alerts, and tested runbooks |
| P2-05 | Extend frontend coverage to Phase 14E status | UI contract aligned with the API surface |
| P2-06 | Complete browser/mobile visual QA | Documented Chromium/mobile evidence |

### BLOCKED — External or Governance Dependencies

| ID | Item | Blocker |
|---|---|---|
| BLOCKED-01 | Live external CORS ingestion | `BLOCKED_EXTERNAL_ACCESS`; no authorized credentials |
| BLOCKED-02 | Physical rover validation | `BLOCKED_HARDWARE_ACCESS` |
| BLOCKED-03 | Non-loopback deployment | Requires superseding ADR and security remediation |
| BLOCKED-04 | Operational correction service | Scientific and security prerequisites unmet |
| BLOCKED-05 | Phase 16 field validation | Phase 16 not started; prerequisites unmet |

---

## 9. External Dependencies and Blockers

1. **Authorized live Nigerian CORS streams.** No credential-bearing external stream is available or approved. The repository must not fabricate one.
2. **Commercial GNSS rover hardware.** No physical receiver validation has been performed.
3. **RTKLIB.** External source is installed at `/home/excellence/RTKLIB`; tests and scientific runs depend on it.
4. **ESA gLAB.** External installation at `/opt/gLAB`; used for independent RTCM/protocol checks.
5. **PRIDE PPP-AR.** External offline precise processing dependency; not invoked in this audit.
6. **External scientific data root.** `/home/excellence/nlgcp-data` is required and must remain outside Git.
7. **Contabo host, DNS, TLS, and secrets.** Not provisioned; no deployment manifests exist.
8. **Security governance.** A superseding ADR and closure/risk acceptance of the 13 open findings are required before non-loopback deployment.
9. **Scientific prerequisites.** Operational VRS, live corrections, and RTK accuracy claims remain blocked by missing evidence, not by missing UI.

No secret, credential, private key, `.env`, or raw GNSS dataset was read, printed, or committed during this audit.

---

## 10. Recommended Phase 02 Plan

### 10.1 Phase 02 Objective

Make the repository reproducibly deployable to a controlled private environment without weakening the loopback-only scientific and security boundary. Phase 02 must not claim operational RTK accuracy, live CORS service, public availability, or field validation.

### 10.2 Work Packages

1. **Reproducible container baseline**
   - Make the API image self-contained.
   - Package or copy all required CSV/JSON assets.
   - Add container build and startup smoke tests for API, web, and ingestor.
   - Pin dependencies or add a lockfile.

2. **Runtime integration**
   - Wire PostgreSQL/PostGIS station metadata into the read-only API where safe.
   - Decide and document whether NATS/Redis are in Phase 02 scope.
   - Fix ingestor readiness semantics and add a guarded loopback ingestion mode.
   - Add database/event integration tests.

3. **Deployment boundary**
   - Add same-origin reverse proxy/TLS design.
   - Replace `CHANGE_ME` and plaintext defaults.
   - Add explicit API base URL configuration for web.
   - Add secrets, backup, monitoring, and incident runbooks.

4. **Security and governance**
   - Remediate or formally risk-accept open findings.
   - Add container scanning and secret scanning.
   - Record the ADR that would permit a controlled private deployment, if approved.
   - Keep public/production deployment explicitly forbidden.

5. **Test and documentation stabilization**
   - Fix the `rtkrcv` timing race.
   - Make full-suite results reproducible with `RTKLIB_SOURCE`.
   - Update `PROJECT_STATUS.md`, `DEPLOYMENT_STATUS.md`, `SECURITY_STATUS.md`, `SYSTEM_ARCHITECTURE.md`, and root `README.md` to match evidence.

### 10.3 Entry Criteria

- Phase 01 report accepted.
- Working tree and protected refs understood.
- No unauthorized source or data changes.
- Security and scientific blockers acknowledged.

### 10.4 Exit Criteria

- All P0 items complete.
- API/web/ingestor containers build and start reproducibly in CI.
- Container smoke test proves API `/health`, web `/`, and ingestor `/health`.
- No plaintext secret defaults in deployment configuration.
- Full test suite reproducible under the documented environment.
- Controlled-private deployment remains blocked until the security ADR and remediation evidence exist.
- `OPERATIONAL_APPROVED = FORBIDDEN` remains unchanged.

### 10.5 Explicit Non-Goals for Phase 02

- Live external CORS ingestion.
- Public production deployment.
- Operational VRS/NRTK service claims.
- RTK accuracy or field-performance claims.
- Fabricated stations, observations, credentials, or corrections.
- Kubernetes, billing, production authentication, or correction streaming beyond the approved boundary.

---

## Appendix A — Evidence Artifacts

| Evidence | Path |
|---|---|
| Full pytest timeout log | `/tmp/opencode/pytest-phase01-audit.log` |
| Remaining pytest subset | `/tmp/opencode/pytest-tail.log` |
| Isolated native RTKLIB test | `/tmp/opencode/pytest-single-native.log` |
| Repeated RTKLIB loopback failures | `/tmp/opencode/pytest-rtkrcv-loop-1.log` through `-3.log` |
| Ruff log | `/tmp/opencode/ruff-audit.log` |
| mypy log | `/tmp/opencode/mypy-audit.log` |
| Go vet/test logs | `/tmp/opencode/go-vet-audit.log`, `/tmp/opencode/go-test-audit.log` |
| API Docker build | `/tmp/opencode/docker-api-build.log` |
| Web Docker build | `/tmp/opencode/docker-web-build-2.log` |
| Ingestor Docker build | `/tmp/opencode/docker-ingestor-build-2.log` |
| API container failure | Captured in audit shell output; `ModuleNotFoundError: nlgcp_rtcm_generation` |
| Go ingestor runtime | `/tmp/opencode/go-ingestor-audit.log` |

Docker images built for audit only, not committed:

- `nlgcp-api-phase01-audit` — build pass, runtime fail.
- `nlgcp-web-phase01-audit` — build/start pass.
- `nlgcp-ingestor-phase01-audit` — build/start pass.

## Appendix B — Audit Limitations

- The full Python suite was not completed in a single invocation because it exceeded the tool timeout; results were combined from a 894-test partial run and a remaining-file rerun.
- The failing RTKLIB loopback test is nondeterministic; a single green isolated run cannot override repeated failures.
- No browser-based visual, accessibility, or mobile viewport QA was performed.
- No live external CORS, field receiver, or Contabo host was used.
- Docker web/ingestor builds were initially interrupted by audit timeouts and then completed successfully on retry.
- No scientific calculations, raw data, or reference frames were changed.
- The audit did not attempt to fix source or deployment defects; defects are recorded for Phase 02.

## Appendix C — Classification Rules

- `IMPLEMENTED`: The component exists and its stated behavior was exercised by tests or runtime evidence.
- `PARTIALLY IMPLEMENTED`: A meaningful implementation exists, but a required runtime, security, scientific, or deployment boundary is missing.
- `STUB`: Only a placeholder or health shell exists; no claimed core behavior is implemented.
- `NOT IMPLEMENTED`: No implementation exists beyond documentation or a placeholder directory.
- `BLOCKED`: The component cannot be used for the intended deployment or operational purpose because of a concrete technical, security, scientific, or external dependency.
- `NEEDS VALIDATION`: Evidence is insufficient or non-reproducible; a claim cannot be accepted as stable.
