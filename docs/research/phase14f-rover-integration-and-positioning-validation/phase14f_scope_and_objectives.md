# NLGCP Phase 14F — Scope, Objectives, and Dual-Track Boundary Specification

**Document Status:** `PLANNED / NOT STARTED` *(Governance & Planning Document Only — NOT Authorisation to Implement)*  
**Parent Phase:** Phase 14E Closed (`ACCEPTED WITH DOCUMENTED LIMITATIONS`, commit `d1eef15c6ef72e53a0de532605abb1d30241434d`)  
**Authoritative Audit Baseline:** `docs/research/phase14e-independent-closure-audit/phase14e_formal_closure_record.md`  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Purpose and Entry Context

Phase 14E independently validated NLGCP multi-GNSS RTCM 3.2 generation (`1006`, `1020`, `1074`, `1084`, `1094`), zero-CRC independent decoding, `100.0%` byte-exact loopback (`127.0.0.1`) NTRIP delivery (`LocalNtripCaster`, `LocalNtripClient`, `str2str`, `rtkrcv`), `56` full-24-hour historical positioning runs (`0` numerical discrepancies against persisted `.pos` files), `FalseFixGuard` expected-epoch accounting (`24,750` guard-accepted FIX epochs, `0` false-fix escapes, reconciled `184/184` `standard_brdc_saas` false fixes rejected), and authentic ROTI/DOP monitoring.

At the same time, the Phase 14E independent closure audit established hard scientific, tooling, dataset, access, hardware, and security boundaries that prevent extrapolating Phase 14E results to short-baseline multi-GNSS ambiguity resolution, live CORS ingestion, WAN NTRIP streaming, or physical rover field accuracy.

Phase 14F (**Rover Integration and Positioning Validation**) is structured to close those gaps methodically without conflating offline software/archive validation with blocked live-network or physical-hardware activities.

> **Governance Notice:** This document defines scope and boundaries only. No Phase 14F code changes, modern RTKLIB builds or benchmarks, live CORS connections, non-loopback bindings, or physical rover tests are authorised until the corresponding entry gates in `phase14f_readiness_and_gate_review.md` are explicitly satisfied and approved.

---

## 2. Dual-Track Execution Structure

Phase 14F is explicitly partitioned into **Track A (Software & Archived Data)** and **Track B (Live CORS & Physical Field Validation)** so that reproducible offline research can proceed under strict governance without premature assumptions about external access, hardware availability, or production security readiness.

### Track A — Software Rover Integration & Archived-Data Positioning Validation

**Current Gate Status:** `READY WITH CONDITIONS` *(requires Gate 1 ADR approval and, for `<50 km` RINEX 3.04 benchmarks, Gate 2 dataset verification; remains strictly localhost `127.0.0.1` and archived-data only).*

**Track A Objectives:**

1. **Software Rover Integration (Offline & Loopback):**
   - Formalise reproducible end-to-end rover-side RTCM ingestion pipelines (`LocalNtripClient`, `str2str`, `rtkrcv`, and offline `convbin -> rnx2rtkp`) with explicit provenance logging, clean process lifecycle management, and zero credential exposure.
   - Address the Phase 14E `rtkrcv` `adjweek()` CPU wall-clock stamping behaviour during historical replay by either documenting offline `convbin -> rnx2rtkp` as the authoritative historical positioning path or evaluating controlled timestamp/live-clock replay interfaces strictly within a gated ADR.
   - Remediate the Phase 14E `--resume-run-dir` `wall_s=0.0` timing provenance ambiguity by recording separate `source_wall_s` and `reused_from_prior_run` metadata fields (never conflating cached reuse with zero execution time).
2. **Parallel Modern RTKLIB Benchmarking (Gated by Proposed ADR-013):**
   - Subject to formal ADR approval (`phase14f_architecture_decision_requirements.md`), evaluate a secondary modern RTKLIB branch (candidate: `RTKLIB demo5` or `RTKLIB v2.4.3-b34`) **in parallel alongside** pinned `RTKLIB v2.4.2-p13` (`rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`) without replacing or mutating the `ADR-002` baseline.
   - Quantify the exact scientific impact of:
     - `MAXPRNGAL = 36` (recovering `E31, E33, E34, E36` dropped by `v2.4.2-p13`).
     - Native RINEX 3.04 and safe RINEX 2.11 band indexing (eliminating the upstream `src/rinex.c:730` `obs->L[3] -> obs->P[0]` overflow workaround).
     - Partial Ambiguity Resolution (PAR) on the Phase 14E `487.636 km` `EKAK -> ABFC` RMS-vs-FIX trade-off (`0.0671 m` kinematic H RMS vs `4.06%–6.46%` FIX availability under full-vector LAMBDA) while enforcing blind `FalseFixGuard` zero-escape verification.
     - Authentic RTCM `1230` (GLONASS code-phase biases) decoding once RINEX 3.04 `GLONASS COD/PHS/BIS` headers are available.
3. **Nigerian Multi-GNSS Short-Baseline Archived Evaluation (`<50 km` Target):**
   - Identify, verify, and register a genuine Nigerian multi-GNSS archived baseline (`<50 km`, native RINEX 3.04 preferred, GPS+GLONASS+Galileo and BeiDou where tracked) with independent PRIDE PPP-AR `IGS20` coordinate verification per `ADR-003` and `ADR-009` (`phase14f_nigerian_dataset_requirements.md`).
   - Re-evaluate single-base multi-GNSS RTCM (`1006`, `1020`, `1074`, `1084`, `1094`, and `1124`/`1230` only where authentic calibrated observations exist) against Direct RINEX baselines under static and kinematic modes.
4. **Controlled `FalseFixGuard` ROTI/PDOP Gate Evaluation:**
   - Because Phase 14E recorded **`0` empirical ROTI/PDOP guard trigger events** across all `56` runs (gates were verified on synthetic unit tests only), design controlled disturbed-epoch / degraded-geometry empirical evaluations on real archived datasets (e.g., high equatorial scintillation nights or satellite-mask stress scenarios) to measure empirical trigger rates, false-fix prevention, and availability cost.

**Track A Explicit Exclusions:**
- No non-loopback network binding (strict `127.0.0.1` loopback invariant retained).
- No live CORS caster connections or WAN latency claims.
- No physical rover hardware claims.
- No closure of Phase 15 security findings without formal security engineering and audit.

---

### Track B — Live Nigerian CORS & Physical Multi-GNSS Rover Field Validation

**Current Gate Status:** **`BLOCKED`** *(explicitly blocked by Gate 3 Security Closure, Gate 4 `BLOCKED_EXTERNAL_ACCESS` and `BLOCKED_HARDWARE_ACCESS`, and — for any operational/commercial usage — Gate 5 `OPERATIONAL_APPROVED = FORBIDDEN`).*

**Track B Objectives (Cannot Begin Until Gates 3 and 4 Are Satisfied):**

1. **Authorised Live Nigerian CORS Integration:**
   - Establish TLS-secured, authenticated ingestion from authorised Nigerian CORS / NIGNET stations with documented institutional permission, coordinate frame provenance (`IGS20` / `ITRF2020`), and antenna metadata (`ANTEX`/radome).
   - Validate live wall-clock `rtkrcv` and `str2str` processing on real-time GPS-week RTCM streams (naturally resolving the historical replay `adjweek()` wall-clock limitation).
2. **Physical Multi-GNSS Rover Interoperability:**
   - Stream NLGCP-generated multi-GNSS RTCM 3.2 corrections to at least one commercial multi-GNSS rover receiver (e.g., u-blox ZED-F9P, Septentrio mosaic-X5, or Trimble/Leica survey-grade receiver) mounted on a surveyed geodetic pillar/rooftop with independently verified `IGS20` coordinates.
   - Verify hardware RTCM frame acceptance, antenna phase-centre offset/variation (`1006`/`1008`/`1033`) handling, and time-to-first-fix (TTFF) / re-convergence after controlled outages.
3. **Real-Time WAN Streaming Performance & Field Positioning Uncertainty:**
   - Measure authentic WAN/cellular latency (`p50/p95/p99`), jitter, packet loss, reconnection recovery, and age-of-correction degradation under realistic Nigerian network conditions.
   - Quantify empirical field horizontal/vertical RMS, 95th-percentile error, expected-epoch FIX availability, and false-fix escape rate across static and dynamic rover trajectories with formal uncertainty budgets.

**Track B Explicit Prohibition:**
- **Zero Track B activities** may be executed, simulated as live, or claimed as complete while `BLOCKED_EXTERNAL_ACCESS`, `BLOCKED_HARDWARE_ACCESS`, or non-loopback blocking security findings (`SEC-01`–`SEC-07`, `SEC-09`, `SEC-10`) remain open.

---

## 3. Evidence & Maturity Classification Standard (Mandatory Across Phase 14F)

To prevent ambiguity between software milestones and field validation, every Phase 14F capability, deliverable, and claim MUST be labelled using the following seven-tier maturity taxonomy:

| Maturity Tier | Precise Definition | Examples from Phase 14E Baseline |
|---|---|---|
| **Implemented** | Source code exists on a tracked branch with schema/interface definitions | RTCM `1124` (BeiDou) type declaration; optional `1230` encoder |
| **Unit-tested** | Verified by automated unit/integration tests using synthetic or fixture inputs | `FalseFixGuard` ROTI/PDOP rejection thresholds; RTCM `1230` encoder round-trip; `1005` fallback |
| **Tested using historical data** | Executed end-to-end against archived real GNSS observations on local infrastructure | `56` full-24h `2011`/`2024` `rnx2rtkp` runs; `2,880`-epoch `1006/1020/1074/1084/1094` streams; `127.0.0.1` loopback NTRIP |
| **Independently audited** | Independently re-verified from raw persisted artifacts with reconciliation records | Phase 14E Closure Audit (`phase14e-independent-closure-audit/`, `0` `.pos` discrepancies, `184/184` reconciled) |
| **Planned** | Scoped and gated in Phase 14F planning documents; no implementation started | Track A modern RTKLIB parallel benchmark (`ADR-013` candidate); `<50 km` RINEX 3.04 archive study |
| **Blocked** | Cannot execute due to unresolved external, hardware, or security prerequisites | Non-loopback NTRIP (`SEC-01`–`SEC-07`/`09`/`10`), Live Nigerian CORS (`BLOCKED_EXTERNAL_ACCESS`), Physical rover (`BLOCKED_HARDWARE_ACCESS`) |
| **Physically validated** | Empirically verified on live physical GNSS hardware over real RF/network paths | **None to date** *(no NLGCP component has reached this tier)* |

---

## 4. Explicit Out-of-Scope & Prohibited Claims

Phase 14F planning and Track A execution do **NOT** include and must **NEVER** claim:
- Production or commercial RTK correction service operation (`OPERATIONAL_APPROVED = FORBIDDEN`).
- Network-RTK (NRTK) / Virtual Reference Station (VRS) operational deployment (Phase 14E/14F focus on single-base multi-GNSS validation and rover integration; VRS remains governed by `ADR-012` and separate network-modelling gates).
- Silent modification of `data/raw/` or `${NLGCP_DATA_ROOT}` immutable archives (`ADR-009`).
- Silent replacement of pinned `RTKLIB v2.4.2-p13` (`ADR-002`) without an approved superseding/parallel ADR.
- Substitution of synthetic observations or loopback latency measurements for real Nigerian CORS archives or WAN field telemetry.

---

## 5. Planned Deliverables Index (Phase 14F Planning Suite)

| Document | Path | Governance Role |
|---|---|---|
| Scope & Objectives | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_scope_and_objectives.md` | Track A vs Track B boundary & maturity taxonomy |
| Architecture Decision Requirements | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_architecture_decision_requirements.md` | Mandatory prerequisites for secondary modern RTKLIB ADR |
| Nigerian Dataset Requirements | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_nigerian_dataset_requirements.md` | Qualification criteria for `<50 km` RINEX 3.04 Nigerian archive |
| Security & Access Dependencies | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_security_and_access_dependencies.md` | Full mapping of `SEC-01`–`SEC-14`, external & hardware blockers |
| Experimental Protocol Draft | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_experimental_protocol_draft.md` | Draft (unexecuted) Track A & Track B experimental design |
| Readiness & Gate Review | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_readiness_and_gate_review.md` | Readiness matrix & 5 mandatory Phase 14F entry gates |
