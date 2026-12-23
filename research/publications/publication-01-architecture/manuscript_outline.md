# Publication 1: Detailed Academic Manuscript Outline

**Working Title:** *"Design and Development of a Locally Adaptable GNSS Correction Platform for Network RTK Services in Nigeria."*  
**Document Role:** Manuscript planning blueprint (NOT the full manuscript).  
**Target Venue Profile (Subject to Author Selection):** *Survey Review*, *Journal of Spatial Science*, *Computers & Geosciences*, or *IEEE Access* (systems architecture / geospatial engineering track).

---

## Research Questions Addressed by Publication 1

- **RQ1.1 (Infrastructure Adaptation):** What architectural requirements and constraints govern a Network RTK correction platform operating within Nigeria's sparse CORS geometry (`105–1,029 km`), equatorial ionospheric regime, and multi-provider institutional landscape?
- **RQ1.2 (Integrity-First Architecture):** How can a multi-plane software architecture enforce fail-closed GNSS integrity (`ADR-011`), hybrid VRS/single-base fallback (`ADR-012`), and strict separation between web control and real-time correction delivery (`ADR-007`) across application, database, and UI boundaries?
- **RQ1.3 (Reproducible GNSS Engineering):** How can unmodified open-source scientific GNSS engines (`RTKLIB`, `PRIDE PPP-AR`, `gLAB`) be integrated with modular quality control, atmospheric modelling, VRS synthesis, RTCM encoding, and loopback NTRIP delivery while maintaining cryptographic provenance and transparent maturity gating?
- **RQ1.4 (Engineering Trade-offs & Readiness Gaps):** Which subsystems have achieved laboratory/offline verification, which remain partially implemented, experimental, or blocked, and what concrete security and infrastructure gates govern progression toward a Nigerian field pilot?

---

## Proposed Manuscript Section-by-Section Plan

### Section 1: Introduction & Motivation
- **Intended Technical Discussion:** Gap between national geodetic reference networks (NIGNET) and operational centimetre-level RTK services in developing equatorial regions; why copying dense temperate-latitude monolithic NRTK architectures fails under `>100 km` station spacing, equatorial scintillation (`ROTI`), Harmattan wet-troposphere gradients, and unreliable/fragmented CORS access; statement of research questions and distinct architectural scope (explicitly differentiating this paper from the companion experimental evaluation in Publication 2).
- **Evidence Needed:** Nigerian spacing statistics (`105.6–1,029.0 km` in 2024; `188.1–1,218.7 km` in 2011), atmospheric regime context (`12.6 cm` ZWD contrast; `5×–6×` ROTI surge), source fragmentation audit (B-09).
- **Relevant Source Files:** `docs/technical-baseline/v1.0/docs/{01,04,05}-*.md`, `docs/research/southern-nigeria-data-audit.md`, `docs/research/b09_live_cors_integration_assessment.md`.
- **Proposed Figures/Tables:** Fig. 1.1 (Conceptual Nigerian CORS spacing vs. local service-cell model — or merged into Fig. 1).
- **References Required:** `VREF-01`, `VREF-08`, `VREF-09`, `RVREF-03`, `RVREF-04`, plus missing Priority Area 6 & 12 references (developing-region CORS/NRTK).

### Section 2: Related Work & Developing-Region GNSS Correction Platforms
- **Intended Technical Discussion:** Comparative review of RTK/NRTK architectures (Single-Base OSR, VRS, FKP, MAC, SSR/PPP-RTK), open-source and institutional software ecosystems (RTKLIB, BKG BNC, PRIDE PPP-AR, gLAB, SNIP), and architectural challenges documented in low-latitude/developing-region CORS deployments.
- **Evidence Needed:** Structured literature synthesis (currently incomplete in repo; requires executing literature review across Priority Areas 3, 6, 8, 11, 12).
- **Relevant Source Files:** `docs/technical-baseline/v1.0/STANDARDS_AND_SOURCES.md`, `docs/research/phase15-empirical-research-design/phase15_publication_strategy.md`.
- **Proposed Tables:** Table 1 (Comparative taxonomy of GNSS correction architectures and open-source platforms, showing NLGCP's design position).
- **References Required:** `VREF-01..06`, `VREF-15..18`, `RVREF-01`, `RVREF-02`, `RVREF-08`, `RVREF-09`, `RVREF-14`, `RVREF-23`, plus Priority Area 12 citations.

### Section 3: Requirements Analysis & Design Methodology
- **Intended Technical Discussion:** Formal Baseline v1.0 specification (`DOMAIN-REQ-NNN`), "pilot-derived" threshold rule preventing premature hard-coding of unvalidated Nigerian parameters, source-admission criteria (`Doc 04`: 9 areas, Suitability Classes A–D), regional service-cell design (`Doc 05`), and the 7-tier validation maturity hierarchy separating compilation/unit tests from empirical and operational readiness.
- **Evidence Needed:** Baseline requirement taxonomy, 12 accepted ADRs (`ADR-001`–`ADR-012`), 5 post-baseline decisions, and planned `ADR-013`.
- **Relevant Source Files:** `docs/technical-baseline/v1.0/docs/{02,03,04,05,09}-*.md`, `docs/technical-baseline/v1.0/adr/ADR-*.md`, `docs/project/TECHNICAL_DECISION_REGISTER.md`, `docs/research/VALIDATION_REGISTER.md`.
- **Proposed Tables:** Table 2 (Summary of NLGCP Architecture Decision Records `ADR-001`–`ADR-012` and alignment status).
- **Limitations to State:** 8 undocumented/divergent implementation rationales flagged `REQUIRES AUTHOR CONFIRMATION` (`CONF-01`–`CONF-08`) must be resolved with authors prior to finalizing Section 3/Section 8.

### Section 4: Overall System Architecture & Four-Plane Separation
- **Intended Technical Discussion:** Four-plane architecture (Immutable Data & Provenance Plane; Offline Scientific Research & Validation Plane; Correction Ingestion, Encoding & Loopback Distribution Plane; Read-Only Control & Monitoring Plane); `ADR-007` control-plane isolation invariant; component interactions via `nlgcp.events.v1` `EventEnvelope` and `BoundedEventBus` / NATS JetStream; explicit architectural boundaries (`services/nrtk-engine` C++ stub and `services/station-monitor` stub disclosed honestly).
- **Evidence Needed:** Verified module maps, Docker Compose topology (`compose.yml`), `NLGCP-E2E-01` architectural integration verification.
- **Relevant Source Files:** `docs/project/SYSTEM_ARCHITECTURE.md`, `compose.yml`, `services/correction-service/src/nlgcp_correction_service/{events,decision_bridge}.py`, `services/gnss-ingestor/`, `services/nrtk-engine/`, `apps/api/`, `apps/web/`.
- **Proposed Figures:** **Fig. 1 (Mandatory):** *NLGCP Four-Plane System Architecture & Component Interaction Diagram* (explicitly colour-coded by Implemented/Tested, Offline Research Validated, Partial/Stub, and Blocked/Planned).

### Section 5: GNSS Processing Pipeline, Local Adaptability & Correction Generation Architecture
- **Intended Technical Discussion:**
  - *5.1 Data Ingestion & Preprocessing:* Offline RINEX 2.11 / Hatanaka `*.24D.Z` (`CRX2RNX`) + broadcast/precise nav handling; Go `gnss-ingestor` & Python Stage A recorded RTCM ingestion; native RINEX 3.04 planned.
  - *5.2 Quality Control:* Phase 4 offline QC engine (`qc-profiles-v1.0.json`, 3 profiles, silent `RUST` `L2=0%` catch, provisional threshold caveats, absent live streaming QC).
  - *5.3 Single-Base RTK, Network IAR & VRS Tiers:* Pinned `RTKLIB v2.4.2-p13` (`ADR-002`) + `PRIDE PPP-AR 3.2.8` (`ADR-003`), non-destructive derived band-6/7/8 staging for upstream `rinex.c:730`, offline 2-ZWD Network IAR & blind `FalseFixGuard`, strict architectural separation of operational `VRS_GEOMETRY_ONLY` (`pipeline.py`) vs. experimental `experimental_vrs.py` and `fixed_vrs.py` (`nlgcp-fixed-vrs-v1.0`), and explicit non-implementation of FKP/MAC.
  - *5.4 Atmospheric Modelling & Hybrid Decision Engine:* Phase 6 + B-05 strictly causal filters vs. operational `BEST = ZERO`; Phase 8 deterministic hybrid routing (`ADR-012`) and B-08 runtime bridge enforcing `AUTO -> SINGLE_BASE` and `VRS_ONLY -> BLOCKED`.
  - *5.5 Multi-GNSS RTCM 3.2 & Loopback NTRIP Architecture:* `MessageFamilyRegistry` (`1005/06/07/08/20/33/74/84/94/1230/4095`; `1124` declared only), clean-room `spec_decoder.py`, `LocalNtripCaster`/`LocalNtripClient` loopback isolation (`NLGCP_TEST` vs. `NLGCP_VRS_EXP`), `str2str`/`rtkrcv` interfaces.
- **Evidence Needed:** Implementation status matrix, brief pointer metrics justifying architectural gates (deferring full quantitative evaluation to Publication 2).
- **Relevant Source Files:** `research/{gnss_qc,single_base_rtk,network_rtk,atmospheric_spatial_model,vrs_generator,hybrid_decision_engine,rtcm_generation,rtcm_replay,ntrip_ingestion}/`, `services/correction-service/`.
- **Proposed Figures/Tables:** **Fig. 2 (Mandatory):** *NLGCP End-to-End GNSS Data Ingestion, Processing, Hybrid Decision, RTCM Encoding, and Loopback NTRIP Pipeline*; **Table 3:** *GNSS & Platform Component Implementation Status Matrix* (Fully implemented / Partially implemented / Experimental / Conceptual / Planned / Not implemented).

### Section 6: Data Architecture, Control Plane, Frontend & Reproducibility Framework
- **Intended Technical Discussion:**
  - *6.1 Database & Geodetic Metadata:* PostgreSQL/PostGIS `17-3.5`, 12 explicit domain tables across 4 Alembic revisions (`9c4a7e2f1b08`), 13 SQL `CHECK` constraints enforcing `operational_approved = false` and coordinate/interval validity, honest disclosure that PostGIS spatial columns are not yet migrated (`Numeric` coords) and API reads CSVs.
  - *6.2 Control-Plane API & Dual Frontend Separation:* FastAPI `15` read-only GET routes (`POST -> 405`), `AppChrome.tsx` isolation of Mission Control 2.0 (8 read-only routes, 7 permanent safety labels, static SVG map) from CP-01 Customer Portal (11 static demo routes, zero backend/auth/billing).
  - *6.3 Reproducibility & Research Archive (B-00):* Immutable vault (`ADR-009`), 6 JSON Schemas (`research/archive/schema/`), read-only `nlgcp archive verify --verify-nested`, SHA-256 binary/dataset/output verification, and authentic-vs-synthetic data separation.
- **Relevant Source Files:** `database/alembic/versions/*.py`, `apps/api/src/nlgcp_api/v1_router.py`, `apps/web/`, `research/research_archive/`, `research/archive/`.
- **Proposed Figures/Tables:** **Fig. 3:** *Data Provenance, PostgreSQL Control-Plane Schema & B-00 Reproducibility Architecture*; **Table 4:** *Database Safety Invariants & Read-Only Control-Plane Endpoint Summary*.

### Section 7: Security Architecture, Implementation Maturity & Deployment Considerations
- **Intended Technical Discussion:** Loopback laboratory security controls (`SEC-14 = VERIFIED_LAB_CONTROL`: `127.0.0.1` binding, constant-time `hmac.compare_digest`, secret redaction, non-root containers, read-only mounts, SQL `CHECK` blocks); transparent audit of `SEC-01`–`SEC-13` remaining formally `OPEN` (reconciling B-08 lab code fixes on `SEC-03/04/05/07/09/11` vs. unaddressed TLS `SEC-01`, API auth/RBAC `SEC-02`, Compose secrets `SEC-06`, containerization `SEC-10`); monitoring gaps (absent Prometheus/Grafana/Redis/`station-monitor`); local Compose vs. future split-plane cloud pilot feasibility (`ADR-010`, strictly gated on Phase 15 security closure).
- **Relevant Source Files:** `research/archive/validation/security_findings_register.json`, `docs/operations/{SECURITY,DEPLOYMENT,FIELD_VALIDATION}_STATUS.md`, `docs/research/supervisor_meeting_2026/deployment_cost_estimate.md`.
- **Proposed Tables:** **Table 5:** *Security Control Posture & Non-Loopback Deployment Readiness Gate Matrix (`SEC-01`–`SEC-14` & Gates 1–5)*.

### Section 8: Engineering Trade-offs, Limitations & Future Architecture Roadmap
- **Intended Technical Discussion:** Key trade-offs encountered during development (pinning unmodified `RTKLIB v2.4.2-p13` vs. `MAXPRNGAL=30`/PAR/`rinex.c:730` limits; custom Python lab RTCM/NTRIP vs. production C/C++ casters; fail-closed integrity vs. nominal VRS availability at `200–520 km`; offline CSV/in-process bus vs. full DB/NATS wiring); explicit roadmap covering **Phase 14F** (`PLANNED / NOT STARTED`, `ADR-013`), **Phase 15** (security hardening & observability), and **Phase 16** (live Nigerian CORS onboarding & physical rover field validation).
- **Relevant Source Files:** `docs/research/phase14f-rover-integration-and-positioning-validation/`, `docs/reports/appendices/Appendix_D_Outstanding_Limitations_Register.md`.

### Section 9: Conclusion
- **Intended Technical Discussion:** Concise synthesis of what NLGCP's architecture achieves today as a reproducible, fail-closed, locally adaptable laboratory GNSS platform, what remains unverified, and how the architecture provides a rigorous blueprint for developing-region NRTK infrastructure.
