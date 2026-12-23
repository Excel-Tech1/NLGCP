# Nigeria Localised GNSS Correction Platform (NLGCP): Technical Development, System Architecture, Implementation and Validation Report

**Reporting Date:** 7 December 2026  
**Document Classification:** Comprehensive Technical Development, Engineering Audit and Scientific Validation Report  
**Authoritative Repository Branch:** `phase14/multignss-realtime-ntrip-validation`  
**Verified Repository HEAD:** `a7330a2f3fda82c4bc15002a9380f3b9b89d974f` (`a7330a2`)  
**Phase 14E Authoritative Implementation & Final Report Commits:** `ba2f3e8036be6c59ebc7fc8729753b4a81f439e0` (`ba2f3e8`), `d1eef15c6ef72e53a0de532605abb1d30241434d` (`d1eef15`), Closure Preservation `734589959e499201d4aa8b99362cee536bd66908` (`7345899`)  
**Phase 14E Closure Decision:** `CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`  
**Phase 14F Status:** `PLANNED / NOT STARTED`  
**Operational Approval Status:** `OPERATIONAL_APPROVED = FORBIDDEN`  

---

## Executive Summary and Governance Declaration

This report presents the authoritative technical development, system architecture, implementation audit, and scientific validation record of the **Nigeria Localised GNSS Correction Platform (NLGCP)** as of **7 December 2026**. NLGCP is an ongoing dual-track research and engineering programme comprising (1) a **Scientific GNSS Research Track** investigating single-base Real-Time Kinematic (RTK), atmospheric error modelling, Network RTK (NRTK), and integer-preserving Virtual Reference Station (VRS) synthesis on authentic Nigerian GNSS reference observations, and (2) a **Correction Platform Engineering Track** implementing fail-closed data ingestion, quality control, RTCM 3.2 correction generation, NTRIP v2/v1 delivery, research provenance archival, and read-only operational observability.

Every technical statement in this document is audited against the active repository state (`phase14/multignss-realtime-ntrip-validation` at `a7330a2`) and its authoritative completion and independent closure records. Historical reports and immutable raw GNSS datasets have been preserved unmodified. In particular, the following binding governance decisions remain in full force:

| Governance Dimension | Authoritative Status (7 December 2026) | Governing Basis |
|---|---|---|
| **Phase 14E Closure** | **`CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`** | Independent closure audit & formal closure record (`7345899`); original `d1eef15` report and empirical JSON (`440c40afae9f…`) preserved unmodified |
| **Phase 14F (Rover Integration & Positioning Validation)** | **`PLANNED / NOT STARTED`** | Six planning & gate documents under `docs/research/phase14f-rover-integration-and-positioning-validation/`; gated by Gates 1–5 |
| **Operational Service Approval** | **`OPERATIONAL_APPROVED = FORBIDDEN`** | Enforced in code, Phase 8 policy, PostgreSQL `CHECK` constraints (`9c4a7e2f1b08`), API contracts, and Operations Centre UI |
| **Real-Time GNSS Core (Pinned)** | **`RTKLIB v2.4.2-p13`** (`71db0ffa…`) | `ADR-002`; unmodified binaries verified by SHA-256 (`rnx2rtkp`, `convbin`, `str2str`, isolated `rtkrcv`) |
| **Offline Validation Engine (Pinned)** | **`PRIDE PPP-AR 3.2.8`** (`4907bfe5…`) | `ADR-003`; `pdp3` (`9e526f55…`) used for independent `IGS05`/`IGS08`/`IGS20` coordinate & ZTD validation |
| **Operational Atmospheric / VRS Defaults** | **`BEST = ZERO`** / **`VRS_GEOMETRY_ONLY`** | Phase 6/7 scientific hardening (`geometry-v3`) & Phase 8 policy v1.0; research VRS tracks remain isolated |
| **External Live CORS Access** | **`BLOCKED_EXTERNAL_ACCESS`** | No authorized live credentials for NIGNET/OSGoF, SOGPOS, or Corslocate NG; zero external hosts dialed |
| **Physical Commercial Rover Testing** | **`BLOCKED_HARDWARE_ACCESS`** | Zero commercial receiver hardware-in-the-loop (HIL) or surveyed Nigerian field campaigns executed (Phase 16 Not Started) |
| **Security Findings `SEC-01`–`SEC-13`** | **Formally `OPEN` in Authoritative Register** | `security_findings_register.json` & `SECURITY_STATUS.md` retain `SEC-01`–`SEC-13` as `OPEN` for Gate 3 governance; B-08 implemented code-level lab mitigations for `SEC-04/05/07/09/11` and partial `SEC-03`, while 7 Phase 15 items (`SEC-01/02/06/08/10/12/13`) remain unaddressed |
| **Lab Security Invariants (`SEC-14`)** | **`VERIFIED_LAB_CONTROL`** | `127.0.0.1` loopback enforcement, constant-time auth, non-root containers, read-only raw vault, fail-closed gates |
| **Raw GNSS Archives & History** | **Immutable (`ADR-009`)** | `18/18` available B-00 datasets, `24/24` top-level artifacts, `311/311` nested B-02 outputs, and `15/15` Phase 14E raw inputs SHA-256 verified (`0` mismatches) |

### Key Verified Achievements vs. Remaining Blockers

NLGCP has demonstrably progressed from its initial Phase 1 engineering scaffold through 14 engineering and research phases plus integrated milestones (`B-00`, `B-02`–`B-09`, Integer-Preserving Fixed-VRS, `NLGCP-E2E-01`, and Phases `14B`–`14E`). Key empirically verified milestones include:
- **Independent Geodetic Reference Verification:** `PRIDE PPP-AR 3.2.8` verification of `4` DOY `2024/026` stations in `IGS20` (`< 0.6 mm` formal 1σ), `9/9` March 2011 stations in `IGS05` (`2.64–13.08 mm` 3D repeatability), `8/9` December 2011 stations in `IGS08` (`1.35–2.98 mm` 3D repeatability, rejecting `RUST` fail-closed due to its silent `L2/P2 = 0%` outage), and proof of 12-year Abuja monument continuity (`OSGF` 2011 → `ABFC00NGA` 2024 to `6.44 mm` horizontal).
- **Centimetre-Level Single-Base RTK FIX on Authentic Long Nigerian Baselines:** Transitioning from `100%` FLOAT under `brdc+saas` (`0.968–1.802 m` horizontal RMSE across `105.6–1,029.0 km`) to long-baseline `est-stec + est-ztd` with blind `FalseFixGuard` achieved `2.32–3.88 cm` static and `6.71–14.47 cm` kinematic horizontal RMSE with **`0` false-fix escapes across `24,750` guard-accepted FIX epochs** in Phase 14E (`56` full-24h runs; reconciled `184/184` `brdc_saas` false fixes blocked).
- **Multi-GNSS RTCM 3.2 Generation & Loopback NTRIP Validation:** End-to-end raw RINEX → RTCM 3.2 (`1006` exact `0.1710 m` height, `1020` GLONASS FCNs, `1074/1084/1094` MSM4) → `127.0.0.1` loopback NTRIP (`100.0%` byte-exact across `5,784` and `8,662` frames, `0` CRC-24Q failures) → 3-decoder audit (`spec_decoder.py`, unmodified `RTKLIB convbin`/`input_rtcm3`, unmodified `ESA gLAB v6.0.0`, plus companion `pyrtcm 1.2.1`) → `str2str`/`rtkrcv`/`rnx2rtkp`, maintaining exact millimetre parity (`0.57–2.52 mm` static / `1.52–5.31 mm` kinematic GPS diff RMS).
- **Atmospheric & Integer-Preserving Fixed-VRS Research:** Strictly causal ionospheric/tropospheric filters (`80–89%` 2011 and `62–78%` 2024 VTEC RMSE reduction with CODE/CAS DCB+IONEX; `3.63 mm` 1-step ZWD RMSE; `+27.5%–30.4%` interior LOOCV gains vs `ZERO`), **`583/583` (`100.0%`) exact zero N1 narrow-lane integer triangle closures** across `22` Nigerian triangles, and the first authentic centimetre guard-validated VRS RTK FIX (`2.31–4.68 cm` H, `0` escapes in primary interior configurations), while honestly documenting low full-day VRS FIX availability (`0.5%–7.4%`) at `200–520 km` spacing.
- **Full Automated Engineering Assurance:** `945/945` `RTKLIB_SOURCE` Python `pytest` pass, `307` strict `mypy` clean files, Ruff clean, Go `gofmt`/`vet`/`test` pass, CTest `1/1` pass, frontend ESLint `0` warnings and `66/66` Vitest pass, and `NLGCP-E2E-01` `15/15` end-to-end validation matrix pass across live Compose PostGIS, NATS JetStream, Redis, Go ingestor, FastAPI, and Next.js Mission Control 2.0.

Despite this engineering and scientific progress, **operational deployment remains strictly forbidden** because live external Nigerian CORS ingestion is unauthenticated/unavailable, commercial hardware rover and field validation have not been executed, non-loopback security hardening (`SEC-01`–`SEC-13`, TLS, RBAC, secrets, `correction-service` containerization) has not been completed and audited, WAN network performance has not been measured, and verified `< 50 km` Nigerian CORS geometry has not yet been evaluated.

### Companion Appendices

Four standalone machine-auditable appendices accompany this master report under [`docs/reports/appendices/`](appendices/):
- **Appendix A:** [Implementation Status Matrix](appendices/Appendix_A_Implementation_Status_Matrix.md)
- **Appendix B:** [Experiment and Validation Register](appendices/Appendix_B_Experiment_and_Validation_Register.md)
- **Appendix C:** [Technical Evidence Register](appendices/Appendix_C_Technical_Evidence_Register.md)
- **Appendix D:** [Outstanding Limitations Register](appendices/Appendix_D_Outstanding_Limitations_Register.md)

---

## CHAPTER 1: INTRODUCTION

### 1.1 Background to GNSS Positioning

Global Navigation Satellite Systems (GNSS)—comprising the United States Global Positioning System (GPS), Russia's GLONASS, Europe's Galileo, and China's BeiDou—provide global navigation and timing via microwave ranging signals transmitted from Medium Earth Orbit (MEO) satellites. Standard Single Point Positioning (SPP), which relies on broadcast satellite orbits, broadcast satellite clocks, and uncalibrated code pseudoranges, typically achieves metre-level horizontal accuracy because measurements are corrupted by satellite orbit and clock errors, dispersive ionospheric group delay, non-dispersive tropospheric delay, multipath, and receiver noise.

High-precision geodetic and surveying applications require centimetre-level positioning, which depends on exploiting the **carrier-phase observable**. Unlike code pseudoranges (metre-level noise), carrier-phase measurements exhibit sub-millimetre to millimetre measurement noise, but contain an unknown integer number of carrier wavelengths (the **carrier-phase integer ambiguity**). Two principal families of high-precision positioning resolve or mitigate these errors:
1. **Differential Real-Time Kinematic (RTK) and Network RTK (NRTK):** Spatially correlated errors (satellite orbits, satellite clocks, ionospheric delay, and tropospheric delay) cancel or reduce substantially when observations from a rover receiver are differenced against one or more static Continuously Operating Reference Stations (CORS) with precisely known coordinates in a well-defined International Terrestrial Reference Frame (ITRF / IGS realization). Once double-differenced carrier-phase ambiguities are resolved to verified integers (**FIXED** solution), centimetre-level positioning can be achieved in real time.
2. **Precise Point Positioning with Ambiguity Resolution (PPP-AR):** Uses precise global orbit, clock, and Observable-Specific Signal Bias (OSB) products from International GNSS Service (IGS) analysis centres to compute centimetre-to-millimetre single-receiver coordinates without local base stations, typically requiring longer convergence windows and serving in NLGCP as an independent offline validation reference (`ADR-003`).

### 1.2 Importance of Accurate Positioning Infrastructure

Reliable, datum-consistent centimetre-level positioning infrastructure underpins modern national geospatial operations: cadastral and boundary surveying, topographic and hydrographic mapping, civil engineering construction (roads, railways, bridges, pipelines, power transmission corridors), deformation and subsidence monitoring, precision agriculture, drone photogrammetry ground-control reduction, and emerging intelligent transport systems. Without an operational, datum-controlled CORS correction service, surveyors must deploy temporary single-base stations over existing control monuments—introducing operational overhead, monument-recovery risk, datum inconsistencies across projects, and degraded precision beyond short baselines.

### 1.3 Nigeria's GNSS Reference Infrastructure and NIGNET Context

Nigeria established the **Nigerian Permanent GNSS Network (NIGNET)** under the stewardship of the **Office of the Surveyor General of the Federation (OSGoF)** as the national geodetic CORS backbone aligned with the African Geodetic Reference Frame (AFREF) and IGS realizations. Alongside NIGNET, private and commercial CORS initiatives have emerged in Nigeria, including **SOGPOS** (Sacredion Nigeria Ltd, `sacredioncors.com`) and **Corslocate NG** (Pink Project NG Ltd, `corslocate.ng`), audited under `ADR-001` in Milestone B-09 (`docs/research/b09_live_cors_integration_assessment.md`).

However, empirical auditing of available Nigerian GNSS archives across both 2011 (`NIGNET2011.zip`, `11` stations, `3,018` observation files) and 2024 (`1,290` canonical station-days across `8` stations) revealed acute structural and operational constraints:
- **Sparse Inter-Station Geometry:** Verified 2024 DOY 026 stations (`ABFC00NGA`, `EKAK00NGA`, `MGBO00NGA`, `PHRI00NGA`) are separated by **`105.553 km` to `1,029.034 km`**, far exceeding the `20–70 km` station spacing typical of operational European or North American NRTK networks. Even the denser 2011 archive (`9` verified stations) spans **`197–650 km`** triangle edges.
- **Intermittent Operational Continuity and Silent Hardware Faults:** In 2011, `997` station-days were missing from the `11 × 365` matrix, and station `RUST` exhibited a silent December 2011 dual-frequency outage (`L2 = 0%`, `P2 = 0%`) while RINEX headers continued declaring dual-frequency observables. In 2024, `341` of `1,290` canonical station-days failed Phase 4 RTK quality control due to severe truncation or gaps exceeding `300 s`, and `BKFP00NGA` failed PRIDE coordinate derivation (`Sig0 ≈ 12.6 m`, `64` observations).
- **Coordinate Metadata and Access Constraints:** Historical 2011 OSGoF station tables omitted reference frame realizations, ARP/monument definitions, and formal uncertainties, requiring independent B-04 PRIDE PPP-AR verification. No unauthenticated public real-time NTRIP caster exists for NIGNET, leaving live external ingestion strictly `BLOCKED_EXTERNAL_ACCESS` without formal institutional or commercial credentials.

### 1.4 Challenges of Sparse Reference-Station Distribution and Equatorial Atmosphere

Nigeria lies across the **low-latitude Equatorial Ionization Anomaly (EIA)** belt (`~4°N` to `14°N` geographic latitude, straddling the geomagnetic dip equator). Sparse station spacing compounds equatorial atmospheric physics in three severe ways:
1. **Steep Ionospheric Spatial Gradients and Post-Sunset Scintillation:** Phase 6 Rate of TEC Index (ROTI) analysis on authentic 2011 NIGNET `30 s` data documented a **5×–6× post-sunset surge** (`19:00–23:00 UTC`) driven by equatorial plasma bubbles, with `ROTI > 0.5 TECU/min` affecting up to `19.71%` of epochs at coastal `ULAG` and peaking at `3.0693 TECU/min` at `RUST` (and `2.6146 TECU/min` at `OSGF` in Phase 14E).
2. **Sharp North–South Tropospheric Humidity Contrast:** During dry-season Harmattan conditions (`2024-01-26`), independent PRIDE PPP-AR ZTD estimates measured a **`12.57 cm` Zenith Wet Delay (ZWD) gradient** between humid coastal `EKAK00NGA` (`0.2288 m`) and arid northern `MGBO00NGA` (`0.1031 m`), challenging single-parameter climatological models.
3. **Extrapolation Breakdown:** When a rover lies outside the convex hull of healthy reference stations (as occurred for all 4 stations on the 2024 DOY 026 network), spatial atmospheric interpolators amplify errors relative to a zero-correction baseline (`3.35–14.37 m` vs `3.076 m` in Phase 6).

### 1.5 Limitations of Conventional Single-Base RTK

Conventional single-base RTK assumes that ionospheric and tropospheric delays cancel through double differencing between base and rover—an assumption valid primarily for short baselines (`< 10–20 km`, and even shorter under active equatorial ionospheric gradients). NLGCP's Phase 3 controlled baseline evaluation on verified 2024 DOY 026 data proved that standard broadcast-ephemeris/Saastamoinen (`brdc+saas`) single-base RTK yields **`0.0%` genuine integer ambiguity fixing** (`100%` FLOAT) across every available baseline from `105.553 km` (`EKAK00NGA → PHRI00NGA`, `0.968 m` horizontal RMSE) to `1,029.034 km` (`MGBO00NGA → PHRI00NGA`, `1.802 m` horizontal RMSE). Furthermore, unguarded long-baseline solvers periodically emit catastrophic **wrong-integer false fixes** (e.g., `1.30–10.16 m` errors observed in B-02 and Phase 14D/14E `brdc_saas` runs) that silently corrupt rover output if not intercepted by an integrity guard.

### 1.6 Motivation for Localised Network RTK Research and Project Justification

Because a dense, nationwide homogeneous NRTK mesh is not immediately realizable across Nigeria's `923,768 km²` territory, NLGCP adopts a **localised regional service-cell architecture (`ADR-008`)** paired with a **hybrid VRS / single-base fallback decision engine (`ADR-012`)** and **fail-closed integrity controls (`ADR-011`)**. Rather than asserting unvalidated national coverage, the project justifies its dual research-and-engineering investment around four core needs:
1. Quantifying how far standard RTKLIB single-base (`est-stec + est-ztd`), multi-GNSS (`GPS+GLONASS+Galileo`), and integer-preserving NRTK/VRS algorithms can be pushed under authentic Nigerian sparse-network and equatorial atmospheric regimes.
2. Designing an open, source-independent (`ADR-001`), standards-compliant RTCM 3.2 / NTRIP v2.0 correction platform that cleanly separates control-plane management from real-time correction transport (`ADR-007`).
3. Building verifiable, fail-closed false-fix protection (`FalseFixGuard`), multi-decoder RTCM auditing, and tamper-evident research provenance (`B-00`) so every scientific claim is reproducible and auditable.
4. Establishing objective empirical evidence on what minimum station density (`< 50–80 km`), atmospheric modelling, and security controls are required before any Nigerian regional correction cell can enter controlled field piloting.

### 1.7 Research Objectives

NLGCP's research objectives (`docs/project/RESEARCH_OBJECTIVES.md`, `RO-01`–`RO-07`) and subsequent Phase 14/15 refinements are:
- **`RO-01` (Immutable Multi-Year Archive & Frame Provenance):** Establish an immutable, SHA-256 verified Nigerian GNSS observation archive with independently verified `IGS05`/`IGS08`/`IGS20` station coordinates and antenna metadata.
- **`RO-02` (Quality Control & Station Health Admission):** Implement fail-closed RINEX quality control and network admission gates preventing silent receiver faults (such as `RUST` `L2=0`) or unverified coordinates from corrupting solutions.
- **`RO-03` (Single-Base & Multi-GNSS Baseline Characterisation):** Quantify positioning accuracy, ambiguity-fix availability, and false-fix risk across Nigerian baselines under both conventional `brdc+saas` and atmospheric-estimation (`est-stec + est-ztd`) strategies, extending from GPS-only to `G+R`, `G+E`, and `G+R+E`.
- **`RO-04` (Equatorial Atmospheric & Spatial Error Modelling):** Develop and validate causal ionospheric (STEC/VTEC/SLM-IPP/ROTI, DCB+IONEX calibration) and tropospheric (UNB3m/ZWD) models and evaluate interior-hull interpolation versus perimeter extrapolation.
- **`RO-05` (Network IAR, Integer-Preserving VRS & Hybrid Decision Logic):** Investigate network double-difference integer ambiguity resolution (triangle loop closures), integer-preserving Fixed-VRS synthesis, and fail-closed hybrid VRS/single-base routing.
- **`RO-06` (Standards-Compliant RTCM 3.2 & NTRIP Delivery Validation):** Implement and multi-decoder-validate RTCM 3.2 correction generation and NTRIP v2/v1 streaming with end-to-end Direct-RINEX vs RTCM-mediated positioning parity auditing.
- **`RO-07` (Reproducible Research Archive & Operational Readiness Governance):** Maintain a machine-readable provenance archive (`B-00`), automated regression suites, security risk register (`SEC-01`–`SEC-14`), and explicit Phase 14F/15/16 readiness gates.

### 1.8 Scope and Limitations

**In Scope (Completed Through 7 December 2026):** Offline and `127.0.0.1` loopback engineering infrastructure; immutable archival and coordinate verification of 2011 and 2024 Nigerian NIGNET datasets; Phase 4 QC across `1,290` canonical 2024 sessions; single-base, multi-GNSS, atmospheric, NRTK, Float-VRS, and Fixed-VRS experiments evaluated against `PRIDE PPP-AR 3.2.8` reference truth; RTCM 3.2 encoding (`1005/1006/1007/1008/1020/1033/1074/1084/1094/1230`) audited across 3+ independent decoders; loopback NTRIP v2/v1 delivery (`LocalNtripCaster`, `LocalNtripClient`, `str2str`, `rtkrcv`); read-only FastAPI control plane (`15` endpoints); Operations Centre Mission Control 2.0 UI and CP-01 Customer Portal frontend prototype; and formal scientific closure audits through Phase 14E.

**Explicitly Out of Scope / Blocked (Not Claimed):** Live external Nigerian CORS connections (`BLOCKED_EXTERNAL_ACCESS`), physical commercial rover receiver interoperability or ISO 17123-8 field campaigns (`BLOCKED_HARDWARE_ACCESS`), real-world WAN/cellular latency measurement (`NOT_MEASURED_LOOPBACK_ONLY`), public internet or production deployment (`OPERATIONAL_APPROVED = FORBIDDEN`), BeiDou observation processing (`0%` in archives; `1124` declared only), and Phase 15 security remediation / Phase 14F execution (`PLANNED / NOT STARTED`).

---

## CHAPTER 2: SYSTEM REQUIREMENTS AND DESIGN OBJECTIVES

NLGCP requirements originate from the authoritative Technical Baseline v1.0 (`docs/technical-baseline/v1.0/docs/02-system-requirements-specification.md`, dated `2026-08-21`) and were systematically refined through evidence-driven controls introduced during Phases 6/7 through 14E and Milestones `B-00` through `B-09`. Crucially, baseline v1.0 explicitly designated Nigerian-condition numeric thresholds (e.g., maximum single-base distance, CORS spacing, residual/ambiguity gates, and latency SLOs) as **Pilot-derived**, forbidding unsubstantiated assumptions.

### 2.1 Functional Requirements

Baseline v1.0 specifies functional requirements across seven domains (`DOMAIN-REQ-NNN`):
- **CORS Ingestion (`ING-REQ-001`–`005`):** Maintain persistent authenticated streams from heterogeneous providers (`ADR-001`); ingest RTCM 3.x while preserving immutable raw byte captures (`ING-REQ-002`); bind every stream to verified station identity and effective-dated equipment/coordinate intervals (`ING-REQ-003`); record host arrival UTC independently from GNSS observation epoch (`ING-REQ-004`); transition connection losses to explicit states without blocking unrelated stations (`ING-REQ-005`).
- **Offline & Replay Data Management (`DAT-REQ-001`–`003`):** Ingest RINEX observation and navigation files; preserve raw archives immutably (`ADR-009`) with derived artefacts isolated; record SHA-256 checksums, source provenance, station ID, time span, sampling interval, format version, and ingestion timestamp.
- **Epoch Alignment & Quality Control (`QC-REQ-001`–`004`):** Align multi-station epochs within tolerance; detect missing epochs, stale streams, malformed/unsupported frames; compute cycle-slip, signal-availability, satellite-count, and residual indicators; exclude `UNAVAILABLE` stations fail-closed from network corrections.
- **GNSS & Network Processing (`RTK-REQ-001`, `NRTK-REQ-001`–`002`, `AMB-REQ-001`, `ATM-REQ-001`):** Support single-base RTK; construct local reference networks from healthy admitted stations; estimate spatially correlated errors per satellite/signal/epoch; validate integer carrier-phase ambiguities prior to fixing; maintain consistent ionospheric and tropospheric modelling.
- **VRS & Hybrid Service (`VRS-REQ-001`–`003`, `HYB-REQ-001`–`002`):** Accept rover approximate position (e.g., NMEA GGA); select validated service cell and reference subset; generate consistent virtual observations/corrections; fall back to single-base only within validated constraints (`ADR-012`); declare degraded/unavailable rather than emitting invalid corrections (`ADR-011`).
- **Correction Distribution (`NTRIP-REQ-001`–`004`):** Distribute corrections via standard NTRIP; publish accurate mountpoint sourcetable metadata (mode, region, frame, operational state); enforce authentication/entitlement without exposing internals; support high-availability caster failover without scientific reconfiguration.
- **Control Plane & User Platform (`PLAT-REQ-001`–`004`):** Support device registration and scoped credentials; organization RBAC and entitlements; operator visibility of station, cell, service, and incident state; strict fault isolation so API/UI outages never disrupt active correction streams (`ADR-007`).

### 2.2 Non-Functional Requirements

- **Integrity Over Uptime (`NFR-INT-001`):** Scientific and positioning integrity strictly overrides nominal availability; fail-closed suppression is mandatory whenever coordinates, QC, ambiguities, or protocol framing cannot be verified.
- **High Availability (`NFR-HA-001`):** Target production topology forbids single application-server dependencies; local research and pilot phases deliberately operate on single-host Docker Compose (`ADR-010`) until operational scale justifies orchestration.
- **Observability (`NFR-OBS-001`):** Every critical component must expose liveness, readiness, and diagnostic telemetry separating process health from scientific validity.
- **Latency Budget:** End-to-end correction latency (`CORS -> Ingest -> Alignment -> Processing -> RTCM Encode -> Caster -> Rover`) must be measured empirically; numeric WAN SLOs remain pilot-derived and unverified under loopback-only testing.
- **Standards Interoperability:** Strict adherence to IGS RINEX 2.11/3.04/4.x, RTCM 3.2/3.3 (MSM4 & station/ephemeris messages), NTRIP v2.0/v1.0, NMEA GGA, IGS SP3/CLK/IONEX/SINEX, and JSON Schema Draft 2020-12.

### 2.3 Scientific Requirements

1. **Zero Fabricated GNSS Mathematics or Data (`AGENTS.md` / `docs/scientific-integrity.md`):** Use validated `RTKLIB v2.4.2-p13` (`ADR-002`) for standard RTK/stream/RTCM primitives and `PRIDE PPP-AR 3.2.8` (`ADR-003`) for independent offline reference verification. Never substitute synthetic fixtures for missing observations; label all synthetic inputs `SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`.
2. **Geodetic Reference Frame Purity:** Never mix coordinate realizations (`IGS05`, `IGS08`, `IGS20`) or apply silent datum transformations; reject unverified RINEX header approximate positions.
3. **Zero Target Leakage:** Held-out rover observations and verified rover truth coordinates must never enter atmospheric models, VRS synthesis, or virtual ARP initialization (`assert_no_rover_leakage()`).
4. **Denominator-Explicit & False-Fix-Audited Metrics:** Positioning and FIX availability must be normalized against `expected_epochs` (e.g., `/2,880`), and every raw `Q=1` fix must be independently audited against true error (`FalseFixGuard`).

### 2.4 Data, Correction Delivery, Security, and Reproducibility Requirements

- **Data Requirements:** Immutable raw vaults (`ADR-009`) outside Git; SHA-256 verification on every raw file, product, and derived manifest; effective-dated station coordinate and equipment provenance intervals without overlaps.
- **Correction Delivery Requirements:** Strict `ADR-007` plane separation (zero RTCM per epoch over web/API); CRC-24Q framing (`0x1864CFB`); classification-enforced mountpoint isolation (`SYNTHETIC_TEST_ONLY` vs `RESEARCH_VALIDATION`; `OPERATIONAL_APPROVED` hard-blocked); multi-decoder RTCM cross-verification.
- **Security and Reliability Requirements:** Network segmentation prohibiting direct internet exposure of PostgreSQL, NATS, Redis, or processing cores; distinct web vs NTRIP credential domains; TLS 1.2/1.3 and managed rotatable credentials prior to any non-loopback deployment; constant-time credential verification; bounded pre-auth concurrency, request deadlines, and backpressure queues; full secret redaction in logs and APIs; audited configuration changes.
- **Research Reproducibility Requirements:** Pinned software commits and binary SHA-256 digests (`RTKLIB`, `PRIDE PPP-AR`, `gLAB`); deterministic `config_sha256` fingerprints; secret-redacted environment snapshots; read-only verification CLI (`nlgcp archive verify --verify-nested`); append-only experiment lineage (`Claim -> Finding -> Experiment -> Config/Software -> Dataset`) where superseded runs remain preserved rather than deleted.

### 2.5 Evolution Matrix: Original Baseline v1.0 vs. Later-Introduced Requirements

| Requirement / Control | Origin Era | Rationale & Evidence Trigger | Current Enforcement |
|---|---|---|---|
| `ING-REQ`, `DAT-REQ`, `QC-REQ`, `RTK/NRTK/VRS/HYB-REQ`, `NTRIP-REQ`, `PLAT-REQ`, `ADR-001`–`012` | **Original Baseline v1.0** (`2026-08-21`) | Foundational dual-plane NIGNET-anchored NRTK platform architecture and fail-closed principles | Active baseline; partially implemented across Phases 1–14E |
| Operational promotion lock (`BEST = ZERO`, `VRS_GEOMETRY_ONLY`) & leakage exclusion | **Phase 6/7 Geometry Hardening** (`2026-09-09`) | 13 audited geometry/equation fixes proved all 2024 DOY 026 folds were extrapolation where `ZERO` beat interpolators | Strictly enforced in Phase 6, 7, 8, API, and UI |
| `B-00` machine-readable research archive, 6 JSON Schemas & read-only `nlgcp archive verify` CLI | **Milestone B-00** (`2026-11-26`) | Need for tamper-evident, schema-validated provenance across `21` datasets and `311+` nested outputs | Active (`exit 0` verified through Phase 14E) |
| Autonomous epoch-0 SPP GGA virtual ARP & strict `IGS05`/`IGS08`/`IGS20` frame-purity gates | **Milestones B-02 & B-04** (`2026-11-26`) | Eliminated rover truth leakage in VRS positioning and resolved provisional 2011 OSGoF coordinate uncertainty | Active in `rover_benchmark` and `vrs_generator` |
| Strictly causal atmospheric filters (`CausalIonoFilter`, `CausalTropoZwdFilter`) & CODE/CAS DCB+IONEX calibration | **Milestone B-05** (`2026-11-26`) | Replaced look-ahead full-24h arc leveling with strictly causal epoch `≤ k` estimation | Implemented & verified (`117` Phase 6/B-05 tests) |
| Network 2-ZWD IAR triangle loop closures (`N_AB+N_BC-N_AC==0`) & blind post-RTKLIB `FalseFixGuard` | **Milestone B-03 & Fixed-VRS** (`2026-11-27`) | B-02 uncovered wrong-integer `Q=1` false fixes (`1.30–2.43 m`); 1-ZWD collapsed across north–south humidity gradient | Enforced across B-03, Fixed-VRS, 14D, and 14E |
| Integer-preserving Fixed-VRS (`nlgcp-fixed-vrs-v1.0`), `require_interior_hull=True`, `min_fixed_aux_refs >= 2`, `LLI |= 1` handover | **Fixed-VRS Sprint** (`2026-11-27`) | Diagnosed 6 root causes of `ANCHOR_RELATIVE_FLOAT` VRS yielding `0` FIX (`rtkpos.c:507` STEC clamp, `EKAK` clock offset, etc.) | Active on research-only track (`fixed_vrs.py`) |
| 3-family independent RTCM decoder verification (`spec_decoder.py` + `RTKLIB` + `ESA gLAB v6.0.0`) | **Milestones B-06 & B-07** (`2026-11-27`) | Prevented self-referential encoder/decoder bias; caught upstream `gLAB input.c:864` bug and resolved GLONASS FCN via `1020+1084` | Active across B-07, Fixed-VRS, E2E-01, 14C–14E |
| `nlgcp.events.v1` envelopes, DB `CHECK` constraints forbidding `OPERATIONAL_APPROVED`, read-only `/api/v1/*`, `SEC-03..11` lab hardening | **Milestone B-08** (`2026-11-27`) | Day 7 security & architecture audit (`SEC-01`–`SEC-14`) and control-plane integration requirement | Active (`9c4a7e2f1b08`, `15` GET endpoints) |
| Stage A (offline/loopback) vs Stage B (`BLOCKED_EXTERNAL_ACCESS`) CORS separation | **Milestone B-09** (`2026-11-27`) | Prevented accidental unauthenticated external dialing while validating ingestion event plumbing | Enforced in `b09_ingestion.py` & `providers.py` |
| Mission Control 2.0 7-label safety bar + strictly isolated CP-01 Customer Portal (`.cp-root`, `AppChrome`, `noindex`) | **Phase 13 & CP-01** (`2026-12-01`) | Needed operator observability without fabricating telemetry or leaking Ops internals into customer routes | Verified (`66/66` Vitest, SSR `200` checks) |
| Historical replay FSM, raw-to-RTCM processing isolation, expected-epoch `/2880` FIX denominator, `rinex.c:730` derived staging, ROTI/DOP monitoring | **Phases 14B–14E** (`2026-12-02`–`04`) | Needed auditable historical streaming, multi-GNSS validation, upstream RTKLIB overflow workaround without modifying raw archives/binaries, and denominator integrity | Formally closed (`d1eef15`, `7345899`) |

---

## CHAPTER 3: SYSTEM ARCHITECTURE

### 3.1 Actual vs. Planned Architecture Overview

NLGCP's architecture implements `ADR-007` (**strict separation of control plane and correction data plane**) and `ADR-010` (**single-host Docker Compose for research and pilot, no Kubernetes**). Because the platform is an active research engineering system rather than a deployed production utility, several layers operate as verified offline or `127.0.0.1` loopback Python pipelines while their future live-production counterparts remain scaffolds or explicitly blocked. Figure 1 presents the verified system architecture as of 7 December 2026, strictly color-coding implemented/verified components, empirically validated research engines, partial scaffolds, and blocked/planned capabilities.

![Figure 1: Overall NLGCP System Architecture](diagrams/fig01_overall_architecture.png)

### 3.2 Component-by-Component Architectural Walkthrough

1. **GNSS Reference Stations (CORS Sources):** Currently backed exclusively by immutable historical Nigerian NIGNET archives (`2011`: `11` stations, `3,018` files; `2024`: `8` canonical stations, `1,290` station-days) plus verified IGS/BKG broadcast and precise products. External Nigerian CORS providers (`SOGPOS_SACREDION`, `NIGNET_OSGOF`, `CORSLOCATE_NG`) are catalogued under `ADR-001` (`research/ntrip_ingestion/src/nlgcp_ntrip_ingest/providers.py`) but remain strictly **`BLOCKED_EXTERNAL_ACCESS`**.
2. **Observation Ingestion:** Split across two verified implementations:
   - **Go Production Ingestor (`services/gnss-ingestor/`):** Built with Go `1.24` (`go.mod`, zero third-party Go dependencies; verified on host `go1.25.6`), implementing 13 NTRIP client/framing/capture/reconnect modules under `internal/ntrip/` plus HTTP `/health`, `/live`, `/ready`, `/status` endpoints on `127.0.0.1:8081` with B-08 `SEC-05` server timeouts (`ReadHeader=5s`, `Read=10s`, `Write=10s`, `Idle=60s`). Live NATS JetStream RTCM publishing is not yet wired in the Go daemon.
   - **Python Stage A Ingestion (`research/ntrip_ingestion/src/nlgcp_ntrip_ingest/b09_ingestion.py`):** Verified on preserved authentic RTCM streams (`vrs_2024_01_26_phri_exp.rtcm3`, `31/31` CRC-valid frames) publishing `nlgcp.events.v1` envelopes onto `BoundedEventBus` with CRC-24Q quarantine.
3. **Data Normalisation and Replay:** Hatanaka decompression (`*.24D.Z` → `uncompress` → `CRX2RNX` → `*.24O`) with per-stage SHA-256 verification (`research/single_base_rtk/src/nlgcp_single_base/conversion.py`), station alias canonicalization (`BIKE`, `YLAD`, `LGLA`, `ENEN`), Phase 14E derived RINEX 2.11 band-6/7/8 staging (`_stage_rnx211_without_band678()`), Phase 9 deterministic RTCM replay (`research/rtcm_replay/`), and Phase 14B `HistoricalReplayOrchestrator` (`services/correction-service/src/nlgcp_correction_service/historical_replay.py`, 8-state FSM).
4. **Quality Control & Station Health:** Implemented as an offline batch RINEX engine (`research/gnss_qc/`, `archive`, `single_base_rtk`, `network_rtk` profiles; `3,870` evaluations across `1,290` canonical 2024 sessions). `services/station-monitor/` is currently a 3-line `README.md` placeholder with **no live runtime daemon** (explicitly displayed as `UNAVAILABLE / NO LIVE DAEMON` in Mission Control).
5. **GNSS Processing Core:** Pinned unmodified **`RTKLIB v2.4.2-p13`** (`rnx2rtkp`, `convbin`, `str2str`, isolated `rtkrcv`) orchestrated by Python pipelines (`research/single_base_rtk/`, `services/correction-service/src/nlgcp_correction_service/{gnss_processing,rtcm_positioning_validation,phase14e_validation}.py`), independently validated against pinned **`PRIDE PPP-AR 3.2.8`** (`pdp3`). The C17/C++20 `services/nrtk-engine/` (`CMakeLists.txt`, `src/health.c`, `src/main.cpp`) remains a Phase 1 `--health`/`--version` scaffold (`1/1` CTest pass) rather than a live C++ NRTK solver.
6. **Network Processing:** Implemented in Python across Phase 5 (`research/network_rtk/` — fail-closed admission, 3-station floor, overlap intersection, multi-baseline residual analysis) and Milestone B-03 / Fixed-VRS (`research/vrs_generator/src/nlgcp_vrs/network_iar.py` — double-difference Melbourne–Wübbena wide-lane + 2-ZWD ionosphere-free narrow-lane LAMBDA/PAR + triangle loop closure verification).
7. **Atmospheric Modelling:** Implemented in Python under `research/atmospheric_spatial_model/` covering Phase 6 (MW+GF cycle slips, STEC/VTEC, 350 km SLM-IPP, Pi et al. 1997 ROTI, Saastamoinen/Niell/UNB3m, arbitrary-N 2D ENU convex-hull LOOCV) and Milestone B-05 (strictly causal `CausalIonoFilter`, `CausalNetworkDiffIonoTracker`, `CausalTropoZwdFilter`, CODE/CAS DCB+IONEX calibration). Operational default remains **`BEST = ZERO`**.
8. **Correction Generation & Hybrid Decision:** Phase 7 operational geometry-only VRS (`pipeline.py`, native C `native/geometry.c`, locked to `VRS_GEOMETRY_ONLY`), offline/causal float experimental VRS (`experimental_vrs.py`), research-only integer-preserving Fixed-VRS (`fixed_vrs.py`, `nlgcp-fixed-vrs-v1.0`), Phase 8 Hybrid Correction Decision Engine (`research/hybrid_decision_engine/`, Policy v1.0), and B-08 fail-closed `DecisionBridge` (`decision_bridge.py`). Live dynamic NMEA GGA virtual-station re-centering is not yet implemented.
9. **RTCM Encoding:** Unified encoders under `research/rtcm_generation/`, `research/vrs_generator/src/nlgcp_vrs/rtcm_bridge.py`, and `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py` supporting `1005/1006`, `1007/1008/1033`, `1020`, `1074/1084/1094`, optional `1230`, and lab `4095` (with BeiDou `1124` strictly `DECLARED`), delegating all framing to Phase 9 CRC-24Q (`0x1864CFB`).
10. **NTRIP Delivery:** `services/correction-service/` implements loopback-only (`127.0.0.1`) `LocalNtripCaster` (NTRIP v2.0 & v1.0, constant-time Basic Auth, `NLGCP_TEST` synthetic and `NLGCP_VRS_EXP` isolated research mountpoints, bounded `MountpointBroker`, 5-dimension diagnostics). Not containerized in `compose.yml` (`SEC-10`), no TLS (`SEC-01`), no public edge.
11. **Rover-Side Correction Reception:** Software-only loopback clients (`LocalNtripClient`, pinned `RTKLIB str2str`, isolated `RTKLIB rtkrcv`, offline `convbin → rnx2rtkp`) paired with blind post-RTKLIB `FalseFixGuard`. Physical commercial rover integration is **`BLOCKED_HARDWARE_ACCESS`**.
12. **Backend Control-Plane Services (`apps/api`):** FastAPI (`0.141.1`) exposing **15 strictly read-only `GET` endpoints** (`/health` plus 14 `/api/v1/*` routes; `POST` returns `405`; loopback-only GET CORS; zero filesystem paths or secrets exposed; zero RTCM per epoch). Currently reads verified station provenance from CSV catalogues (`13` stations: 9 from 2011 B-04 + 4 from 2024 `IGS20`) and in-process `ControlPlaneState` rather than live DB/NATS polling; no API authentication (`SEC-02`).

| Endpoint | Purpose & Classification |
|---|---|
| `GET /health` | Process liveness (independent of downstream dependency state) |
| `GET /api/v1/health/summary` | Dependency health separated from `scientific_validity: "NOT_ASSESSED"` |
| `GET /api/v1/stations` & `/api/v1/stations/{station_id}` | Verified 2011 B-04 (`IGS05`/`IGS08`) + 2024 (`IGS20`) station catalogue (`13` stations) |
| `GET /api/v1/correction/engine/status` | Phase 6/7/8/11 gates (`ZERO`, `VRS_GEOMETRY_ONLY`, `operational_approved: false`) |
| `GET /api/v1/correction/rtcm/stats` | `MessageFamilyRegistry` statuses + runtime generation counters |
| `GET /api/v1/caster/{status,clients,mountpoints}` | Loopback caster snapshot, secret-free active sessions, mountpoint metadata |
| `GET /api/v1/diagnostics` & `/api/v1/diagnostics/errors` | 5-dimension caster health, security register counts, bounded redacted fault ring |
| `GET /api/v1/readiness/scientific` | Fail-closed scientific and operational gate ledger |
| `GET /api/v1/replay/status` | Phase 14B historical replay FSM status (`HISTORICAL DATA REPLAY — NOT LIVE CORS`) |
| `GET /api/v1/processing/status` | Phase 14C raw-to-RTCM processing & generated-corrections status |
| `GET /api/v1/validation/phase14e/status` | Phase 14E multi-GNSS, streaming, ROTI/DOP validation summary (path/secret-free) |

13. **Database, Message Broker & Cache (`compose.yml`, `database/`):**
    - **PostgreSQL / PostGIS (`postgis/postgis:17-3.5`):** Bound to `127.0.0.1:15432`; initialized via `001_enable_postgis.sql` and 4 linear Alembic revisions (`8a8bd64d3102` → `45cf4a80f5ae` → `5d50ff0e583d` → head `9c4a7e2f1b08`) creating **`16` tables** in total (incl. PostGIS/Alembic metadata, 5 Phase 2 station-registry tables `metadata_sources`, `providers`, `stations`, `station_coordinates`, `station_equipment`, and 6 B-08 control-plane tables `cors_providers`, `ntrip_mountpoints`, `correction_decisions`, `rtcm_generation_runs`, `ingestion_sessions`, `control_plane_audit_events`). Enforces database-level `CHECK (operational_approved = false)` and `CHECK (classification <> 'OPERATIONAL_APPROVED')` constraints. Default password `CHANGE_ME` remains open (`SEC-06`).
    - **NATS JetStream (`nats:2.11-alpine`):** Bound to `127.0.0.1:4222` / `:8222` with `--jetstream`; verified live TCP PUB/SUB (`0.441 ms` median in `NLGCP-E2E-01`), while active runtime control-plane events currently execute through the in-process `BoundedEventBus` (`nlgcp.events.v1`). NATS authentication/TLS remains open (`SEC-06`).
    - **Redis (`redis:8-alpine`):** Bound to `127.0.0.1:16379` (`--appendonly yes`); `+PONG` verified (`1.293 ms`), but not yet integrated or monitored (`UNKNOWN / NOT MONITORED` in Mission Control); auth/TLS open (`SEC-06`).
    - **Object Storage:** No S3/MinIO container is deployed in `compose.yml`; immutable raw archives and B-00 provenance reside on host `${NLGCP_DATA_ROOT}` (mounted `:ro` in `api`) and Git `research/archive/`.
14. **Frontend and Operational Monitoring (`apps/web`):** Next.js `16.3.2` / React `19.2.8` / TypeScript `6.0.3` (without MapLibre GL and without live time-series chart feeds) serving two strictly isolated surfaces via path-aware `AppChrome.tsx`:
    - **Operations Centre — Mission Control 2.0:** Eight read-only routes (`/`, `/dashboard`, `/dashboard/{stations,network,corrections,rtcm,ntrip,diagnostics,administration}`) incorporating Phase 14B `HistoricalReplayPanel` and Phase 14C `GnssProcessingPanel`, preserving all 7 mandatory safety banners verbatim across responsive breakpoints (`1440/1280/1024/390 px`), with zero fabricated numbers or charts. *(Note: `/api/v1/validation/phase14e/status` is implemented on the API but not yet rendered in a dedicated UI panel.)*
    - **CP-01 Customer Portal (Frontend Prototype):** Separate monochrome `.cp-root` route group (`/portal` + 7 sub-routes + `/login`, `/register`, `/forgot-password`), `noindex`, static typed demo fixtures only (`PortalDemoProvider`), zero backend/auth/payment/NTRIP provisioning, and explicit prototype banners.

### 3.3 Verified Technology Stack

| Component | Baseline v1.0 Target | Actual Repository Implementation & Verified Version | Containerized (`compose.yml`)? |
|---|---|---|---|
| **Real-Time GNSS Core** | RTKLIB + custom C/C++ | Pinned unmodified `RTKLIB v2.4.2-p13` (`71db0ffa…`) + Python research packages; `services/nrtk-engine` C17/C++20 CMake `3.25` stub | No (host binaries) |
| **Offline Precise Validation** | PRIDE PPP-AR | Pinned `PRIDE PPP-AR 3.2.8` (`4907bfe5…`, `pdp3` `9e526f55…`); plus `ESA gLAB 6.0.0` (`ca530155…`) for RTCM cross-decode | No (host binaries) |
| **Research & Correction Services** | Python | Python `3.12.3` (`hatchling`, `numpy 2.5.3`, `matplotlib 3.11.1`, `PyYAML 6.0.3`, `pytest 8.4.2`, `mypy 1.20.2`, `ruff 0.16.4`, 15 internal packages) | `apps/api` yes; `services/correction-service` **No (`SEC-10`)** |
| **CORS Stream Ingestion** | Go | Go `1.24` (`go.mod`, zero external deps; host `go1.25.6`); 13 NTRIP modules + `SEC-05` HTTP server | Yes (`golang:1.24-alpine` → `alpine:3.22`, non-root) |
| **Control-Plane API** | FastAPI | `fastapi 0.141.1`, `pydantic-settings`, `uvicorn[standard]`, `alembic`, `psycopg[binary]` | Yes (`python:3.12-slim`, `USER 65532`) |
| **Spatial Database** | PostgreSQL 18 + PostGIS | `postgis/postgis:17-3.5` (Alembic head `9c4a7e2f1b08`, 16 tables + SQL `CHECK` gates) | Yes (`127.0.0.1:15432`) |
| **Event Backbone** | NATS JetStream | `nats:2.11-alpine` (`--jetstream`) + Python in-process `BoundedEventBus` (`nlgcp.events.v1`) | Yes (`127.0.0.1:4222`, `:8222`) |
| **Cache / Ephemeral State** | Redis | `redis:8-alpine` (`--appendonly yes`; unused/unmonitored in runtime) | Yes (`127.0.0.1:16379`) |
| **Web Frontend** | Next.js / TS + MapLibre GL | `next 16.3.2`, `react 19.2.8`, `typescript 6.0.3`, `vitest 3.2.7`, `eslint 9.39.5` (**no MapLibre GL**; `NEXT_TEST_WASM=1` on host) | Yes (`node:20-alpine`, `USER node`) |
| **Local Orchestration** | Docker Compose (`ADR-010`) | Single-host `compose.yml` (6 services, all `127.0.0.1`-bound); zero Kubernetes manifests | Active |

### 3.4 Architecture Decision Records (`ADR-001` – `ADR-012`) and Baseline Diagram Audit

All twelve baseline ADRs (`docs/technical-baseline/v1.0/adr/`, accepted `2026-08-21`) remain in effect without silent alteration:
- `ADR-001` (Source-independent ingestion), `ADR-002` (RTKLIB primary core), `ADR-003` (PRIDE PPP-AR offline validation), `ADR-004` (Go persistent ingestion), `ADR-005` (NATS JetStream backbone), `ADR-006` (PostgreSQL/PostGIS authoritative store), `ADR-007` (Separate control and correction planes), `ADR-008` (Regional/local service cells), `ADR-009` (Immutable raw GNSS archive), `ADR-010` (Docker Compose pilot, K8s deferred), `ADR-011` (Fail-closed correction integrity), and `ADR-012` (Hybrid VRS primary with single-base fallback). A proposed **`ADR-013`** (parallel modern RTKLIB benchmarking alongside pinned `v2.4.2-p13`) is drafted in Phase 14F planning (`PLANNED / NOT ADOPTED`).

Inspection of the six canonical v1.0 diagrams (`docs/technical-baseline/v1.0/diagrams/01_system_context.png` through `06_data_architecture.png`) confirms they accurately depict the **target end-state architecture** rather than the current lab implementation. Key audited divergences preserved transparently in this report are: (1) live CORS and physical rovers (`01_system_context.png`) are blocked; (2) Go ingestor-to-NATS live streaming, real-time RTCM QC, and C++ NRTK core (`02_live_data_flow.png`) remain offline/Python or unimplemented; (3) dynamic GGA VRS session routing and entitlement control (`03_vrs_session.png`) are unimplemented; (4) multi-region national cells (`04_multiregion_topology.png`) do not exist (`127.0.0.1` single-host Compose only); (5) public edge, TLS, VPN/SSO, and MinIO/S3 (`05_security_zones.png`, `06_data_architecture.png`) are absent; and (6) PostgreSQL runs `17-3.5` (vs baseline Doc 09 PostgreSQL 18) while `apps/api` currently serves station provenance from verified CSV files and in-process state.

---

## CHAPTER 4: GNSS DATA ACQUISITION AND MANAGEMENT

### 4.1 RINEX Observation Archives and Preservation Policy

Per `ADR-009`, raw GNSS observation files are never committed to Git (`data/raw/` remains empty of multi-GiB payloads) and are preserved strictly read-only inside the external vault `${NLGCP_DATA_ROOT}` (`/home/excellence/nlgcp-data`, ~`23 GiB`), mounted read-only (`:ro`) into the API container. Derived conversions, QC outputs, positioning solutions, and RTCM captures reside strictly under separated `working/`, `processed/`, and `validation/` trees. Figure 2 illustrates the verified ingestion, archival, and provenance boundary between authentic historical archives and blocked live CORS streams.

![Figure 2: GNSS Observation Ingestion, Archival & Provenance Pipeline](diagrams/fig02_observation_ingestion.png)

Two authentic Nigerian NIGNET historical corpora form the entire empirical foundation of NLGCP:
1. **2011 NIGNET Archive (`NLGCP-DATA-2011-001`):** Preserved unmodified in place at `${NLGCP_DATA_ROOT}/incoming/southern-nignet/NIGNET2011.zip` (`5,820,369,120 B` compressed, `18,859,982,918 B` declared uncompressed, SHA-256 `8ccb004540c005a2e0df5d436cb6ee402a280116dc22d316fc98ae6d5ef44fcf`). Contains **`3,018` plain RINEX 2.11 observation files** (`3,018/3,018` integrity `OK`, `0` navigation files, `0` exact duplicates) spanning `2011-01-01` to `2011-12-31` across **`11` stations** (`8,484,486` scanned epoch records; `2,848` complete `2,880`-epoch files; `170` partial files; `997` missing station-days in the `11 × 365` matrix).
2. **2024 NIGNET Archive (`NLGCP-DATA-2024-001`):** Contains **`1,290` canonical station-days** across **`8` stations** over **`294` observed calendar days** (`2024-01-01` to `2024-12-31`), stored as Hatanaka + Unix-compressed RINEX 2.11 (`*.24D.Z` → `uncompress` → `*.24D` → `CRX2RNX` → `*.24O`), with `1` exact duplicate excluded (`EKAK` DOY 200) and `4` explicit station aliases resolved (`BIKE → BKFP00NGA`, `YLAD → FUTY00NGA`, `LGLA → ULAG00NGA`, `ENEN → UNEC00NGA`). Multi-station overlap comprises `266` days with `≥ 2` stations, `222` with `≥ 3`, and `198` with `≥ 4` (among the 4 verified DOY 026 stations: `220` days `≥ 2`, `171` days `≥ 3`, `36` days with all `4`).

### 4.2 Broadcast Navigation and Precise Product Acquisition

- **2011 Broadcast Navigation:** Because `NIGNET2011.zip` contained zero navigation files, NLGCP executed automated public recovery (`docs/research/southern-coordinate-provenance-navigation-recovery.md`): initial recovery (`run-20261030T132927Z`) validated **`70/70`** BKG/IGS RINEX 2 GPS+GLONASS files (`brdcDDD0.11{n,g}.Z`, `54,366` ephemeris records across `35` candidate dates), and automated rerun (`run-20261123T163056Z`) independently validated **`66/66`** BKG products across `33/33` primary dates (`132` CDDIS requests returned `AUTHENTICATION_REQUIRED` and were skipped without credentials).
- **2011 & 2024 B-04 Precise Products:** **`44/44`** files acquired via unauthenticated HTTPS (`igs.bkg.bund.de`, `www.aiub.unibe.ch`, `files.igs.org`) and SHA-256 verified—comprising IGS Final and CODE Final `SP3/EPH`, `CLK_30S/CLK_05S`, `ERP`, CODE `IONEX` (`CODG*.11I`), CODE monthly `P1C1`/`P1P2` DCBs, `igs05_{1617,1627}.atx`, `igs08_1648.atx`, plus 2024 DOY 026 `COD0OPSFIN` GIM/OSB and `CAS0OPSRAP` DCB.
- **2024 Broadcast Navigation:** Expanded from a single DOY 026 file (`BRDC00IGS_R_20240260000_01D_MN.rnx.gz`, SHA-256 `a64183872be90e6052bd2d8e6aed43b59b897abd81a5636a36911c24c1aa7b2b`) to **`220/220` validated BKG/IGS RINEX 3.04 merged BRDC files** (replacing `9` corrupt HTTP-200 downloads). However, `219` of these `220` days remain `BLOCKED_COORDINATE_INTERVAL` because `7` probed public MGEX/WUM precise-product servers required authentication or lacked unauthenticated per-day access for PRIDE PPP-AR verification.

### 4.3 Station Registry, Metadata Contract, and Coordinate Provenance

Phase 2 implemented a transactional PostgreSQL station-registry schema (`45cf4a80f5ae`, `5d50ff0e583d`) and import contract (`docs/phase2-station-metadata-import-spec.md`, schema `"1.0"`) enforcing SHA-256 verification of source provenance files, non-overlapping effective-dated coordinate and equipment intervals, rejection of path traversal, prohibition of guessed frames/epochs/antenna height references, and exclusion of synthetic stations from the authoritative registry.

#### Verified 2024 DOY 026 Station Catalogue (`IGS20`, Epoch `2024-01-26T11:59:42Z` / `2024.070`, `VERIFIED_IGS20_PPP_AR`)

Derived via `PRIDE PPP-AR 3.2.8` with `WUM0MGXRAP_20240260000_01D_05M_ORB.SP3` and `IGS20_2290` ANTEX (`docs/research/igs20_2024_station_coordinate_catalogue.csv`):

| Station | Obs Days (2024) | ECEF X, Y, Z (m) | Lat (°), Lon (°), Ellip. H (m) | Receiver & Firmware | Antenna & Radome | `DELTA H` (m) | Provenance & Uncertainty |
|---|---:|---|---|---|---|---:|---|
| `ABFC00NGA` | 276 | `6246471.17131, 820849.02064, 994268.16646` | `9.027668044, 7.486344398, 532.6336` | `SEPT POLARX5S 5.5.0` | `TRM59800.00     NONE` | `0.1710` | `< 0.6 mm` formal 1σ; `pos_*` `516f0ea9…` |
| `EKAK00NGA` | 269 | `6296841.32517, 875621.00415, 512343.12428` | `4.638406410, 7.916622433, 43.5689` | `SEPT POLARX5 5.5.0` | `SEPCHOKE_B3E6   SPKE` | `0.1710` | 1σ `(0.311, 0.096, 0.074) mm`; `36 G + 23 E` fixed amb; `6d1380ea…` |
| `MGBO00NGA` | 198 | `6080985.75299, 1416995.42834, 1299050.34795` | `11.829772922, 13.117032298, 355.6162` | `SEPT POLARX5 5.5.0` | `SEPCHOKE_B3E6   SPKE` | `0.1710` | `< 0.6 mm` formal 1σ; `pos_*` `d9ff2de5…` |
| `PHRI00NGA` | 221 | `6308877.98392, 772269.10256, 530087.60603` | `4.799413511, 6.978851193, 46.7218` | `TRIMBLE NETR9 5.03` | `TRM59900.00     NONE` | `0.1710` | 1σ `(0.548, 0.161, 0.128) mm`, `45 G` fixed amb (`~5–15 mm` realistic ext.); `7f62d246…` |

Four additional 2024 stations remain excluded from verified processing: `BKFP00NGA` (`87` days; rejected fail-closed with `Sig0 ≈ 12.6 m`, `64` obs), `UNEC00NGA` (`105` days), `FUTY00NGA` (`104` days), and `ULAG00NGA` (`30` days) lack verified `derived-coordinates.json` entries.

#### Verified 2011 B-04 Station Catalogue (`IGS05` @ `2011.21642` & `IGS08` @ `2011.93149`, `PRIDE PPP-AR 3.2.8` Static IF PPP-Float)

Historical RINEX header `APPROX POSITION XYZ` coordinates deviated `0.77–5.87 m` (mean `3.44 m`) from the provisional 2011 OSGoF table and were rejected. Milestone B-04 processed `54` IGS Final jobs (`50 OK / 4 FAILED`) and `18` CODE Final cross-check jobs (`17 OK / 1 FAILED`), strictly separating `IGS05` (`2011-03-20..21`, `igs05_1617.atx`) from `IGS08` (`2011-12-05..08`, `igs08_1648.atx`). All 9 processed stations used `TRM59800.00     NONE` (blank RINEX radome mapped to `NONE`; no physical site photos available to exclude an undocumented radome) at uniform **`DELTA H = 0.1710 m`** on `TRIMBLE NETR8` (v4.19/4.22, 7 stations) or `TRIMBLE NETR9` (v4.22, `MDGR`, `OSGF`):

| Station | 2011 Days | `2011_MAR` (`IGS05`, 2d) 3D Rep / IGS–CODE (mm) | `2011_DEC` (`IGS08`, 4d) ECEF X, Y, Z (m) | `2011_DEC` 3D Rep / IGS–CODE (mm) | Status |
|---|---:|---:|---|---:|---|
| `ABUZ` | 365 | `4.791 / 7.770` | `6203493.81097, 833088.72082, 1225614.64397` | `1.353 / 4.340` | `VERIFIED` (`IGS05` & `IGS08`) |
| `BKFP` | 365 | `7.049 / 6.961` | `6211960.33686, 459365.49965, 1368115.05586` | `2.020 / 4.038` | `VERIFIED` (`IGS05` & `IGS08`) |
| `CGGT` | 365 | `2.945 / 8.821` | `6201032.26787, 995277.26572, 1113815.53117` | `2.437 / 4.369` | `VERIFIED` (`IGS05` & `IGS08`) |
| `FUTY` | 360 | `7.608 / 7.604` | `6145058.48776, 1362078.89631, 1029389.92476` | `1.375 / 4.394` | `VERIFIED` (`IGS05` & `IGS08`) |
| `MDGR` | 261 | `2.636 / 9.279` | `6080449.28970, 1418433.51547, 1299949.42667` | `2.093 / 4.506` | `VERIFIED` (`IGS05` & `IGS08`) |
| `OSGF` | 299 | `2.853 / 8.003` | `6246471.24804, 820848.75467, 994267.94146` | `2.976 / 4.475` | `VERIFIED` (`IGS05` & `IGS08`) |
| `RUST` | 304 | `13.076 / 8.528` | — (`FAILED_NO_DUAL_FREQ_OBS`, `L2/P2 = 0%`) | — | `VERIFIED_IGS05` / **`UNVERIFIED_IGS08`** |
| `ULAG` | 301 | `4.359 / 6.719` | `6326097.28613, 375576.12977, 719131.70182` | `2.613 / 4.155` | `VERIFIED` (`IGS05` & `IGS08`) |
| `UNEC` | 360 | `12.135 / 9.512` | `6284298.29773, 827900.53385, 708988.59782` | `1.981 / 4.191` | `VERIFIED` (`IGS05` & `IGS08`) |

Two remaining 2011 stations (`CLBR`, `36` days; `GEMB`, `2` days) were not processed in B-04 and remain `PROVISIONAL_OSGOF_2011_01_01`. Transforming B-04 `OSGF` (`IGS08`, `2011.93149`) to `ITRF2020` via Altamimi et al. (2023) 14-parameter Helmert parameters and propagating `12.1382 yr` via the Nubian plate motion model matches 2024 verified `ABFC00NGA` to **`6.44 mm` horizontal** (`+6.28 mm` E, `+1.43 mm` N, `-7.44 mm` Up), proving continuous Abuja monument identity. The observed `-8.64` to `-17.64 mm` Up offset between March (`IGS05`) and December (`IGS08`) reflects the documented `igs05_1617.atx → igs08_1648.atx` `TRM59800.00` and satellite PCO update.

### 4.4 Observation Intervals, Signal Availability, Missing Data, and Integrity Verification

- **Observation Interval:** Uniform `30.0 s` GPST (`2,880` expected epochs per 24h session) across both 2011 and 2024 archives. No authentic `1 Hz` Nigerian observations exist in the repository vault.
- **Signal Availability & Anomalies:**
  - *2011 Archive:* Universal GPS (`C1 + P2`, **`P1 = 0%`** across all Trimble NetR8/NetR9 files, retaining uncalibrated `C1-P1` and `P1-P2` DCBs until B-05); GLONASS present across all 9 processed stations (`CGGT` lacked GLONASS L2/P2 on `2011-12-05`; RINEX 2.11 obs headers omit FCNs, recovered from `brdc*0.11g.Z`); silent `RUST` December `L2/P2 = 0%` outage; `0%` Galileo and `0%` BeiDou.
  - *2024 Archive (DOY 026):* Universal GPS (`30/30` sats on `EKAK00NGA`); GLONASS present on `ABFC`, `PHRI`, and `EKAK` (`24` observed, `21` dual-frequency `1C/2C`, with `R06/R10/R23` L1-only causing `10,902` observations to be skipped in Phase 14E); Galileo present on `3/4` verified stations (`ABFC`, `EKAK` `23/23` sats, `MGBO`), absent (`0%`) on `PHRI00NGA` (`TRIMBLE NETR9 5.03`); **`0%` BeiDou** across all inspected observation files despite `1,080` records in merged BRDC.
- **Checksums and Archive Integrity:** Under B-00 (`research/archive/datasets/`), `21` datasets are registered: **`18/18` available datasets pass SHA-256 verification** (`0` mismatches), while `3` are explicitly marked `UNAVAILABLE` in the frozen 2026-11-26 B-00 snapshot (`NLGCP-DATA-2011-006` and `NLGCP-DATA-2024-011` were subsequently acquired outside the frozen B-00 snapshot during B-04; `NLGCP-DATA-2026-004` live external Nigerian CORS remains permanently `UNAVAILABLE` / `BLOCKED_EXTERNAL_ACCESS`). Read-only `.venv/bin/nlgcp archive verify --verify-nested` exits `0` continuously through Phase 14E (`18/18` datasets, `24/24` artifacts + `311/311` nested B-02 outputs, `5/5` hashed tools, plus `15/15` Phase 14E raw inputs verified unmodified).
- **Archived vs. Live Data Boundary:** **100% of NLGCP's authentic empirical GNSS evidence derives from archived historical 2011 and 2024 RINEX observations.** Zero live external Nigerian CORS observations have been acquired or processed.

---

## CHAPTER 5: GNSS QUALITY CONTROL

### 5.1 Phase 4 Quality Control Engine Architecture and Precedence Rules

The NLGCP GNSS Quality-Control Engine (`research/gnss_qc/`) enforces fail-closed observation admission prior to any single-base or network RTK experiment. Profile definitions are versioned in `research/gnss_qc/config/qc-profiles-v1.0.json` (`profile_set_version = "1.0"`), explicitly carrying status **`PROVISIONAL — calibration against reviewed Nigerian field evidence is required`**.

Every evaluated session receives a deterministic classification governed by the strict precedence hierarchy **`REJECT > BLOCKED > WARN > ACCEPT`** (`models.py`), ensuring that missing external navigation or coordinate metadata (`BLOCKED`) can never mask corrupt, truncated, or gapped raw observations (`REJECT`).

| Threshold Parameter | `archive` Profile | `single_base_rtk` Profile | `network_rtk` Profile |
|---|---|---|---|
| `expected_interval_seconds` | `null` | `30.0` | `30.0` |
| `sampling_tolerance_seconds` | `0.001` | `0.001` | `0.001` |
| `accept_completeness_fraction` | `1.0` | `0.99` | `0.99` |
| `reject_below_completeness_fraction` | `0.0` | `0.75` | `0.75` |
| `maximum_warn_gap_seconds` | `86400.0` | `300.0` | `300.0` |
| `require_dual_frequency_phase` | `false` | `true` | `true` |
| `require_navigation` | `false` | `true` | `true` |
| `require_verified_coordinates` | `false` | `true` | `true` |
| `warn_on_partial_session` | `true` | `true` | `true` |

### 5.2 Implemented Checks vs. Explicit Non-Claims

- **Implemented Checks (`classify.py`, `rinex.py`, `dataset.py`, `aggregate.py`):**
  1. *File Integrity & Identity:* Verifies presence, source file size, SHA-256 hash (`HASH_MISMATCH → REJECT`), exact duplicates (`EXACT_DUPLICATE → WARN`), and canonical station mapping (`CANONICAL_MATCH` vs `KNOWN_ALIAS → WARN`; unregistered markers raise `DatasetError`).
  2. *Observation Completeness & Sampling Consistency:* Streaming RINEX 2.x parser checks monotonic epoch timestamps (`MALFORMED_EPOCH_SEQUENCE → REJECT`), empirical median interval against `30.0 ± 0.001 s` (`UNEXPECTED_SAMPLING_INTERVAL → REJECT`), and completeness fraction (`< 0.75` → `SEVERE_SESSION_TRUNCATION / REJECT`; `0.75–0.99` → `PARTIAL_SESSION / WARN`; `≥ 0.99` → `FULL_SESSION / PASS`).
  3. *Data Gaps:* Flags internal gaps exceeding `300.0 s` as `MAJOR_OBSERVATION_GAP → REJECT`, and smaller gaps as `OBSERVATION_GAPS → WARN`.
  4. *Signal Availability:* Requires header-declared dual-frequency `L*` carrier-phase observables for RTK profiles (`REQUIRED_PHASE_OBSERVABLE_MISSING → REJECT`) and records per-constellation min/median/max satellite counts (`satellite-summary.csv`). Content-level dual-frequency enforcement (catching headers that falsely declare `L2/P2`, such as Dec 2011 `RUST`) was subsequently strengthened in Phase 6/7/14C processing gates.
  5. *Cycle Slips:* Phase 4 tallies non-zero RINEX carrier-phase Loss-of-Lock Indicators (`LLI != 0`) strictly as an informational metric (`POTENTIAL_CYCLE_SLIP_INDICATORS`, `PASS`), explicitly noting that `LLI != 0` is an indicator rather than a confirmed slip. Quantitative cycle-slip detection combining **Melbourne–Wübbena (MW) + Geometry-Free (GF) + LLI + cadence-gap checks** is implemented downstream in Phase 6 and B-05 (`ionosphere_estimation.py`, `causal_iono.py`).
  6. *External Product & Station Health Aggregation:* Checks broadcast navigation availability and Phase 3 `derived-coordinates.json` scientific validity (`BLOCKED` when absent/unverified), and aggregates per-station calendar availability (`/366`), QC-usable rate, full-session rate, major-gap counts, equipment-change history, and daily multi-station overlap windows (`9` CSV tables + `4` SVGs per profile).
- **Explicitly Unimplemented Checks (Not Claimed in v1.0):** `qc-profiles-v1.0.json` explicitly declares: *"No C/N0, satellite-count, residual, or cycle-slip rejection threshold is asserted in this version."* Code-carrier **multipath (MP1/MP2)** estimation and rejection thresholds are **not implemented** in `research/gnss_qc/`. Live streaming per-epoch RTCM QC and the `services/station-monitor` daemon remain unimplemented.

### 5.3 Separate Accounting: Synthetic Unit Tests vs. Authentic Empirical QC Results

1. **Synthetic Unit & Provenance Tests (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`):** `43` passing `pytest` cases across `research/gnss_qc/tests/test_phase4_qc.py` (`28` test functions) and `test_aggregation.py` (`8` test functions, including `5` provenance-wording tests) verify hash mismatches, backward epochs, sampling-rate violations, gap/truncation boundaries, alias handling, precedence rules, and deterministic resumability.
2. **Full 2024 Canonical Empirical Run (`NLGCP-EXP-2026-003`, Authentic NIGNET Data):** Executed across all **`1,290` canonical station-days (`8` stations)** yielding **`3,870` profile evaluations** with **`0` unexpected processing failures**:

| QC Profile | `ACCEPT` | `WARN` | `REJECT` | `BLOCKED` | Total Evaluated |
|---|---:|---:|---:|---:|---:|
| `archive` | `694` (`53.8%`) | `596` (`46.2%`) | `0` | `0` | `1,290` |
| `single_base_rtk` | `4` (`0.3%`) | `0` | `341` (`26.4%`) | `945` (`73.3%`) | `1,290` |
| `network_rtk` | `4` (`0.3%`) | `0` | `341` (`26.4%`) | `945` (`73.3%`) | `1,290` |

Key empirical findings: `371` sessions exhibited partial or severe truncation, `263` suffered major internal gaps (`> 300 s`), `1` exact duplicate (`EKAK` DOY 200) was excluded, `4` aliases were resolved, and at Phase 4 closure only `7` sessions had catalogued navigation (`1,283` navigation-blocked, later reduced to `219` coordinate-blocked days after the 220-day BRDC expansion). Only **DOY `2024/026`** produced a 4-station `network_rtk` `ACCEPT` overlap (`ABFC00NGA`, `EKAK00NGA`, `MGBO00NGA`, `PHRI00NGA`). Downstream Phase 14C and `NLGCP-E2E-01` validation further confirmed fail-closed empirical rejection of truncated RINEX files and the authentic December 2011 `RUST` `L2/P2 = 0%` outage.

---

## CHAPTER 6: SINGLE-BASE RTK PROCESSING

### 6.1 GNSS Observation Models and Differencing Formulation

For receiver $r$ observing satellite $s$ on frequency $f_j$ (wavelength $\lambda_j = c/f_j$), the fundamental undifferenced code pseudorange $P_{r,j}^s$ and carrier-phase $\Phi_{r,j}^s = \lambda_j L_{r,j}^s$ observation equations (metres) are:

$$P_{r,j}^s = \rho_r^s + c(dt_r - dt^s) + T_r^s + \mu_j I_{r,1}^s + b_{r,j} - b_j^s + M_{r,j}^s + \varepsilon_{P,r,j}^s$$

$$\Phi_{r,j}^s = \rho_r^s + c(dt_r - dt^s) + T_r^s - \mu_j I_{r,1}^s + \lambda_j N_{r,j}^s + \beta_{r,j} - \beta_j^s + m_{r,j}^s + \varepsilon_{\Phi,r,j}^s$$

where $\rho_r^s$ is geometric range (including Sagnac rotation and relativistic clock corrections), $dt_r$ and $dt^s$ are receiver and satellite clock offsets, $T_r^s$ is non-dispersive tropospheric delay, $I_{r,1}^s$ is first-order L1 slant ionospheric delay with dispersive scaling $\mu_j = (f_1/f_j)^2$ ($\gamma = \mu_2 \approx 1.646944$ for GPS L1/L2), $N_{r,j}^s \in \mathbb{Z}$ is the integer carrier-phase ambiguity, $(b, \beta)$ are code and phase hardware biases, $(M, m)$ are multipath terms, and $\varepsilon$ denotes measurement noise.

- **Single Differencing ($\Delta$ between rover $u$ and base $b$):** Eliminates satellite clock error $dt^s$, satellite hardware biases $(b_j^s, \beta_j^s)$, and greatly reduces orbital errors over short baselines.
- **Double Differencing ($\nabla\Delta$ across reference satellite $k$ and satellite $s$):** Eliminates receiver clock offset $dt_r$ and receiver hardware biases for CDMA constellations (GPS, Galileo, BeiDou), restoring pure integer double-differenced ambiguities $\nabla\Delta N_{bu,j}^{ks} \in \mathbb{Z}$. For FDMA GLONASS, distinct inter-channel frequencies introduce a receiver-dependent inter-frequency bias term unless calibrated (`RTCM 1230` or homogeneous receiver pairs).

### 6.2 Baseline Estimation, Kalman Filtering, and Integer Ambiguity Resolution

In `RTKLIB v2.4.2-p13` (`rnx2rtkp`), baseline coordinates and ambiguity states are estimated recursively via an **Extended Kalman Filter (EKF)** operating in forward mode (`pos1-soltype = forward` for causal parity):
- **State Vector:** Rover 3D position (static constant or kinematic random walk), carrier-phase ambiguities (single-differenced in RTKLIB's internal formulation), and—when enabled for long baselines—slant ionospheric states (`pos1-ionoopt = est-stec`) and zenith tropospheric wet delay states (`pos1-tropopt = est-ztd`).
- **FLOAT Solution (`Q = 2`):** Real-valued ambiguity estimates $\hat{\mathbf{a}}$ and covariance $\mathbf{Q}_{\hat{a}}$ yield decimetre-to-metre accuracy depending on baseline length, ionospheric decorrelation, and convergence duration.
- **Integer Ambiguity Resolution (LAMBDA / MLAMBDA) and FIXED Solution (`Q = 1`):** Double-differenced float ambiguities are decorrelated via Z-transformation and searched in integer space using **MLAMBDA** (Modified Least-squares AMBiguity Decorrelation Adjustment) to obtain the best ($\check{\mathbf{a}}_1$) and second-best ($\check{\mathbf{a}}_2$) integer candidates. Acceptance requires the squared-norm ratio test:

$$\frac{\|\hat{\mathbf{a}} - \check{\mathbf{a}}_2\|_{\mathbf{Q}_{\hat{a}}^{-1}}^2}{\|\hat{\mathbf{a}} - \check{\mathbf{a}}_1\|_{\mathbf{Q}_{\hat{a}}^{-1}}^2} \ge \text{arthres}$$

NLGCP's empirical validation demonstrated that RTKLIB's default ratio threshold (`3.0`) permits wrong-integer false fixes on long equatorial baselines; raising `pos2-arthres = 5.0` coupled with a blind post-solver **`FalseFixGuard`** (`min_ratio = 5.0`, `min_persistence_epochs = 3`, float-to-fix position-jump gate, `max_age_s = 30.0`, and `uncorrected_long_baseline` policy gate) eliminated all false-fix escapes across B-03, Phase 14D, and Phase 14E.
- **Dominant Error Sources:** On `105–1,029 km` Nigerian baselines, residual double-differenced ionospheric delay dominates error budgets under broadcast models (`brdc+saas`), followed by coastal-to-inland wet tropospheric gradients, cycle slips (screened via RTKLIB's `pos2-slipthres = 0.050 m` geometry-free detector), multipath, and broadcast ephemeris errors.

### 6.3 Actual RTKLIB Integration and Processing Pipeline

Per `ADR-002`, NLGCP uses pinned unmodified **`RTKLIB v2.4.2-p13`** (upstream commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`; `rnx2rtkp` SHA-256 `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21`). The Phase 3 single-base package (`research/single_base_rtk/`) enforces a **13-condition fail-closed execution gate** (`gate.py`) verifying base/rover station metadata, coordinates, reference frame, coordinate epoch, equipment interval, raw observations, navigation, overlap, sampling interval, provenance, SHA-256 hashes, and Phase 2 approval. Base station ECEF coordinates are pinned explicitly via both `-r x y z` and `ant2-postype=xyz`/`ant2-pos1..3`. Figure 3 depicts the verified end-to-end GNSS processing pipeline spanning Phases 3, 4, 14C, 14D, and 14E.

![Figure 3: NLGCP GNSS Processing Pipeline](diagrams/fig03_processing_pipeline.png)

Source-level auditing of unmodified `RTKLIB v2.4.2-p13` (`src/rtkpos.c:883-1110`, `rtkpos.c:507`, `src/rinex.c:730`) uncovered three critical behavioral properties documented across NLGCP reports:
1. `zdres()` unconditionally applies hydrostatic Saastamoinen + Niell tropospheric corrections at both base and rover, while `relpos()` ignores `ionoopt = brdc` in relative positioning.
2. `udion()` scales `est-stec` ionospheric process variance proportionally to baseline length (`bl / 1e4`), which enables long-baseline single-base ionospheric estimation over `105–488 km` but clamps STEC estimation to `~2.3 µm` on `< 10 m` VRS baselines.
3. On RINEX 2.11 files containing Galileo `L6`, `src/rinex.c:730` overflows `obs->L[3]` into `obs->P[0]`, requiring Phase 14E's non-destructive derived band-6/7/8 staging workaround.

### 6.4 Empirical Single-Base Results: Phase 3 (`brdc+saas`) vs. B-03 / Phase 14D / 14E (`est-stec + est-ztd`)

All evaluations below were executed on authentic 24-hour (`2,880`-epoch, `30 s`) Nigerian observations and audited against independent `PRIDE PPP-AR 3.2.8` reference truth:

| Phase / Experiment | Baseline (`Base → Rover`, Frame) | Chord (km) | Config / Mode | RTCM / Direct | Guard FIX (`/2880`) | Horiz RMSE (m) | Vert RMSE (m) | 3D RMSE (m) | Escapes |
|---|---|---:|---|---|---:|---:|---:|---:|---:|
| Phase 3 (`EXP-002`) | `EKAK → PHRI` (`IGS20`) | `105.553` | `G` `brdc+saas` Static | Direct | `0.000%` (`0`) | `0.9677` | `0.5838` | `1.1301` | `0` |
| Phase 3 (`EXP-002`) | `ABFC → PHRI` (`IGS20`) | `470.870` | `G` `brdc+saas` Static | Direct | `0.000%` (`0`) | `1.093` | `1.254` | `1.664` | `0` |
| Phase 3 (`EXP-002`) | `ABFC → EKAK` (`IGS20`) | `487.636` | `G` `brdc+saas` Static | Direct | `0.000%` (`0`) | `1.255` | `1.864` | `2.247` | `0` |
| Phase 3 (`EXP-002`) | `ABFC → MGBO` (`IGS20`) | `689.687` | `G` `brdc+saas` Static | Direct | `0.000%` (`0`) | `1.377` | `0.901` | `1.646` | `0` |
| Interim Expansion | `EKAK → MGBO` (`IGS20`) | `979.075` | `G` `brdc+saas` Static | Direct | `0.000%` (`0`) | `1.778` | — | `2.589` | `0` |
| Phase 5 / Expansion | `MGBO → PHRI` (`IGS20`) | `1,029.034` | `G` `brdc+saas` Static | Direct | `0.000%`* (`2` raw) | `1.802` | `1.871` | `2.598` | — |
| B-03 (`2026-11-27`) | `EKAK → PHRI` (`IGS20`) | `105.553` | `G` `est-stec+ztd` Sta / Kin | Direct | `36.88%` / `30.94%` | `0.0259` / `0.0833` | `0.0307` / — | `0.0401` / — | **`0`** |
| B-03 (`2026-11-27`) | `CGGT → OSGF` (`IGS05`) | `216.320` | `G` `est-stec+ztd` Kin | Direct | `36.15%` (`1,041`) | `0.0767` | — | — | **`0`** |
| Phase 14D (`2026-12-03`) | `CGGT → OSGF` (`IGS08`) | `216.291` | `G` `est-stec+ztd` Sta / Kin | **RTCM** | `19.55%` / `20.49%` | `0.0388` / `0.1447` | — | — (`1.26 / 3.58 mm` diff) | **`0`** |
| Phase 14D (`2026-12-03`) | `EKAK → PHRI` (`IGS20`) | `105.553` | `G` `est-stec+ztd` Sta / Kin | **RTCM** | `36.98%` / `30.07%` | `0.0265` / `0.0828` | `0.0302` / `0.2605` | `0.0402` / `0.2734` | **`0`** |
| Phase 14E (`2026-12-04`) | `EKAK → PHRI` (`IGS20`) | `105.553` | `G+R` `est-stec+ztd` Static | **RTCM** | **`37.083%`** (`1,068`) | **`0.0232`** | — | `0.0417` | **`0`** |
| Phase 14E (`2026-12-04`) | `ABUZ → OSGF` (`IGS08`) | `235.623` | `G+R` `est-stec+ztd` Sta / Kin | **RTCM** | **`63.021%`** / **`61.944%`** | `0.0490` / `0.0851` | `0.0559` / `0.0691` | `0.0744` / `0.1096` | **`0`** |
| Phase 14E (`2026-12-04`) | `EKAK → ABFC` (`IGS20`) | `487.636` | `G+R+E` `est-stec+ztd` Sta / Kin | **RTCM** | `4.931%` / `5.208%` | `0.0421` / **`0.0671`** | `0.1132` / `0.1591` | `0.1208` / `0.1727` | **`0`** |

*\*The `2` isolated late-day `Q=1` epochs on `MGBO→PHRI` (`1,029 km`) are explicitly rejected as non-representative ambiguity fixing.*

These results demonstrate that while conventional `brdc+saas` single-base RTK cannot resolve ambiguities on `105–1,029 km` Nigerian baselines, dual/triple-frequency `est-stec + est-ztd` with conservative `arthres = 5.0` and `FalseFixGuard` achieves repeatable centimetre-level accuracy (`0.96–3.58 cm` guard-FIX horizontal RMS) across both direct RINEX and RTCM-mediated loopback pathways with zero false-fix escapes.

---

## CHAPTER 7: NETWORK RTK AND ATMOSPHERIC MODELLING

### 7.1 Network RTK Principles and Phase 5 Reference Geometry Audit

Network RTK (NRTK) overcomes the distance-dependent accuracy decay of single-base RTK by resolving double-differenced carrier-phase ambiguities across a network of static CORS stations, isolating satellite-by-satellite ionospheric and tropospheric errors across the network, and spatially interpolating those delays to a rover's approximate location (either via Virtual Reference Station [VRS] synthetic observations, Master-Auxiliary Concept [MAC], or Flächen-Korrektur-Parameter [FKP]).

Phase 5 (`research/network_rtk/`) established NLGCP's offline multi-reference admission framework enforcing: (1) Phase 4 `network_rtk` `ACCEPT` status, (2) a minimum 3-station polygon floor, (3) frame-pure verified coordinates, and (4) measured temporal overlap `≥ 3,600 s`. On the sole 2024 multi-station `ACCEPT` day (`DOY 2024/026`, `net-2024d026-phri-rover`, references `ABFC00NGA`, `EKAK00NGA`, `MGBO00NGA` → rover `PHRI00NGA`, mean baseline `535.152 km`, extent `1,029.034 km`, Heron triangle area `1.5659 × 10¹¹ m²`), the 3-baseline unweighted aggregate horizontal RMSE (`1.288 m`) underperformed the nearest single reference `EKAK00NGA → PHRI00NGA` (`0.968 m`), proving that naive multi-baseline averaging without valid spatial atmospheric modelling degrades positioning.

### 7.2 Atmospheric Modelling (Phase 6 and Milestone B-05)

Following an independent Phase 6/7 scientific audit (`2026-09-09`, `docs/phase6-7-scientific-validation.md`) that audited 30 equations and fixed **13 compounding defects** (Earth rotation rate, broadcast angle scaling, GPST leap offset, ephemeris age/health, geodetic ENU latitude, barycentric containment, scaled SVD plane fitting, GF sign, Niell mapping matching RTKLIB `nmf` to `< 5 × 10⁻¹⁵`, and fold-local LOOCV datum), NLGCP's atmospheric modelling stack (`research/atmospheric_spatial_model/`) implements both ionospheric and tropospheric branches, illustrated in Figure 5.

![Figure 5: Atmospheric Modelling & Causal Spatial Validation Workflow](diagrams/fig05_atmospheric_workflow.png)

#### Ionospheric Delay Estimation and Low-Latitude Equatorial Physics
- **Observables & Cycle-Slip Screening:** Geometry-free linear combination $\text{GF} = \lambda_1 L_1 - \lambda_2 L_2 = (\gamma - 1)I_1 + \text{amb/bias}$ with $I_1 = +\text{GF}/(\gamma - 1)$ and $\text{TECU} = I_1 f_1^2 / (40.308 \times 10^{16})$ *(constant attribution flagged `REFERENCE REVIEW REQUIRED` in `phase6-7-equation-traceability.md`)*. Combined Melbourne–Wübbena (MW) + GF + LLI + cadence-gap slip detection (online Welford filter in B-05 `CausalIonoFilter`).
- **SLM-IPP & Bias-Free ROTI (`Pi et al., 1997`):** `350 km` Single-Layer Model (SLM) mapping and Ionospheric Pierce Point (IPP) projection. Full-day `30 s` ROTI analysis across 4 north–south 2011 NIGNET stations captured West African post-sunset equatorial plasma bubbles: a **5×–6× surge** from pre-dawn `02–06 UTC` (`0.042–0.050 TECU/min`) to post-sunset `19–23 UTC` (`0.250–0.321 TECU/min`), with severe `ROTI > 0.5 TECU/min` highest at southern coastal stations (`ULAG 19.71%`, `RUST 15.73%` vs `OSGF 10.41%`, `MDGR 11.99%`; peak `3.0693 TECU/min` at `RUST`). Phase 14E confirmed `99.83%` GPS ROTI epoch coverage across all 5 evaluated stations (`1.20%–3.30%` disturbed `> 0.5 TECU/min`, peak `2.6146 TECU/min` at `OSGF`).
- **Arc Leveling, DCB+IONEX Calibration & Causal Filtering (B-05):** Replacing legacy independent-arc detrending (`2.21–3.08 m` noise) with simultaneous pair-arc overlap (`common_arc_sd_l1_iono`) cut zero-baseline noise **4.3×–4.7×** (`2.2084 → 0.4704 m` in 2011; `3.076 → 0.7089 m` in 2024). Applying external CODE/CAS monthly DCBs, SINEX OSBs, and CODE IONEX GIM sun-fixed interpolation (`Schaer et al., 1998`) reduced station VTEC RMSE by **80–89%** in 2011 (`20.0–31.3 → 3.25–4.72 TECU`) and **62–78%** in 2024 (`12.5–23.4 → 4.27–5.10 TECU`). B-05 replaced look-ahead full-24h leveling with strictly causal `CausalIonoFilter` and `CausalNetworkDiffIonoTracker` (epoch $k$ depends strictly on $\le k$, verified bit-identical by prefix-invariance tests; early-arc convergence penalty `0.66–1.19 m` for $\le 15$ epochs decaying to `0.32–0.72 m` steady state).

#### Tropospheric Delay Estimation
- **Hydrostatic & Wet Climatology:** Legacy Saastamoinen + Niell (1996) prior plus **UNB3m** (`Leandro et al., 2006`, explicitly stamped `MODELLED CLIMATOLOGY — NOT MEASURED STATION METEOROLOGY`). Validated against independent `PRIDE PPP-AR 3.2.8` ZTD on `2024-01-26` (`n = 11,520` epochs across 4 stations), UNB3m achieved **`1.85 mm` ZHD RMSE** (`100%` within `5 cm`), and `1.72–5.47 mm` across 54 station-days in B-05.
- **Harmattan ZWD Gradient & Causal ZWD Filter:** PRIDE ZTD exposed a **`12.57 cm` coastal-to-inland ZWD contrast** (`EKAK 0.2288 m` vs arid `MGBO 0.1031 m`), where UNB3m halved coastal `EKAK` error (`11.72 → 5.85 cm`) but overpredicted dry Harmattan inland ZWD by `9–13 cm` (`0.1333 m` ZWD RMSE across 54 days). B-05's scalar Kalman `CausalTropoZwdFilter` ($\tau = 7,200\text{ s}$, stale-gap covariance inflation $> 900\text{ s}$) reduced 1-step ZWD RMSE by **`-97.3%`** to **`3.63 mm`**, noting that live operation still requires a real-time upstream ZWD feed rather than post-processed PRIDE ZTD.

#### Spatial Interpolation and Network Density Limitations
Identical-sample Leave-One-Out Cross-Validation (LOOCV) across `zero`, `nearest`, `idw`, `idw2`, `ipp_idw2`, `planar`, and `planar_lcm` proved that **network hull geometry governs interpolation validity**:
- **2024 DOY 026 Verified 4-Station Network (100% Perimeter Extrapolation):** In both operational Phase 6 (`atm-2024d026-phri-target-geometry-v3`, `n = 15,948`: **`zero 3.076 m`** vs `idw 3.352 m`, `nearest 3.757 m`, `planar 14.373 m`) and B-05 causal LOOCV (`n = 19,405`: **`zero 0.6685 m`** vs `idw2 0.6818 m`, `ipp_idw2 0.6844 m`, `planar 1.2836 m`), **`ZERO` wins**. Operational policy therefore locks **`BEST = ZERO`**.
- **2011 8–9 Station Networks (Interior Convex Hull vs. Perimeter):** Inside the 2D ENU convex hull (`ABUZ`, `CGGT`, `OSGF`, `UNEC`), strictly causal B-05 `ipp_idw2` beat `zero` by **`+27.48%` to `+30.43%`** (`bootstrap_win_prob = 1.000`; offline `OSGF` individually **`+47.66%`**) and remained robust (`+26.60%`–`+29.56%`) during post-sunset scintillation (`18–24 UTC`), whereas `planar` gained `+50.5%`–`+54.1%` during quiet daytime (`06–12 UTC`) but degraded `-9.5%` under scintillation and blew up `-550.8%` to `-840.7%` on 4-station sparse subsets.

### 7.3 Inter-Station Network IAR, VRS Architectures, and Hybrid Decision Engine

NLGCP maintains **three strictly separated VRS implementations** (`research/vrs_generator/`) governed by Phase 8's fail-closed Hybrid Decision Engine (`research/hybrid_decision_engine/`), shown in Figure 4:

![Figure 4: Network RTK, Integer-Preserving Fixed-VRS & Hybrid Decision Architecture](diagrams/fig04_nrtk_architecture.png)

1. **Operational Geometry-Only VRS (`pipeline.py`, `native/geometry.c`):** Reviewed as `geometry-v3` (`78,060` obs across 4 DOY 026 rotations, leakage `PASS`, `APPROVED_WITH_PROVISIONAL_LIMITATIONS` strictly as diagnostic control). Locked to **`VRS_GEOMETRY_ONLY` / `ZERO`**; operational VRS delivery is **`BLOCKED`**.
2. **Offline / Causal Float Experimental VRS (`experimental_vrs.py`, `ANCHOR_RELATIVE_FLOAT`):** Validated in B-02 with autonomous epoch-0 SPP GGA virtual ARP (zero truth leakage). Improved FLOAT positioning (`+8.23%` static H and `+14.14%` kinematic 3D on verified 2024 `PHRI`; `+56.65%` kinematic H and `-57.2%` truth-independent scatter on interior 2011 `OSGF`), but achieved **`0.0%` genuine RTK FIX** across all 52 runs (7 raw `Q=1` epochs confirmed wrong-integer false fixes at `1.30–2.43 m`). Forensic auditing isolated 6 root causes, chiefly arc-median ionospheric bias (`1.14–1.19 m`), RTKLIB `rtkpos.c:507` STEC variance clamping on `< 10 m` baselines, unflagged auxiliary-subset jumps, missing relativistic/rx-clock transmit-time separation (`EKAK` `-0.2819 ms` = `14–23 cm`), and 1-ZWD collapse across Nigeria's humidity gradient.
3. **Research-Only Integer-Preserving Fixed-VRS (`fixed_vrs.py` `nlgcp-fixed-vrs-v1.0` + `network_iar.py`):** Introduced two-ZWD IF narrow-lane LAMBDA/PAR network IAR (lifting `CGGT→UNEC 445.9 km` from `0/12 → 11/12` fixed windows), achieving **`583 / 583` (`100.00%`) exact zero narrow-lane integer triangle closures (`N_AB + N_BC - N_AC == 0`)** across `115/115` checked windows and `22` Nigerian triangles (`197–650 km`, `0` cross-window rejects). Synthesized code-free/DCB-free fixed atmospheric corrections (`planar_lcm` / `idw2` / `ipp_idw2`) with uniform per-epoch auxiliary subsets, explicit `LLI |= 1` handover signaling, and `require_interior_hull = True` (`2024 PHRI` properly failed closed as `BLOCKED_INVALID_GEOMETRY`). Achieved NLGCP's **first authentic centimetre guard-validated VRS RTK FIX (`0` escapes in primary configs)**:
   - `2011-12-05 OSGF` (`IGS08`, 4-ref enclosing quad `ABUZ–BKFP–CGGT–UNEC`, `planar_lcm`, `ionoopt=off`): Static `H = 0.3194 m` (**`+71.84%`** vs anchor `brdc`, **`+58.82%`** vs float VRS, **`+60.79%`** vs causal B-05 VRS, all 95% CIs strictly positive) with `14` guard FIX (`4.68 cm` H / `1.68 cm` V, `0` escapes); Kinematic `H = 1.2943 m` (`25` guard FIX, `0` escapes).
   - `2011-03-20 OSGF` (`IGS05`, `dense8`): `planar_kin_est_stec_t5` achieved `189` guard FIX (`6.56%`, `2.31 cm` H / `11.74 cm` V, `0` escapes); `idw2_kin_off_t5` achieved `99/99` genuine FIX (`3.44%`, `3.94 cm` H, `0` escapes).
   - **Honest Scientific Limits:** At `200–520 km` Nigerian CORS spacing, full-day VRS FIX availability remains low (`0.5%–7.4%`), fail-closed satellite dropping (`7.12 → 5.63` sats/ep) degrades kinematic FLOAT RMSE during scintillation (including a `442.18 m` `ns = 4` PDOP spike), 4 escape clusters were forensically dissected (height–ZTD coupling `17` esc, `03:19 UTC` vertical residual `12` esc, and genuine `59 cm` wrong-integer fixes `5`/`3` esc when `min_fixed_aux_refs` was stress-weakened to `1`, proving `min_fixed_aux_refs ≥ 2` is mandatory), and **physical-anchor `est-stec + est-ztd` remains substantially superior full-day at `200+ km` spacing** (`19.6%–63.0%` FIX, `0` escapes).
4. **Phase 8 Hybrid Correction Decision Engine (`hybrid-decision-policy-v1.json`):** Enforces all 7 VRS operational gates fail-closed. On reviewed DOY 026 inputs, `AUTO` routes to `SINGLE_BASE / OK` (`EKAK00NGA`, `105.553 km`, `VRS_MODEL_NOT_VALIDATED`, explicitly claiming no centimetre accuracy), and `VRS_ONLY` routes to `NO_CORRECTION / BLOCKED`.

### 7.4 Actual Implementation Status of Network RTK and Atmospheric Subcomponents

| Subcomponent | Implementation Location | Operational Status | Research / Empirical Status |
|---|---|---|---|
| Phase 5 Multi-Baseline Admission & Geometry | `research/network_rtk/` | Offline batch only | Empirically validated on DOY `2024/026` (`3` baselines) |
| Phase 6 Ionosphere (STEC/VTEC/SLM/ROTI) & Troposphere (UNB3m/Saas/Niell) | `research/atmospheric_spatial_model/` | Operational default **`BEST = ZERO`** | Empirically validated on 2011 (9 stns) & 2024 (4 stns) |
| B-05 Strictly Causal Ionosphere & Troposphere Filters + DCB/IONEX | `causal_iono.py`, `causal_tropo.py` | Not operationally deployed (requires live ZWD/DCB feeds) | Empirically validated (`54` station-days, `+27.5%–30.4%` interior LOOCV) |
| B-03 / Fixed-VRS 2-ZWD Network IAR & Triangle Closures | `network_iar.py` | Offline/batch Python only | Empirically validated (`583/583` exact zero N1 closures) |
| Phase 7 Geometry-Only VRS | `pipeline.py`, `native/geometry.c` | Locked `VRS_GEOMETRY_ONLY` (diagnostic only) | Reviewed `APPROVED_WITH_PROVISIONAL_LIMITATIONS` |
| Integer-Preserving Fixed-VRS (`nlgcp-fixed-vrs-v1.0`) | `fixed_vrs.py` | **`FORBIDDEN`** operationally; `/NLGCP_VRS_EXP` isolated | Empirically validated (`2.31–4.68 cm` FIX; `0.5–7.4%` avail.) |
| Phase 8 Hybrid Decision Engine & B-08 Bridge | `hybrid_decision_engine/`, `decision_bridge.py` | Enforced fail-closed (`AUTO → SINGLE_BASE`) | Tested & validated (`E2E-01`, `59+` unit tests) |
| Real-Time C/C++ NRTK Daemon & Dynamic Live GGA VRS | `services/nrtk-engine/` (stub only) | **Not Implemented / Blocked** | Phase 1 `--health` stub only (`1/1` CTest) |

---

## CHAPTER 8: MULTI-GNSS PROCESSING

### 8.1 Constellation Coverage and Archive Reality

NLGCP's multi-GNSS implementation (`research/rtcm_generation/`, `services/correction-service/src/nlgcp_correction_service/{multignss_rtcm,phase14e_validation,monitoring_metrics}.py`) strictly reflects what exists in authentic Nigerian observations:
- **GPS (`G`):** Universal across all 2011 and 2024 archives (`L1 C/A` + `L2P`/`L2C`; 2011 Trimble files record `C1 + P2` with `P1 = 0%`).
- **GLONASS (`R`):** Present on all 9 B-04 2011 stations (`CGGT` lacked L2/P2 on `2011-12-05`) and on `ABFC`, `PHRI`, and `EKAK` in 2024 (`24` observed, `21` dual-frequency `1C/2C`; `R06/R10/R23` L1-only skipped fail-closed, `10,902` obs).
- **Galileo (`E`):** Absent (`0%`) in 2011; present on `3/4` verified 2024 stations (`ABFC`, `EKAK` `23/23` sats `1C/5Q`, `MGBO`), absent (`0%`) on `PHRI00NGA` (`TRIMBLE NETR9 5.03`).
- **BeiDou (`C`):** **`0%`** across all inspected 2011 and 2024 Nigerian observation files (despite `1,080` broadcast ephemeris records in 2024 merged BRDC). `MSM4_BEIDOU_1124` therefore remains strictly **`DECLARED`** with zero encoder fabrication.

### 8.2 Inter-System Biases, FDMA Wavelengths, and Upstream RTKLIB Findings

- **GLONASS FDMA & Inter-Frequency Biases:** Unlike CDMA GPS and Galileo, GLONASS assigns per-satellite Frequency Channel Numbers $k \in [-7, +6]$ with exact carrier frequencies $f_1(k) = 1602.0 + 0.5625 k\text{ MHz}$ and $f_2(k) = 1246.0 + 0.4375 k\text{ MHz}$. Because RINEX 2.11 observation headers omit FCNs, `multignss_rtcm.py` parses authentic FCNs from `brdc*.11g.Z` / RINEX 3.04 merged BRDC into RTCM **`1020`** (`23` messages on 2011 `ABUZ`, `21` on 2024 `EKAK00NGA`), resolving the Day 3 GLONASS carrier-phase blocker natively in unmodified `convbin`. Because RINEX 2.11 lacks calibrated GLONASS code-phase bias headers (`GLONASS COD/PHS/BIS`), RTCM **`1230`** is honestly omitted (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`) and `pos2-gloarmode = off` is enforced so GLONASS contributes as float-estimated observations without uncalibrated inter-frequency bias corruption.
- **CDMA Inter-System Biases (ISBs) & Galileo Frequencies:** Galileo E1 (`1C`) + E5a (`5Q`, default) or E5b (`7Q`, unit-tested) are processed with `RTKLIB`'s standard per-constellation double-differencing (separate reference satellite per constellation eliminates receiver ISBs).
- **Two Upstream `RTKLIB v2.4.2-p13` Defects Uncovered in Phase 14E:**
  1. **`MAXPRNGAL = 30` Hardcoded Limit:** Unmodified `RTKLIB v2.4.2-p13` drops Galileo PRNs `> 30` (`E31`, `E33`, `E34`, `E36`), reducing `23` encoded/spec-decoded satellites on `2024 EKAK00NGA` to `19` reconstructed satellites in `convbin` and `rnx2rtkp`.
  2. **RINEX 2.11 Galileo `L6` C-Struct Buffer Overflow (`src/rinex.c:730` + `rtklib.h:486-487`):** Because `obsd_t` places `double L[NFREQ+NEXOBS]` (`NFREQ=3, NEXOBS=0`) immediately before `double P[...]`, RINEX 2.11 Galileo `L6X` (`frq = 4 → p = 3`) writes `obs->L[3]` into `obs->P[0]` (corrupting E1 pseudorange and causing `10,595 km` `pntpos()` divergence). Mitigated cleanly without altering raw archives or pinned binaries via derived band-6/7/8 stripping (`_stage_rnx211_without_band678()`) and `pos1-frequency = l1+l2+l5`.

### 8.3 Satellite Availability, Geometry (DOP), and Phase 14E Multi-GNSS Validation Results

Across the `56` full-24h (`2,880`-epoch) Phase 14E positioning runs (`phase14e-20261204T054439Z-ad9d64`, `0` discrepancies on independent `.pos` audit, `0` false-fix escapes across `24,750` guard-accepted FIX epochs):
- **Geometry & Availability Gains:** Adding GLONASS lifted mean tracked satellites on `2011 ABUZ → OSGF` from `7.09` (`G`) to `12.02` (`G+R`), and adding GLONASS + Galileo on `2024 EKAK → ABFC` lifted satellites from `7.55` (`G`) to `12.83`/`12.68` (`G+E`) and `18.07` Direct / `16.70` RTCM (`G+R+E`, `-1.37` RTCM difference due to `R06/R10/R23` L1-only skips and `MAXPRNGAL=30`). Independent broadcast-ephemeris DOP analysis confirmed **`G → G+E` reduced mean PDOP by `-32.2%` at `ABFC00NGA` (`2.325 → 1.576`) and `-30.5%` at `EKAK00NGA` (`2.137 → 1.486`)**, while honestly reporting `UNAVAILABLE` where Galileo was absent (and no standalone GLONASS RK4 DOP implemented).
- **Multi-GNSS Positioning & Ambiguity Trade-Offs (RTCM-Mediated `est-stec`):**

| Experiment (`Baseline`, Frame) | Const. (Freq) | Mode | RTCM H / V / 3D RMS (m) | Guard FIX (`/2880`) | Guard FIX H RMS (cm) | Key Finding |
|---|---|---|---:|---:|---:|---|
| `2011 ABUZ → OSGF` (`235.623 km`, `IGS08`) | `G` (`l1+l2`) | Static / Kin | `0.0433 / 0.1036` H (`0.0848 / 0.2518` 3D) | `58.056%` / `52.465%` | `0.96` / `1.51` | GPS baseline |
| `2011 ABUZ → OSGF` (`235.623 km`, `IGS08`) | **`G+R`** (`l1+l2`) | Static / Kin | `0.0490 / 0.0851` H (`0.0744 / 0.1096` 3D) | **`63.021%`** / **`61.944%`** | `0.98` / `1.49` | **`+9.48 pp` kin FIX; `-56.5%` kin 3D RMS** |
| `2024 EKAK → ABFC` (`487.636 km`, `IGS20`) | `G` (`l1+l2`) | Static / Kin | `0.0414 / 0.3939` H (`0.1128 / 0.4956` 3D) | `14.514%` / `22.188%` | `2.11` / `3.58` | GPS long baseline |
| `2024 EKAK → ABFC` (`487.636 km`, `IGS20`) | **`G+E`** (`l1+l2+l5`*) | Static / Kin | `0.0505 /` **`0.0893`** H (`0.1099 / 0.1992` 3D) | `4.062%` / `6.458%` | `2.48` / `3.01` | **`-77.3%` kin H RMS**; lower FIX (no PAR) |
| `2024 EKAK → ABFC` (`487.636 km`, `IGS20`) | **`G+R+E`** (`l1+l2+l5`*) | Static / Kin | `0.0421 /` **`0.0671`** H (`0.1208 / 0.1727` 3D) | `4.931%` / `5.208%` | `2.48` / `2.96` | **`-83.0%` kin H RMS**; lower FIX (no PAR) |
| `2024 EKAK → PHRI` (`105.553 km`, `IGS20`) | `G` (`l1+l2`) | Static / Kin | `0.0265 / 0.0828` H (`0.0402 / 0.2734` 3D) | `36.979%` / `30.069%` | `0.96` / `1.40` | Exact Phase 14D parity (`2.52 / 5.31 mm` diff) |
| `2024 EKAK → PHRI` (`105.553 km`, `IGS20`) | **`G+R`** (`l1+l2`) | Static / Kin | **`0.0232`** `/ 0.1005` H (`0.0417 / 0.3060` 3D) | **`37.083%`** / `30.243%` | `0.96` / `1.41` | Best static H RMS (`2.32 cm`) |

Crucially, Phase 14E honestly documents a classic GNSS systems trade-off at `487.6 km`: while `G+E` and `G+R+E` dramatically stabilize kinematic positioning (`-77.3%` and `-83.0%` H RMS), unmodified `RTKLIB v2.4.2-p13` lacks **Partial Ambiguity Resolution (PAR)**, so enlarging the full-vector integer ambiguity set across `12–18` satellites lowered full-vector LAMBDA FIX availability (`14.51%–22.19%` → `4.06%–6.46%`). Addressing this via parallel modern RTKLIB benchmarking (`demo5`/`v2.4.3-b34` under proposed `ADR-013`) is deferred to Phase 14F.

---

## CHAPTER 9: RTCM CORRECTION GENERATION

### 9.1 Role of RTCM 3.2 and Verified Message Inventory

RTCM Special Committee 104 (SC-104) Version 3.2/3.3 binary messages provide the standardized transport layer for real-time differential GNSS corrections, encapsulating reference-station Antenna Reference Point (ARP) coordinates, antenna/receiver descriptors, GLONASS ephemeris/frequency channels, and Multiple Signal Messages (MSM4) pseudorange, carrier-phase, lock-time, and CNR observables. All NLGCP RTCM encoders (`research/rtcm_generation/`, `research/vrs_generator/src/nlgcp_vrs/rtcm_bridge.py`, `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py`) delegate transport framing strictly to Phase 9's single CRC-24Q framing implementation (`0xD3` preamble + 6 reserved zero bits + 10-bit payload length `0..1023` + payload + 24-bit CRC-24Q polynomial `0x1864CFB`).

| RTCM Type | Description | Phase 11 Registry Status | Authentic Empirical Validation Status | Multi-Decoder Verification & Notes |
|---|---|---|---|---|
| **`1005`** | Stationary RTK Reference Station ARP (`0.0001 m` LSB, `DF024` VRS flag) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Ph 7, Fixed-VRS, 14C, 14D) | `spec_decoder`, `RTKLIB`, `ESA gLAB v6.0.0`, `pyrtcm`; ARP err `0.047–0.062 mm` |
| **`1006`** | Stationary RTK ARP + 16-bit Antenna Height (`0.0001 m` LSB) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Fixed-VRS, Phase 14E) | Decoded exact Nigerian `DELTA H = 0.1710 m` (`0.0000 m` err) across all 4 decoders |
| **`1007` / `1008` / `1033`** | Antenna Descriptor / Serial / Receiver & Antenna Descriptors | `SYNTHETICALLY_VALIDATED` | Synthetic B-06/B-07 only | `spec_decoder`, `RTKLIB`, `gLAB` (`1008` caught upstream `gLAB input.c:864` serial bug) |
| **`1020`** | GLONASS Ephemeris (360-bit, FCN $k \in [-7, +6]$) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Phase 14E: `23` in 2011, `21` in 2024) | Resolved Day 3 GLONASS carrier-phase blocker natively in `convbin`; note `F3` 1-yr DOY vs 4-yr `nt` in `DF110` |
| **`1074`** | GPS MSM4 (PRN `1..32`, 19 signal IDs; `1C`/`2P`) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Ph 7, Fixed-VRS, 14C, 14D, 14E) | `spec_decoder`, `RTKLIB convbin` + `input_rtcm3`, `pyrtcm`; `gLAB v6` CRC-24Q only |
| **`1084`** | GLONASS MSM4 (slots `1..24`, 7 signal IDs; `1C`/`2P`/`2C`) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Phase 14E: `2,880` ep × 2 sessions) | `spec_decoder`, `RTKLIB` (with `1020`), `pyrtcm`; `R06/R10/R23` L1-only skipped fail-closed |
| **`1094`** | Galileo MSM4 (PRN `1..36`, 18 signal IDs; `1C`/`5Q`/`7Q`) | `SYNTHETICALLY_VALIDATED` | Empirically validated (Phase 14E: 2024 `EKAK`, `2,880` ep) | `spec_decoder` & `pyrtcm` decode all `23` sats; `RTKLIB v2.4.2-p13` drops `E31/33/34/36` (`MAXPRNGAL=30`) |
| **`1230`** | GLONASS L1/L2 Code-Phase Biases (`0.02 m` LSB) | `SYNTHETICALLY_VALIDATED` | **Omitted on authentic RINEX 2.11** | `spec_decoder` & `pyrtcm` semantic; `RTKLIB v2.4.2-p13` CRC-only; `OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE` |
| **`1124`** | BeiDou MSM4 | **`DECLARED` ONLY** | **Not Implemented (`0%` BeiDou in archives)** | `encoder_key = None`; rejected fail-closed if requested |
| **`4095`** | Proprietary Lab Test Frame (`SYNTHETIC_TEST_FRAME`) | `SYNTHETIC_LAB_ONLY` | Synthetic transport smoke testing only | Never navigable RTCM |

### 9.2 Encoding Precision, Epoch Handling, and Independent Multi-Decoder Validation

- **Bit-Packing & Integer Phase Rebasing:** MSM4 multi-message synchronization (`DF393`) sets `1` on preceding frames within a multi-constellation epoch and `0` on the final frame. Per-arc exact integer-cycle rebasing (`IntegerArcOffset`) bounds MSM4 fine carrier-phase ranges within `±1,171.0 m` without altering fractional cycles. On Phase 14E authentic 24-hour streams (`2011 ABUZ`: `5,784` frames, `958,450 B`; `2024 EKAK`: `8,662` frames, `1,214,247 B`), independent `convbin` RINEX 3.02 reconstruction achieved **`0` CRC-24Q failures**, pseudorange quantization RMS **`5.157–5.181 mm`** (half-LSB `8.93 mm`), and carrier-phase quantization RMS **`0.1676–0.1726 mm`**.
- **Timestamp & Epoch Handling:** GPS `1074` and Galileo `1094` encode GPST/GST milliseconds-of-week (`604,800,000 ms`); GLONASS `1084` encodes UTC+3 `DOW(3b) | TOD_ms(27b)` applying historical GPS–UTC leap seconds (`15 s` in 2011; `18 s` in 2024). Critically, unmodified `RTKLIB v2.4.2-p13` `rtkrcv` invokes `adjweek()` against host CPU wall clock (`rtcm3.c:117 timeget()`), stamping historical replay TOWs into the current week (`2026/12/04`). Consequently, live `rtkrcv` validates real-time parsing and lifecycle while synchronized historical positioning accuracy uses `convbin -tr <date> → rnx2rtkp`.
- **MSM4 Quantization Forensic Finding (Phase 14D Closure Audit):** Bit-level MSM4 auditing (`DF401` LSB = `0.558407 mm`, `spec_decoder` diff `0.000000000 m`) proved that the `0.323 m` static / `0.830 m` kinematic divergence observed on 2024 `standard_brdc_saas` (`EKAK → PHRI`) stemmed from zero physical slip: `G04` at `01:06:00 UTC` had $\Delta\text{GF}_{\text{raw}} = +0.050272\text{ m}$ shifting by `-0.4345 mm` to `+0.049838 m` across RTKLIB's `pos2-slipthres = 0.050 m` boundary, compounded by 5 additional knife-edge crossings (`01:15–02:41 UTC`). A 5-threshold sensitivity sweep (`0.045–0.100 m`) proved raising `pos2-slipthres` degraded absolute error (`0.968 → 1.881 m` static), confirming `0.050 m` must be retained.
- **Four Independent Decoder Families Audited:** (1) Clean-room `spec_decoder.py` (zero shared encoder/framing code; decodes all 10 types), (2) Unmodified pinned `RTKLIB v2.4.2-p13` (`convbin` + native C `input_rtcm3`), (3) Unmodified `ESA / gAGE-UPC gLAB v6.0.0` (CRC-24Q + semantic `1005/1006/1008`; MSM4 unsupported; upstream `input.c:864` bug documented), and (4) Non-RTKLIB `pyrtcm 1.2.1` in the Phase 14E companion audit (`355/355` synthetic frames + `156/156` MSM4 cell-tuples, `0` errors). **Protocol verification is explicitly distinguished from commercial hardware receiver validation (`BLOCKED_HARDWARE_ACCESS`).**

---

## CHAPTER 10: NTRIP DELIVERY ARCHITECTURE

### 10.1 NTRIP Roles, Mountpoints, and Classification Isolation

Networked Transport of RTCM via Internet Protocol (NTRIP) carries RTCM binary correction streams over HTTP/TCP across three roles: **NTRIP Servers** (pushing RTCM from CORS/processing engines), **NTRIP Casters** (authenticating, multiplexing, and publishing mountpoints via sourcetables), and **NTRIP Clients** (rovers pulling RTCM streams). NLGCP implements all three roles within a strict **`127.0.0.1` loopback boundary** across Phase 10 (`services/gnss-ingestor/` Go client + `research/ntrip_ingestion/` Python bridge), Phase 12 (`services/correction-service/` `LocalNtripCaster` & `LocalNtripClient`), and Phase 14E (`RTKLIB str2str` & `rtkrcv`). Figure 6 presents the verified RTCM/NTRIP delivery architecture.

![Figure 6: RTCM 3.2 & NTRIP v2/v1 Correction Delivery Architecture](diagrams/fig06_rtcm_ntrip_delivery.png)

Only **two verified mountpoints** exist in code (`services/correction-service/src/nlgcp_correction_service/mountpoints.py`):
1. **`NLGCP_TEST`** (`DEFAULT_MOUNTPOINT`, identifier `NLGCP_SYNTHETIC_LAB`): `synthetic_only = True`; accepts exclusively `OutputClassification.SYNTHETIC_TEST_ONLY` frames.
2. **`NLGCP_VRS_EXP`** (`EXPERIMENTAL_VRS_MOUNTPOINT`, identifier `NLGCP_VRS_RESEARCH`): `experimental_vrs_only = True`; accepts exclusively `OutputClassification.RESEARCH_VALIDATION` frames (reused for Phase 7 experimental VRS, Phase 14B historical replay, and Phases 14C/14D/14E single-base RTCM loopback delivery).

No operational mountpoint exists (`NLGCP_RTCM_SINGLE` does not exist in code), cross-publication between synthetic and research mountpoints is rejected, and any frame marked `OPERATIONAL_APPROVED` fails closed.

### 10.2 Authentication, Connection Management, Reconnection, and Monitoring

- **Protocol & Authentication:** `LocalNtripCaster` serves NTRIP v2.0 (`GET /`, `GET /<mp>`, `POST /<mp>`) and NTRIP v1.0 (`SOURCETABLE 200 OK`, `ICY 200 OK`, `SOURCE <pw> /<mp>`) with constant-time `hmac.compare_digest` HTTP Basic authentication sourced from environment variables or ephemeral `secrets.token_urlsafe(16)` with full log redaction. `CasterConfig` and `ClientConfig` programmatically reject every host string except exact `"127.0.0.1"`.
- **Connection & Capacity Hardening (Phase 12, Day 6, B-08):** Enforces `max_clients ≤ 128`, `max_request_bytes ≤ 65,536`, `max_queue_frames ≤ 4,096`, atomic client slot reservation, exclusive per-mountpoint source lease + `max_sources` (`SEC-04` lab fix), pre-auth connection semaphore (`SEC-03` partial lab fix; per-IP rate limiting still open), cumulative monotonic header deadline defeating Slowloris (`SEC-07` lab fix), `repr=False` on credential fields (`SEC-09` lab fix), and structured redacted rejection audit events (`SEC-11` lab fix).
- **Bounded Exponential Backoff & Failure Taxonomy:** Shared across Phase 10 Go/Python clients and Phase 12 `LocalNtripClient`: default `base_delay_s = 1.0`, `max_delay_s = 30.0`, `max_attempts = 8` (`≤ 20` cap), schedule $\min(\text{base} \cdot 2^{a-1}, \text{max\_delay})$ with optional `±10%` jitter. Terminal errors (`401`, `403`, `404`, invalid config) fail fast with `0` retries; transient transport failures (reset, EOF, timeout, stall) reconnect cleanly while preserving sequence accounting.
- **Latency & Delivery Monitoring:** 5-dimension `CasterDiagnostics` / `ClientDiagnostics` exposed read-only via `/api/v1/caster/*` and `/api/v1/diagnostics/*`.

### 10.3 Laboratory Loopback Verification vs. Blocked External Live Services

All streaming measurements obtained to date are strictly **laboratory loopback (`127.0.0.1`) controlled replays**; wide-area internet latency is explicitly **`NOT_MEASURED_LOOPBACK_ONLY`**:

| Test Campaign / Tool | Stream / Scenario (`127.0.0.1` Loopback) | Frames / Bytes Delivered | Integrity / CRC / Drops | Measured Loopback Latency & Rate |
|---|---|---|---|---|
| Phase 12 / Day 6 Demo | Synthetic `1005+1074+1084` on `/NLGCP_TEST` | `135/135 B` (`10/10` stages) | `100%` byte-exact, `0` CRC | Lab functional & `14` fault scenarios PASS |
| `NLGCP-E2E-01` | Authentic Fixed-VRS `2011-12-05` on `/NLGCP_VRS_EXP` | `2,641/2,641` fr (`300,508 B`) | `100%` byte-exact, `0` CRC | `856.6 ms` total (`342.6 KB/s`) |
| Phase 14E Short / Med | Authentic `2024 EKAK` (`30` ep @ `10 ms` / `120` ep @ `5 ms`) | `95/95` (`11,451 B`) / `366/366` (`44,994 B`) | `100.0%` byte-exact, `0` drops | E2E `p95 = 13.101 ms` / `8.063 ms`* (`11.0 / 20.5 KB/s`) |
| Phase 14E Full 24h (×3) | `2011 ABUZ` (`5,784` fr) & `2024 EKAK` ×2 (`8,662` fr) | `958,450 B` & `1,214,247 B` ×2 | `100.0%` byte-exact, `0` CRC/dup/OOO | E2E `p95 = 4.519`, `3.972`, `3.723 ms`* (`80–87 KB/s`) |
| Phase 14E `RTKLIB str2str` | Pinned `fe60cfee…`: client pull, server push, forced outage (`-r 500`) | Pull `11,451/11,451 B`; Push `95/95` fr; Reconnect `891 B` | `100%` byte-exact, `0` orphans, redacted | Pull `282.3 ms`; Push `1,163.0 ms` |
| Phase 14E `RTKLIB rtkrcv` | Isolated `2b1f2e52…`: live NTRIP base (`95` fr) + TCP rover (`6,978 B`) | `15` epochs (`2` FLOAT, `13` SINGLE) | `0600` conf deleted, `0` secrets, `0` orphans | `3,036.2 ms` (`adjweek()` wall-clock caveat) |

*\*Companion audit finding `F1` noted `realtime_streaming.py:279-284` folds controlled replay pacing into `e2e_local_ms` (`delivery_wall_ms / N_frames`) rather than pure per-frame socket transit time; publish-side loopback medians were `0.424–0.693 ms` (`p95 = 1.015–1.290 ms`).*

In contrast, **live external Nigerian CORS services remain strictly `BLOCKED_EXTERNAL_ACCESS`** under Milestone B-09 (`SOGPOS_SACREDION`, `NIGNET_OSGOF`, `CORSLOCATE_NG`; Stage B gate requires 6 authorized runtime credentials and dials zero external hosts). Figure 7 illustrates both the executed Phase 14D/14E software-rover loopback integration and the gated Phase 14F staged pathway toward physical rovers.

![Figure 7: Software Rover Integration & Planned Physical Rover Validation Pathway](diagrams/fig07_software_rover_integration.png)

---

## CHAPTER 11: HISTORICAL PROCESSING AND REPRODUCIBILITY

### 11.1 Historical GNSS Processing Architecture

Because live Nigerian CORS access remains blocked, NLGCP engineered a strictly isolated, deterministic historical processing stack across Phases 14B, 14C, 14D, and 14E:
- **Phase 14B (`historical_replay.py`):** 8-state finite-state machine (`IDLE → LOADING → RUNNING ↔ PAUSED → STOPPING → STOPPED / COMPLETED / ERROR`) replaying verified historical `.rtcm3` streams (`2011-12-05_igs08_fixed_vrs`, `2024-01-26_igs20_exp_vrs`, `2011-12-05_igs08_causal_b05`) onto loopback `/NLGCP_VRS_EXP` while preserving exact GPS MSM4 timestamps, verifying SHA-256 and CRC-24Q fail-closed, rejecting `synthetic_data = True` datasets as historical, and tagging all telemetry `HISTORICAL DATA REPLAY — NOT LIVE CORS`.
- **Phase 14C (`gnss_processing.py`):** Raw-archive-to-RTCM processing orchestrator staging immutable raw 2011 RINEX 2.11 and 2024 Hatanaka `*.24D.Z` files read-only through `CRX2RNX`, Phase 4 QC, pinned `RTKLIB`, RTCM `1005/1074` encoding, 3-stage independent decoding, deterministic `config_sha256`, and `processing_manifest.json` emission.
- **Phases 14D & 14E (`rtcm_positioning_validation.py`, `phase14e_validation.py`):** Reproducible end-to-end CLI runners (`scripts/run_phase14d_rtcm_validation.py`, `scripts/run_phase14d_scientific_closure_audit.py`, `scripts/run_phase14e_multignss_realtime_validation.py`) executing matched-epoch Baseline A (Direct RINEX) vs Baseline B (NTRIP-received RTCM → `convbin` → `rnx2rtkp`) evaluations against independent `PRIDE PPP-AR 3.2.8` truth.

### 11.2 Verified Software Provenance and Cryptographic Tool Pinning

All external GNSS binaries are pinned by upstream Git commit and SHA-256 digest (`research/archive/provenance/software_inventory.json` and Phase 14E closure records):

| Tool / Component | Pinned Version & Upstream Commit | Exact Verified SHA-256 Digest | Verification Role |
|---|---|---|---|
| **RTKLIB `rnx2rtkp`** | `v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`) | `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` | Primary offline single-base, multi-GNSS & VRS RTK positioning solver |
| **RTKLIB `convbin`** | `v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`) | `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278` | Independent RTCM 3.x → RINEX 3.02 decoder & observation auditor |
| **RTKLIB `str2str`** | `v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`) | `fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8` | Loopback NTRIP client pull, server push & outage reconnection verifier |
| **RTKLIB `rtkrcv`** | `v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`) | `2b1f2e52a856538dfbc8b869a23e83808e345fb5e9d12332256e6968f97fe8d0` | Isolated multi-GNSS live NTRIP+TCP stream ingestion verifier |
| **PRIDE PPP-AR `pdp3`** | `3.2.8` (`4907bfe5ba1e9d9faf90414fcf7a2bed5ad44695`) | `9e526f55c5ac9b611cc3ba42ae3be7ac34f2f0f31dd32f8a08e9ca55b908ccb7` | Independent offline `IGS05`/`IGS08`/`IGS20` coordinate & ZTD ground truth |
| **ESA gLAB `gLAB_linux`** | `6.0.0` (`/opt/gLAB/gLAB_linux`) | `ca530155b5f64d9b45e841a0be4ca424d92091f3712754b436fc07cb16931eb8` | Independent non-RTKLIB CRC-24Q & RTCM `1005/1006/1008` cross-decoder |
| **`CRX2RNX`** | Runtime-probed `/usr/local/bin/CRX2RNX` | *Not pinned in `software_inventory.json`* | Hatanaka `*.24D → *.24O` decompression (per-file hashes checked) |
| **Host Toolchains** | Python `3.12.3`, Go `1.25.6` (`go 1.24`), Node `20.20.2`, Next `16.3.2` | Recorded in `environment_snapshot_2026-11-26.json` | Secret-redacted lockfile & runtime environment provenance |

### 11.3 B-00 Research Archive, Experiment Provenance, and Independent Validation

Milestone **B-00** (`1cee6bf`, `research/research_archive/`, `research/archive/`) established a zero-disruption, read-only provenance overlay governed by six JSON Schema Draft 2020-12 definitions (`dataset`, `experiment`, `artifact`, `software_provenance`, `reproducibility`, `validation_register`) and the `nlgcp archive` CLI (deterministic exit codes `0/1/2/3`). Every record uses controlled identifiers (`NLGCP-DATA-*`, `NLGCP-EXP-*`, `NLGCP-ART-*`, `NLGCP-SW-*`, `NLGCP-FIND-*`, `NLGCP-LIM-*`, `NLGCP-CLM-*`, `NLGCP-REPRO-*`), enforces programmatic blocking of any `AUTHENTIC` experiment referencing `SYNTHETIC_TEST_DATA`, and retains superseded historical runs (`SUPERSEDED` edges) rather than deleting history. Figure 8 depicts the end-to-end research experiment, provenance, and independent validation workflow.

![Figure 8: Research Experiment, Provenance & Independent Validation Workflow](diagrams/fig08_experiment_validation_workflow.png)

- **Archive Verification Verdict:** `nlgcp archive verify --verify-nested` exits **`0`** (`VERIFIED_WITH_RECORDED_PROVENANCE_GAPS`) continuously through Phase 14E: `18/18` available datasets verified (`3` `UNAVAILABLE` in the frozen 2026-11-26 B-00 snapshot), `24/24` top-level artifacts + `311/311` nested B-02 outputs verified, `5/5` hashed tools verified, `0` SHA-256 mismatches.
- **Recorded Provenance Gaps (Transparently Preserved):** `2/17` B-00 registered experiments (`NLGCP-EXP-2026-016`, `017`) contain complete provenance, whereas **`15/17`** earlier feature-branch pilots (`EXP-001`–`015`, incl. superseded `EXP-005`) honestly record `NOT_RECORDED`/`NOT_APPLICABLE` for unarchived shell commands or environment snapshots. Furthermore, `research/archive/experiments/` remains a frozen 2026-11-26 B-00 snapshot (`EXP-001`–`017`); subsequent milestones (`B-04`–`B-09`, Fixed-VRS, `E2E-01`, Phases `14B`–`14E`) maintain their own versioned JSON manifests and closure audits under `docs/research/` and `${NLGCP_DATA_ROOT}/processed/`.
- **Independent Reproduction & Verification Evidence:**
  - `NLGCP-REPRO-2026-001` & `002` (`LEVEL_3_NUMERICAL` / `REPRODUCED`): B-02 reproduced Phase 3 `EKAK→PHRI` (`0.9677/0.5838/1.1301 m`) to the 4th decimal place across `311` verified outputs.
  - Phase 14D Closure Audit (`27fb3b7`): Reproduced `4/4` affected 2024 `standard_brdc_saas` runs **bit-for-bit** (exact `.pos` SHA-256 match) and confirmed `0` metric discrepancies across all `16` `.pos` files.
  - Phase 14E Independent Closure Audit (`7345899`): From-scratch `.pos` recalculation confirmed **`0` positioning discrepancies across all `56` persisted `.pos` files**, exact 5-decimal Phase 14D GPS parity (`2.52 mm` static / `5.31 mm` kinematic), and `15/15` raw archive SHA-256 immutability.

---

## CHAPTER 12: EXPERIMENTAL RESULTS AND VALIDATION

This chapter consolidates all authentic empirical, protocol, transport, integration, and automated test results achieved across NLGCP through 7 December 2026. The complete tabular register with all `17` B-00 experiments and `14` post-B-00 experimental milestones is preserved in **Appendix B** ([Experiment and Validation Register](appendices/Appendix_B_Experiment_and_Validation_Register.md)). No missing results have been fabricated; synthetic test fixtures are explicitly labelled.

### 12.1 Automated Software & Integration Assurance Baseline

| Verification Suite | Scope & Command | Latest Verified Result (`Phase 14E` / `E2E-01`) | Classification |
|---|---|---|---|
| **Python Unit & RTKLIB Integration** | `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -q -rs` | **`945 passed, 0 failed, 0 skipped`** (`284.88 s`; sandboxed `926 passed, 19 skipped`) | `IMPLEMENTED AND TESTED` |
| **Python Static Typing & Lint** | `.venv/bin/python -m mypy` & `ruff check .` | **Strict `mypy` clean (`307` files, `0` errors)**; Ruff `All checks passed!` | `IMPLEMENTED AND TESTED` |
| **Go Ingestor QA** | `cd services/gnss-ingestor && gofmt -d . && go vet ./... && go test ./...` | **`30+` Go transport & `SEC-05` timeout tests PASS**, `gofmt`/`vet` clean | `IMPLEMENTED AND TESTED` |
| **C/C++ NRTK Scaffold** | `cmake --build build/nrtk-engine && ctest` | **`1/1` CTest (`nrtk-health-test`) PASS** (Phase 1 stub only) | `IMPLEMENTED AND TESTED` |
| **Frontend Web QA (`apps/web`)** | `npm run lint`, `typecheck`, `test`, `build` | ESLint **`0` warnings**; Vitest **`12` files / `66/66` PASS**; Next.js **`22/22` routes**; SSR `200` | `IMPLEMENTED AND TESTED` |
| **Research Archive Verification** | `.venv/bin/nlgcp archive verify --verify-nested` | **Exit `0`** (`18/18` datasets, `24/24` artifacts + `311` nested B-02, `5/5` tools, `0` mismatch) | `IMPLEMENTED AND TESTED` |
| **Unified E2E System Validation** | `scripts/run_e2e_system_validation.py` (`NLGCP-E2E-01`) | **`15/15` (`E2E-01`–`E2E-15`) PASS**, `10/10` fault injections, live PostGIS/NATS/Redis/Go/API/UI | `IMPLEMENTED AND TESTED` (Lab) |

### 12.2 Structured 9-Field Experimental Results Consolidation

Every primary NLGCP experimental campaign is documented below using the mandatory 9-field scientific validation schema.

#### Experiment Group 1 — Dataset & Coordinate Provenance Validation (`NLGCP-EXP-2026-001`, `B-04`)
1. **Experiment Identifiers:** `NLGCP-EXP-2026-001` (Phase 2 / Interim Expansion / Southern Audits) and **Milestone `B-04`** (`1b22779`).
2. **Objective:** Audit 2011 and 2024 Nigerian NIGNET observation/navigation archives and establish independently verified `IGS05`/`IGS08`/`IGS20` station coordinates via `PRIDE PPP-AR 3.2.8`.
3. **Input Datasets:** `NLGCP-DATA-2011-001` (`NIGNET2011.zip`, `3,018` files, 11 stns), `NLGCP-DATA-2024-001` (`1,290` station-days, 8 stns), `70/66` 2011 BKG nav files, `220` 2024 BKG BRDC files, `44` B-04 IGS/CODE final precise products.
4. **Software & Configuration:** Python `3.12.3`, `PRIDE PPP-AR 3.2.8` (`pdp3` `9e526f55…`; 2011 static IF PPP-float `-m S -f -sys G -hion`, `Iono 2nd=YES`; 2024 static PPP-AR `WUM0MGXRAP`, `IGS20_2290`).
5. **Methodology:** Read-only SHA-256 inventory, Hatanaka/RINEX header and content audits, multi-day IGS vs CODE Final cross-checked PPP processing, and 14-parameter Altamimi et al. (2023) `IGS08 → ITRF2020` monument continuity transformation.
6. **Measured Result:** 2024: `1,290` canonical days, `220/220` BKG BRDC validated, `4` DOY 026 stations verified `IGS20` (`< 0.6 mm` formal 1σ; `BKFP` rejected `Sig0 ≈ 12.6 m`). 2011 B-04: `9/9` March `VERIFIED_IGS05_PPP_FLOAT` (`2.64–13.08 mm` 3D rep), `8/9` December `VERIFIED_IGS08_PPP_FLOAT` (`1.35–2.98 mm` 3D rep), `RUST` rejected fail-closed (`L2/P2 = 0%`). `OSGF → ABFC00NGA` matched to `6.44 mm` horizontal.
7. **Interpretation:** Established frame-pure, millimetre-repeatable reference truth across both 2011 and 2024 corpora while catching silent receiver outages (`RUST`) and broken header coordinates (`0.77–5.87 m` error).
8. **Limitations:** 2011 solutions are PPP-float (no 2011 OSB phase biases); `219/220` 2024 nav-ready days lack per-day PRIDE coordinates (`BLOCKED_COORDINATE_INTERVAL`); `CLBR`/`GEMB` remain provisional.
9. **Evidence Location:** `docs/research/DATASET_CATALOGUE.md`, `docs/research/b04_coordinate_verification_report.md`, `docs/research/b04_station_coordinate_catalogue.csv`, `docs/research/igs20_2024_station_coordinate_catalogue.csv`, `docs/thesis/scientific-expansion-2024-evidence.md`.

#### Experiment Group 2 — GNSS Quality Control Validation (`NLGCP-EXP-2026-003`)
1. **Experiment Identifier:** `NLGCP-EXP-2026-003` (Phase 4 Full 2024 QC Run).
2. **Objective:** Evaluate fail-closed RINEX QC admission across all canonical 2024 Nigerian sessions under `archive`, `single_base_rtk`, and `network_rtk` profiles.
3. **Input Datasets:** `NLGCP-DATA-2024-001` (`1,290` canonical sessions, `8` stations), `NLGCP-DATA-2024-002` (DOY 026 BRDC), `derived-coordinates.json`.
4. **Software & Configuration:** `research/gnss_qc/` (`qc-profiles-v1.0.json`: `30.0 ± 0.001 s`, `≥ 99%` ACCEPT, `< 75%` REJECT, `> 300 s` gap REJECT, dual-freq `L*` required for RTK).
5. **Methodology:** Streaming RINEX 2.x inspection with strict `REJECT > BLOCKED > WARN > ACCEPT` precedence and deterministic caching; `43` synthetic unit tests verified edge cases separately.
6. **Measured Result:** `3,870` profile evaluations (`0` unexpected failures): `archive` (`694` ACCEPT, `596` WARN); `single_base_rtk` and `network_rtk` (`4` ACCEPT, `341` REJECT, `945` BLOCKED). Sole 4-station `ACCEPT` overlap: DOY `2024/026`.
7. **Interpretation:** Demonstrates robust automated screening of real Nigerian receiver gaps (`263` major-gap sessions) and truncations (`371` sessions) without misclassifying missing metadata as data corruption.
8. **Limitations:** Profile calibration remains `PROVISIONAL`; C/N0, multipath, residual, and satellite-count rejection thresholds are not asserted in v1.0.
9. **Evidence Location:** `${NLGCP_DATA_ROOT}/processed/qc/profiles/network_rtk/summaries/phase4-summary.json`, `research/gnss_qc/config/qc-profiles-v1.0.json`, `PROJECT_STATUS.md`.

#### Experiment Group 3 — Single-Base RTK & Offline NRTK Baseline (`NLGCP-EXP-2026-002`, `EXP-004`, `B-03`)
1. **Experiment Identifiers:** `NLGCP-EXP-2026-002` (Phase 3), `NLGCP-EXP-2026-004` (Phase 5), and **Milestone `B-03`**.
2. **Objective:** Establish single-base RTK (`brdc+saas` and `est-stec+est-ztd`) and offline multi-baseline NRTK reference performance on verified Nigerian baselines, and validate `FalseFixGuard`.
3. **Input Datasets:** Verified `2024-01-26` (`IGS20`: `ABFC/EKAK/MGBO/PHRI`), `2011-03-20` (`IGS05`), and `2011-12-05` (`IGS08`) archives (`2,880` epochs/day).
4. **Software & Configuration:** Pinned `RTKLIB rnx2rtkp v2.4.2-p13` (`b4a96cd0…`), `research/single_base_rtk/`, `research/network_rtk/`, `network_iar.py` (`FalseFixGuard`: `min_ratio=5.0`, `persist≥3`).
5. **Methodology:** Static and kinematic forward EKF baseline processing evaluated against independent `PRIDE PPP-AR` coordinates; blind `FalseFixGuard` audit of raw `Q=1` epochs.
6. **Measured Result:** Phase 3 (`brdc+saas`): `100%` FLOAT across `105.6–1,029.0 km` (`0.968–1.802 m` H RMSE; distance correlation `r = 0.970`). Phase 5 (`net-2024d026-phri-rover`): 3-baseline aggregate H `1.288 m` underperformed nearest `EKAK→PHRI` (`0.968 m`). B-03 (`est-stec+est-ztd`, `arthres=5.0`): first genuine cm RTK FIX with **`0` escapes** — `2024 PHRI` (`105.6 km`) `2.59 cm` sta (`1,062` FIX) / `8.33 cm` kin (`891` FIX, `-93.63%`); `2011 OSGF` (`216.3 km`) `7.67 cm` kin (`1,041` FIX, `-94.74%`); `FalseFixGuard` rejected `7/7` (`100%`) of B-02 v2 false fixes.
7. **Interpretation:** Conventional `brdc+saas` cannot fix ambiguities over Nigerian spacing, and unweighted multi-baseline averaging degrades accuracy; however, `est-stec + est-ztd` with `FalseFixGuard` unlocks reliable centimetre RTK FIX on verified physical anchors.
8. **Limitations:** GPS-only in Phase 3/5/B-03; offline `30 s` post-processing only; `est-stec` FIX availability remained `30–37%` across full 24h equatorial cycles.
9. **Evidence Location:** `docs/research/b03_network_iar_validation.md`, `research/network_rtk/PILOT_EVIDENCE.md`, `${NLGCP_DATA_ROOT}/processed/rover-benchmark/b03-iar-validation/b03_iar_validation_summary.json`.

#### Experiment Group 4 — Atmospheric & Spatial Validation (`NLGCP-EXP-2026-006`, `EXP-007`, `B-05`)
1. **Experiment Identifiers:** `NLGCP-EXP-2026-006` (Phase 6 `geometry-v3`, superseding `EXP-005`), `NLGCP-EXP-2026-007` (Phase 6/7 Sprint), and **Milestone `B-05`** (`7889e2d`).
2. **Objective:** Evaluate ionospheric/tropospheric estimators, equatorial ROTI, DCB+IONEX calibration, strictly causal filters, and spatial interpolators across interior vs perimeter Nigerian geometries.
3. **Input Datasets:** 2011 9-station windows (`54` B-04 verified station-days + CODE/CAS DCB/IONEX) and 2024 DOY 026 (`4` `IGS20` stations + PRIDE ZTD).
4. **Software & Configuration:** `research/atmospheric_spatial_model/` (`ionosphere_estimation.py`, `troposphere_estimation.py`, `spatial_estimation.py`, `causal_iono.py`, `causal_tropo.py`; `400`-iter `20`-ep block bootstrap).
5. **Methodology:** Identical-sample LOOCV separating 2D ENU convex-hull interior stations from perimeter extrapolation; comparison against CODE IONEX GIM and PRIDE ZTD.
6. **Measured Result:** 2024 DOY 026 (`100%` extrapolation): `ZERO` best (`3.076 m` operational `n=15,948`; `0.6685 m` causal `n=19,405`). 2011 8–9 station interior: causal `ipp_idw2` beat `zero` **`+27.48%–30.43%`** (`win=1.000`; offline `OSGF` `+47.66%`). DCB+IONEX cut VTEC RMSE `80–89%` (2011) / `62–78%` (2024); UNB3m ZHD `1.85 mm` RMSE (`12.57 cm` Harmattan ZWD gradient); `CausalTropoZwdFilter` `3.63 mm` 1-step ZWD RMSE (`-97.3%`). Post-sunset ROTI surged `5×–6×` (peak `3.0693 TECU/min`).
7. **Interpretation:** Spatial atmospheric correction works reliably inside an enclosing Nigerian CORS convex hull (`ipp_idw2` outperforms `planar` under scintillation), whereas extrapolation outside sparse networks degrades accuracy—justifying operational `BEST = ZERO`.
8. **Limitations:** Causal ZWD filter requires a live real-time ZWD upstream feed; verified 2024 network remains 4-station perimeter-only.
9. **Evidence Location:** `docs/phase6-7-scientific-validation.md`, `docs/research/phase6_spatial_validation_report.md`, `docs/research/b05_atmospheric_model_enhancement.md`, `${NLGCP_DATA_ROOT}/processed/atmospheric-model/b05/b05_validation_summary.json`.

#### Experiment Group 5 — VRS Synthesis & Network IAR (`NLGCP-EXP-2026-008`, `EXP-009`, `EXP-016`, `EXP-017`, `Fixed-VRS`)
1. **Experiment Identifiers:** `NLGCP-EXP-2026-008` (Phase 7 `geometry-v3`), `EXP-009` (Phase 7 Sprint), `EXP-016` & `EXP-017` (B-02 Benchmark + B-02 v2), and **Integer-Preserving Fixed-VRS Sprint** (`94c6b55`).
2. **Objective:** Evaluate geometry-only, float experimental, causal, and integer-preserving Fixed-VRS synthesis on authentic Nigerian rover positioning with zero truth leakage.
3. **Input Datasets:** `2024-01-26 PHRI` (`IGS20`), `2011-03-20 OSGF` (`IGS05`), `2011-12-05 OSGF` & `CGGT` (`IGS08`).
4. **Software & Configuration:** `research/vrs_generator/` (`pipeline.py`, `experimental_vrs.py`, `fixed_vrs.py`, `network_iar.py`), `research/rover_benchmark/`, pinned `RTKLIB v2.4.2-p13`, `ESA gLAB v6.0.0`, `spec_decoder.py`.
5. **Methodology:** Zero-leakage autonomous epoch-0 SPP GGA virtual ARP; 2-ZWD network IAR triangle loop closures; full-24h RTKLIB positioning; 3-decoder RTCM cross-audit; `12/12` fail-closed failure scenarios.
6. **Measured Result:** B-02 Float VRS improved FLOAT H RMSE `+8.23%` static (2024 `PHRI`) and `+56.65%` kinematic (2011 interior `OSGF`, `-57.2%` scatter), with `0.0%` genuine FIX (`7` false fixes caught by `FalseFixGuard`). Fixed-VRS achieved **`583/583` (`100.0%`) exact zero N1 triangle closures** (`22` triangles), first authentic cm VRS RTK FIX (`2011-12-05 quad4` static `0.3194 m` H [`+71.84%` vs anchor `brdc`, `+58.82%` vs float VRS, `+60.79%` vs causal B-05], `14` guard FIX at `4.68 cm` H / `0` escapes; `2011-03-20` `189` FIX at `2.31 cm` H & `99` FIX at `3.94 cm` H / `0` escapes), fail-closed `2024 PHRI` hull blocking (`BLOCKED_INVALID_GEOMETRY`), and `100%` 3-decoder RTCM pass.
7. **Interpretation:** Proves mathematically and empirically that integer-preserving 2-ZWD Fixed-VRS restores centimetre VRS RTK fixing inside Nigerian CORS hulls, while confirming `min_fixed_aux_refs ≥ 2` and `< 50–80 km` CORS spacing are required for high full-day availability.
8. **Limitations:** Low full-day VRS FIX availability (`0.5%–7.4%`) at `200–520 km` spacing; kinematic satellite-drop PDOP spikes (`442.18 m`); 4 dissected escape clusters (incl. `min_fixed_aux_refs=1` stress tests); physical-anchor `est-stec` remains superior full-day at `200+ km`.
9. **Evidence Location:** `docs/research/b02_offline_rover_positioning_benchmark.md`, `docs/research/integer_preserving_fixed_vrs_synthesis.md`, `${NLGCP_DATA_ROOT}/processed/rover-benchmark/fixed-vrs-validation/fixed_vrs_validation_summary.json`.

#### Experiment Group 6 — Hybrid Decision, RTCM Encoding, NTRIP Delivery & E2E Stack (`EXP-010..015`, `B-06..B-09`, `NLGCP-E2E-01`, `Phase 14B/14C`)
1. **Experiment Identifiers:** `NLGCP-EXP-2026-010..015`, Milestones **`B-06`–`B-09`**, **`NLGCP-E2E-01`** (`2706354`), **Phase 14B** (`21c1bc9`), **Phase 14C** (`5e2f5c4`).
2. **Objective:** Validate fail-closed hybrid decision routing, multi-GNSS RTCM 3.2 encoders across 3 independent decoders, loopback NTRIP v2/v1 delivery, live Compose stack integration, and raw-to-RTCM processing.
3. **Input Datasets:** Authentic 2011/2024 archives (`vrs_2024_01_26_phri_exp.rtcm3`, Fixed-VRS `.rtcm3`, raw 2011/2024 RINEX) strictly separated from `NLGCP-DATA-2026-003` synthetic fixtures.
4. **Software & Configuration:** `hybrid_decision_engine`, `rtcm_generation`, `rtcm_replay`, `ntrip_ingestion`, `correction-service`, `apps/api`, `apps/web`, `gnss-ingestor`, `compose.yml` (`PostGIS 17-3.5`, `NATS 2.11`, `Redis 8`).
5. **Methodology:** Protocol cross-decoding (`spec_decoder`, `RTKLIB`, `ESA gLAB v6.0.0`), Day 6 fault injection (`14` scenarios), B-08 runtime integration, B-09 Stage A/B CORS gating, `NLGCP-E2E-01` 4-level validation (`E2E-01`–`E2E-15`), and Phase 14B/14C CLI smoke + live SSR verification.
6. **Measured Result:** Phase 8 routed DOY 026 `AUTO → SINGLE_BASE` (`EKAK`) and `VRS_ONLY → BLOCKED`. B-06/B-07 unlocked GLONASS phase via `1020+1084` (`15/15` native+spec tests PASS). `NLGCP-E2E-01` passed **`15/15`** (fixing 3 real cross-component defects: `v1_router.py:227`, `publisher.py:335`, `v1_router.py:99`), delivered `2,641/2,641` Fixed-VRS frames (`300,508 B`) byte-exact over loopback NTRIP (`856.6 ms`, `342.6 KB/s`), verified both PostGIS `CHECK` constraints, NATS (`0.441 ms`), Redis (`1.293 ms`), Go ingestor (`200`), FastAPI (`12/12` `200`, `2.434 ms`), Next.js (`200`), and `10/10` fault injections. Phase 14B/14C `--smoke` achieved byte-exact loopback replay and raw-to-RTCM generation (`0.047–0.062 mm` ARP error).
7. **Interpretation:** Confirmed end-to-end architectural coherence, fail-closed safety invariants, and zero-loss loopback transport across the entire software stack.
8. **Limitations:** Strictly `127.0.0.1` loopback; live CORS `BLOCKED_EXTERNAL_ACCESS`; physical rovers `BLOCKED_HARDWARE_ACCESS`; Phase 15 security items remain open.
9. **Evidence Location:** `docs/research/nlgcp_e2e_system_validation.md`, `docs/research/b06_multignss_rtcm_expansion.md`, `docs/research/b07_independent_protocol_validation.md`, `docs/research/b08_backend_runtime_integration.md`, `docs/research/b09_live_cors_integration_assessment.md`, `EVIDENCE_INDEX.md`.

#### Experiment Group 7 — End-to-End Generated-RTCM Positioning & Multi-GNSS Streaming (`Phase 14D + Audit`, `Phase 14E + Closure Audits`)
1. **Experiment Identifiers:** **Phase 14D** (`9950878`, Audit `27fb3b7`) and **Phase 14E** (`ba2f3e8`, `d1eef15`, Closure `7345899`, run `phase14e-20261204T054439Z-ad9d64`).
2. **Objective:** Prove end-to-end Direct-RINEX vs RTCM-mediated positioning fidelity (`16` GPS runs in 14D; `56` multi-GNSS `G`/`G+R`/`G+E`/`G+R+E` runs in 14E), verify loopback `str2str`/`rtkrcv` streaming, correct the expected-epoch FIX denominator, and attach ROTI/DOP monitoring.
3. **Input Datasets:** `2011-12-05` (`CGGT→OSGF` `216.3 km`, `ABUZ→OSGF` `235.6 km`, `IGS08`), `2024-01-26` (`EKAK→PHRI` `105.6 km`, `EKAK→ABFC` `487.6 km`, `IGS20`).
4. **Software & Configuration:** `multignss_rtcm.py`, `realtime_streaming.py`, `phase14e_validation.py`, `monitoring_metrics.py`, pinned `RTKLIB v2.4.2-p13` (`rnx2rtkp`, `convbin`, `str2str`, isolated `rtkrcv`), `FalseFixGuard` (`/2,880` denominator), `pos2-slipthres = 0.050 m`, derived band-6/7/8 staging for Galileo.
5. **Methodology:** Paired 24h Direct vs RTCM-loopback runs across `standard_brdc_saas` and `long_baseline_est_stec`, static & kinematic, independently audited from scratch against `.pos`/`.conf` files and `PRIDE PPP-AR` truth.
6. **Measured Result:** Phase 14D: `0.57–2.52 mm` static / `1.52–5.31 mm` kinematic GPS parity; `4/4` bit-exact `.pos` reproduction; `49/49` false fixes blocked (`0/6,191` escapes); G04 `01:06Z` anomaly forensically proven to be a `-0.4345 mm` MSM4 boundary crossing. Phase 14E: `100.0%` byte-exact loopback (`5,784` & `8,662` frames, `0` CRC, `p95 = 3.723–13.101 ms`); `str2str` pull/push/reconnect & `rtkrcv` NTRIP+TCP PASS; `2011 G+R` lifted kin FIX `52.47% → 61.94%` (`-56.5%` 3D RMS); `2024 ABFC 487.6 km` `G+R+E` cut kin H `-83.0%` (`0.3939 → 0.0671 m`, FIX `4.06%–6.46%` without PAR); `2024 PHRI G+R` static `2.32 cm` H (`37.083%` FIX); **`24,750` guard FIX epochs, `0` false-fix escapes**, reconciled `184/184` `brdc_saas` false fixes rejected; ROTI `99.83%` cov & `G+E` PDOP `-30.5%` to `-32.2%`; companion `pyrtcm 1.2.1` `355/355` synthetic frames `0` errors.
7. **Interpretation:** Validates that NLGCP's multi-GNSS RTCM 3.2 generation and loopback NTRIP delivery preserve millimetre-to-centimetre positioning fidelity with zero false-fix escapes, while exposing exact `RTKLIB v2.4.2-p13` architectural ceilings (`MAXPRNGAL=30`, absent PAR, `rinex.c:730`, `adjweek()`).
8. **Limitations:** Detailed exhaustively in Chapter 13 (12 audited limitations + code findings `F1`–`F5`).
9. **Evidence Location:** `docs/research/phase14d_generated_rtcm_positioning_validation.md`, `docs/research/phase14d_scientific_closure_audit.md`, `docs/research/phase14e_multignss_realtime_ntrip_validation.md`, `docs/research/phase14e-independent-closure-audit/`, `docs/research/phase14e-multignss-realtime-validation/`.

---

## CHAPTER 13: PHASE 14E COMPLETION AND LIMITATIONS

### 13.1 Formal Closure Decision and Authoritative Lineage

Following completion of Phase 14E implementation (`ba2f3e8`) and its 22-section validation report (`d1eef15c6ef72e53a0de532605abb1d30241434d`), two strictly read-only independent audits were conducted and formally preserved in commit `7345899`:
- **Independent Scientific Closure Audit (`docs/research/phase14e-independent-closure-audit/`):** Verified Git lineage, preservation of all 6 protected historical branches, SHA-256 immutability of all `15/15` raw Phase 14E inputs, binary `.rtcm3` streams, `str2str`/`rtkrcv` captures, and from-scratch recalculation of all `56` persisted `.pos` and `.conf` files (`0` positioning discrepancies; `24,750` guard-accepted FIX epochs; `0` false-fix escapes; exact 5-decimal Phase 14D regression parity `2.52 mm` static / `5.31 mm` kinematic).
- **Companion Protocol & Code Audit (`docs/research/phase14e-multignss-realtime-validation/`):** Independently audited source code (`multignss_rtcm.py`, `realtime_streaming.py`, `network_iar.py`, `phase14e_validation.py`) and executed non-RTKLIB `pyrtcm 1.2.1` cross-decoding (`355/355` synthetic frames, `156/156` MSM4 cell-tuples, `0` errors across all 7 message types including `E31`).

Based on this evidence, the formal closure decision recorded in `docs/research/phase14e-independent-closure-audit/phase14e_formal_closure_record.md` is:

> **Formal Phase 14E Closure Decision: `OPTION B — CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`** (`OPERATIONAL_APPROVED = FORBIDDEN`; `Phase 14F = PLANNED / NOT STARTED`).

### 13.2 Reconciled Audit Observations (Original Historical Artifacts Preserved Unmodified)

Per NLGCP's scientific governance policy, the original Phase 14E report (`d1eef15`) and empirical summary JSON (`${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e_validation_summary.json`, run `phase14e-20261204T054439Z-ad9d64`) were **preserved completely unmodified**. Three audit observations were formally reconciled in `phase14e_audit_observations_and_reconciliation.md`:

1. **Reconciliation of `184/184` vs. `174/174` `standard_brdc_saas` False-Fix Rejections:**
   - Section 15 of the original `d1eef15` report stated that `FalseFixGuard` rejected `174/174` (`100%`) raw `Q=1` false fixes across `standard_brdc_saas` runs.
   - Independent summation across all `28` persisted `standard_brdc_saas` `.pos` files and the unmodified JSON confirmed the true count is **`184/184` (`100%`) rejected, `0` escapes** (a `-10` prose undercount in the original narrative):
     - `2011 ABUZ → OSGF` (`235.623 km`): **`141`** (`G` sta Dir `33` / RTCM `33`; `G` kin Dir `2` / RTCM `2`; `G+R` sta Dir `18` / RTCM `18`; `G+R` kin Dir `18` / RTCM `17`).
     - `2024 EKAK → ABFC` (`487.636 km`): **`19`** (`G` sta Dir `9` / RTCM `9`; `G` kin Dir `0` / RTCM `1`; `G+E` & `G+R+E` all `0`).
     - `2024 EKAK → PHRI` (`105.553 km`): **`24`** (`G` sta Dir `0` / RTCM `3`; `G` kin Dir `20` / RTCM `0`; `G+R` sta `0/0`; `G+R` kin Dir `0` / RTCM `1`).
     - **Authoritative Total:** `141 + 19 + 24 = 184` (`uncorrected_long_baseline = 184`, `0` escapes).

2. **`25/56` Runs Recording `wall_s = 0.0` (`--resume-run-dir` Timing Provenance):**
   - Exactly `25` of the `56` positioning entries in `phase14e_validation_summary.json` record `"wall_s": 0.0`: all `16` runs of `2011_abuz_osgf_gr`, all `8` GPS-only runs of `2024_ekak_abfc_gre`, and `2024_ekak_abfc_gre_g_e_standard_brdc_saas_static_direct`.
   - **Root Cause:** The initial cold-start invocation completed those `25` runs before triple-frequency Galileo `l1+l2+l5` `est-stec` exceeded the original `600 s` subprocess timeout. After increasing the timeout to `2,400 s`, the runner was resumed in the same run directory via `--resume-run-dir`, which verified byte-identical `.conf` files and complete `23:59:30` `.pos` outputs before skipping re-execution and emitting `wall_s = 0.0`.
   - **Impact & Accounting Rule:** `total_wall_s = 1,795.119 s` reflects only the resumed execution segment and must **never** be cited as cold-start runtime. All positioning accuracy, FIX availability, and guard metrics are 100% unaffected (`0` discrepancies vs `.pos` files). Phase 14F Track A will replace `wall_s = 0.0` with explicit `reused_from_prior_run` + `source_wall_s` provenance fields.

3. **Zero Empirical ROTI/PDOP `FalseFixGuard` Triggers vs. Synthetic Unit-Test Coverage:**
   - Genuine ROTI (`99.83%` coverage, `1.20%–3.30%` disturbed epochs `> 0.5 TECU/min`) and `G+E` DOP (`-30.5%` to `-32.2%` mean PDOP) were empirically computed and wired into `FalseFixGuard` on all `56` runs (`roti_monitoring_attached = True`, `pdop_monitoring_attached = True`).
   - Synthetic unit test `test_false_fix_guard_rejects_high_roti_and_poor_dop` verified `6` `disturbed_iono_roti` and `6` `poor_geometry_dop` rejections on labelled synthetic fixtures.
   - However, across all `56` authentic runs, **empirical ROTI and PDOP trigger counts were both `0`** (aggregate rejection histogram: `low_sats: 716`, `insufficient_persistence: 273`, `uncorrected_long_baseline: 184`, `low_ratio: 136`, `large_formal_sd: 118`, `pos_jump_from_float: 8`), because RTKLIB did not emit raw `Q=1` candidate fixes during the observed high-ROTI or high-PDOP epochs. Accordingly, ROTI/PDOP guard gates are classified strictly as **unit-tested and empirically wired — not empirically triggered**, and targeted trigger testing is scheduled in Phase 14F Track A (`RQ-A3`).

### 13.3 Confirmation of Empirical JSON Preservation and Digest Audit

The authoritative Phase 14E empirical summary resides in the immutable external data vault at `${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e_validation_summary.json` (run ID `phase14e-20261204T054439Z-ad9d64`), with its SHA-256 digest recorded across all four closure-audit documents (`phase14e_formal_closure_record.md`, `phase14e_metric_reconciliation.md`, `phase14e_audit_observations_and_reconciliation.md`, `phase14e_evidence_register.md`) as prefix **`440c40afae9f…`**. *(Audit Verification Note: During this 7 December 2026 documentation compilation, the external host volume `/home/excellence/nlgcp-data` is unmounted in the current execution sandbox; therefore, the truncated prefix `440c40afae9f…` is reported verbatim from the signed `7345899` closure records without fabricating the remaining 52 hex characters, and full 64-character digest transcription into the closure record is flagged for supervisor verification on the host with `${NLGCP_DATA_ROOT}` mounted.)*

### 13.4 Remaining Phase 14E Scientific, Operational, and Code-Level Limitations

1. **Twelve Audited Scientific & Operational Limitations (`phase14e_independent_closure_audit.md` §12):** (1) Localhost `127.0.0.1` controlled replay only; (2) WAN latency `NOT_MEASURED_LOOPBACK_ONLY`; (3) Live Nigerian CORS `BLOCKED_EXTERNAL_ACCESS`; (4) Physical multi-GNSS rover `BLOCKED_HARDWARE_ACCESS`; (5) `RTKLIB v2.4.2-p13` `MAXPRNGAL = 30` drops `E31/E33/E34/E36`; (6) Upstream `src/rinex.c:730` RINEX 2.11 band-6/7/8 overflow; (7) Absent PAR lowers `487.6 km` `G+E`/`G+R+E` FIX availability to `4.06%–6.46%`; (8) RTCM `1230` omitted unvalidated on RINEX 2.11 (`pos2-gloarmode = off`); (9) `rtkrcv` `adjweek()` wall-clock timestamping; (10) `2024 EKAK` L1-only GLONASS slots (`R06/R10/R23`, `10,902` obs skipped); (11) `0%` BeiDou in archives (`1124` declared only); (12) No standalone GLONASS RK4 DOP computation.
2. **Five Companion-Audit Code Findings (`F1`–`F5`, `phase14e_limitations_and_remaining_work.md`, deferred to Phase 14F):**
   - `F1` (Medium): `realtime_streaming.py:279-284` folds controlled replay pacing into `e2e_local_ms` instead of measuring per-frame `t_recv[i] - t_pub[i]`.
   - `F2a` (Medium): `network_iar.py:880-1048` lacks duplicate-epoch deduplication/cap in `audit_rover_fix_stream()`.
   - `F2b` (Medium): `phase14e_validation.py:361-377` and `rtcm_positioning_validation.py` leave `gap_s` at default `0.0` instead of computing consecutive `.pos` timestamp deltas.
   - `F3` (Low): `multignss_rtcm.py:262-263` writes 1-year DOY (`339`) instead of 4-year GLONASS leap-cycle day `nt` (`1435`) into RTCM `1020` `DF110`.
   - `F4` (Low): `realtime_streaming.py:91-95` `locate_str2str()` omits `shutil.which("str2str")` / `~/.local/bin/str2str` fallback.
   - `F5` (Low): `multignss_rtcm.py:524` checks `abs(phase_m - p1_m)` instead of `pr_m` for band-2 arc continuity.

---

## CHAPTER 14: SECURITY AND RELIABILITY

### 14.1 Existing Laboratory Security Architecture (`SEC-14 = VERIFIED_LAB_CONTROL`)

NLGCP enforces a strict **loopback-only laboratory security boundary** (`SEC-14 = VERIFIED_LAB_CONTROL`), comprising eight verified invariants: (1) all `compose.yml` ports and `LocalNtripCaster`/`LocalNtripClient` sockets bind strictly to `127.0.0.1`; (2) constant-time `hmac.compare_digest` HTTP Basic credential comparison; (3) Phase 10 NTRIP client defaults to verified TLS (`tls_verify = True`); (4) all containerized services (`api`, `gnss-ingestor`, `web`) run as non-root users (`65532`, `nlgcp`, `node`); (5) `${NLGCP_DATA_ROOT}` is mounted read-only (`:ro`) in `apps/api`; (6) atomic client capacity slot reservation prevents race-condition bypass; (7) fail-closed RTCM, VRS, Phase 8, and PostgreSQL `CHECK` gates forbid `OPERATIONAL_APPROVED`; and (8) secrets are redacted from logs, API responses, and `rtkrcv` `0600` temp configs (deleted on exit).

### 14.2 Complete Security Findings Register (`SEC-01` – `SEC-14`) and Register Transparency Reconciliation

A critical audit finding documented in Phase 14F Gate 3 (`docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_security_and_access_dependencies.md`) is a **register synchronization discrepancy** between the frozen machine-readable register (`research/archive/validation/security_findings_register.json`, `docs/operations/SECURITY_STATUS.md`) and Milestone B-08 (`docs/research/b08_backend_runtime_integration.md`):
- In `security_findings_register.json` and `SECURITY_STATUS.md`, **all 13 findings (`SEC-01`–`SEC-13`, including all 9 `blocks_non_loopback_deployment: true` entries)** remain formally **`OPEN`** because no formal Phase 15 security closure audit has been executed.
- In Milestone B-08 (`2026-11-27`), engineering code-level mitigations and unit tests were implemented for `SEC-04`, `SEC-05`, `SEC-07`, `SEC-09`, `SEC-11`, and partially for `SEC-03` (pre-auth semaphore added; per-IP rate limiting still open), while **7 findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`)** remain completely unaddressed (and are the 7 items cited in Phase 14D/14E closure narratives).
- **Binding Governance Ruling:** Until formal Phase 15 security verification updates `security_findings_register.json`, **all 13 findings `SEC-01`–`SEC-13` remain formally `OPEN` for Gate 3 governance**, while B-08's implemented lab mitigations are credited transparently below.

| ID | Severity | Finding Summary | B-08 Lab Remediation (`2026-11-27`) | Formal Register Status (`security_findings_register.json`) | Blocks Non-Loopback? |
|---|---|---|---|---|---|
| **`SEC-01`** | `CRITICAL` | Plaintext HTTP Basic Auth & NTRIP v1 `SOURCE <password>` without TLS (`caster`/`client`/`auth.py`) | None (`OPEN`) | **`OPEN`** | **YES** |
| **`SEC-02`** | `CRITICAL` | Static in-memory plaintext `CredentialStore` (no hashing/rotation/revocation/RBAC); zero auth on `apps/api` | None (`OPEN`) | **`OPEN`** | **YES** |
| **`SEC-03`** | `HIGH` | Unbounded pre-auth thread-per-connection in `LocalNtripCaster._accept_loop()`; no per-IP rate limit | *Partial lab fix:* `max_pre_auth_connections` semaphore added; per-IP rate limit still open | **`OPEN`** *(not closed in register)* | **YES** |
| **`SEC-04`** | `HIGH` | Missing `max_sources` cap and exclusive single-writer mountpoint lease on `POST`/`SOURCE` | *Lab code fix:* exclusive lease + `max_sources` tested (`caster.py`) | **`OPEN`** *(not closed in register)* | **YES** |
| **`SEC-05`** | `HIGH` | Go `gnss-ingestor` `&http.Server` lacked ReadHeader/Read/Write/Idle timeouts | *Code fix:* `5s/10s/10s/60s` timeouts + `MaxHeader=8192` + `5s` shutdown (`main.go`) | **`OPEN`** *(not closed in register)* | **YES** |
| **`SEC-06`** | `HIGH` | `compose.yml` defaults `POSTGRES_PASSWORD=CHANGE_ME`; local NATS JetStream & Redis lack auth/TLS | None (`OPEN`) | **`OPEN`** | **YES** |
| **`SEC-07`** | `MEDIUM` | `_read_request_head()` used per-`recv()` `5.0 s` timeout without cumulative deadline (Slowloris) | *Code fix:* cumulative monotonic deadline + Slowloris test (`caster.py`) | **`OPEN`** *(not closed in register)* | **YES** |
| **`SEC-08`** | `MEDIUM` | `CasterConfig.allow_unauthenticated_sourcetable` defaults to `True` (exposes mountpoints/port) | None *(intentional lab default)* | **`OPEN`** | No |
| **`SEC-09`** | `MEDIUM` | Credential fields on `CasterConfig` & `ClientConfig` lacked `repr=False` | *Code fix:* `repr=False` added on credential attributes (`config.py`) | **`OPEN`** *(not closed in register)* | **YES** |
| **`SEC-10`** | `MEDIUM` | `services/correction-service` uncontainerized; CI lacks container vulnerability & secret scanning beyond CodeQL | None (`OPEN`) | **`OPEN`** | **YES** |
| **`SEC-11`** | `LOW` | Missing structured audit log events on `405` and source-push rejections | *Code fix:* redacted structured audit events + bounded fault ring (`caster.py`/`diagnostics.py`) | **`OPEN`** *(not closed in register)* | No |
| **`SEC-12`** | `LOW` | `fetch_sourcetable()` returns `(None, "")` on malformed response without incrementing `ClientDiagnostics` | None (`OPEN`) | **`OPEN`** | No |
| **`SEC-13`** | `LOW` | `MountpointBroker` drops frames on overflow without evicting chronically stalled TCP subscribers | None (`OPEN`) | **`OPEN`** | No |
| **`SEC-14`** | `INFO` | Verified laboratory security invariants (8 controls listed in §14.1) | Preserved & verified | **`VERIFIED_LAB_CONTROL`** | No |

### 14.3 Authentication, API Exposure, Secrets, Monitoring, Data Protection, and Operational Readiness

- **Authentication & API Exposure:** `apps/api` exposes 15 strictly read-only `GET` endpoints (`POST` returns `405`, loopback-only GET CORS, zero secrets or absolute host paths returned), but has **no authentication or RBAC (`SEC-02`)**. CP-01 Customer Portal auth routes (`/login`, `/register`, `/forgot-password`) are non-functional frontend prototypes with placeholder credentials.
- **Secrets Management:** `.env` is gitignored; no live NTRIP credentials, private keys, or production tokens exist in Git; runtime credentials use environment variables or ephemeral lab tokens with `repr=False` and log redaction; `compose.yml` still retains `POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-CHANGE_ME}` (`SEC-06`).
- **Logging, Monitoring & Alerting:** Structured redacted caster fault events and 5-dimension diagnostics are implemented, along with Mission Control 2.0 read-only panels and Phase 14E ROTI/DOP API telemetry. However, **Prometheus, Grafana, Alertmanager, Redis health monitoring (`UNKNOWN / NOT MONITORED`), and `services/station-monitor` (`UNAVAILABLE / NO LIVE DAEMON`) are not deployed**.
- **Data Protection, Backup & Recovery:** Raw GNSS observations are protected under `ADR-009` and verified via SHA-256 (`nlgcp archive verify --verify-nested`). Source code and documentation backups were verified on GitHub (`Excel-Tech1/NLGCP`, `13/13` remote branches matched local SHAs with zero force-pushes or rewrites, `docs/research/github_repository_audit/github_backup_execution_report.md`). Automated encrypted PostgreSQL backups, offsite raw archive replication (Storage Box / S3), and recovery drills (Baseline Doc 19) remain **unimplemented** (`PLANNED` for Phase 15).
- **Deployment Restrictions & Operational Readiness:** All non-loopback, campus-network, and public deployments remain **strictly blocked (`Gate 3 BLOCKED`)**, and **`OPERATIONAL_APPROVED = FORBIDDEN`** across every software, database, API, and UI boundary.

---

## CHAPTER 15: IMPLEMENTATION MATURITY AND CURRENT STATUS

### 15.1 Maturity Classification Definitions

To prevent conflating software compilation or synthetic unit tests with scientific or operational validation, every NLGCP subsystem is classified strictly using the following seven standardized maturity levels:

1. **`IMPLEMENTED`:** Code, schema, or scaffold exists in the repository without dedicated automated verification of its operational target role.
2. **`IMPLEMENTED AND TESTED`:** Implemented and verified by automated unit, contract, lint, type, build, or synthetic/loopback integration tests (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS` where applicable).
3. **`EMPIRICALLY VALIDATED`:** Verified on authentic, SHA-256-checked Nigerian NIGNET GNSS observations (`2011` and/or `2024`) with independent reference truth (`PRIDE PPP-AR 3.2.8`) or independent external decoders, with explicit limitations preserved.
4. **`PARTIALLY IMPLEMENTED`:** Core research or local lab functionality exists, but essential production/runtime capabilities (e.g., live streaming daemon, real-time feed wiring, RBAC, or hardware drivers) remain incomplete.
5. **`PLANNED`:** Formally designed and gated in repository planning documents (e.g., Phase 14F, Phase 15, Phase 16), with zero execution started.
6. **`BLOCKED`:** Execution is prevented by explicit external access, physical hardware, dataset, or security gates (`BLOCKED_EXTERNAL_ACCESS`, `BLOCKED_HARDWARE_ACCESS`, `Gate 3 BLOCKED`).
7. **`NOT VERIFIED`:** Claim or runtime capability has not been independently audited or tested in the target environment (e.g., WAN latency, visual browser QA of CP-01, commercial receiver interoperability).

### 15.2 NLGCP Master Implementation Maturity Matrix (As of 7 December 2026)

Full subcomponent granularity and file-level traceability appear in **Appendix A** ([Implementation Status Matrix](appendices/Appendix_A_Implementation_Status_Matrix.md)).

| Subsystem / Domain | Primary Classification | Secondary / Boundary Status | Verified Scope & Key Caveats |
|---|---|---|---|
| **1. Data Ingestion** | **`PARTIALLY IMPLEMENTED`** | Live CORS **`BLOCKED`** (`BLOCKED_EXTERNAL_ACCESS`); Stage A & Go client **`IMPLEMENTED AND TESTED`** | Go `gnss-ingestor` (13 NTRIP modules, `SEC-05` hardened) & Python Stage A recorded ingestion (`31/31` frames → `BoundedEventBus`) tested; Go-to-NATS live publishing not wired; zero live external streams. |
| **2. Station Registry** | **`EMPIRICALLY VALIDATED`** *(Catalogue)* / **`PARTIALLY IMPLEMENTED`** *(Runtime DB Wiring)* | Phase 2 schema & import spec **`IMPLEMENTED AND TESTED`** | `13` verified stations (`9` 2011 B-04 `IGS05`/`IGS08` + `4` 2024 `IGS20`) independently verified by `PRIDE PPP-AR`; PostgreSQL tables exist (`45cf4a80f5ae`), but `apps/api` currently reads verified CSVs rather than live DB queries; `219/220` 2024 days lack PRIDE coordinates. |
| **3. Quality Control** | **`EMPIRICALLY VALIDATED`** *(Offline Batch)* | Live streaming QC **`PLANNED`**; thresholds **`NOT VERIFIED`** *(Provisional)* | Phase 4 evaluated `1,290` canonical 2024 sessions (`3,870` runs, `0` failures) + caught Dec 2011 `RUST` `L2=0`; `43` synthetic tests PASS; C/N0, multipath & residual thresholds absent in v1.0; calibration `PROVISIONAL`. |
| **4. Single-Base RTK** | **`EMPIRICALLY VALIDATED`** | Short-baseline `< 50 km` Nigerian verification **`PLANNED`** (Phase 14F) | Pinned `RTKLIB v2.4.2-p13` + `FalseFixGuard` validated on `105.6–1,029.0 km` (`brdc+saas` FLOAT `0.968–1.802 m`; `est-stec` `2.32–3.88 cm` static / `6.71–14.47 cm` kinematic, `0` escapes across `24,750` FIX epochs). |
| **5. Network RTK** | **`EMPIRICALLY VALIDATED`** *(Offline Python IAR)* / **`PARTIALLY IMPLEMENTED`** *(Live Daemon)* | C/C++ `services/nrtk-engine` **`IMPLEMENTED`** *(Phase 1 Stub)* | Phase 5 multi-baseline pilot & B-03/Fixed-VRS 2-ZWD Network IAR (`583/583` exact zero N1 triangle closures across `22` triangles) validated offline; live C++ NRTK solver not implemented. |
| **6. Atmospheric Modelling** | **`EMPIRICALLY VALIDATED`** *(Research)* | Operational default locked to **`BEST = ZERO`**; live ZWD feed **`PLANNED`** | Phase 6 & B-05 causal filters validated (`80–89%` 2011 / `62–78%` 2024 VTEC RMSE reduction; `1.85 mm` UNB3m ZHD; `3.63 mm` causal ZWD; `+27.5–30.4%` interior LOOCV); 2024 4-station perimeter remains `ZERO`-dominated. |
| **7. Multi-GNSS** | **`EMPIRICALLY VALIDATED`** *(`G`, `G+R`, `G+E`, `G+R+E`)* | BeiDou (`C`) **`BLOCKED`** (`0%` archive obs); `MAXPRNGAL=30` & PAR **`PLANNED`** (Phase 14F `ADR-013`) | `56` full-24h Phase 14E runs (`2011 G+R` kin 3D `-56.5%`, FIX `61.94%`; `2024 ABFC 487.6 km` `G+R+E` kin H `-83.0%` with FIX trade-off `4.06–6.46%` due to absent PAR); `rinex.c:730` mitigated via derived staging; `1230` omitted on RINEX 2.11. |
| **8. RTCM Generation** | **`EMPIRICALLY VALIDATED`** *(`1005/06/20/74/84/94`)* | `1007/08/33/1230` **`IMPLEMENTED AND TESTED`**; `1124` **`PLANNED`** (`DECLARED`); HW decode **`BLOCKED`** | `5,784` & `8,662` authentic frames (`0` CRC fails, `5.16–5.18 mm` PR RMS, `0.17 mm` phase RMS) cross-decoded across `spec_decoder`, `RTKLIB`, `ESA gLAB v6.0.0`, and `pyrtcm 1.2.1` (synthetic). Registry max status remains `SYNTHETICALLY_VALIDATED`. |
| **9. NTRIP Delivery** | **`IMPLEMENTED AND TESTED`** *(Loopback `127.0.0.1`)* | Public/WAN NTRIP **`BLOCKED`** (`SEC-01`–`13`); WAN latency **`NOT VERIFIED`** | `100.0%` byte-exact loopback (`NLGCP_TEST`, `NLGCP_VRS_EXP`, `p95 = 3.72–13.10 ms`, `str2str` pull/push/reconnect, `rtkrcv` live NTRIP+TCP); uncontainerized (`SEC-10`), no TLS (`SEC-01`), no dynamic GGA routing. |
| **10. VRS Synthesis** | **`EMPIRICALLY VALIDATED`** *(Research Fixed-VRS)* | Operational VRS **`BLOCKED`** (`VRS_GEOMETRY_ONLY` / `FORBIDDEN`) | `nlgcp-fixed-vrs-v1.0` achieved first authentic cm VRS FIX (`2.31–4.68 cm` H, `0` escapes in primary configs), but full-day FIX is `0.5%–7.4%` at `200–520 km` spacing; operational VRS blocked by Phase 8 & DB `CHECK` gates. |
| **11. Backend Control Plane** | **`IMPLEMENTED AND TESTED`** *(Read-Only Lab)* | Auth/RBAC & mutations **`PLANNED`** (`SEC-02` OPEN) | FastAPI exposes `15` read-only GET endpoints (`POST → 405`, loopback CORS, zero paths/secrets); `BoundedEventBus` (`nlgcp.events.v1`); reads CSVs & in-process state rather than live DB/NATS polling. |
| **12. Database & Broker** | **`IMPLEMENTED AND TESTED`** *(Schema & Compose)* | Live runtime wiring **`PARTIALLY IMPLEMENTED`**; Auth/TLS **`BLOCKED`** (`SEC-06`) | `PostGIS 17-3.5` (Alembic `9c4a7e2f1b08`, `16` tables, both SQL `CHECK` gates verified), `NATS 2.11` JetStream (`0.441 ms` TCP), `Redis 8` (`+PONG`, unused/unmonitored); no MinIO/S3; default `CHANGE_ME` password open. |
| **13. Frontend (`apps/web`)** | **`IMPLEMENTED AND TESTED`** *(Ops Centre)* / **`PARTIALLY IMPLEMENTED`** *(CP-01 Prototype)* | CP-01 browser visual QA **`NOT VERIFIED`**; MapLibre GL & live charts **`PLANNED`** | Mission Control 2.0 (8 read-only routes, 7 safety labels, headless Chromium verified, `66/66` Vitest); CP-01 Customer Portal (11 routes, `.cp-root`, demo local state only, zero backend/auth/billing). |
| **14. Monitoring & Observability** | **`PARTIALLY IMPLEMENTED`** | `station-monitor`, Prometheus, Grafana, Redis telemetry **`PLANNED`** / **`NOT VERIFIED`** | 5-dimension caster diagnostics, bounded fault ring, ROTI/DOP API endpoint (`/api/v1/validation/phase14e/status`), and Ops Centre panels exist; `station-monitor` is a README stub; Redis `UNKNOWN`; ROTI/DOP UI panel pending. |
| **15. Security** | **`PARTIALLY IMPLEMENTED`** *(Lab Controls `SEC-14`)* | Non-loopback security **`BLOCKED`** (`SEC-01`–`SEC-13` formally `OPEN`) | `SEC-14` (`127.0.0.1`, constant-time auth, non-root, redaction, `CHECK` gates) verified; B-08 implemented lab fixes for `SEC-04/05/07/09/11` & partial `SEC-03`, while `SEC-01/02/06/08/10/12/13` remain unaddressed and all 13 await Phase 15 audit. |
| **16. Software Rover** | **`EMPIRICALLY VALIDATED`** *(Loopback/Offline)* | Modern RTKLIB (`ADR-013`) & empirical ROTI/PDOP trigger test **`PLANNED`** (Phase 14F Track A) | `LocalNtripClient`, `str2str`, `rtkrcv`, `convbin → rnx2rtkp`, and `FalseFixGuard` validated; `rtkrcv` `adjweek()` wall-clock caveat and `F1`–`F5` code items documented for Phase 14F. |
| **17. Physical Rover Integration** | **`BLOCKED`** | Field campaign (Phase 16) **`PLANNED`** / **`NOT VERIFIED`** | `BLOCKED_HARDWARE_ACCESS`: zero commercial receiver HIL tests (u-blox, Septentrio, Trimble, Leica) and zero ISO 17123-8 surveyed Nigerian monument campaigns executed. |
| **18. External CORS Integration** | **`BLOCKED`** | Provider catalogue **`IMPLEMENTED AND TESTED`** (fail-closed) | `BLOCKED_EXTERNAL_ACCESS`: `SOGPOS_SACREDION`, `NIGNET_OSGOF`, and `CORSLOCATE_NG` audited under `ADR-001`, requiring authorized credentials/institutional agreements; zero external hosts dialed. |

---

## CHAPTER 16: OUTSTANDING WORK AND FUTURE DEVELOPMENT

> **Governance Notice:** Every activity described in this chapter is **`PLANNED / NOT STARTED`** as of 7 December 2026. None of the Phase 14F, Phase 15, or Phase 16 activities below have been executed, and `OPERATIONAL_APPROVED = FORBIDDEN` remains binding throughout.

### 16.1 Phase 14F Planning Decisions and Mandatory Entry Gates (`PLANNED / NOT STARTED`)

Phase 14F (**Rover Integration and Positioning Validation**, `docs/research/phase14f-rover-integration-and-positioning-validation/`) is structured into two decoupled tracks and a 3-stage supervisor evaluation model governed by **five mandatory entry gates**:
- **Track A — Software Rover Integration & Archived-Data Validation (`READY WITH CONDITIONS`, strictly `127.0.0.1`/offline):**
  1. Complete software rover harness (`LocalNtripClient`, `str2str`, `rtkrcv`, `convbin → rnx2rtkp`), fix companion-audit items `F1`–`F5` (pure per-frame latency measurement, duplicate-epoch cap, `gap_s` population, RTCM `1020` 4-year `nt`, `locate_str2str` fallback, band-2 continuity check), persist short/medium/server-push `.rtcm3` captures, and replace `wall_s = 0.0` with explicit `reused_from_prior_run` + `source_wall_s` provenance.
  2. Adopt proposed **`ADR-013`** (8 mandatory requirements `R1`–`R8`): benchmark a modern RTKLIB branch (`demo5` vs `v2.4.3-b34`) **in parallel** alongside pinned `ADR-002` `v2.4.2-p13` (never replacing it) to evaluate `MAXPRNGAL ≥ 36` (recovering `E31/E33/E34/E36`), native RINEX 3.04 / safe RINEX 2.11 without `rinex.c:730` overflow, Partial Ambiguity Resolution (PAR) paired with blind `FalseFixGuard`, and authentic RTCM `1230` once RINEX 3.04 `GLONASS COD/PHS/BIS` headers are acquired.
  3. Execute controlled empirical ROTI and PDOP `FalseFixGuard` trigger evaluation (`RQ-A3`) using disturbed equatorial nights and elevation-mask geometry stress tests.
- **Track B — Live Nigerian CORS & Physical Rover Field Validation (`BLOCKED`):** Live TLS-secured CORS ingestion, real-time wall-clock `rtkrcv`, commercial multi-GNSS rover HIL/field evaluation on surveyed `IGS20` pillars (ISO 17123-8), and empirical Nigerian cellular WAN latency (`p50/p95/p99`), jitter, and outage recovery.
- **Five Mandatory Gates (`phase14f_readiness_and_gate_review.md`):**
  - **Gate 1 (Research & Architecture — `PENDING APPROVAL`):** Signed `ADR-013`, pre-registered protocol, and supervisor sign-off (unblocks Track A on existing archives).
  - **Gate 2 (Dataset Readiness — `NOT MET / PENDING ACQUISITION`):** `< 50 km` (`10–40 km` target) Nigerian native RINEX 3.04 multi-GNSS datasets (`D1`–`D5`: `≥ 95%` completeness, `PRIDE PPP-AR` `IGS20` truth `< 5 mm` H / `< 15 mm` V, verified `igs20.atx` + `DELTA H/E/N`, authentic `GLONASS COD/PHS/BIS`, immutable SHA-256 archival).
  - **Gate 3 (Security Readiness — `BLOCKED`):** Formal Phase 15 remediation and audited closure of all non-loopback-blocking findings in `security_findings_register.json` (`SEC-01`–`SEC-13` formally open; `9` block non-loopback deployment).
  - **Gate 4 (Hardware & External Access — `BLOCKED`):** Written external CORS authorisation + provisioned physical multi-GNSS rover + calibrated antenna + surveyed `IGS20` test pillar.
  - **Gate 5 (Operational Approval — `FORBIDDEN`):** Permanently locked throughout Phase 14F.

### 16.2 Archived CORS/Rover Datasets, Physical Rover Evaluation, and External CORS Engagement

- **3-Stage Supervisor Evaluation Roadmap (`supervisor_meeting_briefing_notes.md`):** Stage 1 (Software rover integration) → Stage 2 (Archived departmental CORS + rover evaluation — immediately executable from historical RINEX + verified station metadata without waiting for live NTRIP) → Stage 3 (Physical rover & field campaign using u-blox ZED-F9P / Septentrio mosaic-X5 / Trimble / Leica hardware on surveyed `IGS20` monuments).
- **External Nigerian CORS Engagement:** Pursue formal access with `NIGNET_OSGOF` (institutional agreement), `SOGPOS_SACREDION` or `CORSLOCATE_NG` (commercial benchmarking subscription), and a 9-item departmental CORS collaboration proposal prioritizing `< 5–30 km` baselines, station identity/custodian, sampling rate, historical RINEX export, verified `IGS20` coordinates/epoch, antenna model/height, and maintenance logs.
- **Multi-Season 2024 Expansion (`EXP-16.2-01`):** Derive `PRIDE PPP-AR` `IGS20` coordinates for `12–16` additional 2024 NIGNET days already archived on disk (once unauthenticated or authorized MGEX precise products are obtained) plus at least one public `1 Hz` / `< 30 km` low-latitude IGS control baseline (`EXP-16.2-02`, `EXP-16.2-04`).

### 16.3 Mission Control, Security Remediation, and Cloud Feasibility

- **Mission Control 2.0 & Portal Improvements:** Wire a dedicated UI panel for `/api/v1/validation/phase14e/status` (ROTI/DOP and multi-GNSS telemetry); connect `apps/api` to live PostgreSQL/PostGIS, NATS JetStream, and Redis health probes; implement `services/station-monitor`; add MapLibre GL station/baseline visualization and time-series telemetry APIs; perform headless browser visual QA on CP-01 Customer Portal before any backend/auth/entitlement integration.
- **Phase 15 Security & Reliability Remediation (`PLANNED`):** Terminate TLS 1.2/1.3 (HTTPS + `NTRIPS`) via Caddy/Nginx (`SEC-01`), replace in-memory `CredentialStore` with hashed/rotatable managed credentials and API RBAC (`SEC-02`), add per-IP rate limiting (`SEC-03`), replace `compose.yml` `CHANGE_ME` defaults and enable NATS/Redis auth + TLS (`SEC-06`), containerize `services/correction-service` with CI secret/image scanning (`SEC-10`), close `SEC-08/12/13`, audit and update `security_findings_register.json`, deploy Prometheus/Grafana alerting, and implement encrypted nightly PostgreSQL backups with restore drills.
- **Cloud Feasibility & Preliminary Research Pilot Budget (`docs/research/supervisor_meeting_2026/deployment_cost_estimate.md`, checked `2026-12-04` at CBN official central rate `₦1,384.06 / USD`; `ADR-010` single-host/split-VPS Compose, no Kubernetes; strictly blocked until Phase 15 security closure):**
  - *Tier 1 (Single-Node Research Demo — Hetzner Cloud EU CX32 + BX11 1 TB Storage Box + Cloudflare `.com` + Let's Encrypt OSS):* **`~$13.50/month` (`~₦18,685/month`)** / `~$162/year` (`~₦224,218/year`). *(AWS Lightsail alternative `~$26/month`.)*
  - *Tier 2 (Split-Plane Research Pilot — DigitalOcean 8 GB Correction Node + 4 GB Control Node + Managed PostgreSQL + 250 GiB Spaces + Snapshots):* **`~$98–$108/month` (`~₦135,638–₦149,478/month`)** / `~$1,176–$1,296/year`. *(AWS Lightsail split alternative `~$82/month`.)*
  - *Strict 5-Category Budget Separation:* Non-cloud costs (**GNSS Hardware**, **Field Validation Campaign**, **Nigerian 4G/5G Internet Connectivity**, and **Commercial CORS Subscription**) are explicitly marked **`QUOTATION REQUIRED`** with zero fabricated prices; Maintenance & Operations assumes researcher management (no 24/7 commercial SLA).

### 16.4 Phase 15 Statistical Analysis Plan and Publication Roadmap (`PLANNED / NOT STARTED`)

- **Pre-Specified Statistical Analysis Plan (`docs/research/phase15-empirical-research-design/phase15_statistical_analysis_plan.md`, `STAT-01`–`STAT-08`):** Explicitly defeats epoch-level pseudoreplication (autocorrelation times `10–40 min`) via Bartlett/Newey-West effective sample size $N_{\text{eff}}$ and three replication tiers:
  - `STAT-01`: Robust descriptive summaries (RMS, Median, IQR, `p95`, `p99`, Max, CDF).
  - `STAT-02`: Paired Moving-Block Bootstrap (`B = 5,000`, `20 min` blocks) testing RTCM non-inferiority ($\Delta_{\text{eq}} = 10\text{ mm}$, **H1**) and within-day strategy gains (**H2, H5**).
  - `STAT-03` & `STAT-04`: Paired Wilcoxon Signed-Rank Test + Hodges-Lehmann shift + rank-biserial correlation $r_{\text{rb}}$ across independent station-days ($M \ge 12$–$16$), with Holm-Bonferroni FWER control.
  - `STAT-05`: Clustered McNemar discordance + Clopper-Pearson exact 95% upper risk bound at the **independent FIX-arc level** ($p_{\text{upper},95} \approx 3/n_{\text{arcs}}$, **H3**).
  - `STAT-06`, `STAT-07` & `STAT-08`: Spearman $\rho_S$ + Jonckheere-Terpstra ordered trend tests (**H4**), Newey-West HAC / Linear Mixed-Effects baseline-scaling regression (only when $M \ge 15$ across $\ge 3$ baselines), and Kaplan-Meier censored survival analysis for TTFF and post-outage FIX recovery.
- **Anti-Salami-Slicing Publication Strategy (`phase15_publication_strategy.md`, `PUB-1`–`PUB-4`):**
  1. **`PUB-1` (Core Review — Plan A):** Critical review of developing-region equatorial CORS, RTCM/NTRIP, and NRTK architectures (target: *Survey Review* / *Journal of Spatial Science* / *GPS Solutions*).
  2. **`PUB-2` (Core Flagship Empirical — Plan A):** NLGCP architecture, millimetre RTCM fidelity, multi-season Nigerian baseline scaling, and blind `FalseFixGuard` evaluation (target: *GPS Solutions* / *Journal of Geodesy* / *Measurement*).
  3. **`PUB-3` (Conditional Systems — Plan A+):** Bandwidth efficiency, multi-GNSS Pareto trade-offs, `1 Hz` streaming, and synthetic WAN impairment survival curves (proceeds standalone only if all three pillars complete; otherwise folds into `PUB-2`).
  4. **`PUB-4` (Prospective Field Validation — Plan B):** Physical Nigerian CORS-to-rover ISO 17123-8 accuracy and commercial receiver interoperability campaign (strictly contingent on Phase 16.3 hardware, CORS access, and security closure).

---

## CHAPTER 17: CONCLUSION

### 17.1 What NLGCP Has Achieved and Empirically Demonstrated

As of **7 December 2026**, the Nigeria Localised GNSS Correction Platform (NLGCP) has evolved into a rigorously audited, end-to-end research and laboratory engineering platform anchored in authentic Nigerian GNSS observations (`2011` and `2024` NIGNET archives) and strict scientific governance. Specifically, NLGCP has demonstrated:

1. **Verifiable Geodetic Foundations:** Independent `PRIDE PPP-AR 3.2.8` coordinate verification across `13` Nigerian stations (`9` in 2011 `IGS05`/`IGS08`, `4` in 2024 `IGS20`, plus `6.44 mm` 12-year Abuja monument continuity), SHA-256 archive integrity (`nlgcp archive verify --verify-nested` exit `0`), and automated Phase 4 QC screening across `1,290` canonical 2024 station-days (`3,870` evaluations).
2. **Centimetre Single-Base & Multi-GNSS RTK via Generated RTCM 3.2 / Loopback NTRIP:** Overcame the `100%` FLOAT barrier of conventional `brdc+saas` on `105.6–487.6 km` Nigerian baselines, achieving `2.32–3.88 cm` static and `6.71–14.47 cm` kinematic horizontal RMSE via `est-stec + est-ztd`, `0.57–2.52 mm` static / `1.52–5.31 mm` kinematic Direct-vs-RTCM parity, `100.0%` byte-exact loopback NTRIP delivery (`5,784` & `8,662` frames, `0` CRC fails, `str2str` & `rtkrcv` verified), multi-decoder RTCM validation across `4` independent decoder families, and **`0` false-fix escapes across `24,750` guard-accepted FIX epochs** (`184/184` `brdc_saas` false fixes rejected).
3. **Equatorial Atmospheric & Integer-Preserving Fixed-VRS Feasibility (With Honest Limits):** Quantified West African post-sunset equatorial scintillation (`5×–6×` ROTI surge) and Harmattan wet-troposphere gradients (`12.57 cm`), validated strictly causal ionospheric/tropospheric filters (`+27.5%–30.4%` interior LOOCV gains vs `ZERO`), achieved **`583/583` (`100.0%`) exact zero N1 narrow-lane integer triangle closures**, and demonstrated the first authentic centimetre guard-validated VRS RTK FIX (`2.31–4.68 cm` H, `0` escapes in primary interior configurations)—while objectively proving that `200–520 km` Nigerian CORS spacing limits full-day VRS FIX availability to `0.5%–7.4%` and makes physical-anchor `est-stec` superior until denser `< 50–80 km` CORS cells exist.
4. **Coherent Control-Plane Separation and Software Assurance:** Verified `ADR-007` control/correction separation across FastAPI (`15` read-only endpoints), PostgreSQL/PostGIS (`16` tables with SQL `CHECK` safety gates), NATS JetStream, Go `gnss-ingestor`, Next.js Mission Control 2.0, CP-01 Customer Portal prototype, `945/945` `RTKLIB_SOURCE` Python tests, `307` strict `mypy` files, `66/66` Vitest tests, and `15/15` `NLGCP-E2E-01` system checks.

### 17.2 What Remains Experimentally Unverified and Prevents Operational Approval

Operational approval remains strictly **`FORBIDDEN` (`OPERATIONAL_APPROVED = FORBIDDEN`)** due to six concrete, evidence-documented blockers:
1. **No Authorized Live Nigerian CORS Ingestion (`BLOCKED_EXTERNAL_ACCESS`):** Zero live over-the-air CORS streams have been ingested.
2. **No Physical Commercial Rover or Field Validation (`BLOCKED_HARDWARE_ACCESS`):** Zero hardware-in-the-loop receiver interoperability tests or ISO 17123-8 surveyed monument campaigns have been executed.
3. **Unremediated Non-Loopback Security Controls (`Gate 3 BLOCKED`):** All `13` findings `SEC-01`–`SEC-13` remain formally `OPEN` in `security_findings_register.json` (with TLS `SEC-01`, managed auth/RBAC `SEC-02`, Compose/NATS/Redis hardening `SEC-06`, and `correction-service` containerization `SEC-10` completely unaddressed).
4. **Unmeasured Wide-Area Network Performance (`NOT_MEASURED_LOOPBACK_ONLY`):** All NTRIP latencies were measured strictly on `127.0.0.1` loopback.
5. **Sparse Reference Geometry & Absence of `< 50 km` Verified Multi-GNSS Nigerian Baselines:** Verified 2024 coverage remains 1 day (`DOY 026`, `105–1,029 km`, 100% perimeter extrapolation), operational atmospheric/VRS modes remain locked to `BEST = ZERO` and `VRS_GEOMETRY_ONLY`, BeiDou observations remain `0%`, and empirical ROTI/PDOP `FalseFixGuard` trigger events remain `0`.
6. **Runtime Engine & Observability Gaps:** `services/nrtk-engine` (C/C++) and `services/station-monitor` remain Phase 1 stubs, Go-to-NATS live RTCM publishing and Redis/Prometheus monitoring are unimplemented, and `RTKLIB v2.4.2-p13` imposes `MAXPRNGAL = 30`, absent PAR, and `adjweek()` wall-clock limits.

### 17.3 Ordered Next Engineering and Research Milestones

1. **Supervisor Review & Phase 14F Gate 1 Sign-Off:** Approve proposed `ADR-013` (parallel modern RTKLIB benchmarking alongside pinned `v2.4.2-p13`) and authorize **Phase 14F Track A** (software rover harness, fixes `F1`–`F5`, `reused_from_prior_run` timing provenance, and empirical ROTI/PDOP guard trigger testing).
2. **Departmental / Archived Short-Baseline Dataset Acquisition (Gate 2):** Acquire `< 50 km` (`10–40 km` target) Nigerian multi-GNSS RINEX 3.04 observations with verified `IGS20` coordinates and `GLONASS COD/PHS/BIS` headers, alongside multi-season 2024 `PRIDE PPP-AR` expansion (`EXP-16.2-01`) for Phase 15 statistical analysis (`STAT-01`–`STAT-08`) and flagship manuscripts (`PUB-1`, `PUB-2`).
3. **Phase 15 Security & Container Hardening (Gate 3):** Formally remediate, test, and audit `SEC-01`–`SEC-13` (TLS/NTRIPS, RBAC, secrets, NATS/Redis auth, `correction-service` containerization, monitoring, and backup drills) before lifting the `127.0.0.1` loopback boundary via an explicit superseding ADR.
4. **Live CORS Onboarding & Phase 14F Track B / Phase 16 Physical Rover Field Validation (Gate 4):** Secure authorized Nigerian CORS access and departmental/project physical multi-GNSS rover hardware to execute ISO 17123-8 field validation and real cellular WAN profiling prior to any controlled pilot consideration.

---

## TECHNICAL REFERENCES

All references below are drawn strictly from verified NLGCP baseline documents (`docs/technical-baseline/v1.0/STANDARDS_AND_SOURCES.md`), equation-traceability records (`docs/phase6-7-equation-traceability.md`), and Phase 14/15 research documentation. Entries whose full bibliographic metadata (publisher/volume/pages/DOI or licensed edition PDF) is not stored verbatim inside the repository are explicitly flagged **`[VERIFICATION REQUIRED]`** for supervisor confirmation prior to journal submission.

### 1. GNSS Observation, Orbit, and Geodetic Format Standards
1. **International GNSS Service (IGS).** *IGS Formats and Standards* (RINEX, SINEX, SP3, IONEX, Bias-SINEX, SSR). Available at: `https://igs.org/formats-and-standards/`
2. **IGS RINEX Working Group.** *RINEX: The Receiver Independent Exchange Format, Version 2.11.* Available at: `https://files.igs.org/pub/data/format/rinex211.txt`
3. **IGS / RTCM-SC104 RINEX Working Group.** *RINEX: The Receiver Independent Exchange Format, Version 3.04.* Available at: `https://files.igs.org/pub/data/format/rinex304.pdf`
4. **IGS RINEX Working Group.** *RINEX Version 4.02 Guidance and Current Specifications.* Available at: `https://igs.org/wg/rinex/`
5. **IGS Real-Time Service (RTS).** *IGS Real-Time Service Formats.* Available at: `https://igs.org/rts/formats/`
6. **U.S. Space Force / GPS Directorate.** *Interface Specification IS-GPS-200: Navstar GPS Space Segment/Navigation User Segment Interfaces* (Table 20-IV broadcast ephemeris, frequencies, and Keplerian relativistic clock correction; cited in `docs/phase6-7-equation-traceability.md`). `[VERIFICATION REQUIRED: confirm exact revision letter, e.g., IS-GPS-200N, for thesis/journal bibliography]`

### 2. RTCM and NTRIP Correction Delivery Standards
7. **RTCM Special Committee 104 (SC-104).** *RTCM Standard 10403.3 — Differential GNSS (Global Navigation Satellite Systems) Services – Version 3* (Messages `1005/1006/1007/1008/1020/1033/1074/1084/1094/1124/1230`, CRC-24Q). `[VERIFICATION REQUIRED: licensed standard not stored in repository; confirm exact amendment number (e.g., Amendment 2) prior to formal publication]`
8. **RTCM Special Committee 104 (SC-104).** *RTCM Standard 10410.1 — Networked Transport of RTCM via Internet Protocol (NTRIP), Version 2.0* (and legacy NTRIP v1.0). `[VERIFICATION REQUIRED: licensed standard not stored in repository; confirm publication year/revision]`
9. **Federal Agency for Cartography and Geodesy (BKG).** *NTRIP Information and Caster Resources.* Available at: `https://igs.bkg.bund.de/ntrip/`
10. **International Organization for Standardization (ISO).** *ISO 17123-8: Optics and optical instruments — Field procedures for testing geodetic and surveying instruments — Part 8: GNSS field measurement systems in real-time kinematic (RTK).* Cited in `docs/research/phase15-empirical-research-design/`. `[VERIFICATION REQUIRED: confirm 2015 edition date and licensed text before Phase 16.3 execution]`

### 3. Validated GNSS Software Engines and Libraries
11. **Takasu, T.** *RTKLIB: An Open Source Program Package for GNSS Positioning* (Pinned locally at `v2.4.2-p13`, Git commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`). Official repository: `https://github.com/tomojitakasu/RTKLIB`
12. **Geng, J., Chen, X., Pan, Y., Mao, S., Li, C., Zhou, J., & Zhang, K. (PRIDE Lab, Wuhan University).** *PRIDE PPP-AR: An Open-Source Software for GPS/GNSS Precise Point Positioning with Ambiguity Resolution* (Pinned locally at `v3.2.8`, Git commit `4907bfe5ba1e9d9faf90414fcf7a2bed5ad44695`). Official repository: `https://github.com/PrideLab/PRIDE-PPPAR` `[VERIFICATION REQUIRED: confirm companion GPS Solutions (2019) journal DOI if citing the peer-reviewed software paper alongside the repository]`
13. **ESA / gAGE-UPC.** *gLAB: GNSS-Lab Tool Suite, Version 6.0.0* (`/opt/gLAB/gLAB_linux`, SHA-256 `ca530155…`; used as independent non-RTKLIB CRC-24Q and RTCM `1005/1006/1008` decoder). `[VERIFICATION REQUIRED: confirm official gLAB v6.0.0 manual URL/year]`
14. **Karney, C. F. F. / PROJ Contributors.** *PROJ Geodesics (GeographicLib).* Available at: `https://proj.org/en/stable/geodesic.html`

### 4. GNSS Observation Modelling, RTK, Network RTK, and Geodetic Reference Frames
15. **Teunissen, P. J. G., & Montenbruck, O. (Eds.). (2017).** *Springer Handbook of Global Navigation Satellite Systems.* Cham: Springer. `https://doi.org/10.1007/978-3-319-42928-1`
16. **ESA / UPC Navipedia.** *GNSS Basic Observables*, *Combination of GNSS Measurements*, *Transformations between ECEF and ENU coordinates*, and *Mapping of Niell.* Available at: `https://gssc.esa.int/navipedia/`
17. **Landau, H., Vollath, U., & Chen, X. (2002).** Virtual Reference Station Systems *(cited in `docs/research/phase15-empirical-research-design/phase15_publication_strategy.md`).* `[VERIFICATION REQUIRED: confirm full journal volume, issue, pages, and DOI — Journal of Global Positioning Systems, 1(2), 137–143]`
18. **Weber, G., Dettmering, D., & Gebhard, H. (2005).** Networked Transport of RTCM via Internet Protocol (NTRIP) *(cited in `phase15_publication_strategy.md`).* `[VERIFICATION REQUIRED: confirm full conference/proceedings pages and DOI]`
19. **Altamimi, Z., Rebischung, P., Collilieux, X., Métivier, L., & Chanard, K. (2023).** ITRF2020: an augmented reference frame refining the modeling of nonlinear station motions *(14-parameter Helmert transformation and ITRF2020-PMM Nubian plate motion model used in B-04 `OSGF → ABFC00NGA` continuity verification).* `[VERIFICATION REQUIRED: confirm Journal of Geodesy volume, pages, and DOI]`

### 5. Atmospheric Modelling and Low-Latitude / Equatorial GNSS Positioning
20. **Niell, A. E. (1996).** Global mapping functions for the atmosphere delay at radio wavelengths. *Journal of Geophysical Research* (cited in `docs/phase6-7-equation-traceability.md` via ESA Navipedia). `[VERIFICATION REQUIRED: confirm volume 101(B2), pages 3227–3246, and DOI]`
21. **Pi, X., Mannucci, A. J., Lindqwister, U. J., & Ho, C. M. (1997).** Monitoring of global ionospheric irregularities using the Worldwide GPS Network *(5-minute ROTI formulation implemented in Phase 6 and Phase 14E).* `[VERIFICATION REQUIRED: confirm Geophysical Research Letters volume 24(18), pages 2283–2286, and DOI]`
22. **Schaer, S., Gurtner, W., & Feltens, J. (1998).** IONEX: The IONosphere Map EXchange Format Version 1 *(sun-fixed rotated-longitude interpolation implemented in Milestone B-05).* `[VERIFICATION REQUIRED: confirm IGS AC Workshop proceedings bibliographic details]`
23. **Leandro, R., Santos, M., & Langley, R. B. (2006).** UNB Neutral Atmosphere Models: Development and Performance *(UNB3m model implemented in Phase 6 and B-05).* `[VERIFICATION REQUIRED: confirm ION NTM 2006 proceedings pages]`
24. **Equation Attribution Flags (`docs/phase6-7-equation-traceability.md`):** Two legacy textbook/implementation attributions remain explicitly flagged **`[REFERENCE REVIEW REQUIRED]`**: (a) the primary literature citation for the exact `40.308` first-order ionospheric constant (`40.308e16`), and (b) the `"Berg 1948"` attribution for the standard-atmosphere pressure exponent `5.2559` (vs RTKLIB's `5.2568`).

### 6. Nigerian Geodetic Infrastructure and Low-Latitude African GNSS Context
25. **Jatau, B., Fernandes, R. M. S., Adebomehin, A., & Gonçalves, N. (2010).** NIGNET — The New Permanent GNSS Network of Nigeria *(cited in `docs/research/phase15-empirical-research-design/phase15_publication_strategy.md`).* `[VERIFICATION REQUIRED: confirm FIG Congress 2010 Sydney paper number and URL]`
26. **Adebomehin, A. A. (Office of the Surveyor General of the Federation, OSGoF). (August 2016).** *OSGoF NIGNET Presentation* (Slides 39–40 provisional 2011-01-01 station coordinate table; audited in `docs/research/southern-coordinate-provenance-navigation-recovery.md` and `b04_coordinate_verification_report.md`). `[VERIFICATION REQUIRED: confirm full presentation title, venue, and archive citation]`
27. **Bolaji, O. S., Adeniyi, J. O., Radicella, S. M., & Doherty, P. H. (2012).** Variability of total electron content over an equatorial West African station during low solar activity *(cited in `phase15_publication_strategy.md`).* `[VERIFICATION REQUIRED: confirm Radio Science volume, issue, and DOI]`

### 7. Statistical Validation Methodology (Phase 15 SAP)
28. **Wilcoxon, F. (1945).** Individual comparisons by ranking methods. *Biometrics Bulletin*, 1(6), 80–83. `https://doi.org/10.2307/3001968`
29. **Holm, S. (1979).** A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics*, 6(2), 65–70. `https://doi.org/10.2307/4615733`
30. **Newey, W. K., & West, K. D. (1987).** A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica*, 55(3), 703–708. `https://doi.org/10.2307/1913610`
31. **Künsch, H. R. (1989).** The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics*, 17(3), 1217–1241. `https://doi.org/10.1214/aos/1176347265`
32. **Politis, D. N., & Romano, J. P. (1994).** The stationary bootstrap. *Journal of the American Statistical Association*, 89(428), 1303–1313. `https://doi.org/10.1080/01621459.1994.10476870`

### 8. Platform Engineering Stack Documentation
33. **NATS JetStream Documentation:** `https://docs.nats.io/nats-concepts/jetstream`
34. **PostgreSQL & PostGIS Documentation:** `https://www.postgresql.org/docs/current/` and `https://postgis.net/`
35. **FastAPI Documentation:** `https://fastapi.tiangolo.com/`
36. **Docker Compose & Kubernetes Documentation:** `https://docs.docker.com/compose/` and `https://kubernetes.io/docs/`
37. **Prometheus & JSON Schema Draft 2020-12:** `https://prometheus.io/docs/` and `https://json-schema.org/draft/2020-12/schema`
