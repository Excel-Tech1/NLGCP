# Phase 02B — Container Runtime Verification

- Date: 2026-12-11
- Repository: `/home/excellence/NLGCP`
- Branch: `phase14/multignss-realtime-ntrip-validation`
- Baseline HEAD: `8669f2268bf0567f00115d82ffaade1ef0ba3267`
- Status: **PHASE 02B COMPLETE**
- Scope: independent verification of the existing Docker Compose API and Operations Centre frontend runtime; no operational, scientific, or architectural change.

## 1. Executive Summary

Phase 02B verified the existing Compose runtime without modifying application code, Compose configuration, Dockerfiles, scientific assets, or historical results. The API and frontend images built successfully, including a forced no-cache build. Both containers started, became healthy, and served their expected HTTP surfaces.

The API served all 15 OpenAPI paths as read-only GET routes, returned `200` for every route, preserved the existing scientific and security gates, and remained healthy without PostgreSQL, NATS, Redis, or the `gnss-ingestor` service. The frontend served all tested Operations Centre and Customer Portal routes and rendered real dashboard data from 13 successful browser-to-API requests.

Browser-level verification used headless Chromium through the Chrome DevTools Protocol (CDP). The dashboard made 13 API requests; all 13 returned `200`, with zero runtime exceptions. The only observed browser-side `404` was `/favicon.ico`, which is non-fatal.

Failure and recovery checks showed that the frontend remains available when the API is stopped, displays explicit `CONTROL PLANE OFFLINE` / `API UNAVAILABLE` states, and does not fabricate telemetry. After the API was restored, a fresh browser load recovered to `API 13/13`. Manual API and web restarts recovered successfully. Compose has `restart: no` for both services, so automatic container restart is not provided; this is documented as a limitation rather than changed in Phase 02B.

Host publication is loopback-only for both services: `127.0.0.1:8000` and `127.0.0.1:3000`. The Compose network provides service DNS, and `api:8000` is reachable from the web container, but the frontend application is browser-side and does not use a server-side container API URL.

No acceptance-blocking defect was found. Relevant regression tests passed, the test stack was shut down cleanly, and no commit, push, staging, raw-data change, secret exposure, public exposure, or Phase 14E change was performed.

## 2. Scope, Objectives, and Acceptance Criteria

The assigned objective was to establish whether the existing API and frontend can start, remain healthy, and communicate correctly in Docker, then record the result without changing architecture. The work covered:

- Compose configuration validity and required environment inputs.
- API and frontend image builds.
- Container startup, health, and expected listening interfaces.
- API health, OpenAPI, and representative application routes.
- Frontend page serving and browser-visible API integration.
- Browser-to-API and container network behaviour.
- Restart, API-unavailable, recovery, and forced-failure behaviour.
- Loopback-only publication and CORS boundaries.
- Relevant regression tests and repository integrity.

Acceptance identifiers used in this report:

| ID | Criterion |
|---|---|
| 02B-01 | Existing Compose configuration validates with documented required inputs |
| 02B-02 | Existing API image builds successfully |
| 02B-03 | API container starts and remains running |
| 02B-04 | API health/liveness responds correctly |
| 02B-05 | Representative API routes return expected read-only responses |
| 02B-06 | Existing frontend image builds successfully |
| 02B-07 | Frontend container starts and remains healthy |
| 02B-08 | Frontend routes and static assets serve correctly |
| 02B-09 | Frontend-to-API communication works on the actual browser path |
| 02B-10 | API and frontend restart behaviour is verified and documented |
| 02B-11 | API-unavailable behaviour is explicit, safe, and recoverable |
| 02B-12 | Runtime services are not publicly exposed |
| 02B-13 | Relevant regression tests pass |
| 02B-14 | Repository and Git integrity are preserved |

The final acceptance matrix is in Section 14.

## 3. Constraints, Safety Boundaries, and Changes

The following constraints were applied throughout:

- No branch switching, reset, clean, stash, rebase, amend, force-push, staging, commit, or push.
- No reading or printing of `.env` contents; Compose was invoked with an explicit empty env file and an isolated temporary data root.
- No public port exposure and no change to the loopback-only boundary.
- No raw GNSS data, historical experiment records, Phase 14E records, protected Git references, or scientific thresholds changed.
- No modification of `OPERATIONAL_APPROVED = FORBIDDEN`.
- No implementation of PostgreSQL/PostGIS application integration, NATS/Redis integration, live Nigerian CORS, operational VRS, FKP/MAC, rover integration, public NTRIP, public deployment, authentication redesign, or new GNSS algorithms.
- No claim of operational readiness, RTK accuracy, live CORS availability, or hardware validation.

Phase 02B made **no application or deployment configuration changes**. It created this report and updated the handoff documents. The tracked modifications already present from Phase 02A were preserved. The test-generated `apps/web/tsconfig.tsbuildinfo` modification was restored to HEAD; no generated TypeScript build file remains modified.

The existing scientific boundary remains unchanged:

- `OPERATIONAL_APPROVED = False` in the API readiness response.
- `operational_classification = FORBIDDEN`.
- `phase7_operational_vrs_mode = VRS_GEOMETRY_ONLY`.
- `phase12_network_boundary = 127.0.0.1_LOOPBACK_ONLY`.
- Security register summary remains `14` findings with `13` open.
- Station catalogue remains `13` verified stations.

Phase 02A recommended future supply-chain hardening, including digest pinning and vulnerability scanning. That recommendation is outside the assigned Phase 02B runtime-verification scope and was not performed.

## 4. Environment and Baseline

Observed environment:

- Docker: `29.4.3`, build `055a478`.
- Docker Compose: `v2.5.0`.
- Kernel: `Linux 7.0.0-28-generic x86_64`.
- Branch: `phase14/multignss-realtime-ntrip-validation`.
- HEAD: `8669f2268bf0567f00115d82ffaade1ef0ba3267`.
- `git rev-list --left-right --count origin/main...HEAD`: `0` left, `33` right.
- Baseline worktree: 9 modified tracked files and 12 untracked entries; no staged changes.
- `.env` exists but was not read. Compose used `/tmp/opencode/phase02b-empty.env`.

The Compose project name was overridden to `nlgcp-phase02b` to isolate containers, networks, and evidence from other projects. The data root was `/tmp/opencode/phase02b-data`, containing empty test directories. No real `NLGCP_DATA_ROOT` content was mounted or mutated.

The API service requires `NLGCP_DATA_ROOT` to be configured. Running Compose without it fails closed:

```text
required variable NLGCP_DATA_ROOT is missing a value
compose_config_exit=15
```

With the explicit test data root, configuration validation returned exit `0`:

```bash
NLGCP_DATA_ROOT=/tmp/opencode/phase02b-data \
docker compose --env-file /tmp/opencode/phase02b-empty.env \
  -p nlgcp-phase02b config --quiet
```

The defined Compose services are `api`, `gnss-ingestor`, `nats`, `postgres`, `redis`, and `web`. Phase 02B started only `api` and `web`; the other services were not required for the verified API and frontend runtime.

## 5. Existing Compose and Container Architecture

### 5.1 API service

`compose.yml:48-91` defines the API:

- Build context `.` with `apps/api/Dockerfile`.
- `NLGCP_DATA_ROOT=/data/nlgcp` inside the container.
- Read-only bind mount of `${NLGCP_DATA_ROOT}` to `/data/nlgcp`.
- Separate writable bind mounts for `manifests`, `working`, `processed`, and `validation`.
- Host publication `127.0.0.1:${API_PORT:-8000}:8000`.
- Health check against `http://localhost:8000/health`.

The API image is multi-stage (`apps/api/Dockerfile`). It installs the self-contained `nlgcp-api` wheel plus the RTCM import closure from a local wheelhouse, copies only the three authoritative read-only assets, sets `NLGCP_API_ASSETS_ROOT=/app/assets`, runs as UID/GID `65532`, exposes port 8000, and runs Uvicorn on `0.0.0.0:8000`.

The application itself binds `0.0.0.0` inside the container. The Compose publish rule is the external boundary and maps only host loopback.

### 5.2 Frontend service

`compose.yml:123-133` defines the web service:

- Build context `.` with `apps/web/Dockerfile`.
- Host publication `127.0.0.1:${WEB_PORT:-3000}:3000`.
- Health check against `http://127.0.0.1:3000/`.

`apps/web/Dockerfile` builds Next.js with Node 20 Alpine, copies the standalone output and static assets, sets `HOSTNAME=0.0.0.0`, `PORT=3000`, runs as `node` (UID 1000), and starts `node server.js`.

### 5.3 Frontend API architecture

`apps/web/next.config.ts` only enables `output: "standalone"`. It defines no rewrites, proxy, or server-side API route.

`apps/web/lib/api/config.ts` defines the browser API target:

- `NEXT_PUBLIC_NLGCP_API_URL` if configured.
- Otherwise `FALLBACK_API_BASE_URL = "http://127.0.0.1:8000"`.
- Endpoint manifest has 14 entries, including station detail and the caster endpoints, but not `/api/v1/validation/phase14e/status`.

`apps/web/components/shell/TelemetryProvider.tsx` and `apps/web/lib/api/client.ts` fetch the API from the browser. The web container does not make the primary API calls.

### 5.4 Other Compose services

`compose.yml:4-46` defines PostgreSQL/PostGIS, NATS, and Redis. `compose.yml:93-121` defines the `gnss-ingestor` service. None was started for this verification. Their inclusion confirms that the project Compose file is broader than the two services under test; it does not mean those services are required by the current API or frontend runtime.

## 6. Build Procedure and Artefacts

The API and web images were built with a forced no-cache build:

```bash
NLGCP_DATA_ROOT=/tmp/opencode/phase02b-data \
docker compose --env-file /tmp/opencode/phase02b-empty.env \
  -p nlgcp-phase02b build --no-cache api web
```

Build result: success, exit `0`; evidence in `/tmp/opencode/phase02b-build-nocache.log`.

Observed images:

| Image | Image ID | Size | Created |
|---|---|---|---|
| `nlgcp-phase02b_api:latest` | `sha256:e465df7730aa6e4dec4cd06a6bab0166af47cffd6898e274180a391f16f556ee` | `62,847,131 B` | `2026-12-11T14:25:45+01:00` |
| `nlgcp-phase02b_web:latest` | `sha256:04a4328d52e430ed78f3dfc68b71ea50e5a72914e9990014c985ceaf4262b0a1` | `71,816,870 B` | `2026-12-11T14:31:23+01:00` |

The API image is self-contained for imports. This was checked directly:

```bash
docker exec nlgcp-phase02b-api-1 python -c \
  "import nlgcp_api.main, nlgcp_rtcm_generation.registry, nlgcp_rtcm_replay.framing"
```

Result: `imports ok`.

The API runtime user was `uid=65532 gid=65532`; the web runtime user was `uid=1000(node) gid=1000(node)`.

## 7. API Runtime Verification

Container started:

- Name: `nlgcp-phase02b-api-1`.
- Container ID: `a7e059553b4924f8608d9d5c8f8e8fa90833d6b2fcf3a87f969421d017898171`.
- Initial state: running and healthy.
- Host publication: `127.0.0.1:8000->8000/tcp`.
- Restart policy: `no`.

Startup log:

```text
Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

Health check:

```http
GET /health
200 OK
{"status":"ok","service":"nlgcp-api"}
```

The API was exercised with the real OpenAPI route inventory and direct GET requests. `/openapi.json` returned `200` and `path_count=15`. Every path declared only the `GET` method, and every GET returned `200`:

- `/health`
- `/api/v1/health/summary`
- `/api/v1/stations`
- `/api/v1/stations/{station_id}`
- `/api/v1/correction/engine/status`
- `/api/v1/correction/rtcm/stats`
- `/api/v1/caster/status`
- `/api/v1/caster/clients`
- `/api/v1/caster/mountpoints`
- `/api/v1/diagnostics`
- `/api/v1/diagnostics/errors`
- `/api/v1/readiness/scientific`
- `/api/v1/replay/status`
- `/api/v1/processing/status`
- `/api/v1/validation/phase14e/status`

Unknown station behaviour:

```http
GET /api/v1/stations/NONEXISTENT99
404 Not Found
```

Observed API contract values:

- `station_count = 13`.
- `security_findings_summary = {"total": 14, "open": 13}`.
- `operational_approved = False`.
- `operational_classification = FORBIDDEN`.
- `phase7_operational_vrs_mode = VRS_GEOMETRY_ONLY`.
- `phase12_network_boundary = 127.0.0.1_LOOPBACK_ONLY`.

The API remained healthy after the frontend tests, browser tests, and restart/failure checks. The API healthcheck logs consistently returned exit `0`.

## 8. Frontend Runtime Verification

Container started:

- Name: `nlgcp-phase02b-web-1`.
- Container ID: `b0755fb379d4aafc39f4c2297585f2e9306e3e28031c398d8bc8921a03d44343`.
- Initial state: running and healthy.
- Host publication: `127.0.0.1:3000->3000/tcp`.
- Restart policy: `no`.

Startup log:

```text
▲ Next.js 16.3.2
- Local:        http://localhost:3000
- Network:      http://0.0.0.0:3000
✓ Ready in 0ms
```

The container health check repeatedly returned `200` with exit `0`.

Frontend HTTP route checks covered 20 routes across the Operations Centre, authentication prototypes, and Customer Portal. The tested routes returned `200`; root HTML contained the expected Mission Control and safety text, including `OPERATIONAL APPROVAL: FORBIDDEN`, `Mission Control Sections`, and `NLGCP`. Static assets returned `200`.

The frontend container's `/dashboard` returned `200` even while the API was stopped, confirming that the web container does not depend on API availability to serve the application shell.

## 9. Frontend-to-API Integration

The actual integration path is browser-to-API. This is not a server-side Next.js proxy.

Observed configuration:

- `NEXT_PUBLIC_NLGCP_API_URL` was empty in the web container.
- The built web bundle contained one `http://127.0.0.1:8000` reference, confirming the fallback was compiled into the client bundle.
- `next.config.ts` has no rewrites or proxy.
- The frontend fetches the API through `TelemetryProvider` and `lib/api/client.ts` in the browser.

Browser-level verification used headless Chromium `156.0.8078.4` with CDP on `127.0.0.1:9223`. The dashboard loaded successfully at `http://127.0.0.1:3000/dashboard`.

Observed dashboard integration:

- 13 API requests were issued by the browser.
- All 13 responses were `200`.
- No runtime exceptions were recorded.
- The page displayed `API 13/13` and real station data.
- The only observed browser-side `404` was `/favicon.ico`; this is non-fatal and does not affect API integration.

The 13 browser requests were:

- `GET /health`
- `GET /api/v1/health/summary`
- `GET /api/v1/stations`
- `GET /api/v1/correction/engine/status`
- `GET /api/v1/correction/rtcm/stats`
- `GET /api/v1/caster/status`
- `GET /api/v1/caster/clients`
- `GET /api/v1/caster/mountpoints`
- `GET /api/v1/diagnostics`
- `GET /api/v1/diagnostics/errors?limit=50`
- `GET /api/v1/readiness/scientific`
- `GET /api/v1/replay/status`
- `GET /api/v1/processing/status`

Container-network checks provided additional context:

- From the web container, `http://api:8000/health` returned `200`.
- From the web container, `http://127.0.0.1:8000/health` failed, because the API is not running inside the web container namespace.

This confirms that the Compose network path exists while the current frontend application does not use a server-side container API URL. For the current architecture, container-to-container frontend application communication is **not applicable**; the verified path is browser-to-host-loopback. The built-in fallback also limits the current configuration to browsers on the same host.

The frontend endpoint manifest omits `/api/v1/validation/phase14e/status` even though the API exposes it. The dashboard does not request that endpoint, so this did not affect the verified runtime. It is recorded as contract drift rather than changed in Phase 02B.

## 10. Startup, Restart, and Recovery Behaviour

The API and web containers were started together with:

```bash
NLGCP_DATA_ROOT=/tmp/opencode/phase02b-data \
docker compose --env-file /tmp/opencode/phase02b-empty.env \
  -p nlgcp-phase02b up -d api web
```

Both became healthy. No `depends_on` relationship between the API and web service was exercised; startup does not require ordered readiness because the page shell is served independently and API data is fetched from the browser.

Manual API restart:

- Command: `docker compose ... restart api`.
- Result: container restarted, returned to healthy, `/health` returned `200`.
- API health was temporarily `starting` during startup; this is expected.
- The browser continued polling and the API logged successful requests after recovery.

Manual web restart:

- Command: `docker compose ... restart web`.
- Result: container restarted, returned to healthy, `/dashboard` returned `200`.

Forced API failure:

```bash
docker kill nlgcp-phase02b-api-1
```

Observed result:

- API state: `exited`, exit code `137`, restart count `0`, restart policy `no`.
- Web state: running and healthy.
- Host API health: connection refused.
- Web `/dashboard`: `200`.

No automatic API restart occurred. Manual `docker compose ... start api` restored the API and `/health` returned `200`. This is acceptable for the current private lab runtime but is an availability limitation, not an automatic-restart guarantee.

Clean shutdown:

```bash
docker compose ... down
```

Result: exit `0`; both containers and the Compose network were removed; no project containers remained; host listeners on ports 3000 and 8000 were gone. Named data volumes created by the project were retained; no important data was deleted.

## 11. Failure Behaviour and Error Handling

The API was stopped while the frontend remained running to test the browser's explicit failure state.

Observed browser behaviour with the API unavailable:

- 26 network failures, all `net::ERR_CONNECTION_REFUSED` (13 API requests with one retry attempt each).
- Zero API responses.
- Zero runtime exceptions.
- Page displayed `CONTROL PLANE OFFLINE` and `API UNAVAILABLE`.
- Page displayed `LAST API UPDATE: NOT AVAILABLE`, `LAST DATA RECEIVED: NO STREAM DATA`, and an explicit statement that no fabricated telemetry or station coordinates were rendered.
- Subsystem values were shown as `N/A`, `Unknown`, `Awaiting API`, or equivalent instead of invented values.

API restoration:

- API restarted manually and returned to healthy.
- A fresh browser dashboard load issued 13 API requests; all 13 returned `200`.
- Page displayed `API 13/13`; the offline state disappeared.
- No network failures or runtime exceptions were observed on the recovery load.

This verifies the frontend's explicit failure and recovery behaviour for a temporary API outage. It does not establish automatic container recovery.

## 12. Network Exposure and Security

Network publication observed:

| Service | Container port | Host publication | Host listener |
|---|---|---|---|
| API | `8000/tcp` | `127.0.0.1:8000` | `127.0.0.1:8000` |
| Web | `3000/tcp` | `127.0.0.1:3000` | `127.0.0.1:3000` |

Both containers were on the Compose bridge network `nlgcp-phase02b_default` with ephemeral addresses `172.22.0.3` (API) and `172.22.0.2` (web). No other host ports were published for the selected services. `ss` showed only loopback listeners on 8000 and 3000. No `0.0.0.0` publication was observed.

CORS checks:

- With `Origin: http://127.0.0.1:3000`, the API returned `Access-Control-Allow-Origin: http://127.0.0.1:3000`.
- With a disallowed origin `https://example.com`, no `Access-Control-Allow-Origin` was returned.
- The API still returned the resource to a non-browser client; CORS is a browser policy, and the loopback host bind is the actual network boundary.

Security boundaries preserved:

- `OPERATIONAL_APPROVED = FORBIDDEN`.
- `operational_approved = False`.
- Read-only API GET surface only.
- No authentication was added or claimed; the UI remains `READ-ONLY · NO AUTH (LAB)`.
- No TLS is configured; the runtime is private loopback-only.
- `.env` was not read or printed.
- No real NTRIP credentials, secrets, or raw datasets were passed to the containers.
- No public exposure or external network access was performed.
- `NEXT_PUBLIC_NLGCP_API_URL` contains no secret; it is a public browser URL.

## 13. Regression and Contract Tests

Relevant tests run during Phase 02B:

| Check | Command | Result |
|---|---|---|
| API tests | `.venv/bin/python -m pytest apps/api/tests -q` | `44 passed in 47.42s` |
| API container smoke | `NLGCP_API_CONTAINER_TEST=1 NLGCP_API_IMAGE=nlgcp-phase02b_api:latest .venv/bin/python -m pytest tests/container -q` | `1 passed in 23.48s` |
| Frontend lint | `npm run lint` in `apps/web` | exit `0`; no warnings/errors |
| Frontend typecheck | `npm run typecheck` in `apps/web` | exit `0` |
| Frontend tests | `npm test` in `apps/web` | `12` files, `66/66` tests passed |

The API test run covered the existing API contract and asset/security tests. The container smoke test ran against the Phase 02B Compose image and passed. The frontend test run included the dashboard, station pages, API client, safety gates, customer portal, replay, processing, and geodesy tests.

The full repository Python suite was not rerun in Phase 02B. Its prior failures/timeouts and the flaky RTKLIB loopback test remain open, so `945/945` is not claimed.

## 14. Acceptance Matrix

| ID | Result | Evidence and notes |
|---|---|---|
| 02B-01 | **PASS** | Compose config exit `0` with explicit `NLGCP_DATA_ROOT`; missing required variable fails closed with exit `15`. |
| 02B-02 | **PASS** | No-cache Compose build of API succeeded; image `sha256:e465df77...`, `62,847,131 B`. |
| 02B-03 | **PASS** | API running and healthy; Uvicorn on `0.0.0.0:8000`; container ID recorded. |
| 02B-04 | **PASS** | `/health` returned `200` with `{"status":"ok","service":"nlgcp-api"}`. |
| 02B-05 | **PASS** | OpenAPI `path_count=15`; all 15 GET paths returned `200`; unknown station returned `404`; gates preserved. |
| 02B-06 | **PASS** | No-cache Compose build of web succeeded; image `sha256:04a4328d...`, `71,816,870 B`. |
| 02B-07 | **PASS** | Web running and healthy; Next.js `16.3.2`; `127.0.0.1:3000`; clean restart. |
| 02B-08 | **PASS** | 20-route frontend sweep returned `200`; safety text and static assets present. |
| 02B-09 | **PASS (browser path)** | CDP browser test: 13/13 API responses `200`; zero runtime exceptions; container-to-container application path not applicable. |
| 02B-10 | **PASS WITH LIMITATION** | Manual API and web restart recover; no automatic restart because `restart: no`. |
| 02B-11 | **PASS** | API stop/kill: web remained `200` and healthy; browser showed explicit offline state; restoration recovered 13/13. |
| 02B-12 | **PASS** | API/web published only on `127.0.0.1`; `ss` confirmed loopback-only listeners; no public binding. |
| 02B-13 | **PASS** | API `44 passed`; container `1 passed`; frontend `66/66`, lint, and typecheck pass. Full suite remains unreproduced. |
| 02B-14 | **PASS** | HEAD/branch unchanged; no staging/commit/push; no source/config changes; cleanup complete; final checks recorded in Section 17. |

Overall: **PHASE 02B COMPLETE**, with the documented limitations in Section 16.

## 15. Evidence Register

Temporary evidence was stored under `/tmp/opencode/`:

- `phase02b-compose-config.log`: Compose configuration check.
- `phase02b-compose-services.txt`: service inventory.
- `phase02b-build.log`, `phase02b-build-nocache.log`: image builds.
- `phase02b-image-ids.log`: image and container IDs, health, restart policy.
- `phase02b-api-startup.log`, `phase02b-web-startup.log`: initial startup logs.
- `phase02b-api-routes.txt`: health, OpenAPI, and 15 GET route results.
- `phase02b-openapi-routes-final.txt`: final OpenAPI inventory.
- `phase02b-api-contract.txt`: station count, security summary, readiness gates.
- `phase02b-cors-headers.txt`: allowed/disallowed origin checks.
- `phase02b-web-routes.txt`: 20-route frontend sweep.
- `phase02b-browser-cdp.log`, `phase02b-browser-cdp.json`: initial browser dashboard and 13/13 API evidence.
- `phase02b-browser-404.log`: browser fallback/404 check.
- `phase02b-browser-api-down.log`, `phase02b-browser-api-down.json`: API-unavailable browser state.
- `phase02b-browser-recovered.log`, `phase02b-browser-recovered.json`: API recovery to 13/13.
- `phase02b-web-to-api-service.txt`: `api:8000` container-network check.
- `phase02b-network-inspect.log`: networks, IPs, published ports, host listeners.
- `phase02b-restart-api.log`, `phase02b-restart-web.log`: manual restart evidence.
- `phase02b-stop-api.log`, `phase02b-restore-api.log`: controlled outage and restore.
- `phase02b-kill-api.log`, `phase02b-recover-killed-api.log`: forced failure and manual recovery.
- `phase02b-api-healthlog.txt`, `phase02b-web-healthlog.txt`: healthcheck timing.
- `phase02b-final-ps.log`, `phase02b-api-final.log`, `phase02b-web-final.log`: final state/logs.
- `phase02b-pytest-api.log`, `phase02b-container-test.log`, `phase02b-web-lint.log`, `phase02b-web-typecheck.log`, `phase02b-web-tests.log`: regression evidence.
- `phase02b-down.log`, `phase02b-post-down-ps.log`: clean shutdown.

Repository evidence:

- `compose.yml`
- `apps/api/Dockerfile`
- `apps/web/Dockerfile`
- `apps/web/lib/api/config.ts`
- `apps/web/lib/api/client.ts`
- `apps/web/components/shell/TelemetryProvider.tsx`
- `apps/api/src/nlgcp_api/main.py`
- `apps/api/src/nlgcp_api/v1_router.py`
- `apps/api/tests/`
- `tests/container/test_api_container.py`

## 16. Issues, Limitations, and Risks

1. **No automatic container restart.** Both services use `restart: no`. A killed API remained exited until manually started. Manual recovery is verified; automatic restart is not provided. This is an availability limitation, not an operational approval.
2. **No startup dependency ordering.** The API and web service have no exercised `depends_on` relationship. The web shell remains available without the API, and the client renders an explicit offline state. Ordered readiness is not provided.
3. **Browser API URL is same-host.** The frontend document is browser-side and falls back to `http://127.0.0.1:8000`; the web container has no server-side API URL or proxy. Remote browsers would require a build-time `NEXT_PUBLIC_NLGCP_API_URL` and a network-boundary change, neither of which is approved or implemented.
4. **Container-to-container frontend application path is not used.** The Compose network resolves `api:8000`, but the application performs API calls in the browser. This is an architectural characteristic, not a communication failure.
5. **Favicon 404.** `/favicon.ico` returned `404` in the browser. No runtime or API impact was observed.
6. **Frontend endpoint manifest drift.** The manifest has 14 entries and omits the API's 15th path, `/api/v1/validation/phase14e/status`. The dashboard does not request it; no current runtime impact.
7. **No automatic API health recovery.** Docker health checks detect status but do not restart the container under the current Compose configuration.
8. **Real data root not exercised.** The API used an empty temporary data root. No PostgreSQL, PostGIS, NATS, Redis, or `gnss-ingestor` integration was started. This is outside the selected Phase 02B runtime and does not affect health/route verification.
9. **Full repository suite remains non-green/unreproduced.** Prior timeouts and the flaky RTKLIB loopback test remain. Phase 02B reports only the relevant tests it ran.
10. **No supply-chain hardening.** Base image tags are not digest-pinned, the Python lock has no hashes, and no image scanner was run. These are documented Phase 02A limitations and outside Phase 02B scope.
11. **No HTTPS or application authentication.** The runtime is intentionally loopback-only and remains `READ-ONLY · NO AUTH (LAB)`; this is not a production deployment.
12. **Browser verification is functional, not visual regression.** CDP checked DOM/network/runtime behaviour; screenshot-based visual and accessibility QA were not performed.

## 17. Repository and Git Integrity

Final state:

- Branch unchanged: `phase14/multignss-realtime-ntrip-validation`.
- HEAD unchanged: `8669f2268bf0567f00115d82ffaade1ef0ba3267`.
- No staged changes.
- No commits, pushes, force-pushes, rebases, stashes, or amendments.
- No application source, Compose, Dockerfile, scientific asset, raw data, protected ref, or Phase 14E change was made in Phase 02B.
- Test-generated `apps/web/tsconfig.tsbuildinfo` was restored to HEAD and is not part of the final worktree delta.
- The pre-existing Phase 02A tracked modifications and untracked artifacts remain preserved.
- This report is new; the handoff documents are updated with Phase 02B facts.
- `git diff --check` is run at final verification; the test stack was removed with `docker compose down` and no test containers, host listeners, or Chromium CDP port remained.
- No secrets, `.env` contents, NTRIP credentials, or raw GNSS observations were read, copied, or committed.

The worktree remains intentionally dirty because Phase 02A/02B changes are not yet staged or committed. No commit is claimed or implied.

## 18. Conclusion and Next Phase

**PHASE 02B COMPLETE.**

The existing Compose API and frontend can build, start, remain healthy, and communicate through the actual browser path. The API is read-only, loopback-bound, asset-complete, and independent of the unstarted database/messaging services for its verified health and routes. The frontend serves the expected pages, renders real API data, and degrades to explicit offline states when the API is unavailable.

The principal follow-up decisions are security and deployment decisions, not Phase 02B corrections:

- Decide whether automatic restart policy is required for the private lab Compose runtime.
- Decide whether a future build should expose a configurable browser API URL and whether any non-loopback access is ever permitted.
- Address the existing supply-chain findings (digest pinning, hashes, scanning) in a separately authorised task.
- Resolve the full-suite RTKLIB flakiness before claiming a repository-wide green suite.

No Phase 02C or later implementation was started. No operational, scientific, or accuracy claim is made. Work should stop for approval before any follow-on change.
