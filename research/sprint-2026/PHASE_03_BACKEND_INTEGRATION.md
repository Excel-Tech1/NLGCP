# Phase 03 — Backend Integration (Workstream 3)

**Date:** 2026-12-14 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed)
**Predecessor:** `PHASE_02_APPLICATION_STABILISATION.md` (WS2 complete)
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`. Control writes are loopback-lab gated (disabled by default + bearer token); WS6 hardens further.

**Exit verdict: WORKSTREAM 3 COMPLETE for the recorded-stream milestone.** The deployed API now owns a supervised runtime: replay attached in-container and driven end-to-end (31/31 frames, CRC-clean) through gated endpoints; processing attached where RTKLIB exists and a gated run completed on the host topology (manifest + RTCM bundle produced). Live sources remain blocked by design (WS4 gates).

---

## 1. Within-workstream sequence

Inspect (managers, scripts' attach pattern, API image closure) → Plan (lifespan supervisor + gated control; extend API image instead of a second service) → Implement (§3) → Integrate (lifespan in deployed Docker API; Mission Control runtime panel) → Test (§5) → Verify through deployed topologies (container replay E2E + host processing E2E) → Document (this report + handoffs).

## 2. Initial state (defects being closed)

- `main.py` attached nothing; `control_plane_state` managers only set by scripts/tests. Container API always `NOT_ATTACHED` for replay/processing/caster.
- API image lacked `nlgcp_correction_service` and its research closure entirely.
- Host editable install `.pth` omitted `services/correction-service/src` (pytest `pythonpath` masked it; plain uvicorn host runs failed import).
- No control endpoints existed (GET-only API), so "initiate through backend" was impossible outside scripts.

## 3. Implementation

| File | Change |
|---|---|
| `apps/api/src/nlgcp_api/runtime.py` (new) | `RuntimeSupervisor`: `attach()` builds one `BoundedEventBus` + loopback `LocalNtripCaster` (ephemeral internal port, generated ephemeral credentials never exposed) + `HistoricalReplayOrchestrator`; attaches `GnssProcessingManager` only if `rnx2rtkp` on PATH, else honest `DEGRADED`/`NOT_ATTACHED` with reason. `detach()` stops replay+caster, idempotent. Single processing worker thread (concurrent run rejected). `control_gate()`: disabled by default → 403; enabled requires `NLGCP_CONTROL_TOKEN` bearer (constant-time `secrets.compare_digest`) → 401. Failures recorded by exception *type name only* — no paths/secrets in payloads. |
| `apps/api/src/nlgcp_api/main.py` | Lifespan: `supervisor.attach()` at startup, `detach()` at shutdown; attach failure never blocks read-only catalogue (logged, recorded DEGRADED). Deferred import so source-only runs degrade gracefully. |
| `apps/api/src/nlgcp_api/config.py` | `control_enabled=False`, `control_token=None`, `replay_speed=100.0` (env `NLGCP_CONTROL_*`) |
| `apps/api/src/nlgcp_api/v1_router.py` | `runtime_status` state field; `GET /runtime/status`; gated `POST /replay/{start,pause,resume,stop}` (409 `REPLAY_NOT_ATTACHED` when detached, 409 on state errors) and `POST /processing/run` (400 invalid config, 409 detached/already-active, else 202-equivalent accepted on worker thread). OpenAPI now 30 paths; all non-control paths remain GET-only (contract test updated). |
| `apps/api/pyproject.toml`, `apps/api/Dockerfile`, `.dockerignore` | API wheel/image extended with WS3 closure: `nlgcp_correction_service`, `nlgcp_atmospheric_model`, `nlgcp_gnss_qc`, `nlgcp_single_base`, `nlgcp_vrs`, `nlgcp_ntrip_ingest`, `nlgcp_hybrid_decision`; added `numpy==2.5.3` (required transitively by atmospheric interpolation; verified missing→fixed in-container). |
| `pyproject.toml`, `apps/api/pyproject.toml` | Pinned `hatchling==1.28.0` in build-system (WS2 drift fix extended to host setups). Host `.venv` editable reinstall (venv-only: hatchling + editables, `pip install -e . --no-deps --no-build-isolation`) so plain host uvicorn imports `nlgcp_correction_service`. |
| `compose.yml`, `infrastructure/deployment/compose.deploy.yml` | `NLGCP_CONTROL_ENABLED: "false"` explicit default on api (staging also false). |
| `apps/web/lib/api/{config,types}.ts`, `components/views/HistoricalReplayView.tsx` | `RuntimeStatusResponse` + `/runtime/status` consumer; R-04 panel now shows live supervised state (state/caster/replay/processing/control) with execution honestly gated outside the browser (no token held in UI, button disabled with reason). No fake jobs. |
| `apps/api/tests/test_runtime_control.py` (new), `tests/container/test_api_container.py`, `apps/api/tests/test_container_contract.py` | Gate/attach/detach tests; path-count 24→30 contracts. |

## 4. Infrastructure decisions (recorded, not silently wired)

- **PostgreSQL — DEFERRED as system of record.** Asset-backed catalogue remains the single source of truth for stations/experiments/datasets (packaged, hash-checked). DB schema (4 Alembic revisions) stays available; probe reports `TCP_REACHABLE_DRIVER_UNAVAILABLE` in-image honestly. Wiring the catalogue to SQL now would create two truths. Revisit when a job-persistence requirement is funded (processing runs currently persist as on-disk manifests under the data root + in-memory manager history — documented state, sufficient for lab).
- **NATS JetStream — DEFERRED as application bus.** `BoundedEventBus` (in-process, bounded) is the actual event path for replay/processing; NATS server + contracts + INFO probe exist and probe `CONNECTED`, but no JetStream publisher is implemented. Claiming JetStream integration would be false; recorded here as an explicit deferral with the contract (`nlgcp.events.v1` subjects) ready for a future publisher.
- **Redis — no application consumer (by decision).** Container + authenticated probe only (WS2). No cache use-case is justified yet; adding one to tick a box was rejected.

## 5. Tests executed

| Test | Result |
|---|---|
| `pytest apps/api/tests` (incl. new `test_runtime_control.py`: gate disabled/no-token/wrong-token/detached, attach→detach with tmp data root) | **57 passed** |
| Container import check (built image): `historical_replay`, `caster`, `gnss_processing`, `runtime` | OK after numpy addition (numpy initially missing — found & fixed) |
| Frontend typecheck/lint/Vitest | clean / clean / **68 passed** |

## 6. Verification through intended topologies

**Container (deployed topology):** built API image run with host data root mounted read-only, `NLGCP_CONTROL_ENABLED=true` + dummy token. `GET /runtime/status` → `DEGRADED` (replay ATTACHED, processing `NOT_ATTACHED` — `rnx2rtkp` absent in slim image, reason recorded; no fabrication). Unauthenticated `POST /replay/start` → 401. With token: start `2024-01-26_igs20_exp_vrs` → RUNNING → **COMPLETED 31/31 frames, 3,914 B**; caster status: RUNNING, `crc_failures: 0`, frames_received 31 (1005×1, 1074×30). Second cycle on `2011-12-05_igs08_fixed_vrs`: start→pause→resume→stop transitions all correct. Container removed after.

**Host source topology (processing):** `TestClient` with lifespan attach (data root `/home/excellence/nlgcp-data`, RTKLIB on PATH) → runtime `AVAILABLE` (all attached). Gated `POST /processing/run` (2024 raw dataset, 15 epochs) → accepted on worker thread → terminal `CORRECTION_GENERATION_COMPLETED`; manifest (`config_sha256 94ad30b1…`, 16 RTCM frames, errors []) + `.rtcm3` bundle + validation report produced (archived to session scratch; stray repo-relative output dir from the run was removed — outputs belong under the data root; future runs should pass absolute `output_dir` under `${NLGCP_DATA_ROOT}/processed/…`).

**Recorded-stream workflow status:** Recorded RTCM → ingestion-by-replay → caster → (status-evaluable) ✅ in-container; Recorded RINEX → QC → processing → RTCM generation ✅ host topology (RTKLIB present), DEGRADED-honest in-container (binary absent by context constraints — host binaries live outside the Docker build context and are not committed). Software-rover evaluation of generated streams remains the Phase 14D/E archived evidence (not re-run here).

## 7. Limitations / security notes

- Control POSTs are lab-gated (enable flag + bearer token, constant-time). No TLS/auth hardening yet — WS6. Browser holds no token by design; Mission Control is state-display only for execution.
- Processing in-container is unavailable until an RTKLIB provisioning decision (copy pinned binaries via a builder stage from a pinned RTKLIB source build, or accept host-only processing). Recorded as explicit limitation, not hidden.
- Job state: replay state in orchestrator (live + snapshot), processing history in manager (bounded deque, 20 runs) + on-disk manifests. No DB persistence (decision §4).
- Detach joins processing thread ≤5 s then abandons daemon thread (recorded); replay/caster stop synchronously.

## 8. Exit criteria

| Criterion (Master Prompt §6) | Met |
|---|---|
| Existing components attached to supervised runtime | ✅ lifespan supervisor (replay always when data root valid; processing when RTKLIB present) |
| Initiation through backend interface | ✅ gated POSTs (replay lifecycle + processing run) |
| Persistent or explicitly documented job state | ✅ documented: live snapshots + on-disk manifests (DB deferred by decision) |
| Predictable errors/shutdown | ✅ 401/403/409/400 mapping tested; detach idempotent; container stop clean in E2E |
| Recorded-stream processing through integrated topology | ✅ container replay E2E + host processing E2E (§6) |
| Independently inspectable output | ✅ caster/replay status counters + processing manifest/bundle |

**Next: Workstream 4 (GNSS ingestion)** — wire the Go ingestor client (recorded file first, live only if authorised, which it currently is not).

---

*Architecture (text form): `uvicorn lifespan → RuntimeSupervisor.attach() → BoundedEventBus + LocalNtripCaster(127.0.0.1:ephemeral) + HistoricalReplayOrchestrator (+ GnssProcessingManager if rnx2rtkp present) → control_plane_state → GET status endpoints (Mission Control) + gated POST control → detach on shutdown.`*
