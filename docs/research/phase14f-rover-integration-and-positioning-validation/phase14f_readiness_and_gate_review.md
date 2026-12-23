# NLGCP Phase 14F — Readiness Matrix and Mandatory Entry Gate Review

**Document Status:** `PLANNED / NOT STARTED` *(Readiness & Gate Governance Specification — NOT Implementation Authorisation)*  
**Parent Closure Record:** `docs/research/phase14e-independent-closure-audit/phase14e_formal_closure_record.md` (`B. ACCEPTED WITH DOCUMENTED LIMITATIONS`)  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Phase 14F Readiness Matrix

Each Phase 14F workstream is classified strictly as **`Ready`**, **`Ready with conditions`**, **`Blocked`**, or **`Forbidden`** based on independently audited Phase 14E evidence (`phase14e_phase14f_readiness.md`, `security_findings_register.json`, and `phase14e_formal_closure_record.md`):

| Workstream / Activity | Track | Readiness Classification | Blocking Dependencies / Conditions |
|---|---|---|---|
| **Phase 14E archival regression & loopback software-rover harness refinement** *(e.g., `reused_from_prior_run` provenance, persisting short/medium/push `.rtcm3` captures)* | Track A | **Ready** *(upon explicit Phase 14F start authorisation)* | Strictly offline / `127.0.0.1` loopback; preserves `v2.4.2-p13` baseline and `SEC-14` invariants |
| **Controlled archived-data ROTI/PDOP `FalseFixGuard` empirical trigger evaluation** | Track A | **Ready with conditions** | Requires pre-registered protocol (`Gate 1`) and disturbed-epoch / controlled-mask archive selection; must remain strictly blind |
| **Secondary modern RTKLIB parallel benchmark (`demo5` / `v2.4.3-b34`) on existing `2011`/`2024` archives** | Track A | **Ready with conditions** | **Requires Gate 1:** formal approval of proposed `ADR-013` mandating parallel execution alongside pinned `v2.4.2-p13` (`ADR-002`) |
| **Short-baseline (`<50 km`) Nigerian multi-GNSS RINEX 3.04 & authentic RTCM `1230`/`1124` evaluation** | Track A | **Ready with conditions** *(dataset pending)* | **Requires Gate 1 + Gate 2:** acquisition, SHA-256 archival (`ADR-009`), and PRIDE PPP-AR `IGS20` verification (`ADR-003`) of a genuine `<50 km` Nigerian RINEX 3.04 baseline |
| **Non-loopback NTRIP caster/client testing (LAN/WAN) & authenticated API exposure** | Track B | **Blocked** | **Blocked by Gate 3:** `9` non-loopback-blocking findings (`SEC-01`–`07`, `09`, `10`) remain `OPEN` in `security_findings_register.json` |
| **Live Nigerian CORS / NIGNET ingestion & live wall-clock `rtkrcv` validation** | Track B | **Blocked** | **Blocked by Gate 3 + Gate 4:** non-loopback security findings `OPEN` + `BLOCKED_EXTERNAL_ACCESS` (no authorised live CORS credentials/connectivity) |
| **Physical multi-GNSS rover integration, WAN latency profiling & real-time field positioning** | Track B | **Blocked** | **Blocked by Gate 3 + Gate 4:** non-loopback security findings `OPEN` + `BLOCKED_HARDWARE_ACCESS` (no physical rover/surveyed pillar) + `BLOCKED_EXTERNAL_ACCESS` |
| **Operational RTK / commercial correction service deployment** | Operational | **Forbidden** | **Locked by Gate 5:** **`OPERATIONAL_APPROVED = FORBIDDEN`** across the entire repository |

---

## 2. Five Mandatory Entry Gates for Phase 14F

No Phase 14F activity may commence until its governing gate(s) have produced the required verifiable evidence and received explicit human/supervisor sign-off.

### Gate 1 — Research & Architecture Readiness *(Governs All Track A Activities)*

- **Scope Unlocked Upon Passing:** Isolated Track A branch creation, software-rover provenance enhancements, controlled archived ROTI/PDOP guard tests, and parallel modern RTKLIB benchmarking on existing verified Nigerian archives (`105.6 km`, `235.6 km`, `487.6 km`).
- **Mandatory Prerequisites:**
  1. Phase 14E formal closure (`ACCEPTED WITH DOCUMENTED LIMITATIONS`) recorded and acknowledged *(DONE: `phase14e_formal_closure_record.md`)*.
  2. Proposed **Secondary Modern RTKLIB Engine ADR (`ADR-013`)** drafted against all eight requirements (`R1`–`R8`) in `phase14f_architecture_decision_requirements.md`, explicitly preserving pinned `RTKLIB v2.4.2-p13` (`ADR-002`) in parallel.
  3. Experimental protocol (`phase14f_experimental_protocol_draft.md`) finalized and pre-registered with locked `FalseFixGuard` parameters and `reused_from_prior_run` / `source_wall_s` timing provenance schema.
  4. Explicit written authorisation from project lead / supervisor to open a new isolated Phase 14F branch (preserving all Phase 14C/14D/14E commits untouched).
- **Required Verification Evidence:** Signed ADR document in `docs/technical-baseline/v1.0/adr/`, finalised protocol sign-off, clean Git baseline verification.
- **Current Gate 1 Status:** **`PENDING APPROVAL`** *(prerequisite 1 complete; prerequisites 2–3 drafted 2026-12-22 — `ADR-013` Proposed in `docs/technical-baseline/v1.0/adr/` with R1–R8 bound and the R2 candidate pin left as a recorded open amendment item, protocol finalised as `phase14f_experimental_protocol_v1.md`; prerequisite 4 supervisor sign-off still pending)*.

---

### Gate 2 — Dataset Readiness *(Governs Track A Short-Baseline `<50 km` & Authentic `1230`/`1124` Studies)*

- **Scope Unlocked Upon Passing:** Short-baseline (`<50 km`) Nigerian multi-GNSS positioning benchmarks, empirical RTCM `1230` (where authentic `GLONASS COD/PHS/BIS` headers exist), and empirical RTCM `1124` (where authentic BeiDou observations exist).
- **Mandatory Prerequisites:**
  1. Genuine Nigerian multi-GNSS archived baseline (`<50 km` preferred, native RINEX 3.04 preferred, dual/triple-frequency `G+R+E` and `C` where tracked) meeting `D1`–`D5` in `phase14f_nigerian_dataset_requirements.md`.
  2. Independent **PRIDE PPP-AR** (`ADR-003`) ground-truth coordinate verification in `IGS20` with documented repeatability/uncertainty and verified `ANTEX` + `DELTA H/E/N` metadata.
  3. Matching merged multi-GNSS broadcast (`BRDM`/`BRDC`) and IGS/MGEX precise auxiliary products archived read-only under `${NLGCP_DATA_ROOT}` (`ADR-009`).
  4. Passing `nlgcp archive verify --verify-nested` SHA-256 integrity audit with zero synthetic substitution.
- **Required Verification Evidence:** Updated archive manifest with SHA-256 digests, PRIDE PPP-AR coordinate verification report, station metadata/continuity inspection log.
- **Current Gate 2 Status:** **`NOT MET / PENDING ACQUISITION`** *(no `<50 km` Nigerian RINEX 3.04 archive registered yet)*.

---

### Gate 3 — Security Readiness *(Mandatory Prerequisite Before ANY Non-Loopback Network Activity or Track B)*

- **Scope Unlocked Upon Passing:** Controlled non-loopback staging/pilot networking (TLS-secured NTRIP caster/client, authenticated control-plane API, hardened Go ingestor and Compose services) — **still non-operational unless Gate 5 passes**.
- **Mandatory Prerequisites:**
  1. Formal remediation, automated security testing, and independent closure of **all 9 non-loopback-blocking findings** in `research/archive/validation/security_findings_register.json`:
     - Critical: **`SEC-01`** (TLS for NTRIP/HTTP auth; retire plaintext v1 `SOURCE` outside loopback), **`SEC-02`** (hashed/rotatable credentials, per-mountpoint ACLs, authenticated `/api/v1`).
     - High: **`SEC-03`** (pre-auth connection cap & per-IP rate limiting), **`SEC-04`** (`max_sources` & single-writer mountpoint lock), **`SEC-05`** (Go ingestor HTTP server timeouts), **`SEC-06`** (remove `CHANGE_ME` DB default; NATS/Redis auth + TLS).
     - Medium: **`SEC-07`** (cumulative monotonic header deadline), **`SEC-09`** (`repr=False` on secret dataclass fields), **`SEC-10`** (`correction-service` non-root container + CI container/secret scanning).
  2. Policy resolution and planned hardening for remaining medium/low findings (**`SEC-08`**, **`SEC-11`**, **`SEC-12`**, **`SEC-13`**) plus regression proof that **`SEC-14`** lab invariants remain intact.
  3. Updated `research/archive/validation/security_findings_register.json` backed by an independent Phase 15 security closure audit report.
- **Required Verification Evidence:** Passing Phase 15 security test suite, TLS/auth penetration/verification report, updated audited `security_findings_register.json`.
- **Current Gate 3 Status:** **`BLOCKED`** *(updated 2026-12-22: 9/14 `RESOLVED_VERIFIED` incl. SEC-11/13 in sprint S2; SEC-01/02/06/10 remain `OPEN` non-loopback blockers — Gate 3 still not passed)*.

---

### Gate 4 — Hardware & External Access Readiness *(Governs All Track B Live CORS & Physical Rover Experiments)*

- **Scope Unlocked Upon Passing (Together with Gate 3):** Authorised live Nigerian CORS ingestion, live wall-clock `rtkrcv`, WAN latency/jitter profiling, and physical multi-GNSS rover bench/field positioning validation.
- **Mandatory Prerequisites:**
  1. **Clear `BLOCKED_EXTERNAL_ACCESS`:** Written institutional authorisation and verified metadata (`IGS20` coordinates, antenna/radome, `DELTA H/E/N`) for live Nigerian CORS / NIGNET mountpoints, with credentials managed exclusively outside Git/plaintext logs.
  2. **Clear `BLOCKED_HARDWARE_ACCESS`:** Provisioned physical dual/triple-frequency multi-GNSS rover receiver + calibrated antenna, documented firmware version, and surveyed known-coordinate test pillar/rooftop verified in `IGS20`.
  3. Gate 3 passed (zero open non-loopback security blockers).
- **Required Verification Evidence:** Signed CORS access authorisation record, hardware inventory & firmware/ANTEX record, surveyed monument PRIDE PPP-AR report, pre-flight logging checklist.
- **Current Gate 4 Status:** **`BLOCKED`** *(`BLOCKED_EXTERNAL_ACCESS` and `BLOCKED_HARDWARE_ACCESS` both active)*.

---

### Gate 5 — Operational Approval *(Governs Any Production or Commercial Correction Service)*

- **Scope Unlocked Upon Passing:** Production / operational RTK correction service deployment.
- **Current Policy Setting:** **`OPERATIONAL_APPROVED = FORBIDDEN`**
- **Mandatory Prerequisites (Outside Phase 14F Scope):**
  1. Independent completion and scientific closure of both Track A and Track B (reaching **`Physically validated`** maturity tier across sustained multi-day field campaigns).
  2. Full closure of **all 13 security findings (`SEC-01`–`SEC-13`)**, external penetration test, incident-response runbooks, SLA/availability engineering, and regulatory/institutional licensing in Nigeria.
  3. Explicit formal executive/institutional release sign-off lifting `OPERATIONAL_APPROVED = FORBIDDEN`.
- **Current Gate 5 Status:** **`FORBIDDEN`** *(remains permanently locked throughout Phase 14F)*.

---

## 3. Gate-to-Track Summary Decision Table

| Gate | Governs | Current Status | Can Proceed Today? |
|---|---|---|---|
| **Gate 1:** Research & Architecture Readiness | Phase 14F Track A (existing archives & software rover) | `PENDING APPROVAL` (ADR-013 + sign-off needed) | **No — awaits Gate 1 sign-off** |
| **Gate 2:** Dataset Readiness (`<50 km` RINEX 3.04) | Phase 14F Track A (short-baseline & `1230`/`1124`) | `NOT MET` (dataset not yet acquired) | **No — awaits dataset & Gate 2** |
| **Gate 3:** Security Readiness (`SEC-01`–`SEC-13`) | Any non-loopback NTRIP/API & all Track B | `BLOCKED` (9 non-loopback blockers `OPEN`) | **No — strictly prohibited** |
| **Gate 4:** Hardware & External Access Readiness | Phase 14F Track B (live CORS & physical rover) | `BLOCKED` (`BLOCKED_EXTERNAL_ACCESS` + `BLOCKED_HARDWARE_ACCESS`) | **No — strictly blocked** |
| **Gate 5:** Operational Approval | Production / commercial RTK services | **`FORBIDDEN`** (`OPERATIONAL_APPROVED = FORBIDDEN`) | **No — explicitly forbidden** |
