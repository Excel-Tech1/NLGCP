# Publication 1: Figures and Tables Plan

**Rule:** Zero fabricated metrics. All existing diagrams under `docs/reports/diagrams/` are referenced as design precursors, while Publication 1 requires publication-grade vector figures (SVG/PDF, 300+ DPI) adhering strictly to colour-coded maturity legends. Missing or author-confirmation values use `[VALUE REQUIRED]` / `[AUTHOR CONFIRMATION REQUIRED]`.

---

## 1. Proposed Figures (Publication 1)

### Figure 1 (Mandatory): NLGCP Four-Plane System Architecture & Component Maturity Map
- **Purpose:** Visually establish `ADR-007` control-plane/correction-plane separation, `ADR-009` immutable archive isolation, and exact component maturity (solid = Implemented & Tested; hatched = Offline Research Validated; dashed = Partial/Stub; dotted red = Blocked/Planned).
- **Source Files:** `docs/project/SYSTEM_ARCHITECTURE.md`, `compose.yml`, `apps/{api,web}/`, `services/{correction-service,gnss-ingestor,nrtk-engine,station-monitor}/`, `database/alembic/versions/`, existing precursor `docs/reports/diagrams/fig01_overall_architecture.png`.
- **Key Elements (Mermaid Blueprint):**
```mermaid
flowchart TB
    subgraph P1["Plane 1: Immutable Data & Provenance (ADR-009)"]
        RAW["External Raw Vault ${NLGCP_DATA_ROOT}\n(Read-Only RINEX / Nav / Precise Products)"]
        ARCH["B-00 Research Archive\n(research/archive/ + 6 JSON Schemas +\nnlgcp archive verify CLI)"]
    end
    subgraph P2["Plane 2: Offline Scientific & GNSS Research (Python + Pinned Unmodified Tools)"]
        QC["Phase 4 QC (v1.0)\nProvisional Thresholds"]
        ENG["Pinned Engines (Unmodified)\nRTKLIB v2.4.2-p13 | PRIDE PPP-AR 3.2.8\ngLAB v6.0.0 | CRX2RNX 4.2.0"]
        NRTK["Offline Research Modules\nSingle-Base | Phase 5 NRTK | Phase 6/B-05 Atmo\n2-ZWD Network IAR | Fixed-VRS | FalseFixGuard"]
        DEC["Phase 8 Hybrid Decision Engine\n(ADR-011 / ADR-012: AUTO->SINGLE_BASE)"]
    end
    subgraph P3["Plane 3: Correction Ingestion, RTCM & Loopback Delivery (127.0.0.1 Only)"]
        ING["Go gnss-ingestor (NTRIP v2/v1)\n[Live External CORS: BLOCKED]"]
        RTCM["Phase 11/14E RTCM 3.2 Encoders\n1005/06/20/74/84/94 + spec_decoder"]
        CASTER["LocalNtripCaster (127.0.0.1)\n/NLGCP_TEST & /NLGCP_VRS_EXP\n[Public TLS/NTRIPS: BLOCKED SEC-01]"]
        STUBS["Phase 1 Stubs (Not Implemented)\nC++ nrtk-engine | station-monitor"]
    end
    subgraph P4["Plane 4: Read-Only Control & Monitoring Plane (ADR-007)"]
        DB["PostGIS 17-3.5 (12 Tables, 13 CHECKs)\n[0 Spatial Cols Yet; SEC-06 Open]"]
        BUS["BoundedEventBus (nlgcp.events.v1)\n[NATS 2.11 / Redis 8 Partially Wired]"]
        API["FastAPI Control Plane\n(15 Read-Only GET Routes; SEC-02 Open)"]
        UI["Next.js 16 Frontend (AppChrome)\nMission Control 2.0 (Ops) |\nCP-01 Customer Portal (Static Demo)"]
    end
    RAW --> QC --> NRTK --> DEC --> RTCM --> CASTER
    ENG -.-> NRTK
    ING -.-> BUS
    CASTER --> BUS --> API --> UI
    RAW -.-> ARCH
    DB -.-> API
```

### Figure 2 (Mandatory): End-to-End GNSS Observation Processing, Hybrid Decision & RTCM Delivery Pipeline
- **Purpose:** Show exact algorithmic dataflow from raw Nigerian RINEX 2.11 / `*.24D.Z` and broadcast/precise products through QC, derived band-6/7/8 staging, single-base/VRS branches, fail-closed integrity gating (`FalseFixGuard` & Phase 8), RTCM 3.2 framing, loopback NTRIP, and independent multi-decoder verification.
- **Source Files:** `services/correction-service/src/nlgcp_correction_service/{gnss_processing,multignss_rtcm,decision_bridge,realtime_streaming}.py`, `research/vrs_generator/src/nlgcp_vrs/{pipeline,fixed_vrs,network_iar}.py`, precursor `docs/reports/diagrams/fig03_processing_pipeline.png` and `fig06_rtcm_ntrip_delivery.png`.
- **Key Elements:** Explicit fail-closed exit branches (`RUST L2=0% -> REJECT`, exterior hull `PHRI00NGA -> BLOCKED_INVALID_GEOMETRY`, `VRS_ONLY -> NO_CORRECTION`, `OPERATIONAL_APPROVED -> FORBIDDEN`, `1124 BeiDou -> REJECT`).

### Figure 3: Local Service-Cell Design & Nigerian Verified Station Topology (`ADR-008`)
- **Purpose:** Geographic plot of the 13 verified Nigerian stations (`9` 2011 `IGS05/IGS08` + `4` 2024 `IGS20`) contrasting the 2011 enclosing convex hull (`607,707–623,401 km²`, 4 interior stations) against the 2024 4-station perimeter hull (`181,177.5 km²`, 0 interior stations) and illustrating why regional service-cell densification (`<50 km` target) is architecturally required.
- **Source Files:** `docs/research/b04_station_coordinate_catalogue.csv`, `docs/research/igs20_2024_station_coordinate_catalogue.csv`, `docs/technical-baseline/v1.0/docs/05-cors-network-and-local-service-cell-design.md`.

### Figure 4: B-00 Research Archive & Reproducibility Governance Workflow
- **Purpose:** Depict the 6 JSON Schema domains, SHA-256 verification chain (`nlgcp archive verify --verify-nested`), and hard boundary separating `AUTHENTIC` Nigerian evidence from `SYNTHETIC_TEST_ONLY` fixtures.
- **Source Files:** `docs/architecture/b00_research_archive_architecture.md`, `research/archive/schema/*.schema.json`, precursor `docs/reports/diagrams/fig08_experiment_validation_workflow.png`.

---

## 2. Proposed Tables (Publication 1)

| Table # | Title | Columns / Structure | Data Source & Missing-Value Placeholders |
|---|---|---|---|
| **Table 1** | Comparative Taxonomy of Open-Source & Institutional GNSS Correction Platforms vs. NLGCP | Platform (`RTKLIB`, `BKG BNC`, `SNIP`, `PRIDE PPP-AR`, `NLGCP`), Primary Role, Control/Data Separation, Fail-Closed Integrity Gates, Equatorial Local-Cell Support, Built-in Provenance Archive, Current Readiness | Repository baseline + systematic literature search (`[VALUE REQUIRED]` for external platform feature audit citations). |
| **Table 2** | NLGCP Architecture Decision Records (`ADR-001`–`ADR-012`) & Proposed `ADR-013` | ADR ID, Decision Summary, Documented Rationale, Compliance Status, Key Trade-Off | `engineering_decisions.md` (100% populated from repo; note 8 `CONF-01..08` items marked `[AUTHOR CONFIRMATION REQUIRED]`). |
| **Table 3** | NLGCP Master Implementation Status Matrix (GNSS & Platform Subsystems) | Subsystem, Implementation Status (6-level scale), Core Modules/Versions, Verified Scope, Explicit Gaps/Blockers | `implementation_status_matrix.md` (100% populated from code audit). |
| **Table 4** | Database Schema, SQL Integrity Constraints & Read-Only Control-Plane API Summary | Layer (`PostGIS 17-3.5`, `FastAPI`, `Mission Control 2.0`, `CP-01`), Implemented Artefacts (`12` domain tables, `13` SQL `CHECK`s, `15` GET endpoints, `8+11` routes), Wiring Gaps | `architecture_inventory.md`, `database/alembic/versions/*.py`, `v1_router.py`. |
| **Table 5** | Security Posture (`SEC-01`–`SEC-14`) & Five-Gate Operational Readiness Matrix | Gate / Finding Group, Severity, Lab Control Status, Non-Loopback Status, Required Phase 15 Remediation | `security_findings_register.json`, `docs/operations/SECURITY_STATUS.md`, `phase14f_readiness_and_gate_review.md`. |
| **Table 6** | Preliminary Infrastructure & Pilot Deployment Cost Boundaries *(Optional — confirm inclusion with authors)* | Deployment Tier (`Local Loopback`, `Tier 1 Single-Node Demo`, `Tier 2 Split-Plane Pilot`), Hosting Stack, Cloud Estimate (`~$13.50/mo`, `~$98–108/mo`), Non-Cloud Hardware/CORS/Cellular Items (`[QUOTATION REQUIRED]`), Blocking Security Gate | `docs/research/supervisor_meeting_2026/deployment_cost_estimate.md` (strictly retain `[QUOTATION REQUIRED]` for hardware/CORS/cellular). |
