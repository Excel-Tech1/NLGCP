# Publication 1: System, GNSS & Data Architecture Inventory

**Source Basis:** Direct inspection of `/home/excellence/NLGCP` source tree (`apps/`, `services/`, `research/`, `database/`, `compose.yml`, `pyproject.toml`, `apps/web/package.json`, `services/gnss-ingestor/go.mod`) and baseline docs (`docs/project/SYSTEM_ARCHITECTURE.md`, `docs/technical-baseline/v1.0/`).

---

## 1. Component & Technology Inventory

### 1.1 Frontend Architecture (`apps/web/`)
- **Stack:** `Next.js 16.3.2`, `React 19.2.8`, `React DOM 19.2.8`, `TypeScript 6.0.3`, `ESLint 9.39.5`, `Vitest ^3.2.7`, `Node v20.20.2` (`node:20-alpine`, `USER node`). Built with `NEXT_TEST_WASM=1 next build --webpack`.
- **Shell Isolation (`components/shell/AppChrome.tsx`):** Strictly isolates two frontend applications inside one repository:
  1. **Operations Centre — Mission Control 2.0:** Read-only dark engineering console (`--bg #16171b`, `168px` sidebar, `46px` top bar, `32px` permanent amber safety annunciator). **9 URLs / 8 sections:** `/` & `/dashboard` (Overview), `stations`, `network`, `corrections`, `rtcm`, `ntrip`, `diagnostics`, `administration`. Consumes `13` parallel read-only GET endpoints (`lib/api/client.ts`) + on-demand `/api/v1/stations/{id}` (`/api/v1/validation/phase14e/status` not yet wired to UI). Network map uses custom static `SvgNigeriaMapRenderer.tsx` (Baseline `MapLibre GL` and live time-series charts not yet implemented). Verified with `38` Ops tests + headless Chromium across `1440×900`, `1280×800`, `1024×768`, `390×844`.
  2. **CP-01 Customer Portal (Prototype):** Scoped monochrome `.cp-root` shell with vanilla-orange brand accent (`#e8a13b`) across **11 routes** (`/portal` + 7 sub-routes `corrections`, `ntrip`, `devices`, `usage`, `subscriptions`, `support`, `settings`, plus `/login`, `/register`, `/forgot-password`), `noindex` metadata. Backed strictly by client-side typed demo fixtures (`lib/portal/demo-data.ts`, `PortalDemoProvider.tsx`) resetting on reload; **zero backend, auth, payment, or NTRIP provisioning**; **no browser visual QA executed** (no Chromium/Playwright available during CP-01).

### 1.2 Backend Control-Plane API (`apps/api/`)
- **Stack:** `Python 3.12.3`, `FastAPI 0.141.1`, `pydantic-settings >=2.7,<3`, `uvicorn[standard] >=0.34,<1`, `python:3.12-slim` (`USER 65532:65532`).
- **Endpoints (`main.py`, `v1_router.py`):** Exactly **15 strictly read-only `GET` routes** (`POST`/`PUT`/`DELETE` return `405`; loopback-only GET CORS; zero filesystem paths or secrets exposed; **no authentication/RBAC — `SEC-02`**):
  - `/health`, `/api/v1/health/summary`, `/api/v1/stations`, `/api/v1/stations/{station_id}`, `/api/v1/correction/engine/status`, `/api/v1/correction/rtcm/stats`, `/api/v1/caster/status`, `/api/v1/caster/clients`, `/api/v1/caster/mountpoints`, `/api/v1/diagnostics`, `/api/v1/diagnostics/errors`, `/api/v1/readiness/scientific`, `/api/v1/replay/status`, `/api/v1/processing/status`, `/api/v1/validation/phase14e/status`.
- **Data Backing:** Reads verified CSV coordinate catalogues (`b04_station_coordinate_catalogue.csv`, `igs20_2024_station_coordinate_catalogue.csv`), `security_findings_register.json`, and in-process `control_plane_state` objects (`caster`, `event_bus`, `replay_orchestrator`, `processing_manager`). Does **not** yet query live PostgreSQL/PostGIS or NATS JetStream at runtime.

### 1.3 Correction, Ingestion & Engine Services (`services/`)
- **`services/correction-service/` (Python, 19 modules, uncontainerized — `SEC-10`):**
  - Loopback (`127.0.0.1`) NTRIP v2/v1 caster & client (`caster.py`, `client.py`, `config.py`, `auth.py`, `mountpoints.py`, `publisher.py`, `validation.py`, `diagnostics.py`, `pipeline.py`).
  - B-08 control-plane events & Phase 8→11 fail-closed decision bridge (`events.py`, `decision_bridge.py`).
  - Phase 14B–14E runtime orchestrators & validators (`historical_replay.py`, `gnss_processing.py`, `rtcm_positioning_validation.py`, `multignss_rtcm.py`, `monitoring_metrics.py`, `realtime_streaming.py`, `phase14e_validation.py`).
- **`services/gnss-ingestor/` (Go `1.24` / tested `go1.25.6`, `alpine:3.22` non-root, zero external deps):**
  - HTTP health/status server (`cmd/ingestor/main.go`: `/health`, `/live`, `/ready`, `/status`, `SEC-05` hardened timeouts & `5s` graceful shutdown).
  - 13 `internal/ntrip/` modules (`admission`, `auth`, `buffer`, `capture`, `client`, `config`, `crc`, `doc`, `framing`, `handshake`, `reconnect`, `sourcetable`, `subjects`, `util`). Live NATS publishing and live stream startup are not yet wired in `main.go`.
- **`services/nrtk-engine/` (C17 / C++20, CMake ≥3.25):** Phase 1 `--health` / `--version` stub only (`1/1` CTest PASS); zero GNSS algorithms.
- **`services/station-monitor/`:** Reserved `README.md` stub only; zero code.

### 1.4 Database, Spatial Store & Messaging (`database/`, `compose.yml`)
- **PostgreSQL / PostGIS (`postgis/postgis:17-3.5`, `127.0.0.1:15432`):**
  - Migration chain: `001_enable_postgis.sql` (`CREATE EXTENSION IF NOT EXISTS postgis`) → Alembic `8a8bd64d3102` → `45cf4a80f5ae` → `5d50ff0e583d` → `9c4a7e2f1b08`.
  - **12 explicit domain/migration tables** (`schema_migrations`, `metadata_sources`, `providers`, `stations`, `station_coordinates`, `station_equipment`, `cors_providers`, `ntrip_mountpoints`, `correction_decisions`, `rtcm_generation_runs`, `ingestion_sessions`, `control_plane_audit_events`, plus Alembic `alembic_version` and PostGIS system tables = `16` verified live in `E2E-01`).
  - **13 SQL `CHECK` constraints** (10 in `45cf4a80f5ae` enforcing SHA-256 length, valid lat/lon/ECEF pairs, effective-date intervals, non-negative antenna heights; 3 in `9c4a7e2f1b08` enforcing port bounds and hard database blocks `operational_approved = false` and `classification <> 'OPERATIONAL_APPROVED'`).
  - **Critical Spatial Audit Finding:** Despite enabling PostGIS (`001_enable_postgis.sql`), **zero PostGIS `geometry` or `geography` columns exist in any migration**; coordinates use SQL `NUMERIC` (`latitude_deg NUMERIC(12,9)`, `longitude_deg NUMERIC(12,9)`, `ecef_{x,y,z}_m NUMERIC(16,5)`).
- **Messaging & Cache:**
  - `nats:2.11-alpine` (JetStream enabled, `127.0.0.1:4222`/`8222`): verified live in `E2E-01` (`0.441 ms` median PUB/SUB), with versioned `nlgcp.events.v1` contracts & `NatsJetStreamConfig` (`events.py`), but runtime currently uses in-process `BoundedEventBus`.
  - `redis:8-alpine` (`127.0.0.1:16379`): responds `+PONG` (`1.293 ms` in `E2E-01`), but has **zero application consumers** and reports `UNKNOWN / NOT MONITORED` in Ops UI.

---

## 2. GNSS Processing Engine & Research Package Inventory

### 2.1 External Pinned Scientific Engines (Strictly Unmodified)
| Engine | Version & Commit | Role in Architecture | Read-Only Native Adapters / Known Limits |
|---|---|---|---|
| **RTKLIB** | `v2.4.2-p13` (`71db0ffa…`) | Primary offline single-base RTK (`rnx2rtkp`), RTCM→RINEX reconstruction (`convbin`), loopback relay (`str2str`), live smoke test (`rtkrcv`) | 3 read-only C adapters (`geometry.c`, `rtklib_rtcm_decode.c`, `reference.c`). Documented upstream limits: `zdres()` hydrostatic removal (`rtkpos.c:883-1110`), `est-stec` short-baseline clamp (`rtkpos.c:507`), RINEX 2.11 band-6/7/8 overflow (`rinex.c:730`), `MAXPRNGAL=30`, no PAR, no RTCM `1230`, `rtkrcv adjweek()` wall-clock bug (`rtcm3.c:117`). |
| **PRIDE PPP-AR** | `3.2.8` (`4907bfe5…`) | Independent offline station coordinate & ZTD reference truth (`ADR-003`) | Unmodified `pdp3` (`9e526f55…`); derived 2024 `IGS20` PPP-AR and 2011 `IGS05`/`IGS08` PPP-FLOAT coordinates. |
| **ESA/gAGE-UPC gLAB** | `6.0.0` (`/opt/gLAB`) | Independent non-RTKLIB RTCM `1005`/`1006`/`1008` + CRC-24Q cross-decoder | Read-only C adapter (`glab_rtcm1005_decode.c`); MSM4 unsupported; upstream `input.c:864` `1008` serial-read bug documented. |
| **`pyrtcm`** | `1.2.1` (BSD-3-Clause) | Non-RTKLIB Python RTCM3 cross-decoder (Phase 14E companion audit) | Verified `355/355` synthetic frames (`1005/1006/1020/1074/1084/1094/1230`, incl. `E31`). |
| **`CRX2RNX`** | `ver.4.2.0` | Read-only decompression of 2024 Hatanaka `*.24D.Z` archives | Staged exclusively into derived working directories (`nlgcp_single_base/conversion.py`). |

### 2.2 Modular Python Research Packages (`research/`, 14 packages)
1. `gnss_qc` (`nlgcp_gnss_qc`, 8 modules): Phase 4 streaming RINEX 2 QC, versioned `qc-profiles-v1.0.json`, profile classification (`archive`, `single_base_rtk`, `network_rtk`).
2. `single_base_rtk` (`nlgcp_single_base`, 22 modules): Hatanaka staging, PRIDE coordinate derivation, nav matching, `rnx2rtkp` wrapper, ENU metrics.
3. `network_rtk` (`nlgcp_network_rtk`, 11 modules): Phase 5 fail-closed QC admission, common-epoch overlap, multi-baseline processing, residual extraction.
4. `atmospheric_spatial_model` (`nlgcp_atmospheric_model`, 22 modules): Phase 6 MW/GF/STEC/VTEC/SLM-IPP/ROTI, Saastamoinen/Niell & UNB3m vs. PRIDE ZTD, zero/nearest/IDW/IPP-IDW/planar LOOCV, and B-05 strictly causal filters (`causal_iono.py`, `causal_tropo.py`) + DCB/IONEX parsers.
5. `vrs_generator` (`nlgcp_vrs`, 10 modules + `native/geometry.c`): Operational geometry-only VRS (`pipeline.py`), experimental float VRS (`experimental_vrs.py`), RTCM bridge (`rtcm_bridge.py`), 2-ZWD Network IAR + blind `FalseFixGuard` (`network_iar.py`), and integer-preserving Fixed-VRS (`fixed_vrs.py`, `nlgcp-fixed-vrs-v1.0`).
6. `hybrid_decision_engine` (`nlgcp_hybrid_decision`, 11 modules): Phase 8 fail-closed VRS / single-base / no-correction policy `v1.0` router + decision fingerprinting.
7. `rtcm_replay` (`nlgcp_rtcm_replay`, 18 modules): Phase 9 CRC-24Q, RTCM 3.x framing, admission, observed inventory, deterministic pacing/checkpoints/backpressure.
8. `ntrip_ingestion` (`nlgcp_ntrip_ingest`, 20 modules): Phase 10 Python NTRIP v2/v1 client, streaming framer, crash-safe immutable capture, B-09 Nigerian provider catalogue & Stage A ingestion.
9. `rtcm_generation` (`nlgcp_rtcm_generation`, 16 modules + 2 native C harnesses): Phase 11/B-06/B-07 bit-level encoders (`1005/06/07/08/20/33/74/84/94/1230/4095`; `1124` declared only), `MessageFamilyRegistry`, clean-room `spec_decoder.py`, RTKLIB/gLAB decoder harnesses.
10. `rover_benchmark` (`nlgcp_rover_benchmark`, 5 modules): B-02 reproducible zero-leakage rover benchmark & moving-block bootstrap metrics.
11. `research_archive` (`nlgcp_research_archive`, 8 modules): B-00 read-only JSON Schema validator, SHA-256 verifier, `nlgcp archive` CLI.
12. `scientific_expansion` (`nlgcp_scientific_expansion`, 10 modules): 2024 archive coverage & BKG BRDC acquisition/verification.
13. `southern_network_audit` (`nlgcp_southern_audit`, 8 modules): 2011 ZIP-first audit & BKG/CDDIS nav recovery.
14. `scientific_validation` (audit scripts + `native/reference.c`): Phase 6/7 `geometry-v3` audit & regeneration.

---

## 3. Data Architecture, Provenance & Security Inventory

- **Storage Isolation (`ADR-009`):** Immutable external vault `${NLGCP_DATA_ROOT}` mounted read-only into `api` (`/data/nlgcp:ro`) with explicit writable sub-mounts only for derived outputs (`manifests/`, `working/`, `processed/`, `validation/`). Raw `data/raw/` inside Git remains empty.
- **Coordinate Reference Systems:** Native IGS realizations preserved without silent frame mixing (`IGS05` epoch `2011.21642`, `IGS08` epoch `2011.93149`, `IGS20` epoch `2024.070`), with explicit 14-parameter Helmert + `ITRF2020-PMM` Nubian plate transformation documented in B-04; WGS84 ellipsoid (`a = 6378137.0 m`, `f = 1/298.257223563`) used for RTKLIB LLH ↔ ECEF ↔ local ENU evaluation.
- **Monitoring & Observability:** 5-dimension caster/client diagnostics (`SERVICE_HEALTH`, `CONNECTION_HEALTH`, `STREAM_HEALTH`, `RTCM_FRAME_HEALTH`, `SCIENTIFIC_READINESS`), bounded fault ring (`maxlen=200`), genuine ROTI (`99.83%` cov) and `G+E` DOP API telemetry. Prometheus, Grafana, Alertmanager, Redis health monitoring, and `services/station-monitor` are **not implemented**.
- **Security Posture (`security_findings_register.json`):** `SEC-14 = VERIFIED_LAB_CONTROL` (loopback `127.0.0.1` enforcement, constant-time `hmac.compare_digest` over all accounts, `repr=False` secrets, log redaction, non-root containers, read-only raw mounts, SQL `CHECK` blocks). All **`13` findings `SEC-01`–`SEC-13` remain formally `OPEN`** in the machine-readable register awaiting Phase 15 audit (`SEC-04/05/07/09/11` & partial `SEC-03` have B-08 lab code fixes; `SEC-01` TLS, `SEC-02` API auth/RBAC, `SEC-06` Postgres `CHANGE_ME` + NATS/Redis auth/TLS, `SEC-08`, `SEC-10` `correction-service` containerization, `SEC-12`, `SEC-13` remain unaddressed).
