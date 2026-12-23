# Appendix C: NLGCP Technical Evidence Register

**Parent Report:** [NLGCP Technical Development, System Architecture, Implementation and Validation Report](../NLGCP_Technical_Development_and_Implementation_Report_2026.md)  
**Reporting Date:** 7 December 2026  
**Active Branch & HEAD:** `phase14/multignss-realtime-ntrip-validation` @ `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`

---

## 1. Authoritative Git Lineage & Protected Historical Baselines

| Branch / Ref | Verified Commit SHA-1 | Role & Integrity Status |
|---|---|---|
| `phase14/multignss-realtime-ntrip-validation` (`HEAD`) | `a7330a2f3fda82c4bc15002a9380f3b9b89d974f` | Active branch; GitHub backup execution report (`docs/research/github_repository_audit/github_backup_execution_report.md`) |
| Phase 14E Closure & Phase 14F Planning Preservation | `734589959e499201d4aa8b99362cee536bd66908` | Preserved 41 closure/audit/planning docs (`phase14e-independent-closure-audit/`, `phase14e-multignss-realtime-validation/`, `phase14f-*/`, `phase15-*/`, `supervisor_meeting_2026/`) |
| Phase 14E Final Validation Report Commit | `d1eef15c6ef72e53a0de532605abb1d30241434d` | Original 22-section Phase 14E report + handoff updates (preserved unmodified) |
| Phase 14E Feature Implementation Commit | `ba2f3e8036be6c59ebc7fc8729753b4a81f439e0` | Multi-GNSS RTCM, loopback `str2str`/`rtkrcv`, ROTI/DOP, 56-run validation suite |
| `phase14d/scientific-closure-audit` (Protected) | `27fb3b787745efeec75c7d3140edf7da7f72be44` | Phase 14D independent closure audit (origin of Phase 14E; untouched) |
| `phase14/generated-rtcm-positioning-validation` (Protected) | `995087858ef3adec4892e28607987ff10ece8529` | Phase 14D end-to-end generated RTCM validation (feature `3e26499`; untouched) |
| `phase14/gnss-processing-integration` (Protected) | `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` | Phase 14C raw-to-RTCM processing & Ops Centre integration (untouched) |
| `phase14/historical-replay-runtime` (Protected) | `21c1bc9f411eebb020b6cff23967e41e3ca334b5` | Phase 14B historical RTCM replay & 2024 `IGS20` catalogue (untouched) |
| `integration/main-consolidation-pre-phase14` (Protected) | `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f` | Pre-Phase 14 consolidation baseline (untouched) |
| `main` (Protected) | `5b5217a0033191134effebe0027d4ee16f70de5f` | Protected base branch (untouched; synced with `origin/main`) |

---

## 2. Cryptographically Verified Software Binaries & Raw Archive Artifacts

| Evidence ID | Artifact / Binary | Exact Verified SHA-256 Digest | Location / Notes |
|---|---|---|---|
| `SW-01` | `RTKLIB v2.4.2-p13` `rnx2rtkp` (`71db0ffa…`) | `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` | `/home/excellence/.local/bin/rnx2rtkp` (unmodified) |
| `SW-02` | `RTKLIB v2.4.2-p13` `convbin` (`71db0ffa…`) | `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278` | `/home/excellence/.local/bin/convbin` (unmodified) |
| `SW-03` | `RTKLIB v2.4.2-p13` `str2str` (`71db0ffa…`) | `fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8` | `/home/excellence/RTKLIB/app/str2str/gcc/str2str` (unmodified) |
| `SW-04` | `RTKLIB v2.4.2-p13` `rtkrcv` (`71db0ffa…`) | `2b1f2e52a856538dfbc8b869a23e83808e345fb5e9d12332256e6968f97fe8d0` | `.../phase14e-multignss-realtime/bin/rtkrcv_build/gcc/rtkrcv` (isolated) |
| `SW-05` | `PRIDE PPP-AR 3.2.8` `pdp3` (`4907bfe5…`) | `9e526f55c5ac9b611cc3ba42ae3be7ac34f2f0f31dd32f8a08e9ca55b908ccb7` | `/home/excellence/.PRIDE_PPPAR_BIN/pdp3` (`178,876 B`) |
| `SW-06` | `ESA / gAGE-UPC gLAB 6.0.0` `gLAB_linux` | `ca530155b5f64d9b45e841a0be4ca424d92091f3712754b436fc07cb16931eb8` | `/opt/gLAB/gLAB_linux` (non-RTKLIB C decoder; `input.c` `16fd82ea…`) |
| `DATA-01` | `NIGNET2011.zip` (`NLGCP-DATA-2011-001`, `5.82 GiB`) | `8ccb004540c005a2e0df5d436cb6ee402a280116dc22d316fc98ae6d5ef44fcf` | `${NLGCP_DATA_ROOT}/incoming/southern-nignet/NIGNET2011.zip` (`3,018` files) |
| `DATA-02` | `BRDC00IGS_R_20240260000_01D_MN.rnx.gz` | `a64183872be90e6052bd2d8e6aed43b59b897abd81a5636a36911c24c1aa7b2b` | 2024 DOY 026 merged multi-GNSS broadcast ephemeris |
| `ART-14D-A` | Phase 14D `2011 CGGT` generated RTCM (`541,872 B`) | `e15a9bce…` *(prefix recorded in `EVIDENCE_INDEX.md`)* | `2,881` frames (`1005+1074`), byte-exact loopback |
| `ART-14D-B` | Phase 14D `2024 EKAK` generated RTCM (`530,190 B`) | `495c122f…` *(prefix recorded in `EVIDENCE_INDEX.md`)* | `2,881` frames (`1005+1074`), byte-exact loopback |
| `ART-14E-A` | Phase 14E `2011 ABUZ` RTCM (`958,450 B`) | `f30cb4c7…` *(prefix recorded in Phase 14E audit)* | `5,784` frames (`1006+1020+1074+1084`), `0` CRC fails |
| `ART-14E-B` | Phase 14E `2024 EKAK` RTCM (`1,214,247 B`) | `174dd006…` *(prefix recorded in Phase 14E audit)* | `8,662` frames (`1006+1020+1074+1084+1094`), `0` CRC fails |
| `ART-14E-SUM` | `phase14e_validation_summary.json` | `440c40afae9f…` *(prefix recorded across 4 closure docs; external vault unmounted in current sandbox)* | `${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e_validation_summary.json` (run `phase14e-20261204T054439Z-ad9d64`) |

---

## 3. Authoritative Documentation & Evidence Map

| Domain | Authoritative Repository Paths |
|---|---|
| **Governance & Handoff** | `AGENTS.md`, `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md`, `docs/project/{PROJECT_CHARTER,RESEARCH_OBJECTIVES,SYSTEM_ARCHITECTURE,TECHNICAL_DECISION_REGISTER}.md` |
| **Technical Baseline v1.0** | `docs/technical-baseline/v1.0/docs/01`–`24`, `adr/ADR-001`–`ADR-012`, `diagrams/01`–`06_*.png`, `STANDARDS_AND_SOURCES.md` |
| **Data & Coordinates** | `docs/research/{DATASET_CATALOGUE,b04_coordinate_verification_report,southern-nigeria-data-audit,southern-coordinate-provenance-navigation-recovery}.md`, `docs/research/{b04_station_coordinate_catalogue,b04_coordinate_uncertainty,igs20_2024_station_coordinate_catalogue}.csv`, `docs/thesis/scientific-expansion-2024-evidence.md` |
| **QC, NRTK, Atmosphere, VRS** | `research/gnss_qc/config/qc-profiles-v1.0.json`, `research/network_rtk/PILOT_EVIDENCE.md`, `docs/phase6-7-{equation-traceability,scientific-validation}.md`, `docs/research/{phase6_spatial_validation_report,phase7_vrs_validation_report,b02_offline_rover_positioning_benchmark,b03_network_iar_validation,b05_atmospheric_model_enhancement,integer_preserving_fixed_vrs_synthesis}.md`, `docs/phase8-hybrid-correction-decision-engine.md` |
| **RTCM, NTRIP & Backend** | `docs/phase9-recorded-rtcm-replay.md`, `docs/phase10-{live-cors-ntrip-ingestion,operational-hardening}.md`, `docs/phase11-correction-generation-scaffold.md`, `docs/sprints/14-day-beta-sprint/{09-day3-report,10-phase12-ntrip-implementation,11-day6-integration-assurance,12-day7-backend-architecture-audit,13-day7-backend-security-review,14-day7-beta-readiness-assessment}.md`, `docs/research/{b06_multignss_rtcm_expansion,b07_independent_protocol_validation,b08_backend_runtime_integration,b09_live_cors_integration_assessment,nlgcp_e2e_system_validation}.md` |
| **Frontend & Archive** | `docs/phase13/phase13_dashboard_{handover,implementation}.md`, `docs/customer-portal/cp01_customer_portal_handover.md`, `docs/architecture/b00_{research_archive_architecture,archive_data_model}.md`, `docs/sprints/b00-research-archive/10-b00-archive-completeness-report.md`, `research/archive/` |
| **Phase 14D & 14E Closure** | `docs/research/phase14d_{generated_rtcm_positioning_validation,scientific_closure_audit}.md`, `docs/research/phase14e_multignss_realtime_ntrip_validation.md`, `docs/research/phase14e-independent-closure-audit/phase14e_{formal_closure_record,audit_observations_and_reconciliation,independent_closure_audit,metric_reconciliation,evidence_register,phase14f_readiness,audit_summary}.md`, `docs/research/phase14e-multignss-realtime-validation/` |
| **Security & Operations** | `research/archive/validation/security_findings_register.json`, `docs/operations/{SECURITY_STATUS,DEPLOYMENT_STATUS,FIELD_VALIDATION_STATUS}.md`, `docs/research/github_repository_audit/github_backup_execution_report.md` |
| **Phase 14F, Phase 15 & Supervisor** | `docs/research/phase14f-rover-integration-and-positioning-validation/`, `docs/research/phase15-empirical-research-design/`, `docs/research/supervisor_meeting_2026/{deployment_cost_estimate,nlgcp_project_status_for_supervisor,supervisor_meeting_briefing_notes,supervisor_meeting_phase14e_closure_update_notes}.md` |
