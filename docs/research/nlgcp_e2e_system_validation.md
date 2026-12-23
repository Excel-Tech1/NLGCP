# NLGCP-E2E-01: Full Integrated End-to-End System Validation Report

**Project:** Nigeria GNSS Correction Platform (NLGCP)  
**Validation ID:** `NLGCP-E2E-01`  
**Branch:** `research/nlgcp-14-day-beta-sprint` (baseline commit `94c6b55`, unpushed)  
**Execution Timestamp (UTC):** `2026-11-27T11:56:37.768722Z`  
**Primary Machine-Readable Evidence:** `/home/excellence/nlgcp-data/processed/e2e-validation/e2e01_system_validation_summary.json`  
**Operational Approval Status:** `OPERATIONAL_APPROVED = FORBIDDEN` (Research & Local Loopback Laboratory Validation Only)

> **Operational Safety Notice:** Throughout `NLGCP-E2E-01`, all mandatory operational controls remained strictly enforced: `OPERATIONAL_APPROVED = FORBIDDEN`, operational Phase 6 atmospheric model remains `BEST = ZERO`, operational Phase 7 VRS remains `VRS_GEOMETRY_ONLY`, network exposure is strictly restricted to `127.0.0.1` loopback, live external CORS access remains `BLOCKED_EXTERNAL_ACCESS`, physical commercial GNSS rover testing remains `BLOCKED_HARDWARE_ACCESS`, and zero immutable raw GNSS archive bytes were modified.

---

## 1. Executive Summary

`NLGCP-E2E-01` evaluated the Nigeria GNSS Correction Platform (NLGCP) as an integrated GNSS correction and positioning system rather than as isolated modules, testing the central research question:

> *Can NLGCP ingest authentic Nigerian GNSS reference-station observations, assess their quality, generate scientifically defensible corrections, encode and distribute those corrections through RTCM/NTRIP, and enable a rover processing engine to produce an independently validated positioning solution?*

**Verdict: PARTIALLY YES (Research & Local Loopback Verified) — NOT OPERATIONALLY READY.**

1. **Authentic Archived-Data End-to-End Pipeline (`VERIFIED` on `127.0.0.1` Loopback):** Authentic 24-hour Nigerian NIGNET observations (`2011-12-05` DOY 339 `OSGF` / `IGS08` enclosing 4-station quad `ABUZ–BKFP–CGGT–UNEC`; `2024-01-26` DOY 026 `PHRI00NGA` / `IGS20`) passed end-to-end through Stage A ingestion, Stage B Phase 4 QC (`ACCEPT` on valid sessions; rejection of truncated RINEX and authentic December 2011 `RUST` `L2=0` outage), Stage C/D causal atmospheric modelling & two-ZWD network integer ambiguity resolution (`27/36` fixed windows on 2011 quad4 with `51/51` exact zero narrow-lane triangle closures across `CGGT–ABUZ–BKFP` and `CGGT–ABUZ–UNEC`; `10/24` fixed windows on 2024 `EKAK–ABFC–MGBO`), Stage E experimental integer-preserving Fixed-VRS synthesis (`FIXED_VRS_SYNTHESIZED`, `15,667` observations, `2,640` epochs, zero target-truth leakage, and fail-closed `BLOCKED_INVALID_GEOMETRY` on 2024 exterior `PHRI00NGA`), Stage F RTCM `1005 + 1074` encoding (`2,641` frames, `300,508 B`) passing all three independent decoder families (`spec_decoder.py`, unmodified `RTKLIB v2.4.2-p13` `convbin` + native `input_rtcm3`, and unmodified `ESA gLAB v6.0.0` with `0` CRC/decode errors), Stage G live local `127.0.0.1` NTRIP v2.0 distribution (`2,641/2,641` frames, `300,508/300,508 B`, `byte_exact_match=True`, `0` frames lost, FIFO order preserved in `856.602 ms` at `342.6 KB/s`), Stage H unmodified `RTKLIB v2.4.2-p13` (`convbin -> rnx2rtkp`) rover processing of the NTRIP client output, and Stage I independent accuracy verification against B-04 `IGS08` and verified `IGS20` PRIDE PPP-AR coordinates.
2. **Independent Positioning Findings (Honest Scientific Limits):**
   - **NTRIP-Delivered Fixed-VRS (`2011-12-05 OSGF`, `ionoopt=off`, `arthres=5.0`):** Reproduced offline results bit-for-bit after live `127.0.0.1` NTRIP delivery: static `H RMSE = 0.3194 m` (`V = 1.2240 m`), **`14` guard-validated FIX epochs (`0.49%`, `4.68 cm` H / `1.68 cm` V RMSE, `0` false-fix escapes)**; kinematic `H RMSE = 1.2943 m` (`V = 2.4046 m`), **`25` guard-validated FIX epochs (`0.87%`, `14.77 cm` H / `18.25 cm` V RMSE, `0` false-fix escapes)**.
   - **Contrast with Float-Levelled VRS over Live NTRIP:** Causal B-05 VRS (`2,879` frames, `369,597 B` byte-exact over NTRIP) had static `H RMSE = 0.6847 m` and **`14/14` false-fix escapes** (`0.3352 m` H / `1.3103 m` V on `Q=1`), while offline-float VRS (`2,881` frames, `371,021 B` byte-exact over NTRIP) yielded `0` guard-validated FIX epochs (`H = 0.5570 m`).
   - **Single-Base `est-stec + est-ztd` Superiority at Current Nigerian CORS Spacing (`105–216 km`):** Verified physical single-base `EKAK00NGA -> PHRI00NGA` (`105.553 km`, `2024-01-26 IGS20`) achieved **`2.59 cm` static H RMSE (`3.07 cm` V, `1,062` guard-validated FIX = `36.88%`, `0` escapes)** and **`8.33 cm` kinematic H RMSE (`891` FIX = `30.94%`, `0` escapes)**; `CGGT -> OSGF` (`216.291 km`, `2011-12-05 IGS08`) achieved **`3.87 cm` static H RMSE (`565` FIX = `19.62%`, `0` escapes)** and **`14.43 cm` kinematic H RMSE (`595` FIX = `20.66%`, `0` escapes)**.
3. **Live Loopback Backend, Dashboard & Real Defects Discovered (`15/15` Matrix PASS):** Real local Docker Compose infrastructure (`PostgreSQL/PostGIS 17-3.5` migrated to Alembic head `9c4a7e2f1b08`, `NATS 2.11` JetStream PUB/SUB verified, `Redis 8`), compiled Go `gnss-ingestor`, Stage A recorded RTCM ingestion -> `BoundedEventBus`, `LocalNtripCaster` -> `LocalNtripClient`, FastAPI `/api/v1/*` (`12/12` routes HTTP `200`, median `2.434 ms`), and the newly wired read-only Next.js Operations Centre dashboard (`apps/web`, HTTP `200`, zero fabricated metrics) executed together cleanly. Real end-to-end execution uncovered and fixed **three genuine cross-component integration defects**:
   - **Defect #1 (`apps/api/src/nlgcp_api/v1_router.py:227`):** `/api/v1/caster/mountpoints` referenced nonexistent attribute `defn.rtcm_format` instead of `defn.format_name`, crashing with `AttributeError` whenever a real `LocalNtripCaster` was attached.
   - **Defect #2 (`services/correction-service/src/nlgcp_correction_service/publisher.py:335`):** `MountpointBroker.publish_experimental_vrs_frames()` only accepted `mode="VRS_EXPERIMENTAL"` and rejected `mode="VRS_EXPERIMENTAL_FIXED"` produced by `research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py:2555`.
   - **Defect #3 (`apps/api/src/nlgcp_api/v1_router.py:99`):** `_open_security_finding_counts()` looked up JSON key `"findings"` instead of `"security_findings"` in `research/archive/validation/security_findings_register.json`, silently reporting `0/0` open security findings instead of the registered Day 7 findings.
4. **Explicitly Blocked & Unapproved Boundaries:** Live external CORS ingestion remains `BLOCKED_EXTERNAL_ACCESS` (no authorized Nigerian CORS credentials); commercial physical rover testing remains `BLOCKED_HARDWARE_ACCESS`; Go `gnss-ingestor` is not yet wired to publish live RTCM frames to NATS JetStream; `services/nrtk-engine` (C++) and `services/station-monitor` remain build/documentation scaffolds while scientific processing runs in Python; and 7 Phase 15 security items (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) block non-loopback deployment.

---

## 2. System Architecture

### 2.1 Integrated Boundary Diagram (Loopback Research Validation)

```mermaid
flowchart TD
    A["Archived NIGNET RINEX 2011 & 2024<br/>(Immutable NLGCP_DATA_ROOT)"] --> B["Stage A/B: RINEX Loader & Phase 4 QC<br/>(research/gnss_qc)"]
    B --> C["Stage C/D: Causal Atmos + 2-ZWD Network IAR<br/>(research/atmospheric_spatial_model, research/vrs_generator)"]
    B --> D["Phase 8 Hybrid Decision Engine<br/>(AUTO -> SINGLE_BASE; VRS_ONLY -> BLOCKED)"]
    C --> E["Stage E: Experimental Fixed-VRS / Causal VRS<br/>(fixed_vrs.py / experimental_vrs.py)"]
    E --> F["Stage F: RTCM 1005/1006/1074/1084/1094 Encoder<br/>(research/rtcm_generation)"]
    F --> G["3-Decoder Protocol Audit<br/>(spec_decoder + RTKLIB convbin/native + ESA gLAB v6.0.0)"]
    F --> H["Stage G: LocalNtripCaster 127.0.0.1<br/>(services/correction-service, NLGCP_VRS_EXP / NLGCP_TEST)"]
    H --> I["LocalNtripClient 127.0.0.1<br/>(Byte-exact RTCM Reception)"]
    I --> J["Stage H: Unmodified RTKLIB v2.4.2-p13<br/>(convbin -> rnx2rtkp)"]
    J --> K["Stage I: FalseFixGuard & Independent Truth<br/>(B-04 IGS08 & Verified IGS20 PRIDE PPP-AR)"]

    L["Recorded RTCM / Loopback Stream"] --> M["Stage A RTCM Ingestion<br/>(nlgcp_ntrip_ingest/b09_ingestion.py)"]
    M --> N["BoundedEventBus nlgcp.events.v1<br/>(services/correction-service/events.py)"]
    H -. "Read-only diagnostics" .-> O["FastAPI Control Plane /api/v1/*<br/>(apps/api, 127.0.0.1:18000)"]
    N -. "Read-only counters" .-> O
    P["PostgreSQL/PostGIS 17-3.5<br/>(Alembic 9c4a7e2f1b08)"] -. "Health & Schema" .-> O
    Q["NATS 2.11 JetStream & Redis 8"] -. "Loopback Probes" .-> O
    R["Go gnss-ingestor<br/>(127.0.0.1:18081 /health /ready /status)"] -. "Health Probe" .-> O
    O --> S["Next.js Operations Centre Dashboard<br/>(apps/web, 127.0.0.1:13000, Read-Only)"]
```

### 2.2 Complete 14-Stage Architecture & Dependency Map

| # | Intended NLGCP Stage | Source Code Location | Input Format | Output Format | Key Dependencies | Runtime Service | Existing Tests | Scientific Validation Status | Operational Status | Known Limitations & Gaps |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **CORS Reference Stations** | `research/ntrip_ingestion/src/nlgcp_ntrip_ingest/providers.py`, `apps/api/src/nlgcp_api/station_metadata/` | Provider catalogue JSON, B-04 CSV, immutable RINEX archives | Provider registry & coordinate provenance records | `NLGCP_DATA_ROOT` (read-only) | Static catalogue / PostgreSQL `stations` & `cors_providers` | `test_b09_cors_ingestion.py`, `apps/api/tests/station_metadata/` | `VERIFIED_IGS08_PPP_FLOAT` (2011) / `VERIFIED_IGS20_PPP_AR` (2024) | `BLOCKED_EXTERNAL_ACCESS` for live CORS | Zero authorized live Nigerian CORS credentials (`SOGPOS_SACREDION`, `NIGNET_OSGOF`, `CORSLOCATE_NG`); 2011/2024 archived data only. |
| 2 | **GNSS Observation Ingestion** | Python: `research/ntrip_ingestion/src/nlgcp_ntrip_ingest/b09_ingestion.py`, `research/atmospheric_spatial_model/src/nlgcp_atmospheric_model/rinex.py`; Go: `services/gnss-ingestor/` | RINEX 2.11 (`.o`, `.Z`, `.zip`), recorded `.rtcm3`, loopback NTRIP TCP | `StationDataset`, `EventEnvelope` (`nlgcp.events.v1`), raw captures | `StreamingFramer`, `BoundedEventBus`, Go `net/http` | Go binary (`127.0.0.1:18081`); Python in-process (`b09_ingestion.py`) | 94 Python Phase 10 + B-09 tests; 30+ Go tests (`internal/ntrip`, `internal/health`, `cmd/ingestor`) | `AUTHENTIC_DATA_VALIDATED` (RINEX & recorded RTCM replay) | Stage A loopback ready; Stage B live external `BLOCKED_EXTERNAL_ACCESS` | **Disconnection:** Go `gnss-ingestor` exposes `/health`/`/live`/`/ready`/`/status` and `internal/ntrip` client library, but live NATS JetStream RTCM publishing currently resides in Python `b09_ingestion.py`, not Go. |
| 3 | **Observation Quality Control** | `research/gnss_qc/src/nlgcp_gnss_qc/{rinex,classify,dataset,profiles,models}.py` | RINEX 2.11 observation files, BRDC nav, coordinate eligibility | `RinexAnalysis`, `Finding[]`, `Classification` (`ACCEPT`/`WARN`/`REJECT`/`BLOCKED`) | `nlgcp_api.rinex_inventory` | Offline Python library / CLI | `research/gnss_qc/tests/` + `tests/e2e/test_nlgcp_e2e_validation.py` | `AUTHENTIC_DATA_VALIDATED` (`1,290` 2024 sessions + 2011 sessions; QC calibration `PROVISIONAL`) | Offline batch only (no streaming per-epoch QC daemon) | Operates on completed RINEX session files; live epoch-by-epoch RTCM QC daemon is not yet built. |
| 4 | **Station Health Monitoring** | `services/station-monitor/` (README scaffold), `apps/api/src/nlgcp_api/v1_router.py` (`/api/v1/stations`), `services/correction-service/src/nlgcp_correction_service/diagnostics.py` | B-04 catalogue CSV, caster diagnostics snapshots | 5-dimension health dicts, station provenance JSON | FastAPI, `ControlPlaneState` | FastAPI `/api/v1/stations` + `/api/v1/diagnostics` | `test_v1_api.py`, `test_nlgcp_e2e_validation.py` | `NOT_ASSESSED` (explicitly decoupled from positioning validity) | Read-only loopback telemetry only | **Disconnection:** `services/station-monitor/` contains no runtime daemon yet; live CORS heartbeat/latency metrics report `NOT AVAILABLE` honestly. |
| 5 | **Network Processing & IAR** | Python: `research/network_rtk/`, `research/vrs_generator/src/nlgcp_vrs/network_iar.py`; C++: `services/nrtk-engine/` | Multi-station dual-freq `StationDataset`, verified ECEF coords, BRDC nav | `NetworkFixedField`, narrow-lane DD integers, triangle closures, `FalseFixGuard` audits | `numpy`, `scipy`, `nlgcp_atmospheric_model` | Python research engine; C++ `services/nrtk-engine` build scaffold | `research/network_rtk/tests/`, `test_network_iar.py`, `test_fixed_vrs.py`, CTest (`1/1`) | `AUTHENTIC_DATA_VALIDATED` (`583/583` exact zero N1 triangle closures in Fixed-VRS sprint; `51/51` in E2E-01 quad4) | Research-only (not real-time daemon) | **Disconnection:** `services/nrtk-engine` (C++/CMake) is a Phase 1 scaffold (`1/1` CTest), while actual NRTK/IAR algorithms are implemented in Python. |
| 6 | **Atmospheric & Spatial Modelling** | `research/atmospheric_spatial_model/src/nlgcp_atmospheric_model/{ionosphere_estimation,troposphere_estimation,spatial_estimation,causal_iono,causal_tropo}.py` | Dual-freq `StationDataset`, BRDC nav, CODE/CAS DCB+IONEX, UNB3m/PRIDE ZTD | `IonosphericPointEstimate`, causal STEC/ZWD grids, `SpatialCorrectionAssessment` | `numpy`, external IGS/CODE products | Python research library | 117 Phase 6 & B-05 tests | `INDEPENDENTLY_VALIDATED` (research interior hull `+27.5%–30.4%`); Operational `BEST = ZERO` | Operational `BEST = ZERO` preserved | Perimeter/extrapolation geometry (e.g., 2024 4-station `PHRI`) remains `ZERO`-dominated; operational promotion forbidden without dense interior CORS. |
| 7 | **Correction Decision & Bridge Engine** | `research/hybrid_decision_engine/src/nlgcp_hybrid_decision/{decision,discovery,network,single_base,vrs,policy}.py`; `services/correction-service/src/nlgcp_correction_service/decision_bridge.py` | `DecisionRequest`, `DiscoveryResult`, Phase 6/7 assessments, `BridgeInputContext` | `CorrectionDecision`, fail-closed Phase 11 `CorrectionGenerationResult` | `nlgcp_rtcm_generation` | Python library / in-process bridge | 59 Phase 8 tests + B-08 bridge tests + `test_nlgcp_e2e_validation.py` | `AUTHENTIC_DATA_VALIDATED` (`AUTO -> SINGLE_BASE`, `VRS_ONLY -> BLOCKED`) | Operational `VRS` strictly `BLOCKED`; `OPERATIONAL_APPROVED` raises `DecisionBridgeError` | Without live authenticated CORS input, bridge intentionally fails closed (`AUTHENTIC_INPUT_SOURCE_UNAVAILABLE`). |
| 8 | **Single-Base / NRTK / VRS Synthesis** | `research/single_base_rtk/`, `research/vrs_generator/src/nlgcp_vrs/{pipeline,experimental_vrs,fixed_vrs}.py` | Reference `StationDataset`, `NetworkFixedField`, autonomous SPP virtual ARP | Operational `VRS_GEOMETRY_ONLY`, experimental Float/Causal VRS, experimental `FixedVrsResult` | `nlgcp_atmospheric_model`, `network_iar` | Python research engine | Phase 3/5/7/B-02/B-03/Fixed-VRS suites (`test_fixed_vrs.py` 10 tests) | Single-Base `est-stec` & Fixed-VRS `AUTHENTIC_DATA_VALIDATED` (research); Operational VRS `VRS_GEOMETRY_ONLY` | `OPERATIONAL_APPROVED = FORBIDDEN` | Fixed-VRS full-day FIX availability is low (`0.49%–0.87%` on 2011-12-05 quad4; `0.5%–7.4%` across 2011) at `200–520 km` spacing; fails closed on exterior hulls (`2024 PHRI`). |
| 9 | **RTCM 3.x Encoding & Validation** | `research/rtcm_generation/src/nlgcp_rtcm_generation/{messages,encoder,generator,registry,validation,spec_decoder,independent_decoder}.py`; `research/vrs_generator/src/nlgcp_vrs/{rtcm_bridge,fixed_vrs}.py` | Station ARP, VRS/synthetic observations, GLONASS FCN/ephemeris | RTCM 3.2/3.3 binary frames (`1005/1006/1007/1008/1020/1033/1074/1084/1094/1230`) + CRC-24Q + `CorrectionStreamArtifact` | Phase 9 `nlgcp_rtcm_replay` framing; optional `RTKLIB_SOURCE` + `/opt/gLAB` | Python library | 200+ RTCM tests incl. 15 native B-06/B-07 tests + `test_fixed_vrs.py` | Protocol-validated across 3 independent decoders (authentic GPS `1005/1006/1074`; synthetic multi-GNSS `1007/1008/1020/1033/1084/1094/1230`) | Max registry status `SYNTHETICALLY_VALIDATED` (`OPERATIONAL_APPROVED` forbidden) | BeiDou `1124` is `DECLARED` only; authentic multi-GNSS GLONASS/Galileo VRS RTCM streaming not yet run on live streams; `gLAB v6.0.0` does not decode MSM4 payloads (CRC-24Q + `1005/1006/1008` only). |
| 10 | **NTRIP Caster & Event Bus** | `services/correction-service/src/nlgcp_correction_service/{caster,publisher,mountpoints,auth,config,events,diagnostics}.py` | `CorrectionGenerationResult` / `GeneratedCorrectionFrame[]` + `CorrectionStreamArtifact` | Authenticated NTRIP v2.0/v1.0 TCP RTCM stream (`127.0.0.1`), `nlgcp.events.v1` events | Stdlib `socket`/`threading`, `hmac`, `nlgcp_rtcm_generation` | In-process `LocalNtripCaster` (`127.0.0.1`); Compose `nats:2.11-alpine` JetStream (`127.0.0.1:4222`) | 59 correction-service tests + `test_nlgcp_e2e_validation.py` | Transport byte-exact verified on authentic 24h Fixed-VRS (`2,641` frames) & Causal VRS (`2,879` frames) | Loopback `127.0.0.1` ONLY (`OPERATIONAL_APPROVED = FORBIDDEN`) | No Dockerfile/Compose entry (`SEC-10`); no TLS (`SEC-01`); plaintext in-memory credentials (`SEC-02`); `BoundedEventBus` is in-process (NATS JetStream live wire-up is Phase 15+). |
| 11 | **Rover NTRIP Connection** | `services/correction-service/src/nlgcp_correction_service/client.py`, `research/ntrip_ingestion/src/nlgcp_ntrip_ingest/{handshake,framing,backoff}.py` | Loopback NTRIP HTTP/1.1 or 1.0 stream | Reconstructed `StreamedFrame[]` with CRC-24Q verification + `.rtcm3` capture | `StreamingFramer`, `ReconnectPolicy` | `LocalNtripClient` (`127.0.0.1`) | Phase 12 + Day 6 + E2E tests | Transport byte-exact verified (`0` CRC failures, `0` loss) | Loopback software client only | Commercial rover hardware NTRIP client testing is `BLOCKED_HARDWARE_ACCESS`; rover GGA dynamic virtual-station re-centering over live NTRIP is not yet automated. |
| 12 | **GNSS Positioning Engine** | `research/rover_benchmark/src/nlgcp_rover_benchmark/rtklib_pipeline.py`; external unmodified `RTKLIB v2.4.2-p13` (`/home/excellence/.local/bin/{convbin,rnx2rtkp}`) | Rover RINEX + NTRIP-received `.rtcm3` (converted via `convbin`) + BRDC nav | `.pos` LLH epoch time series (`Q=1/2/5`, ratio, ns, age, SD) | Pinned RTKLIB `71db0ffa...` | External subprocess (`convbin`, `rnx2rtkp`) | `test_rover_benchmark.py`, `test_fixed_vrs.py` | `INDEPENDENTLY_VALIDATED` (pinned unmodified RTKLIB `v2.4.2-p13`) | Offline post-mission RINEX pipeline (`convbin -> rnx2rtkp`) | `rnx2rtkp` does not ingest raw RTCM TCP streams in real time (`rtkrcv` real-time daemon & commercial rover ASICs remain untested / `BLOCKED_HARDWARE_ACCESS`). |
| 13 | **Independent Position Validation** | `research/rover_benchmark/src/nlgcp_rover_benchmark/metrics.py`, `research/vrs_generator/src/nlgcp_vrs/network_iar.py` (`audit_rover_fix_stream`), `research/research_archive/` | `.pos` solutions + B-04 `IGS08` / verified `IGS20` PRIDE PPP-AR truth | 19 positioning metrics, ENU residuals, `FalseFixGuard` audit, escape counts | `PRIDE PPP-AR 3.2.8` truth catalogues | Python library + `nlgcp archive` CLI | `test_rover_benchmark.py`, `test_network_iar.py`, `test_research_archive.py` | `INDEPENDENTLY_VALIDATED` (`0` false-fix escapes on Fixed-VRS & Single-Base `est-stec`; caught `14/14` escapes on Causal B-05) | Research validation & archive integrity CLI | Offline evaluation against archived PRIDE PPP-AR truth; real-time rover accuracy feedback is unavailable without truth beacons. |
| 14 | **Operations Centre Dashboard & API** | API: `apps/api/src/nlgcp_api/{main,v1_router}.py`; Web: `apps/web/app/{layout,page,ops-dashboard,style}.{tsx,css}`; DB: `database/alembic/versions/9c4a7e2f1b08_*.py` | Read-only `ControlPlaneState`, B-04 CSV, security register, PostGIS schema | 10 read-only `/api/v1/*` JSON endpoints + Next.js Operations Centre UI | FastAPI/Uvicorn, Next.js `16.3.2` / React `19.2.8`, PostGIS `17-3.5` | FastAPI (`127.0.0.1:18000`), Next.js (`127.0.0.1:13000`), PostGIS (`127.0.0.1:15432`) | `test_v1_api.py`, `test_nlgcp_e2e_validation.py`, ESLint, `tsc`, Next.js build | `NOT_ASSESSED` (explicitly reports `OPERATIONAL APPROVAL: FORBIDDEN`) | Strictly read-only loopback control plane (`POST` -> `405`, loopback-only CORS) | Unauthenticated API (`SEC-02`); `apps/web` requires `NEXT_TEST_WASM=1` on this host to avoid `@next/swc` SIGBUS; `apps/api` connects to `ControlPlaneState` in-process rather than remote NATS/DB polling yet. |

---

## 3. Repository and Implementation Audit

Before executing any integration changes, the full repository state and prior sprint evidence were directly verified:

- **Branch & Commit Baseline:** `research/nlgcp-14-day-beta-sprint` at local commit `94c6b55` (`Complete integer-preserving fixed-VRS synthesis research sprint`, above `cca758e`, `0695467`, `a85925d`, `5437c6d`, `6900d9e`, `7889e2d`, `1b22779`, `1cee6bf`, `5b5217a`), clean working tree, unpushed to `origin`.
- **Prior Evidence Cross-Check:** Verified presence and integrity of immutable archives (`NIGNET2011.zip`, 2024 canonical archive), B-04 `b04_analysis_summary.json`, B-05/B-03/B-06/B-07/B-08/B-09 reports, Fixed-VRS `fixed_vrs_validation_summary.json`, and Phase 12 demo (`scripts/run_phase12_lab_demo.py --format json` re-executed and passed `10/10` stages, `byte_exact_match=true`, `135/135 B`, `convbin` + native `input_rtcm3` PASS).
- **Three Genuine Cross-Component Defects Discovered and Repaired in `NLGCP-E2E-01`:**
  1. **`apps/api/src/nlgcp_api/v1_router.py:227` (`AttributeError` on attached caster):** B-08 unit tests ran with `attached_caster=None`, leaving an untested reference to `defn.rtcm_format` where `MountpointDefinition` defines `format_name` (and `format_details`). Fixed cleanly and regression-tested with a live attached `LocalNtripCaster` in `tests/e2e/test_nlgcp_e2e_validation.py`.
  2. **`services/correction-service/src/nlgcp_correction_service/publisher.py:335` (`PublicationError` on Fixed-VRS handoff):** `encode_fixed_vrs_to_rtcm()` emits `CorrectionStreamArtifact(mode="VRS_EXPERIMENTAL_FIXED")`, whereas `MountpointBroker.publish_experimental_vrs_frames()` only permitted `mode="VRS_EXPERIMENTAL"`. Fixed to admit only `("VRS_EXPERIMENTAL", "VRS_EXPERIMENTAL_FIXED")` on isolated `experimental_vrs_only` research mountpoints while preserving strict rejection of operational `mode="VRS"` and `OPERATIONAL_APPROVED`; regression-tested in `tests/e2e/test_nlgcp_e2e_validation.py`.
  3. **`apps/api/src/nlgcp_api/v1_router.py:99` (Security register key mismatch):** `_open_security_finding_counts()` queried `data.get("findings", [])` while `research/archive/validation/security_findings_register.json` stores items under `"security_findings"`, causing `/api/v1/diagnostics` and `/api/v1/readiness/scientific` to report `0/0`. Fixed to read `data.get("security_findings") or data.get("findings", [])` and asserted `total >= 14` and `open >= 1` in `tests/e2e/test_nlgcp_e2e_validation.py`.
- **Additional Integration Enablers Added Without Weakening Safety Controls:**
  - Read-only loopback-only CORS (`http://127.0.0.1:{3000,13000}`, `http://localhost:{3000,13000}`, `allow_methods=["GET"]`, `allow_credentials=False`) in `apps/api/src/nlgcp_api/main.py`.
  - Read-only infrastructure status fields (`database_status`, `nats_status`, `ingestor_status`, defaulting honestly to `"UNKNOWN"`) and `fixed_vrs_synthesis` readiness gate in `apps/api/src/nlgcp_api/v1_router.py`.
  - Read-only Operations Centre dashboard (`apps/web/app/{ops-dashboard.tsx,page.tsx,layout.tsx,style.css}`) wired to `/api/v1/*` with zero fabricated values and permanent `OPERATIONAL APPROVAL: FORBIDDEN` banner.
  - Unified reproducible E2E orchestrator `scripts/run_e2e_system_validation.py` and sandbox-safe regression suite `tests/e2e/test_nlgcp_e2e_validation.py`.

---

## 4. End-to-End Workflow

`NLGCP-E2E-01` executed two complementary, strictly separated validation workflows:

1. **Level 1 — Authentic Archived-Data End-to-End Workflow (Stages A–I):**
   - **Stage A (Ingestion):** Read immutable `NIGNET2011.zip` (`2011-12-05`, DOY 339: `ABUZ, BKFP, CGGT, OSGF, UNEC`, `2,880` epochs each + `RUST` outage check) and canonical 2024 DOY 026 (`ABFC00NGA, EKAK00NGA, MGBO00NGA, PHRI00NGA`, `2,880` epochs) with SHA-256 verification.
   - **Stage B (QC):** Executed Phase 4 `analyse_rinex2` + `classify_session` (`network_rtk` profile) on valid sessions (`2011 OSGF/CGGT`, `2024 PHRI00NGA/EKAK00NGA`), verified rejection of truncated/corrupted RINEX (`RinexParseError`), and confirmed authentic December 2011 `RUST` exclusion (`8,150` L1 vs `0` L2 observations).
   - **Stage C & D (Atmospheric Modelling, Network IAR & Operational Decision Engine):** Executed Phase 8 `decide_full` under reviewed operational `BEST=ZERO` / `VRS_GEOMETRY_ONLY` (proving `AUTO -> SINGLE_BASE [EKAK00NGA]` and `VRS_ONLY -> NO_CORRECTION [BLOCKED: VRS_MODEL_NOT_VALIDATED]`), verified Phase 8->11 `DecisionBridge` fail-closed blocking without live CORS and strict rejection of `OPERATIONAL_APPROVED`, and ran reference-only two-ZWD Network IAR (`resolve_reference_network_iar`, `verify_triangle_closures=True`) on both `2011-12-05 quad4` and `2024-01-26`.
   - **Stage E (Correction Generation — All 5 Strategies):** Evaluated (1) Single-Base RTK (`CGGT->OSGF`, `EKAK00NGA->PHRI00NGA`), (2) Network IAR/NRTK (`27/36` & `10/24` fixed windows), (3) Anchor-Relative Offline Float VRS (`ipp_idw2_unb3m`), (4) Causal B-05 VRS (`CausalNetworkDiffIonoTracker` + `CausalTropoZwdFilter` with CODE `P1P2`/`P1C1` DCBs), and (5) Integer-Preserving Fixed-VRS (`nlgcp-fixed-vrs-v1.0`, `planar_lcm`, autonomous epoch-0 SPP ARP with zero target-truth leakage, plus strict hull block on 2024 `PHRI00NGA`).
   - **Stage F (RTCM Encoding & 3-Decoder Audit):** Encoded full 24-hour RTCM `1005 + 1074` streams for Fixed-VRS (`2,641` frames), Causal B-05 VRS (`2,879` frames), and Float VRS (`2,881` frames), auditing Fixed-VRS and Causal B-05 streams across `spec_decoder.py`, unmodified `RTKLIB convbin` + native `input_rtcm3`, and unmodified `ESA gLAB v6.0.0`.
   - **Stage G (Live Local `127.0.0.1` NTRIP Delivery):** Published all three full 24-hour authentic RTCM streams to `LocalNtripCaster` (`/NLGCP_VRS_EXP`, `127.0.0.1`, HTTP Basic Auth, NTRIP v2.0), streamed them to `LocalNtripClient`, verified byte-exact SHA-256 identity, `0` frame loss, and FIFO ordering, and persisted the NTRIP-client-received `.rtcm3` files.
   - **Stage H & I (RTKLIB Rover Processing & Independent Accuracy Validation):** Converted the NTRIP-client-received `.rtcm3` streams to RINEX via unmodified `convbin`, executed 8 full-24h (`2,880`-epoch) `rnx2rtkp` rover runs in parallel (4 workers), applied `FalseFixGuard` (`min_ratio=5.0, min_persistence_epochs=3`), and evaluated positioning errors against independent B-04 `IGS08` and verified `IGS20` PRIDE PPP-AR coordinates.
2. **Level 2 & 4 — Live Loopback Backend Stack, Failure Injection & Security Verification:**
   - Started real local Compose `PostgreSQL/PostGIS 17-3.5`, `NATS 2.11` JetStream, and `Redis 8` on `127.0.0.1`; applied Alembic upgrade to head `9c4a7e2f1b08`; verified SQL transactions and both `OPERATIONAL_APPROVED` `CHECK` constraints; verified live NATS TCP PUB/SUB and Redis `PING`; built and ran Go `gnss-ingestor` on `127.0.0.1:18081`; ingested recorded `vrs_2024_01_26_phri_exp.rtcm3` (`31` frames) via Stage A into `BoundedEventBus`; served FastAPI on `127.0.0.1:18000` (all 12 routes HTTP `200`, CORS, `405` write block, secret scan) and Next.js `apps/web` on `127.0.0.1:13000` (HTTP `200`, safety banner & zero fabricated metrics verified); executed all 10 failure-injection tests and all NTRIP/API/bridge/DB security probes; and cleanly stopped all processes and containers.

---

## 5. Dataset Provenance

All authentic inputs were consumed strictly read-only from `/home/excellence/nlgcp-data` (verified untouched via `.venv/bin/nlgcp archive verify --verify-nested`):

| Dataset / Artifact | Path (under `/home/excellence/nlgcp-data` unless noted) | SHA-256 (Observed in E2E-01) | Role & Verification Status |
|---|---|---|---|
| 2011 NIGNET Archive | `incoming/southern-nignet/NIGNET2011.zip` | Immutable raw archive (`8ccb0045...`) | Source for `2011-12-05` (DOY 339) `ABUZ, BKFP, CGGT, OSGF, UNEC, RUST` |
| 2011-12-05 `OSGF` RINEX | Extracted read-only to derived working path | `a27ace30c5b866a60d0c282c5cc7ea12dcc5fd96f9106e571f1323f05893bb2b` | Held-out rover (`2,880` ep, `30 s`, QC `ACCEPT`) |
| 2011-12-05 `CGGT` RINEX | Extracted read-only to derived working path | `972f9b0db07ccee454afe4bb2d0eb8fc13f2c4a21dbecfac80ba8dee8a5cab9b` | Physical anchor (`216.291 km` to `OSGF`, `2,880` ep, QC `ACCEPT`) |
| 2011 B-04 Truth Coordinates | `processed/b04-coordinate-verification/b04_analysis_summary.json` | Verified in B-04 (`VERIFIED_IGS08_PPP_FLOAT`, 4-day 3D rep `1.35–2.98 mm`) | Independent `IGS08` (`2011.93149`) reference truth (`OSGF` withheld from VRS) |
| 2011 Autonomous VRS ARP | Epoch-0 SPP coordinate (`[6246481.6814, 820848.9057, 994269.8784]`) | `10.6127 m` offset from `OSGF` truth | Zero target-truth leakage (`held_out_target_observations_used_in_synthesis = false`) |
| 2024-01-26 `PHRI00NGA` RINEX | Canonical 2024 raw observation file | `a2bae005e8973aedd9a920540a8a96c77ffda4c12d1d1630d37c8610a43f24b6` | Held-out rover (`2,880` ep, `30 s`, QC `ACCEPT`) |
| 2024-01-26 `EKAK00NGA` RINEX | Canonical 2024 raw observation file | `57e1917af8ad784227ec1e2c30b5ccf5a684284d2b0a4c886ceb41c15aabb9fc` | Physical anchor (`105.553 km` to `PHRI00NGA`, `2,880` ep, QC `ACCEPT`) |
| 2024 Verified Truth Coordinates | `processed/single-base/derived-coordinates.json` | Verified Phase 2/3 PRIDE PPP-AR `3.2.8` (`VERIFIED_IGS20_PPP_AR`) | Independent `IGS20` (`2024-01-26`) reference truth |
| Recorded 2024 RTCM Stream | `processed/vrs/sprint-phase67/vrs_2024_01_26_phri_exp.rtcm3` | `3,914 B` (`31` authentic experimental VRS frames) | Stage A recorded RTCM -> `BoundedEventBus` loopback ingestion |
| Synthetic Phase 11/12 Fixtures | `services/correction-service/src/nlgcp_correction_service/pipeline.py` | Labelled `SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS` | Loopback `NLGCP_TEST` transport, API, failure-injection & security regression tests only |

---

## 6. Test Environment

| Component | Exact Version / Pinned Provenance | SHA-256 / Commit | Runtime Scope |
|---|---|---|---|
| Host OS / Python | Linux x86_64, Python `3.12.3` (`.venv/bin/python`) | Local research workstation | Strictly `127.0.0.1` loopback |
| Unmodified `RTKLIB rnx2rtkp` | `v2.4.2-p13` (`/home/excellence/.local/bin/rnx2rtkp`) | `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` (commit `71db0ffa...`) | Independent rover positioning engine |
| Unmodified `RTKLIB convbin` | `v2.4.2-p13` (`/home/excellence/.local/bin/convbin`) | `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278` (commit `71db0ffa...`) | Independent RTCM -> RINEX decoder |
| Unmodified `RTKLIB input_rtcm3` | Compiled read-only C adapter against `/home/excellence/RTKLIB` (`v2.4.2-p13`) | Commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807` | Native frame-level RTCM cross-decoder |
| Unmodified `ESA gLAB` | `v6.0.0` (`/opt/gLAB`, read-only C adapter `glab_rtcm1005_decode.c`) | Verified in B-00/B-07 | Non-RTKLIB independent CRC-24Q + `1005`/`1006`/`1008` decoder |
| `PostgreSQL / PostGIS` | Docker `postgis/postgis:17-3.5` (`nlgcp-postgres-1`) | Alembic head `9c4a7e2f1b08` (`16` public tables) | `127.0.0.1:15432` (stopped cleanly post-test) |
| `NATS JetStream` | Docker `nats:2.11-alpine --jetstream` (`nlgcp-nats-1`) | HTTP monitor `:8222`, TCP `:4222` | `127.0.0.1:4222` (stopped cleanly post-test) |
| `Redis` | Docker `redis:8-alpine` (`nlgcp-redis-1`) | Append-only enabled | `127.0.0.1:16379` (stopped cleanly post-test) |
| Go `gnss-ingestor` | Go `1.25.6` (`GOTOOLCHAIN=local`, `services/gnss-ingestor/cmd/ingestor`) | Compiled in ephemeral temp dir | `127.0.0.1:18081` (graceful SIGTERM exit `0`) |
| FastAPI Control Plane | `apps/api` via `uvicorn` (`_NoSignalUvicornServer`) | 10 `/api/v1/*` + `/health` routes | `127.0.0.1:18000` (stopped cleanly post-test) |
| Operations Centre Web App | Next.js `16.3.2` / React `19.2.8` (`apps/web`, `NEXT_TEST_WASM=1`) | Static/SSR production build | `127.0.0.1:13000` (stopped cleanly post-test) |

---

## 7. Processing Configurations

- **Network IAR (`nlgcp-fixed-vrs-v1.0`):** `constellation="G"`, `window_hours=2`, `iar_stride=2`, `nominal_step_s=30.0`, `ratio_threshold=3.0`, `min_success_rate=0.995`, `max_postfix_rms_m=0.025`, `verify_triangle_closures=True`, two-ZWD tropospheric parameterization.
- **Fixed-VRS Synthesis:** `spatial_method="planar_lcm"`, `require_interior_hull=True`, `uniform_aux_set_per_epoch=True`, zero rover observation/coordinate leakage (autonomous epoch-0 SPP ARP).
- **RTKLIB `v2.4.2-p13` Rover (`rnx2rtkp`):** `pos1-frequency=l1+l2`, `pos1-soltype=forward`, `pos1-elmask=15`, `pos1-navsys=1` (GPS), `pos2-armode=continuous`, `pos2-arlockcnt=5`, `pos2-arelmask=20`, `pos2-maxage=30`, `stats-eratio1=100`, explicit `ant2-postype=xyz`. Per-run config hashes (`config_sha256`):
  - `dec2011_ntrip_fixed_vrs_sta_off_t5` (`static, off, saas, arthres=5.0`): `c19526b6...`
  - `dec2011_ntrip_fixed_vrs_kin_off_t5` (`kinematic, off, saas, arthres=5.0`): `26822f9c...`
  - `dec2011_ntrip_causal_b05_sta_brdc_t3` & `float_off_sta_brdc_t3` (`static, brdc, saas, arthres=3.0`): `ee5fe293...`
  - `dec2011_single_base_cggt_sta_est_stec_t5` (`static, est-stec, est-ztd, arthres=5.0`): `d62c2d76...`
  - `dec2011_single_base_cggt_kin_est_stec_t5` (`kinematic, est-stec, est-ztd, arthres=5.0`): `edae2a42...`
  - `y2024_single_base_ekak_sta_est_stec_t5` (`static, est-stec, est-ztd, arthres=5.0`): `3ad65b1a...`
  - `y2024_single_base_ekak_kin_est_stec_t5` (`kinematic, est-stec, est-ztd, arthres=5.0`): `25b05271...`
- **Blind `FalseFixGuard`:** `min_ratio=5.0`, `min_persistence_epochs=3`, `max_age_s=30.0`; escape threshold defined strictly as `H_err > 0.25 m` or `3D_err > 0.40 m` against independent truth.

---

## 8. Archived-Data Results (Level 1 — Stages A–E)

### 8.1 Stage A & B: Observation Ingestion and Phase 4 QC

| Session | Dataset | Epochs | Completeness | Gaps | Median Sats | Potential Slip Flags | Phase 4 `network_rtk` Classification |
|---|---|---:|---:|---:|---:|---:|---|
| `2011_OSGF` | `2011-12-05` DOY 339 | `2,880` | `100.0%` | `0` | `18.0` | `20,290` | `ACCEPT` |
| `2011_CGGT` | `2011-12-05` DOY 339 | `2,880` | `100.0%` | `0` | `20.0` | `23,233` | `ACCEPT` |
| `2024_PHRI00NGA` | `2024-01-26` DOY 026 | `2,880` | `100.0%` | `0` | `16.0` | `27,923` | `ACCEPT` |
| `2024_EKAK00NGA` | `2024-01-26` DOY 026 | `2,880` | `100.0%` | `0` | `35.0` | `3,952` | `ACCEPT` |
| `2011_RUST` (degraded) | `2011-12-05` DOY 339 | Sampled `stride=4` | `L1=8,150`, **`L2=0`** | — | — | — | Excluded (`L2=0` outage confirmed) |
| Truncated RINEX probe | Injected corrupt header | — | — | — | — | — | Rejected (`RinexParseError = True`) |

### 8.2 Stage C, D & E: Decision Engine, Network IAR & VRS Strategy Comparison

- **Phase 8 Operational Decision Engine (`2024-01-26 PHRI00NGA`, operational `BEST=ZERO`, `VRS_GEOMETRY_ONLY`):**
  - `DesiredMode.AUTO` -> `mode=SINGLE_BASE`, `status=OK`, `selected_reference=EKAK00NGA`, `reason_code=SINGLE_BASE_SELECTED`.
  - `DesiredMode.VRS_ONLY` -> `mode=NO_CORRECTION`, `status=BLOCKED`, `reason_code=VRS_MODEL_NOT_VALIDATED`.
  - Phase 8 -> Phase 11 `DecisionBridge`: `status=BLOCKED` (`AUTHENTIC_INPUT_SOURCE_UNAVAILABLE`, `CORRECTION_MODEL_NOT_APPROVED`, `ENCODER_NOT_VALIDATED`); `OPERATIONAL_APPROVED` request raised `DecisionBridgeError`.
- **Stage D Reference-Only Two-ZWD Network IAR:**
  - `2011-12-05 quad4` (`CGGT` anchor; aux `ABUZ, BKFP, UNEC`): **`27/36` fixed baseline windows** (`40,426` fixed samples), **`0` cross-window mismatches**, **`0` loop-closure rejects**, **`51/51` (`100.0%`) exact zero narrow-lane integer triangle closures** (`CGGT-ABUZ-BKFP`: `19/19` over `4/4` windows; `CGGT-ABUZ-UNEC`: `32/32` over `6/6` windows).
  - `2024-01-26` (`EKAK00NGA` anchor; aux `ABFC00NGA, MGBO00NGA`): **`10/24` fixed baseline windows** (`7,613` fixed samples), `0` mismatches.
- **Stage E Experimental VRS Synthesis:**
  - `2011-12-05 OSGF` Fixed-VRS (`quad4_planar`): `status=FIXED_VRS_SYNTHESIZED`, `operational_approved=False`, `inside_convex_hull=True`, `2,640` epochs, `28` GPS satellites, `15,667` synthesized observations (`8,295` loop-closure verified; `16,151` observations fail-closed dropped for `<2` fixed auxiliary refs; `9` topology-step slips explicitly flagged). Observable integer-preservation audit against withheld `OSGF`: `dd_wl_frac_median = 0.0756 cyc`, `dd_if_n1_frac_median = 0.1672 cyc`, `dd_code_iono_rms = 0.9638 m` (`12,032` DD samples).
  - `2024-01-26 PHRI00NGA` Fixed-VRS (`require_interior_hull=True`): cleanly failed closed with `status=BLOCKED_INVALID_GEOMETRY`, `reason_codes=["TARGET_OUTSIDE_REFERENCE_CONVEX_HULL_EXTRAPOLATION"]`, `0` observations emitted.

---

## 9. Loopback Integration Results (Level 2)

All live backend infrastructure, control-plane services, and monitoring UI ran simultaneously on `127.0.0.1` and shut down cleanly with zero lingering listeners:

| Service / Component | Endpoint / Bind | Observed Status | Key Measured Verification |
|---|---|---|---|
| **PostgreSQL / PostGIS `17-3.5`** | `127.0.0.1:15432` | `AVAILABLE` | Alembic head `9c4a7e2f1b08` (`16` tables, all 6 B-08 tables present); `INSERT/SELECT/DELETE` TX `69.122 ms`; BOTH `OPERATIONAL_APPROVED` SQL `CHECK` constraints blocked illegal inserts; unreachable-port fail-closed in `1.493 ms`. |
| **NATS `2.11` JetStream** | `127.0.0.1:4222` & `:8222` | `AVAILABLE` | `/jsz` HTTP `73.905 ms`; live TCP `PUB/SUB` (`10/10` messages on `correction.replay.E2EPROBE`), median `0.441 ms`, p95 `0.722 ms`. |
| **Redis `8`** | `127.0.0.1:16379` | `AVAILABLE` | Live RESP `PING -> +PONG` in `1.293 ms`. |
| **Go `gnss-ingestor`** | `127.0.0.1:18081` | `HEALTHY_LOOPBACK` | Built (`GOTOOLCHAIN=local`), startup `52.386 ms`; `/health`, `/live`, `/ready`, `/status` all HTTP `200` (`0.74–0.98 ms`), honest `INGESTION_DISABLED_NO_CASTER_CONFIGURED` & `scientific_validity: not_assessed`; graceful `SIGTERM` exit `0` in `3.265 ms`. |
| **Stage A Recorded RTCM Ingestion** | In-process `b09_ingestion.py` | `PASS` | Ingested preserved `vrs_2024_01_26_phri_exp.rtcm3` (`31/31` valid frames, `0` quarantined) -> `31/31` `nlgcp.events.v1` events published & consumed in `46.973 ms` (`660.0 frames/s`). |
| **BoundedEventBus (`nlgcp.events.v1`)** | In-process | `PASS` | `200` decision events benchmarked: median `52.02 µs`, p95 `85.00 µs`, `17,299.1 events/s`, `0` evictions, `0` handler errors. |
| **Phase 11 -> 12 Synthetic Loopback** | `127.0.0.1` (`NLGCP_TEST`) | `PASS` | `generate_phase11_synthetic_bundle()` (`2.546 ms`) -> `CorrectionGenerator.handoff()` -> caster -> client received `3/3` frames (`1005/1074/1084`, `ok=True`); standalone `scripts/run_phase12_lab_demo.py` also exited `0` (`135/135 B`, `convbin` + native `input_rtcm3` PASS). |
| **FastAPI Control Plane (`apps/api`)** | `127.0.0.1:18000` | `PASS` | Startup `763.374 ms`; **`12/12` routes HTTP `200`** (median `2.434 ms`, p95 `3.208 ms`); loopback CORS allowed, untrusted origin denied, `POST /api/v1/stations` -> `405`, `0` secret leaks. |
| **Operations Centre UI (`apps/web`)** | `127.0.0.1:13000` | `PASS` | Next.js `16.3.2` (`NEXT_TEST_WASM=1`) startup `2,270.4 ms`; HTTP `200`; `OPERATIONAL APPROVAL: FORBIDDEN` banner, Reference Stations & RTCM/NTRIP sections present; zero fabricated metrics (`99%` / `OPERATIONAL_APPROVED` absent). |

---

## 10. RTCM Validation Results (Stage F — 3 Independent Decoder Families)

Protocol correctness is reported strictly separately from positioning accuracy:

| Authentic 24h Stream (`2011-12-05 OSGF`) | Bytes & SHA-256 | Clean-Room `spec_decoder.py` | Unmodified `RTKLIB convbin` | Unmodified `RTKLIB input_rtcm3` | Unmodified `ESA gLAB v6.0.0` | Commercial Hardware |
|---|---|---|---|---|---|---|
| **Fixed-VRS `quad4_planar`** (`1005` + `1074`, `station_id=2077`) | `300,508 B` (`4184a7f2...`) | `2,641/2,641` decoded (`1×1005`, `2,640×1074`), `0` CRC fails, `0` stray, `truncated=False` | `rc=0`, `2,640` epochs, `G: [C1C, L1C, S1C, C2P, L2P, S2P]` | `2,641` events (`1×1005`, `2,640×1074`), `0` CRC errors, `0` decode errors, `0` trailing | `2,641/2,641` CRC-24Q pass, `1005` exact ARP `[6246481.6814, 820848.9057, 994269.8784]`, `ref_sta_ind=1` (`2,640` MSM4 CRC-only) | `BLOCKED_HARDWARE_ACCESS` |
| **Causal B-05 VRS `quad4`** (`1005` + `1074`, `station_id=72`) | `369,597 B` (`b5df2b39...`) | `2,879/2,879` decoded (`1×1005`, `2,878×1074`), `0` CRC fails, `0` stray, `truncated=False` | `rc=0`, `2,878` epochs, `G: [C1C, L1C, S1C, C2P, L2P, S2P]` | `2,879` events (`1×1005`, `2,878×1074`), `0` CRC errors, `0` decode errors, `0` trailing | `2,879/2,879` CRC-24Q pass, `1005` exact ARP `[6246481.6814, 820848.9057, 994269.8784]`, `ref_sta_ind=1` (`2,878` MSM4 CRC-only) | `BLOCKED_HARDWARE_ACCESS` |

Additionally, the native B-06/B-07/Fixed-VRS pytest suites (`RTKLIB_SOURCE=/home/excellence/RTKLIB`, `/opt/gLAB`) verified synthetic multi-GNSS `1006 + 1007 + 1008 + 1020 + 1033 + 1074 + 1084 + 1094 + 1230` decoding cleanly (`25/25` native + spec tests PASS).

---

## 11. NTRIP Delivery Results (Stage G — Local `127.0.0.1` Full 24h Streams)

| Delivered Authentic 24h Stream | Mountpoint | Frames Sent / Recv | Frames Lost | Bytes Sent / Recv | SHA-256 Match (Byte-Exact) | FIFO Order | Caster / Client CRC Fails | Publish Time | Delivery Time | Effective Throughput |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| **Fixed-VRS `quad4_planar`** | `/NLGCP_VRS_EXP` | `2,641 / 2,641` | `0` | `300,508 / 300,508` | `True` (`4184a7f2...`) | `True` | `0 / 0` | `612.271 ms` | `856.602 ms` | `3,083.1 fr/s` (`342.6 KB/s`) |
| **Causal B-05 VRS `quad4`** | `/NLGCP_VRS_EXP` | `2,879 / 2,879` | `0` | `369,597 / 369,597` | `True` (`b5df2b39...`) | `True` | `0 / 0` | `735.876 ms` | `957.520 ms` | `3,006.7 fr/s` (`376.9 KB/s`) |
| **Offline Float VRS `quad4`** | `/NLGCP_VRS_EXP` | `2,881 / 2,881` | `0` | `371,021 / 371,021` | `True` (`7ba6b79c...`) | `True` | `0 / 0` | `708.365 ms` | `954.571 ms` | `3,018.1 fr/s` (`379.6 KB/s`) |

All three streams transited authenticated HTTP/1.1 NTRIP v2.0 TCP sockets on `127.0.0.1` with zero dropped frames, zero CRC errors, and exact SHA-256 preservation. Notice that **loopback delivery proves software transport integrity only — it does NOT constitute live CORS or public internet NTRIP validation**.

---

## 12. RTKLIB Rover Results (Stage H — Consuming NTRIP Client Output & Physical Baselines)

All 8 full-24-hour (`2,880`-epoch, `30.0 s`) runs completed cleanly with `100.0%` solution availability:

| Run ID | Source Pathway | Mode / Iono / Tropo / `arthres` | Epochs | Raw `Q=1` | Guard FIX (`%`) | Float `%` | Single `%` | Resets | Guard TTFF (s) | Runtime (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dec2011_ntrip_fixed_vrs_sta_off_t5` | **Live NTRIP Fixed-VRS** (`convbin`) | `static / off / saas / 5.0` | `2,880` | `59` | `14 (0.49%)` | `89.17%` | `8.78%` | `8` | `24,240` | `13.90` |
| `dec2011_ntrip_fixed_vrs_kin_off_t5` | **Live NTRIP Fixed-VRS** (`convbin`) | `kinematic / off / saas / 5.0` | `2,880` | `28` | `25 (0.87%)` | `90.24%` | `8.78%` | `6` | `42,090` | `13.07` |
| `dec2011_ntrip_causal_b05_sta_brdc_t3` | **Live NTRIP Causal B-05** (`convbin`) | `static / brdc / saas / 3.0` | `2,880` | `55` | `14 (0.49%)*` | `98.06%` | `0.03%` | `4` | `8,100*` | `15.66` |
| `dec2011_ntrip_float_off_sta_brdc_t3` | **Live NTRIP Float VRS** (`convbin`) | `static / brdc / saas / 3.0` | `2,880` | `33` | `0 (0.00%)` | `98.85%` | `0.00%` | `9` | `None` | `15.10` |
| `dec2011_single_base_cggt_sta_est_stec_t5` | Physical Single-Base `CGGT` (`216.3 km`) | `static / est-stec / est-ztd / 5.0` | `2,880` | `689` | `565 (19.62%)` | `76.08%` | `0.00%` | `29` | `32,340` | `183.05` |
| `dec2011_single_base_cggt_kin_est_stec_t5` | Physical Single-Base `CGGT` (`216.3 km`) | `kinematic / est-stec / est-ztd / 5.0` | `2,880` | `729` | `595 (20.66%)` | `74.69%` | `0.00%` | `26` | `32,340` | `184.68` |
| `y2024_single_base_ekak_sta_est_stec_t5` | Physical Single-Base `EKAK` (`105.6 km`) | `static / est-stec / est-ztd / 5.0` | `2,880` | `1,076` | `1,062 (36.88%)` | `62.64%` | `0.00%` | `33` | `10,260` | `195.74` |
| `y2024_single_base_ekak_kin_est_stec_t5` | Physical Single-Base `EKAK` (`105.6 km`) | `kinematic / est-stec / est-ztd / 5.0` | `2,880` | `899` | `891 (30.94%)` | `68.78%` | `0.00%` | `24` | `11,760` | `195.08` |

*\*Note: All 14 `Q=1` guard-passed epochs on float-levelled `dec2011_ntrip_causal_b05_sta_brdc_t3` were **wrong-integer false fixes** (see Section 13), proving why RTKLIB `Q=1` status must never be equated with validated centimetre accuracy.*

---

## 13. Independent Positioning Accuracy (Stage I — vs. PRIDE PPP-AR Truth)

Evaluated strictly against independent B-04 `IGS08` (`2011.93149`, 4-day 3D repeatability `2.98 mm`) and verified `IGS20` (`2024-01-26`, 45 fixed ambiguities) PRIDE PPP-AR `3.2.8` coordinates:

| Run ID | Independent Truth | All-Epoch H RMSE (m) | All-Epoch H Median (m) | All-Epoch H P95 (m) | All-Epoch V RMSE (m) | All-Epoch 3D RMSE (m) | Guard-FIX H RMSE (m) | Guard-FIX V RMSE (m) | False-Fix Escapes (`>0.25m H` or `>0.40m 3D`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dec2011_ntrip_fixed_vrs_sta_off_t5` | B-04 `OSGF` `IGS08` | **`0.3194`** | `0.0759` | `0.8561` | `1.2240` | `1.2650` | **`0.0468`** | **`0.0168`** | **`0`** |
| `dec2011_ntrip_fixed_vrs_kin_off_t5` | B-04 `OSGF` `IGS08` | `1.2943` | `0.4336` | `1.7300` | `2.4046` | `2.7308` | `0.1477` | `0.1825` | **`0`** |
| `dec2011_ntrip_causal_b05_sta_brdc_t3` | B-04 `OSGF` `IGS08` | `0.6847` | `0.1383` | `1.2547` | `1.3773` | `1.5381` | `0.3352` *(FALSE)* | `1.3103` *(FALSE)* | **`14 / 14`** |
| `dec2011_ntrip_float_off_sta_brdc_t3` | B-04 `OSGF` `IGS08` | `0.5570` | `0.1409` | `1.0373` | `1.1235` | `1.2539` | `N/A` (`0` FIX) | `N/A` | `0` |
| `dec2011_single_base_cggt_sta_est_stec_t5` | B-04 `OSGF` `IGS08` | **`0.0387`** | `0.0086` | `0.0233` | `0.1082` | `0.1149` | **`0.0107`** | **`0.0063`** | **`0`** |
| `dec2011_single_base_cggt_kin_est_stec_t5` | B-04 `OSGF` `IGS08` | **`0.1443`** | `0.0300` | `0.3715` | `0.3061` | `0.3385` | **`0.0210`** | **`0.0198`** | **`0`** |
| `y2024_single_base_ekak_sta_est_stec_t5` | Verified `PHRI` `IGS20` | **`0.0259`** | `0.0067` | `0.0389` | **`0.0307`** | **`0.0401`** | **`0.0092`** | **`0.0265`** | **`0`** |
| `y2024_single_base_ekak_kin_est_stec_t5` | Verified `PHRI` `IGS20` | **`0.0833`** | `0.0158` | `0.2410` | `0.2613` | `0.2743` | **`0.0139`** | **`0.0529`** | **`0`** |

**Key Scientific Conclusions:**
1. **Live NTRIP Transport Introduced Zero Positioning Degradation:** `dec2011_ntrip_fixed_vrs_sta_off_t5` (`H=0.3194 m`, `14` FIX at `4.68 cm H / 1.68 cm V`, `0` escapes) and `dec2011_ntrip_fixed_vrs_kin_off_t5` (`H=1.2943 m`, `25` FIX at `14.77 cm H / 18.25 cm V`, `0` escapes) matched the direct offline Fixed-VRS sprint results identically.
2. **Integer Preservation Matters Scientifically:** On the exact same live NTRIP pathway, float-levelled Causal B-05 VRS suffered `14/14` false-fix escapes (`0.3352 m H / 1.3103 m V`), whereas integer-preserving Fixed-VRS achieved `0` escapes and halved static horizontal RMSE (`0.6847 m -> 0.3194 m`).
3. **Physical Single-Base `est-stec + est-ztd` Remains Best Full-Day at `105–216 km`:** Because `Fixed-VRS` fail-closed drops unfixed auxiliary satellites (`8.78%` `SINGLE` epochs vs `0.00%` on physical baselines) at Nigeria's wide `200–520 km` reference spacing, physical single-base `est-stec + est-ztd` remains decisively stronger full-day (`2.59–3.87 cm` static H, `8.33–14.43 cm` kinematic H, `19.6%–36.9%` FIX, `0` escapes).

---

## 14. Latency and Performance Measurements (Laboratory Loopback Only)

> **Scope Restriction (`LABORATORY_LOOPBACK_BENCHMARK_ONLY_NOT_NATIONAL_SCALE_CAPACITY`):** All metrics below were measured on a single local workstation over `127.0.0.1` loopback with single/small-count lab clients. They MUST NOT be extrapolated into national-scale concurrent rover capacity claims.

| Subsystem / Pipeline Stage | Measured Metric | Observed Value |
|---|---|---:|
| End-to-end validation runner total wall time (Levels 1–4, 4-worker RTKLIB) | Wall / CPU user / CPU sys / Peak RSS | `430.06 s` / `163.48 s` / `3.50 s` / `889.22 MiB` |
| Stage A RINEX archived observation loading (2011 + 2024) | Duration | `32,980.0 ms` (`32.98 s`) |
| Stage B Phase 4 QC (4 full-24h sessions + corrupt/outage audit) | Duration | `6,743.7 ms` |
| Stage D Reference-only 2-ZWD Network IAR (`2011-12-05 quad4`, 24h) | Duration | `43.934 s` |
| Stage E Fixed-VRS synthesis (`2,640` epochs, `15,667` obs) | Duration | `6.972 s` (`2.64 ms/epoch`) |
| Stage F RTCM encoding (`2,641` frames, `300,508 B`) | Duration / Rate | `2,591.44 ms` / `1,019.1 frames/s` |
| Stage G Live `127.0.0.1` NTRIP delivery (`2,641` frames, `300,508 B`) | Caster startup / Publish / Delivery / Rate | `1.376 ms` / `612.271 ms` / `856.602 ms` / `3,083.1 fr/s` (`342.6 KB/s`) |
| Stage A Recorded RTCM ingestion -> `BoundedEventBus` (`31` frames) | Duration / Rate | `46.973 ms` / `660.0 frames/s` |
| `BoundedEventBus` in-process pub/sub (`200` events) | Median / P95 / Throughput | `52.02 µs` / `85.00 µs` / `17,299.1 events/s` |
| `NATS 2.11` JetStream live TCP PUB/SUB (`10` messages) | Median / P95 / `/jsz` HTTP | `0.441 ms` / `0.722 ms` / `73.905 ms` |
| `PostgreSQL / PostGIS 17-3.5` | Connect / `INSERT+READ+DELETE` TX / Fail detect | `19.589 ms` / `69.122 ms` / `1.493 ms` |
| `Redis 8` | `PING` RTT | `1.293 ms` |
| Go `gnss-ingestor` (`127.0.0.1:18081`) | Startup / HTTP `/health../status` / Shutdown | `52.386 ms` / `0.74–0.98 ms` / `3.265 ms` |
| FastAPI `/api/v1/*` (`127.0.0.1:18000`, 12 routes) | Startup / Median / P95 | `763.374 ms` / `2.434 ms` / `3.208 ms` |
| Next.js Operations Centre (`127.0.0.1:13000`) | Startup (`NEXT_TEST_WASM=1`) | `2,270.4 ms` |
| Caster restart & client reconnection recovery | Restart recovery / Total roundtrip | `252.29 ms` / `505.00 ms` |

---

## 15. Failure-Injection Results

All 10 controlled failure-injection & recovery tests executed cleanly and passed fail-closed:

| # | Injected Failure Scenario | Expected Safe Behaviour | Observed Result | Status |
|---|---|---|---|---|
| 1 | **Missing reference station observations** (2 coords, 1 dataset) | Refuse synthesis fail-closed (`BLOCKED_INVALID_GEOMETRY`) | `status=BLOCKED_INVALID_GEOMETRY`, `INSUFFICIENT_OR_MISMATCHED_REFERENCES_MIN_3_REQUIRED` | `PASS` |
| 2 | **Malformed RTCM bytes** (`\x00\x01\x02GARBAGE_NOT_RTCM`) | Skip stray bytes without crashing; continue framing valid packets | `1` valid frame recovered cleanly after garbage + corrupt prefix | `PASS` |
| 3 | **Invalid RTCM CRC-24Q** (flipped trailing checksum byte) | Quarantine corrupt frame, never publish to correction bus, emit `AUDIT_SECURITY` | `frames_quarantined=1`, `frames_valid_passed=1`, `security_audit_events=1` | `PASS` |
| 4 | **Event bus subscriber exception (`E2E-11`)** | Isolate fault, increment `handler_errors_total`, deliver subsequent events | `handler_errors_total=1`, subsequent event `fi-2` delivered cleanly | `PASS` |
| 5 | **Database unavailability** (connect to unreachable `127.0.0.1:15999`) | Fail closed immediately with explicit `psycopg.Error` | Caught deterministically in `1.493 ms` (`db_interruption_fail_closed=True`) | `PASS` |
| 6 | **NTRIP client disconnect** | Clean socket release and client completion without leaking threads/FDs | Clean disconnect (`r_before.ok=True`), `0` lingering clients | `PASS` |
| 7 | **Caster restart & client reconnection (`E2E-12`)** | Clean shutdown, fresh restart, client reconnects under `ReconnectPolicy` | `r_after.ok=True`, `1/1` frame received, `restart_recovery_ms=252.29 ms` | `PASS` |
| 8 | **Stale observations (`E2E-13`, `age_s=60s > 30s`)** | Reject fix claim fail-closed in `FalseFixGuard` | `validated_fix_epochs=0`, `stale_age` recorded in rejection histogram | `PASS` |
| 9 | **Insufficient station geometry (<3 references / exterior hull, `E2E-03`)** | Fail closed (`BLOCKED_INVALID_GEOMETRY`) | Both 2-station sparse (`INSUFFICIENT_OR_MISMATCHED_REFERENCES_MIN_3_REQUIRED`) and 2024 exterior `PHRI00NGA` (`TARGET_OUTSIDE_REFERENCE_CONVEX_HULL_EXTRAPOLATION`) blocked | `PASS` |
| 10 | **Invalid ambiguity information (`E2E-06`, unfixed IAR / `0.35 cyc` offset)** | Reject fix claim fail-closed (`REJECTED_FALSE_FIX`) | `validated_fix_epochs=0`, `upstream_network_iar_unfixed=1`, `fractional_cycle_offset=1` | `PASS` |

---

## 16. Security Assessment

### 16.1 Live Loopback Security Probes Executed in `NLGCP-E2E-01` (`E2E-15`)

- **NTRIP Caster Controls (`127.0.0.1`):** Missing auth -> HTTP `401` (`True`); wrong password -> HTTP `401` (`True`); unknown mountpoint -> HTTP `404` (`True`); disallowed `DELETE` method -> HTTP `405` (`True`); slowloris incomplete header closed by `SEC-07` cumulative deadline in `1,002.9 ms` (`True`); credentials redacted from `repr(caster.config)` (`SEC-09`: `True`); non-loopback `0.0.0.0` bind rejected with `ValueError` (`True`).
- **Operational Classification Guards (Defense in Depth across 5 Layers):**
  1. `LocalNtripCaster.publish_raw_frame(..., OPERATIONAL_APPROVED)` -> `PublicationError` (`True`).
  2. `MountpointBroker.publish_experimental_vrs_frames(..., mode="VRS")` -> `PublicationError` (`True`).
  3. `DecisionBridge` (`OPERATIONAL_APPROVED`) -> `DecisionBridgeError` (`True`).
  4. `BoundedEventBus` (`OPERATIONAL_APPROVED`) -> `EventContractError` (`True`).
  5. **PostgreSQL SQL `CHECK` Constraints (`9c4a7e2f1b08`):** `ntrip_mountpoints.operational_approved = true` -> `CheckViolation` (`True`); `rtcm_generation_runs.classification = 'OPERATIONAL_APPROVED'` -> `CheckViolation` (`True`).
- **Control-Plane API Security (`apps/api`):** All 12 endpoints strictly read-only (`POST /api/v1/stations` -> HTTP `405`); CORS strictly restricted to `127.0.0.1`/`localhost` ports `3000`/`13000` (`https://untrusted.example` receives no `Access-Control-Allow-Origin` header); zero client or source secrets present in any API response or fault ring buffer.

### 16.2 Security Findings Register Status (`SEC-01` – `SEC-14`)

| Security ID | Severity | Current Status (Post B-08 + E2E-01) | Blocks Non-Loopback / Production? | Summary |
|---|---|---|---|---|
| `SEC-01` | CRITICAL | **OPEN (Phase 15)** | **YES** | Plaintext HTTP Basic Auth / NTRIP v1 SOURCE without TLS. |
| `SEC-02` | CRITICAL | **OPEN (Phase 15)** | **YES** | Plaintext in-memory credential store (no Argon2/bcrypt, rotation, ACLs); unauthenticated `apps/api`. |
| `SEC-03` | HIGH | **REMEDIATED (B-08)** | Mitigated in lab | Pre-auth concurrency semaphore enforced in `caster.py`. |
| `SEC-04` | HIGH | **REMEDIATED (B-08)** | Mitigated in lab | Single-writer source mountpoint lock & `max_sources` enforced in `caster.py`. |
| `SEC-05` | HIGH | **REMEDIATED (B-08)** | Mitigated in lab | Go `gnss-ingestor` `http.Server` ReadHeader/Read/Write/Idle timeouts enforced & unit-tested. |
| `SEC-06` | HIGH | **OPEN (Phase 15)** | **YES** | `compose.yml` defaults `POSTGRES_PASSWORD=CHANGE_ME`; local NATS/Redis lack auth & TLS. |
| `SEC-07` | MEDIUM | **REMEDIATED (B-08, verified live)** | Mitigated in lab | Cumulative monotonic header deadline closed slowloris probe in `1,002.9 ms`. |
| `SEC-08` | MEDIUM | **OPEN (Phase 15)** | Policy review | Unauthenticated source-table disclosure enabled by default. |
| `SEC-09` | MEDIUM | **REMEDIATED (B-08, verified live)** | Mitigated in lab | `repr=False` redacts credential fields from `CasterConfig`/`ClientConfig`. |
| `SEC-10` | MEDIUM | **OPEN (Phase 15)** | **YES** | `services/correction-service` lacks Dockerfile/Compose service & container vulnerability scanning. |
| `SEC-11` | LOW | **REMEDIATED (B-08, verified live)** | Mitigated in lab | Structured audit logs emitted on `405` and source-push auth/mountpoint failures. |
| `SEC-12` | LOW | **OPEN (Phase 15)** | No | `fetch_sourcetable()` malformed-response error accounting in `client.py`. |
| `SEC-13` | LOW | **OPEN (Phase 15)** | No | Chronically stalled subscriber eviction policy vs queue drop accounting. |
| `SEC-14` | INFO | **VERIFIED_LAB_CONTROL** | No | 8 verified lab controls intact across `make check` and `tests/e2e`. |

---

## 17. Dashboard Integration Status

- **Implementation (`apps/web/app/ops-dashboard.tsx`, `page.tsx`, `layout.tsx`, `style.css`):** Upgraded the Phase 1 static placeholder into a strictly **read-only Operations Centre dashboard** fetching live telemetry exclusively from FastAPI `/api/v1/*` (`health/summary`, `stations`, `correction/engine/status`, `correction/rtcm/stats`, `caster/status`, `caster/clients`, `caster/mountpoints`, `diagnostics`, `diagnostics/errors`, `readiness/scientific`).
- **Four Required Monitoring Panels Covered Honestly:**
  1. *Reference Stations:* Displays B-04 verified coordinate provenance (`9` historical stations), explicitly showing `live_stream_connected: false`, `live_cors_ingestion_status: BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS`, and `NOT AVAILABLE` for live latency/missing-epoch telemetry.
  2. *Processing & Scientific Readiness:* Displays operational `Phase 6 = ZERO`, `Phase 7 = VRS_GEOMETRY_ONLY`, `Phase 8 Auto VRS = BLOCKED`, `Fixed-VRS = AUTHENTIC_DATA_VALIDATED_RESEARCH_ONLY_NOT_OPERATIONAL`, active blockers, and RTCM generation counters.
  3. *RTCM & NTRIP Caster:* Displays attached caster status, `127.0.0.1_LOOPBACK_ONLY` boundary, mountpoint classifications (`operational_approved: false`), active client sessions, and message-family registry statuses.
  4. *System Health & Security:* Displays process health vs scientific readiness separation, `database_status`, `nats_status`, `ingestor_status` (`UNKNOWN` when unattached), `BoundedEventBus` counters, registered security finding counts (fixed by Defect #3), and recent redacted caster fault events.
- **Verification:** `npm --prefix apps/web run lint` (`eslint --max-warnings=0`), `tsc --noEmit`, and `next build --webpack` exited `0`; live Next.js server (`127.0.0.1:13000`, `NEXT_TEST_WASM=1`) served HTTP `200` with safety banner and zero fabricated metrics.

---

## 18. Hardware Validation Status (`BLOCKED_HARDWARE_ACCESS`)

Physical commercial GNSS rover testing was **NOT performed** because no physical commercial RTK receiver or field test range is connected to this environment. This is explicitly classified as **`BLOCKED_HARDWARE_ACCESS`** (not a software failure).

### Commercial Rover Interoperability Readiness Specification (Prepared for Phase 16 Field Validation)

| Compatibility Check | Target Receivers (Trimble / Leica / Septentrio / u-blox ZED-F9P) | Current NLGCP Readiness | Remaining Prerequisite Before Field Test |
|---|---|---|---|
| **NTRIP v2.0 / v1.0 Transport** | HTTP/1.1 Basic Auth (`Ntrip-Version: Ntrip/2.0`) & HTTP/1.0 fallback | Loopback verified (`127.0.0.1`); RFC-compliant source table & auth | TLS termination (`SEC-01`), production credential store (`SEC-02`), controlled public/VPN endpoint |
| **Rover NMEA GGA Reception** | Periodic `$GPGGA`/`$GNGGA` uplink for VRS placement | `LocalNtripCaster` logs/accepts client connection; dynamic per-client VRS synthesis loop not yet wired | Wire live GGA parser -> autonomous VRS placement & per-session stream generator |
| **Station ARP & Antenna (`1005/1006`, `1007/1008/1033`)** | Exact ECEF ARP + `0.1710 m` antenna height + receiver/antenna descriptors | Encoded & 3-decoder verified (`1005/1006/1008` in RTKLIB + ESA gLAB v6.0.0) | Validate receiver-specific IGS ANTEX matching (`TRM59800.00 NONE`) on live hardware |
| **Multi-GNSS MSM4 + GLONASS Bias (`1074/1084/1094`, `1020`, `1230`)** | GPS + GLONASS (with FCN via `1020` & code-phase bias `1230`) + Galileo | Synthetic 3-decoder verified; authentic GPS `1074` verified end-to-end | Run authentic multi-GNSS live stream (`1020 + 1230 + 1074 + 1084 + 1094`) with real rover hardware |
| **Reference Frame & Coordinate Datum** | Consistent ITRF2020/IGS20 alignment with rover datum | Verified `IGS08` (2011) & `IGS20` (2024) | Publish explicit real-time datum metadata matching live Nigerian CORS monuments |
| **Independent Field Truth Benchmark** | Static/kinematic rover over surveyed Nigerian control pillar (`< 2 cm` 3D truth) | `BLOCKED_HARDWARE_ACCESS` | Execute controlled Phase 16 field campaign with independent PRIDE PPP-AR static truth |

---

## 19. Limitations and Unresolved Defects

1. **Three Defects Resolved During `NLGCP-E2E-01`:** `v1_router.py:227` (`defn.rtcm_format` -> `defn.format_name`), `publisher.py:335` (`VRS_EXPERIMENTAL_FIXED` mode acceptance on isolated experimental mountpoint), and `v1_router.py:99` (`"security_findings"` JSON key lookup).
2. **Remaining Architectural Disconnections:**
   - **Go Ingestor -> NATS JetStream Wire-Up:** `services/gnss-ingestor` runs cleanly on `:18081`, but live RTCM frame parsing & publishing to `nlgcp.events.v1` currently runs in Python (`b09_ingestion.py`), not yet inside the Go service against live NATS JetStream streams.
   - **In-Process vs Distributed Control Plane:** `apps/api` reads attached caster/event-bus state in-process via `ControlPlaneState` rather than subscribing to distributed NATS JetStream subjects and querying PostgreSQL control-plane tables live.
   - **Scaffold-Only Services:** `services/nrtk-engine` (C++/CMake) and `services/station-monitor` (README-only) do not yet host production daemons; scientific processing runs in Python.
   - **Offline vs Real-Time Rover Processing:** `RTKLIB rnx2rtkp` is a post-mission RINEX processor (`convbin -> rnx2rtkp`); continuous real-time `rtkrcv` streaming and live rover GGA-driven VRS generation remain future milestones.
   - **Host Node/SWC Constraint:** Running `apps/web` (`Next.js 16.3.2`) on this host requires `NEXT_TEST_WASM=1` to avoid a native `@next/swc-linux-x64-gnu` `SIGBUS` during `next start` / `next build`.
3. **Remaining Scientific & Operational Blockers:**
   - **Low Full-Day VRS FIX Availability (`0.49%–0.87%` on `2011-12-05 quad4`; `0.5%–7.4%` across 2011):** Driven by Nigeria's sparse `200–520 km` historical reference spacing and equatorial ionospheric scintillation; dense `<70 km` CORS geometry is needed for operational VRS FIX availability.
   - **Exterior Hull Blocking:** `2024-01-26 PHRI00NGA` lies outside the `ABFC–EKAK–MGBO` convex hull and rightly fails closed (`BLOCKED_INVALID_GEOMETRY`).
   - **External Access & Hardware:** Live Nigerian CORS ingestion (`BLOCKED_EXTERNAL_ACCESS`) and physical commercial receiver field testing (`BLOCKED_HARDWARE_ACCESS`).
   - **Phase 15 Production Security:** 7 open items (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`), including TLS, credential hashing/RBAC, API authentication, and `correction-service` containerization.

---

## 20. Overall Acceptance Assessment

### 20.1 Validation Matrix (`E2E-01` through `E2E-15` — `15 / 15` PASS)

| Test ID | Scenario | Expected Behaviour | Actual Observed Outcome | Status |
|---|---|---|---|---|
| `E2E-01` | Valid archived GNSS observations -> ingestion & QC | Successful ingestion & QC `ACCEPT` on verified 2011/2024 sessions | `2011 OSGF=ACCEPT, CGGT=ACCEPT; 2024 PHRI=ACCEPT, EKAK=ACCEPT` | `PASS` |
| `E2E-02` | Missing or corrupted observations -> QC rejection | Corrupted RINEX & Dec 2011 `RUST` `L2=0%` outage detected/rejected | `truncated_rejected=True, RUST_L2_obs=0 (L1=8,150)` | `PASS` |
| `E2E-03` | Insufficient reference stations / outside-hull extrapolation | Fail-closed `BLOCKED_INVALID_GEOMETRY` | `2024_PHRI=BLOCKED_INVALID_GEOMETRY, sparse2=BLOCKED_INVALID_GEOMETRY` | `PASS` |
| `E2E-04` | Valid network observations -> Network processing & Phase 8 decision | Network IAR loop closures & fail-closed Phase 8 operational routing | `quad4_fixed=27/36 (51/51 zero closures), AUTO=SINGLE_BASE, VRS_ONLY=NO_CORRECTION` | `PASS` |
| `E2E-05` | Valid fixed-VRS inputs -> Experimental VRS synthesis | `FIXED_VRS_SYNTHESIZED`, `operational_approved=False`, integer preservation | `status=FIXED_VRS_SYNTHESIZED, obs=15,667, dd_wl_med=0.0756 cyc` | `PASS` |
| `E2E-06` | Invalid ambiguity information -> `FLOAT_ONLY` or rejection | Unfixed IAR & fractional cycle offset rejected fail-closed | `validated_fix_epochs=0; upstream_network_iar_unfixed=1, fractional_cycle_offset=1` | `PASS` |
| `E2E-07` | Valid RTCM generation -> Independent 3-decoder acceptance | `0` CRC/decode errors on `spec_decoder`, `RTKLIB convbin/native`, `ESA gLAB v6.0.0` | `2,641/2,641` decoded (`Fixed-VRS`) & `2,879/2,879` (`Causal B-05`), `0` CRC fails | `PASS` |
| `E2E-08` | Local NTRIP distribution -> Stream delivery over `127.0.0.1` | Byte-exact delivery, `0` loss, exact FIFO ordering | `Fixed-VRS 2,641/2,641 (300,508 B), byte_exact=True, 856.602 ms`; Causal & Float also byte-exact | `PASS` |
| `E2E-09` | RTKLIB rover processing of NTRIP-received stream | Reproducible static & kinematic solutions from NTRIP client output | `sta H=0.3194 m (gFix=14, esc=0); kin H=1.2943 m (gFix=25, esc=0)` | `PASS` |
| `E2E-10` | Independent position comparison vs PRIDE PPP-AR reference | Accuracy verified against independent B-04 `IGS08` & `IGS20` truth | `2011 Fixed-VRS sta=0.3194 m (FIX=4.68 cm); 2011 SB=3.87 cm; 2024 PHRI SB=2.59 cm (0 esc)` | `PASS` |
| `E2E-11` | Event bus interruption -> Controlled recovery | Fault isolated, counted, subsequent events delivered | `handler_errors_total=1, recovered_event_ids=['fi-2']` | `PASS` |
| `E2E-12` | NTRIP disconnection & caster restart -> Reconnection evaluation | Clean socket release, restart, and client reconnection | `r_before.ok=True, r_after.ok=True, recovery_ms=252.29 ms` | `PASS` |
| `E2E-13` | Stale observations -> Correction rejection | `age_s=60 s > 30 s` rejected by `FalseFixGuard` | `validated_fix_epochs=0, stale_age=1` | `PASS` |
| `E2E-14` | Dashboard monitoring -> Accurate read-only system-state reporting | All 10 `/api/v1` endpoints + Next.js Operations Centre live, zero fake stats | `API 12/12 HTTP 200 (med=2.434 ms), Web HTTP 200, safety banner & zero fake metrics` | `PASS` |
| `E2E-15` | Security control verification -> Unauthorized & operational blocks | `401/404/405`, slowloris timeout, non-loopback blocked, `OPERATIONAL_APPROVED` blocked at API/caster/bridge/DB | All loopback NTRIP, API, CORS, bridge, event-bus, and PostgreSQL `CHECK` probes passed | `PASS` |

### 20.2 Explicit 8-Question Final Verdict

1. **What works end to end?**
   The complete archived-data research-to-delivery pipeline works end to end on `127.0.0.1` loopback: authentic Nigerian RINEX ingestion -> Phase 4 QC -> two-ZWD Network IAR & Fixed-VRS / Causal VRS synthesis -> RTCM `1005/1074` encoding (3-decoder verified) -> live authenticated `LocalNtripCaster` -> `LocalNtripClient` (byte-exact `2,641/2,641` frames, `300,508 B`) -> unmodified `RTKLIB convbin` + `rnx2rtkp` -> `FalseFixGuard` & independent PRIDE PPP-AR accuracy evaluation. Separately, the live local control-plane stack (PostGIS `9c4a7e2f1b08`, NATS JetStream, Redis, Go `gnss-ingestor`, Stage A recorded RTCM ingestion -> `BoundedEventBus`, FastAPI `/api/v1/*`, and read-only Next.js Operations Centre dashboard) runs together cleanly on loopback.
2. **What works only in isolated tests?**
   Multi-GNSS RTCM `1006/1007/1008/1020/1033/1084/1094/1230` encoding/3-decoder cross-checks, Go `gnss-ingestor` NTRIP client library (`internal/ntrip`), C++ `services/nrtk-engine` CTest scaffold (`1/1`), `DecisionBridge` operational single-base RTCM emission (requires live admitted authentic input), and NATS JetStream pub/sub (verified directly on `:4222` but not yet wired as the live transport between Go ingestor, Python correction engine, and FastAPI).
3. **What has been validated using authentic Nigerian GNSS data?**
   - `2011-12-05` (`IGS08`, `OSGF` + `ABUZ/BKFP/CGGT/UNEC` + `RUST` outage) and `2024-01-26` (`IGS20`, `PHRI00NGA/EKAK00NGA/ABFC00NGA/MGBO00NGA`): Stage A/B QC, Stage C/D causal atmosphere & two-ZWD network IAR (`51/51` zero triangle closures in E2E-01; `583/583` in Fixed-VRS sprint), Stage E Fixed-VRS vs Causal B-05 vs Float VRS vs Single-Base, Stage F 3-decoder RTCM `1005/1074` validation, Stage G live `127.0.0.1` NTRIP delivery (`2,641/2,879/2,881` frames), Stage H/I `RTKLIB` positioning against independent PRIDE PPP-AR truth (Single-Base `est-stec`: `2.59–3.87 cm` static H, `8.33–14.43 cm` kinematic H, `0` escapes; NTRIP Fixed-VRS: `31.94 cm` static H with `14` FIX at `4.68 cm` H and `0` escapes; NTRIP Causal B-05: `14/14` false-fix escapes), and Stage A recorded RTCM ingestion (`31/31` frames of preserved `vrs_2024_01_26_phri_exp.rtcm3`).
4. **What has only been tested synthetically?**
   Multi-GNSS `1007/1008/1020/1033/1084/1094/1230` RTCM streams, Phase 11->12 `NLGCP_TEST` demo (`135 B`), GLONASS FDMA IFPB fail-closed unit gates, injected failure-mode & reconnect tests (`E2E-06`, `E2E-11`, `E2E-12`, `E2E-13`), and loopback API/caster security probes (`E2E-15`).
5. **What remains blocked by external CORS access (`BLOCKED_EXTERNAL_ACCESS`)?**
   Live Stage B real-time RTCM ingestion from Nigerian CORS providers (`SOGPOS_SACREDION`, `NIGNET_OSGOF`, `CORSLOCATE_NG`), continuous live station-health monitoring, real-time NRTK/VRS streaming over authentic live station feeds, and multi-day dense (<70 km) Nigerian CORS geometry evaluation.
6. **What remains blocked by physical rover hardware (`BLOCKED_HARDWARE_ACCESS`)?**
   Commercial GNSS receiver (Trimble, Leica, Septentrio, u-blox F9P) NTRIP handshake & GGA uplink interoperability, hardware RTK engine RTCM `1005/1006/1020/1230/1074/1084/1094` acceptance, antenna phase-center consistency on real monuments, and independent field kinematic/static accuracy trials.
7. **What prevents operational approval (`OPERATIONAL_APPROVED = FORBIDDEN`)?**
   (a) Scientific: low full-day VRS FIX availability (`0.5%–7.4%`) at sparse `200–520 km` spacing, exterior-hull blocking (`2024 PHRI`), and operational Phase 6 `BEST=ZERO` / Phase 7 `VRS_GEOMETRY_ONLY` gates; (b) Infrastructure/Integration: absent live authorized CORS streams, un-wired Go->NATS->Python->Caster real-time loop, and offline-only `rnx2rtkp` vs real-time streaming rover engine; (c) Security: 7 open Phase 15 items (`SEC-01` TLS, `SEC-02` credential hashing/RBAC/API auth, `SEC-06` Compose/NATS/Redis secrets, `SEC-08`, `SEC-10` containerization, `SEC-12`, `SEC-13`); (d) Hardware: `BLOCKED_HARDWARE_ACCESS` for Phase 16 field validation.
8. **What should the next engineering milestone be?**
   **Phase 15 Security & Runtime Messaging Wiring + Authorized Nigerian CORS Pilot Acquisition (Stage B):** (1) close `SEC-01`, `SEC-02`, `SEC-06`, and `SEC-10` (TLS reverse proxy/mTLS, Argon2 credential store + API auth, containerized `correction-service`, authenticated NATS JetStream); (2) wire Go `gnss-ingestor` -> NATS JetStream -> live correction/station-monitor consumers -> PostgreSQL persistence -> FastAPI `/api/v1/*`; and (3) obtain written credentials for an authorized Nigerian CORS network (ideally `<70 km` cluster spacing) plus one commercial dual/triple-frequency receiver (e.g., u-blox ZED-F9P or survey rover) to unblock Stage B live ingestion and Phase 16 hardware field validation.

---

## 21. Reproduction Instructions

All checks and experiments are reproducible from the repository root (`/home/excellence/NLGCP`):

```bash
# 1. Start strictly loopback local infrastructure and migrate PostGIS to head 9c4a7e2f1b08
docker compose up -d --wait postgres nats redis
set -a && source .env && set +a && .venv/bin/alembic upgrade head

# 2. Run full unified NLGCP-E2E-01 Levels 1-4 validation suite (~7 min with 4 RTKLIB workers)
set -a && source .env && set +a && \
  NLGCP_DATA_ROOT=/home/excellence/nlgcp-data \
  RTKLIB_SOURCE=/home/excellence/RTKLIB \
  .venv/bin/python scripts/run_e2e_system_validation.py

# Optional 15-second Level 2 & 4 loopback services/DB/API/Web/security smoke check:
set -a && source .env && set +a && \
  NLGCP_DATA_ROOT=/home/excellence/nlgcp-data \
  .venv/bin/python scripts/run_e2e_system_validation.py --level2-smoke

# 3. Cleanly stop local Compose infrastructure
docker compose stop postgres nats redis

# 4. Run Phase 12 loopback demo regression, repository quality gates, native decoders & archive check
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python scripts/run_phase12_lab_demo.py --format json
make check && git diff --check
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest \
  tests/e2e \
  research/vrs_generator/tests/test_fixed_vrs.py \
  research/rtcm_generation/tests/test_b06_b07_multignss_and_decoders.py \
  research/rtcm_generation/tests/test_independent_decoder.py -v
.venv/bin/nlgcp archive verify --verify-nested
```

---

## 22. Recommended Next Milestones

| Priority | Milestone | Concrete Scope & Exit Criteria | Unblocks |
|---|---|---|---|
| **P0** | **Phase 15: Security Hardening & Containerization** | Close `SEC-01` (TLS), `SEC-02` (Argon2/RBAC/API auth), `SEC-06` (authenticated Postgres/NATS/Redis, no `CHANGE_ME`), `SEC-08`, `SEC-10` (`services/correction-service/Dockerfile` + CI vuln scan). | Controlled non-loopback staging deployment |
| **P1** | **Distributed Runtime Wiring (Go -> NATS -> DB -> API)** | Wire Go `gnss-ingestor` live RTCM frame publishing into NATS JetStream (`NLGCP_CORRECTIONS`), implement `services/station-monitor` epoch QC/health consumer persisting to PostGIS, and connect `apps/api` to live DB/NATS state. | Continuous real-time operations plane |
| **P2** | **Authorized Nigerian CORS Acquisition (B-09 Stage B)** | Secure written authorization & credentials for an active Nigerian CORS network (targeting `<70 km` inter-station spacing in Lagos/Abuja/Niger Delta). | Live CORS ingestion & dense-network VRS validation |
| **P3** | **Real-Time Streaming Rover & Dynamic GGA VRS** | Wire live rover NMEA GGA uplink -> continuous Fixed-VRS / Single-Base stream generation and validate with real-time `RTKLIB rtkrcv` prior to field hardware. | End-to-end real-time software rover loop |
| **P4** | **Phase 16: Controlled Physical Hardware Field Validation** | Test physical commercial dual/triple-frequency rovers (u-blox ZED-F9P + survey-grade Trimble/Leica/Septentrio) over surveyed Nigerian control points against independent PRIDE PPP-AR truth. | Scientific evidence required before any future operational approval review |
