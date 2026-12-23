# NLGCP Dual-Publication Research Context

**Project:** Nigeria Localised GNSS Correction Platform (NLGCP)  
**Audit Date:** 2026-12-08  
**Authoritative Branch & HEAD:** `phase14/multignss-realtime-ntrip-validation` @ `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`  
**Phase 14E Formal Closure Decision:** `CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS` (`d1eef15c6ef72e53a0de532605abb1d30241434d`, `734589959e499201d4aa8b99362cee536bd66908`)  
**Phase 14F Status:** `PLANNED / NOT STARTED`  
**Operational Approval State:** `OPERATIONAL_APPROVED = FORBIDDEN`

---

## 1. Purpose of This Evidence Extraction

This directory (`research/publications/`) establishes the strictly evidence-driven research foundation for **two independent, non-overlapping academic manuscripts** derived from actual engineering implementation, technical baseline documentation, and audited experimental artefacts in the NLGCP repository:

1. **Publication 1 (Architecture & Development):** *"Design and Development of a Locally Adaptable GNSS Correction Platform for Network RTK Services in Nigeria."*
2. **Publication 2 (Experimental Evaluation):** *"Experimental Evaluation of Multi-GNSS Correction Processing and RTCM-Based Positioning Workflows for a Nigerian GNSS Correction Platform."*

Every quantitative result, architectural status, engineering rationale, and proposed scientific claim across this directory is traced to verified repository files, code modules, schemas, ADRs, or signed closure records. Unmeasured quantities are explicitly recorded as `NOT MEASURED`, unverified external data or unavailable archives are declared unavailable, and undocumented historical engineering rationales are flagged `REQUIRES AUTHOR CONFIRMATION`.

---

## 2. Problem Context & Nigerian GNSS Infrastructure Constraints

Drawing directly from the authoritative technical baseline ([01-product-and-system-vision.md](../../../docs/technical-baseline/v1.0/docs/01-product-and-system-vision.md), [04-nignet-and-data-source-assessment.md](../../../docs/technical-baseline/v1.0/docs/04-nignet-and-data-source-assessment.md), [05-cors-network-and-local-service-cell-design.md](../../../docs/technical-baseline/v1.0/docs/05-cors-network-and-local-service-cell-design.md)) and empirical repository audits ([southern-nigeria-data-audit.md](../../../docs/research/southern-nigeria-data-audit.md), [b09_live_cors_integration_assessment.md](../../../docs/research/b09_live_cors_integration_assessment.md), [phase6_spatial_validation_report.md](../../../docs/research/phase6_spatial_validation_report.md)):

1. **Sparse Geodetic Backbone vs. Operational RTK Density:** Nigeria's national geodetic network (NIGNET, operated by the Office of the Surveyor General of the Federation, OSGoF) was established as a continental/national geodetic reference backbone rather than a dense operational RTK service. Observed inter-station spacings in verified NLGCP archives span **`105.553 km` to `1,029.034 km`** (2024 DOY 026 4-station perimeter hull: `181,177.5 km²`, zero interior stations) and **`188.10 km` to `1,218.71 km`** (2011 9-station network: `607,707–623,401 km²`, 4 interior stations). These distances exceed conventional `<30–50 km` single-base RTK limits.
2. **Equatorial / Low-Latitude Atmospheric Regime:** Nigeria lies within the Equatorial Ionization Anomaly (EIA) crest and trough region (`~4.8°N–12.5°N`), exhibiting severe post-sunset ionospheric irregularities (`5×–6×` ROTI surge during `19–23 UTC`, up to `19.71%` of epochs `>0.5 TECU/min` at `ULAG` and peak `3.0693 TECU/min` in 2011; `1.20%–3.30%` disturbed epochs on 2011-12-05 and 2024-01-26) alongside strong north-south dry-Harmattan versus humid-coastal wet tropospheric gradients (`12.57–12.6 cm` ZWD contrast between coastal `EKAK00NGA` `0.229 m` and arid `MGBO00NGA` `0.103 m`).
3. **Fragmented Source Access & Metadata Provenance:** Live Nigerian CORS streams (`NIGNET_OSGOF`, `SOGPOS_SACREDION`, `CORSLOCATE_NG`) require formal institutional agreements or commercial subscriptions (`BLOCKED_EXTERNAL_ACCESS`). Archived RINEX headers contain approximate coordinates deviating by `0.77–5.87 m` (2011) and `5.22 m` (`PHRI00NGA`, 2024) from independently verified `PRIDE PPP-AR` coordinates, plus silent hardware faults (e.g., Dec 2011 `RUST` `L2=0%/P2=0%` dual-frequency outage; 2024 `EKAK00NGA` L1-only GLONASS slots `R06/R10/R23`; `0%` BeiDou observations in inspected archives).
4. **Fail-Closed Integrity Requirement:** Under sparse equatorial baselines, uncorrected standard RTK (`brdc+saas`) produces sporadic wrong-integer `Q=1` false fixes with `1.30–10.16 m` errors. NLGCP therefore enforces **integrity before availability** (`ADR-011`): rejecting unvalidated corrections or degrading to single-base/no-correction (`ADR-012`) rather than streaming misleading "green" RTK states.

---

## 3. Programme Evolution & Verified Project Posture (As of 2026-12-08)

The platform progressed across structured phases from Phase 0–1 (technical baseline, 12 ADRs, engineering foundation) through Phase 2–8 (station registry, single-base RTK, GNSS QC, offline NRTK, atmospheric modelling & `geometry-v3` hardening, VRS synthesis, hybrid decision engine), Phases 9–12 (RTCM replay, live CORS ingestion scaffold, bit-level RTCM 3.2 encoders, loopback NTRIP v2/v1 caster/client), Research Sprints B-00 through B-09 and Integer-Preserving Fixed-VRS (`583/583` zero N1 triangle closures), `NLGCP-E2E-01` integrated stack validation, Phase 13 (Mission Control 2.0 read-only Ops Centre + CP-01 Customer Portal static prototype), and Phases 14B–14E (historical replay runtime, raw RINEX-to-RTCM processing integration, Phase 14D generated-RTCM positioning parity + audit, and Phase 14E 56-run multi-GNSS + loopback `str2str`/`rtkrcv` + ROTI/DOP validation + independent closure audit).

### Mandatory Governance Boundaries (Non-Negotiable Across Both Publications)

| Governance Dimension | Verified Repository State | Authoritative Source |
|---|---|---|
| Operational Service Approval | **`OPERATIONAL_APPROVED = FORBIDDEN`** (enforced in code, API, events, PostgreSQL `CHECK` constraints, UI) | `PROJECT_STATUS.md`, `9c4a7e2f1b08_*.py`, `v1_router.py` |
| Phase 14E Closure Status | **`CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`** (original `d1eef15` report & `440c40afae9f…` JSON unmodified) | `docs/research/phase14e-independent-closure-audit/phase14e_formal_closure_record.md` |
| Phase 14F Status | **`PLANNED / NOT STARTED`** (Track A `READY WITH CONDITIONS`; Track B `BLOCKED`) | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_readiness_and_gate_review.md` |
| Operational Atmospheric Default | **`BEST = ZERO`** (research causal/interior filters validated offline, not promoted operationally) | `docs/phase6-7-scientific-validation.md`, `v1_router.py` |
| Operational VRS Mode | **`VRS_GEOMETRY_ONLY` / BLOCKED** (research `nlgcp-fixed-vrs-v1.0` validated offline only) | `research/vrs_generator/PILOT_EVIDENCE.json`, `v1_router.py` |
| Network Boundary | **`127.0.0.1` Loopback Only** (`WAN = NOT_MEASURED_LOOPBACK_ONLY`) | `services/correction-service/.../config.py`, `realtime_streaming.py` |
| External CORS Access | **`BLOCKED_EXTERNAL_ACCESS`** (zero live Nigerian CORS streams ingested) | `docs/research/b09_live_cors_integration_assessment.md` |
| Physical Rover Hardware | **`BLOCKED_HARDWARE_ACCESS`** (zero commercial receiver HIL or ISO 17123-8 field tests) | `docs/operations/FIELD_VALIDATION_STATUS.md` |
| Security Register | **`SEC-01`–`SEC-13` formally `OPEN`** in machine-readable register (`SEC-14 = VERIFIED_LAB_CONTROL`); B-08 lab code mitigations on `SEC-03/04/05/07/09/11` await Phase 15 audit | `research/archive/validation/security_findings_register.json`, `docs/operations/SECURITY_STATUS.md` |

---

## 4. Relationship to Prior Internal Publication Planning

An earlier internal Phase 15 planning document ([phase15_publication_strategy.md](../../../docs/research/phase15-empirical-research-design/phase15_publication_strategy.md), audited against Phase 14D commit `27fb3b7`) envisioned a 4-paper roadmap (`PUB-1` Literature Review, `PUB-2` Core Empirical, `PUB-3` Conditional Multi-GNSS/Resilience Systems, `PUB-4` Prospective Field Validation). Following the formal closure of **Phase 14E** (multi-GNSS RTCM/positioning and loopback `str2str`/`rtkrcv`) and **Workstream A** (the 17-chapter technical development report), the present dual-publication extraction restructures the immediate publishable research into **two clearly bounded papers** — **Publication 1 (System Architecture & Engineering Methodology)** and **Publication 2 (Experimental Multi-GNSS & RTCM/NTRIP Workflow Evaluation)** — while preserving strict anti-salami-slicing boundaries (detailed in [publication_boundaries.md](publication_boundaries.md)) and transparently cataloging what additional evidence (e.g., Phase 14F Track A/Gate 2 `<50 km` RINEX 3.04 datasets, multi-season 2024 `PRIDE PPP-AR` expansion, Phase 15 security remediation, and Phase 16 physical rover testing) is required before journal submission.
