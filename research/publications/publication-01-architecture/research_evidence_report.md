# Publication 1: Architecture & Development — Research Evidence Report

**Working Title:** *"Design and Development of a Locally Adaptable GNSS Correction Platform for Network RTK Services in Nigeria."*  
**Audit Date:** 2026-12-08  
**Repository Baseline:** `phase14/multignss-realtime-ntrip-validation` @ `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`  
**Governance Posture:** Research & laboratory engineering platform (`OPERATIONAL_APPROVED = FORBIDDEN`; `127.0.0.1` loopback boundary; live CORS `BLOCKED_EXTERNAL_ACCESS`; physical rover `BLOCKED_HARDWARE_ACCESS`).

---

## 1. Motivation & Problem Addressed by NLGCP

Nigeria's national geodetic network (NIGNET) provides essential continental/national reference frame infrastructure (`docs/technical-baseline/v1.0/docs/01-product-and-system-vision.md`, `04-nignet-and-data-source-assessment.md`), but its sparse physical station spacing (`105.6–1,029.0 km` in verified 2024 archives; `188.1–1,218.7 km` in 2011 archives) cannot sustain homogeneous national centimetre-level RTK service. Compounding this geometric sparsity are:
- **Equatorial ionospheric dynamics:** Post-sunset irregularities (`5×–6×` ROTI surge during `19–23 UTC`, peaking at `3.07 TECU/min`) and severe baseline decorrelation causing `100%` FLOAT failure (`0.0%` guard FIX) under conventional `brdc+saas` RTK.
- **Strong dry-Harmattan to humid-coastal wet-troposphere gradients:** `12.6 cm` ZWD contrast across southern and northern Nigeria (`EKAK00NGA 0.229 m` vs. `MGBO00NGA 0.103 m`).
- **Institutional and metadata fragmentation:** Multiple candidate CORS sources (`NIGNET_OSGOF`, `SOGPOS_SACREDION`, `CORSLOCATE_NG`), unverified RINEX header approximate coordinates (`0.77–5.87 m` deviations in 2011; `5.22 m` on `PHRI00NGA` in 2024), and silent receiver hardware outages (Dec 2011 `RUST` `L2/P2=0%`).

NLGCP addresses this problem through a **locally adaptable, source-independent, fail-closed, and cryptographically reproducible GNSS correction platform architecture** structured around bounded regional service cells (`ADR-008`) rather than a monolithic nationwide interpolation surface.

---

## 2. System Requirements, Design Methodology & Four-Plane Architecture

The engineering methodology is governed by a formal **Technical Baseline v1.0** (`docs/technical-baseline/v1.0/`, 24 specification documents + `ADR-001`–`ADR-012`) adopting two core discipline rules:
1. **Pilot-derived parameterization (`Doc 01–05`):** Field-dependent thresholds (max single-base distance, inter-station spacing, residual/ROTI/PDOP thresholds, commercial SLOs) are explicitly marked *pilot-derived* rather than copied unvalidated from temperate-latitude CORS networks.
2. **Evidence-gated phased progression (`PROJECT_STATUS.md`, `VALIDATION_REGISTER.md`):** Strict separation of `IMPLEMENTED`, `UNIT_TESTED`, `INTEGRATION_TESTED`, `INDEPENDENTLY_VALIDATED`, `SCIENTIFICALLY_VALIDATED`, `HARDWARE_VALIDATED`, and `OPERATIONALLY_APPROVED` prevents synthetic unit passes from being misrepresented as scientific or field readiness.

### Four-Plane System Separation (`docs/project/SYSTEM_ARCHITECTURE.md`, `ADR-007`, `ADR-009`)
1. **Immutable Data & Provenance Plane:** External read-only raw vault `${NLGCP_DATA_ROOT}` + B-00 machine-readable research archive (`research/archive/`, `research/research_archive/`, 6 JSON schemas, `nlgcp archive verify`).
2. **Offline Scientific Research & Validation Plane:** 14 modular Python packages under `research/` integrating strictly unmodified pinned external engines (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`, `CRX2RNX ver.4.2.0`).
3. **Correction Ingestion, Encoding & Loopback Distribution Plane:** Go `services/gnss-ingestor` (NTRIP v2/v1 client modules), Python `research/rtcm_replay` & `research/ntrip_ingestion`, `research/rtcm_generation`, and `services/correction-service` (`127.0.0.1` loopback `LocalNtripCaster`, `LocalNtripClient`, B-08 runtime event/decision bridge, Phase 14B–14E orchestrators).
4. **Read-Only Control & Monitoring Plane:** Containerized FastAPI (`apps/api`, `15` read-only GET routes), Next.js (`apps/web`: Mission Control 2.0 Ops Centre + CP-01 Customer Portal static prototype), and single-host Docker Compose infrastructure (`postgis/postgis:17-3.5`, `nats:2.11-alpine`, `redis:8-alpine`) bound strictly to `127.0.0.1`.

---

## 3. Synthesis Across All 16 Publication 1 Investigation Themes

| # | Investigation Theme | Verified Implementation Reality (Distinguishing Implemented vs. Conceptual/Planned) |
|---|---|---|
| 1 | **Motivation & Problem** | **Verified** in Baseline Docs 01/04/05 and empirical 2011/2024 Nigerian archive audits. |
| 2 | **Nigerian Infrastructure Requirements & Constraints** | **Verified:** Source classes (NIGNET, partner, IGS/AFREF, platform-owned), 9-dimension admission criteria (`Doc 04`), site/cell commissioning (`Doc 05`), and B-09 audit of `NIGNET_OSGOF`, `SOGPOS_SACREDION`, `CORSLOCATE_NG` (`BLOCKED_EXTERNAL_ACCESS`). |
| 3 | **System Requirements & Design Methodology** | **Verified:** `DOMAIN-REQ-NNN` functional/non-functional specs (`Doc 02`), 12 accepted ADRs, strict `mypy` (`307` files), Ruff, ESLint, Go vet, `945` Python + `66` frontend + `30+` Go tests. |
| 4 | **Overall System Architecture** | **Implemented (Local Lab) / Partially Wired:** Four-plane separation active; `services/nrtk-engine` (C/C++) and `services/station-monitor` remain Phase 1 stubs; `services/correction-service` uncontainerized (`SEC-10`). |
| 5 | **Software Architecture & Component Interactions** | **Verified:** `nlgcp.events.v1` immutable `EventEnvelope` + in-process `BoundedEventBus` + fail-closed Phase 8→11 `decision_bridge.py`; live NATS JetStream wiring (`BE-02`) and Go-to-NATS live publishing remain incomplete. |
| 6 | **GNSS Observation Ingestion & Preprocessing** | **Partially Implemented:** Offline RINEX 2.11 + Hatanaka `*.24D.Z` (`CRX2RNX ver.4.2.0`) + RINEX 2.10/3.04 nav ingestion fully working; Stage A recorded RTCM ingestion wired (`31/31` frames); Go NTRIP client library tested; live external CORS `BLOCKED_EXTERNAL_ACCESS`; native raw RINEX 3.04 obs ingestion planned (Phase 14F). |
| 7 | **Observation Quality Control** | **Implemented (Offline v1.0, Provisional) / Not Implemented (Live):** Phase 4 `research/gnss_qc/` validated on `1,290` 2024 sessions (`3,870` profile runs) and catches silent `RUST` `L2=0%` outages; multipath/C/N0/residual gates absent in v1.0; live per-epoch QC (`station-monitor`) unimplemented. |
| 8 | **Single-Baseline RTK Processing** | **Implemented & Empirically Validated (Offline):** Pinned `RTKLIB v2.4.2-p13` (`rnx2rtkp`), WGS84 ENU transforms, `brdc+saas` and `est-stec` strategies, and blind `FalseFixGuard`. Short-baseline (`<50 km`) Nigerian validation planned (Phase 14F). |
| 9 | **Network RTK & Atmospheric Modelling** | **Offline Research Validated / Operational Locked Fail-Closed:** Phase 5 offline multi-baseline engine, Phase 6 STEC/VTEC/SLM-IPP/ROTI & UNB3m/Niell, B-05 strictly causal filters + DCB/IONEX, B-03/Fixed-VRS 2-ZWD Network IAR (`583/583` zero N1 closures), and experimental `fixed_vrs.py` exist in Python. Operational Phase 6 remains `BEST = ZERO`, operational Phase 7 remains `VRS_GEOMETRY_ONLY` (`BLOCKED`), live C++ `nrtk-engine` is a stub, and **FKP/MAC are conceptual/not implemented**. |
| 10 | **Multi-GNSS Processing Integration** | **Partially Implemented & Empirically Validated (`G`, `G+R`, `G+E`, `G+R+E`):** GLONASS `1020+1084` FDMA and Galileo `1094` E1/E5a/E5b validated; non-destructive derived band-6/7/8 staging mitigates upstream `RTKLIB v2.4.2-p13` `src/rinex.c:730` overflow; `MAXPRNGAL=30` drops `E31/33/34/36`; no PAR; `1230` omitted on RINEX 2.11; **BeiDou (`C` / `1124`) is `DECLARED` only (`0%` archive obs)**. |
| 11 | **RTCM Message Generation & Handling** | **Partially Implemented (Research/Lab Validated):** Bit-level Python encoders + Phase 9 CRC-24Q framing (`1005`, `1006`, `1020`, `1074`, `1084`, `1094` empirically validated; `1007`, `1008`, `1033`, `1230`, `4095` synthetically validated; `1124` declared only); clean-room `spec_decoder.py` + RTKLIB/gLAB/`pyrtcm` harnesses. Registry max status remains `SYNTHETICALLY_VALIDATED`. |
| 12 | **NTRIP Caster & Client Architecture** | **Implemented (Loopback `127.0.0.1` Only) / Public Deployment Blocked:** `LocalNtripCaster` & `LocalNtripClient` (NTRIP v2/v1, constant-time Basic auth, bounded queues, backoff, `NLGCP_TEST` & `NLGCP_VRS_EXP` isolation, `str2str`/`rtkrcv` compatibility). No TLS (`SEC-01`), no dynamic GGA routing, no chunked transfer, no WAN/live CORS testing. |
| 13 | **Database, API, Messaging & Frontend** | **Implemented (Lab) / Partially Wired:** `postgis/postgis:17-3.5` (`12` domain tables, `13` SQL `CHECK` gates incl. `operational_approved = false`, **zero PostGIS spatial columns yet**); FastAPI `15` read-only GET routes (reads CSVs & in-process state, no auth/RBAC); Mission Control 2.0 (8 read-only routes, SVG map — not MapLibre GL); CP-01 Customer Portal (11 routes, static local demo prototype, zero backend/auth/visual QA); Redis unused/unmonitored. |
| 14 | **Reproducibility & Experiment Management** | **Fully Implemented & Verified:** B-00 `research/archive/` (21 datasets, 17 experiments, 24 artifacts + 311 nested B-02 outputs, 6 JSON schemas), read-only `nlgcp archive verify --verify-nested` (exit `0`), immutable raw archive `ADR-009`, deterministic SHA-256 tool/config tracking. |
| 15 | **Security Architecture & Deployment** | **Loopback Controls Verified (`SEC-14`) / Non-Loopback Strictly Blocked (`SEC-01`–`SEC-13` `OPEN`):** 8 lab invariants verified; B-08 implemented code fixes for `SEC-04/05/07/09/11` & partial `SEC-03`, while TLS (`SEC-01`), API auth/RBAC (`SEC-02`), Compose/NATS/Redis secrets (`SEC-06`), `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13` remain unaddressed. Docker Compose pilot-only (`ADR-010`); no Kubernetes; cloud deployment strictly gated on Phase 15. |
| 16 | **Engineering Decisions, Trade-offs & Limitations** | **Documented with Explicit Confirmation Flags:** 12 accepted ADRs + 5 post-baseline decisions + planned `ADR-013` are fully documented; **8 undocumented/divergent engineering choices** (e.g., `v2.4.2-p13` initial selection, custom Python RTCM/NTRIP vs. C++/BKG, Postgres 17 vs. 18, `Numeric` vs. PostGIS geometry, SVG vs. MapLibre, unused Redis, omitted MinIO, FastAPI/Next.js comparative rationale) are flagged `REQUIRES AUTHOR CONFIRMATION` in [engineering_decisions.md](engineering_decisions.md). |

---

## 4. Key Architectural Strengths & Honest Boundaries for Publication 1

- **Strongest Publishable Core:** NLGCP's **four-plane fail-closed systems architecture** (`ADR-001`–`ADR-012`) specifically engineered for sparse, low-latitude, multi-provider developing-region CORS environments — pairing database-enforced safety invariants (`CHECK` constraints), cryptographic reproducibility (B-00 archive + unmodified pinned external binaries), hybrid fallback gating (`ADR-012`), and honest separation between offline research algorithms and operational readiness.
- **Non-Negotiable Honesty Framing:** Publication 1 must present NLGCP as an **implemented research and laboratory-validated platform architecture** with verified end-to-end software integration (`NLGCP-E2E-01`, Phases 14B–14E), **never** as an operationally deployed or production-certified national RTK service.
