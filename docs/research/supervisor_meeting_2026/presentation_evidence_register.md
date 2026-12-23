# NLGCP Supervisor Presentation — Research Evidence Register

**Presentation File:** `docs/research/supervisor_meeting_2026/NLGCP_Supervisor_Research_Progress_Meeting.pptx`  
**Audit Date:** 2026-12-04  
**Repository Snapshot:** Branch `phase14/multignss-realtime-ntrip-validation`, HEAD `27fb3b7` (`phase14d/scientific-closure-audit`) + uncommitted Phase 14E WIP  
**Operational Classification:** `OPERATIONAL_APPROVED = FORBIDDEN` (`127.0.0.1` loopback only; live CORS `BLOCKED_EXTERNAL_ACCESS`; physical rover `BLOCKED_HARDWARE_ACCESS`)

---

## Traceability Governance

Every quantitative claim in the 12-slide presentation traces directly to checked-in repository documentation, source code, or independently inspected machine-readable JSON/CSV artifacts under `/home/excellence/nlgcp-data/processed/`. No invented figures, synthetic substitutions, or assumed approvals are included.

---

## Slide-by-Slide Evidence Register

### Slide 1 — Nigeria GNSS Correction Platform (NLGCP): Project Overview & Research Problem

| Claim / Metric | Value & Unit | Supporting Repository Files / Artifacts | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|---|
| Existing Nigerian GNSS infrastructure acknowledged (NIGNET/OSGoF, SOGPOS, Corslocate) | Qualitative + provider audit | `docs/technical-baseline/v1.0/docs/01-product-and-system-vision.md`, `04-nignet-and-data-source-assessment.md`, `docs/research/b09_live_cors_integration_assessment.md` | Directly audited in repo docs | Live uptime/operational station counts of external networks are not directly probed (`BLOCKED_EXTERNAL_ACCESS`) |
| Sparse Nigerian baseline spacing | `105–520+ km` (`105.553 km` EKAK–PHRI; `216.291 km` CGGT–OSGF; `487.636 km` EKAK–ABFC; `1,029.034 km` MGBO–PHRI) | `docs/research/phase14d_generated_rtcm_positioning_validation.md`, `docs/thesis/scientific-expansion-2024-evidence.md`, `phase14e_validation_summary.json` | Independently verified (ECEF Euclidean baselines from PRIDE PPP-AR coords) | Departmental CORS spacing remains unknown pending institutional access |
| Equatorial post-sunset ROTI surges | Up to `3.07 TECU/min` (2011-03-20); `1.60–2.61 TECU/min` (2011-12-05 / 2024-01-26) | `EVIDENCE_INDEX.md` (Phase 6/7 Exp 2–4), `phase14e_validation_summary.json` | Independently verified on archived dual-freq GPS RINEX | Single-day/few-day seasonal sampling; multi-season equatorial campaign pending |
| Coastal-to-Harmattan ZWD gradient | `12.6 cm` (`EKAK 0.229 m` vs `MGBO 0.103 m`) | `docs/project/RESEARCH_OBJECTIVES.md`, `EVIDENCE_INDEX.md` (Phase 6) | Independently validated against PRIDE PPP-AR ZTD | Derived from DOY 2024/026; wet-season gradient not yet measured |
| Verified NIGNET station geometry map | `13` stations (`9 × 2011 IGS08` + `4 × 2024 IGS20`, `OSGF→ABFC` `6.44 mm` monument continuity) | `docs/research/b04_station_coordinate_catalogue.csv`, `docs/research/igs20_2024_station_coordinate_catalogue.csv` | Independently verified (PRIDE PPP-AR 3.2.8) | 2011 coordinates are PPP float (`1.4–13.1 mm` rep); only DOY 2024/026 has verified IGS20 PPP-AR coords |
| Archive & test baseline | `21` registered datasets (`18` verified, ~23 GiB), `924/924` full RTKLIB pytest, `66/66` Vitest | `docs/research/DATASET_CATALOGUE.md`, `docs/research/phase14d_generated_rtcm_positioning_validation.md` | Directly verified in repo | `3` external datasets remain explicitly `UNAVAILABLE` |

---

### Slide 2 — NLGCP System Architecture

| Claim / Component | Status Labelled on Slide | Supporting Repository Files | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|---|
| Control vs Correction Plane separation (`ADR-007`), Immutable Archive (`ADR-009`), Fail-Closed (`ADR-011`) | Enforced in code & DB | `docs/technical-baseline/v1.0/adr/ADR-007*.md`, `ADR-009*.md`, `ADR-011*.md`, `compose.yml`, `database/alembic/versions/9c4a7e2f1b08*.py` | Code-verified & E2E-tested | Non-loopback enforcement requires Phase 15 TLS/Auth hardening |
| Implemented Lab/Loopback components (`gnss-ingestor`, Phase 4–12, 14B/14C/14D, FastAPI 12 endpoints, Ops Centre UI, PostGIS/NATS/Redis) | Implemented (Lab / Loopback) | `compose.yml`, `apps/api/src/nlgcp_api/v1_router.py`, `apps/web/`, `services/correction-service/`, `services/gnss-ingestor/` | Implemented, unit & E2E integration tested | Bound strictly to `127.0.0.1`; `services/correction-service` lacks Dockerfile (`SEC-10`) |
| Under-Development Phase 14E components (multi-GNSS RTCM, `str2str`/`rtkrcv`, ROTI/DOP, `/api/v1/validation/phase14e/status`) | Under Development (14E WIP) | Uncommitted files on `phase14/multignss-realtime-ntrip-validation` (`multignss_rtcm.py`, `realtime_streaming.py`, `monitoring_metrics.py`, `phase14e_validation.py`, `v1_router.py`) | Implemented & unit-tested (`21/21` PASS), prelim run executed | Uncommitted; open burst-drop and Galileo `rnx2rtkp` issues |
| Placeholder / unimplemented services (`services/nrtk-engine`, `services/station-monitor`, Customer Portal backend) | Explicitly flagged as unimplemented/planned | `services/nrtk-engine/src/`, `services/station-monitor/README.md`, `docs/customer-portal/cp01_customer_portal_handover.md` | Code-verified | No real-time C++ NRTK engine or live station-monitoring daemon exists |
| External Dependencies (Live CORS, Physical Rover) | External Dependency (Blocked) | `docs/operations/DEPLOYMENT_STATUS.md`, `FIELD_VALIDATION_STATUS.md`, `b09_live_cors_integration_assessment.md` | Verified blockers | Require departmental/institutional agreement and hardware access |

---

### Slide 3 — Development Journey: Phases 14A–14D

| Phase | Claimed Status & Commit | Supporting Repository Files | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|---|
| Phase 14A (Historical Data & Deployment Readiness) | Audit Complete | `PROJECT_STATUS.md`, `CURRENT_WORK.md`, `docs/operations/{DEPLOYMENT,SECURITY,FIELD_VALIDATION}_STATUS.md`, `docs/sprints/14-day-beta-sprint/13-day7-backend-security-review.md` | Verified via B-00 archive CLI (`exit 0`, `18/18` datasets) & security register | No single standalone `phase14a_*.md` report exists; evidence spans `PROJECT_STATUS.md` and B-00/Day 7 docs |
| Phase 14B (Historical Replay Runtime) | Complete (`21c1bc9`) | `historical_replay.py`, `run_phase14_historical_replay.py`, `test_historical_replay.py`, `HistoricalReplayPanel.tsx`, `EVIDENCE_INDEX.md` | Unit, integration, & loopback replay validated (`2,641/2,641` & `31/31` frames, `898` pytest, `63/63` Vitest) | Loopback transport & observability only; not raw RINEX processing or live CORS |
| Phase 14C (GNSS Processing Integration) | Complete (`5e2f5c4`) | `gnss_processing.py`, `run_phase14c_gnss_processing.py`, `test_gnss_processing.py`, `GnssProcessingPanel.tsx`, `EVIDENCE_INDEX.md` | Unit, integration, & archived RINEX→RTCM validated (`16/16` smoke frames, ARP err `0.047–0.062 mm`, `903` pytest, `66/66` Vitest) | GPS `1005+1074` only; did not claim rover positioning accuracy |
| Phase 14D + Scientific Closure Audit | Complete — Accepted w/ Limitations (`9950878`, `27fb3b7`) | `rtcm_positioning_validation.py`, `run_phase14d_rtcm_validation.py`, `run_phase14d_scientific_closure_audit.py`, `phase14d_generated_rtcm_positioning_validation.md`, `phase14d_scientific_closure_audit.md` | Independently audited (`4/4` bit-exact `.pos` SHA-256, `0` discrepancies across 16 runs, `924/924` full RTKLIB pytest) | Offline 30 s historical GPS-only on `127.0.0.1`; `OPERATIONAL_APPROVED = FORBIDDEN` |

---

### Slide 4 — Phase 14D Scientific Validation Results

| Metric Category | Exact Value & Unit | Dataset / Baseline | Source Artifact | Independently Verified? |
|---|---|---|---|---|
| Evaluation A baseline & frame | `216.291 km`, `CGGT → OSGF`, `2011-12-05`, `IGS08`, `30 s`, `2,880` ep | `2011_cggt_osgf` | `phase14d_combined_validation_summary.json` | Yes (JSON + Closure Audit `27fb3b7`) |
| Evaluation B baseline & frame | `105.553 km`, `EKAK00NGA → PHRI00NGA`, `2024-01-26`, `IGS20`, `30 s`, `2,880` ep | `2024_ekak_phri` | `phase14d_combined_validation_summary.json` | Yes (JSON + Closure Audit `27fb3b7`) |
| RTCM generation & loopback NTRIP | `2,881/2,881` frames (`1×1005 + 2,880×1074`), `541,872 B` (2011) / `530,190 B` (2024), `100%` byte-exact, `0` CRC/drops, ARP err `0.047 mm` / `0.062 mm` | Eval A & Eval B | `phase14d_combined_validation_summary.json` + Report §§8–10 | Yes (`spec_decoder` + Phase 9 + SHA-256) |
| `convbin` RINEX 3.02 reconstruction | `2,880/2,880` (`100.0%`) epochs; `31,856` (2011) & `31,046` (2024) dual-freq GPS sat-obs; PR `±9 mm`, phase `±0.2 mm` | Eval A & Eval B | `phase14d_generated_rtcm_positioning_validation.md` §11 | Yes (unmodified pinned `convbin` `b575f81e…`) |
| Direct vs RTCM Parity (`est-stec`) | `0.57 mm` H / `1.26 mm` 3D (2011 sta); `1.52 mm` H / `3.58 mm` 3D (2011 kin); `2.52 mm` H / `3.27 mm` 3D (2024 sta); `5.31 mm` H / `9.30 mm` 3D (2024 kin); `99.24%–99.97%` Q agreement | Eval A & Eval B (`est-stec`) | `phase14d_combined_validation_summary.json` + Report Table 13 | Yes (`0` discrepancies in Closure Audit §14) |
| Absolute Positioning Accuracy (`est-stec`, RTCM-mediated) | 2011: `3.88 cm` H sta (`1.07 cm` FIX), `14.47 cm` H kin (`2.11 cm` FIX); 2024: `2.65 cm` H sta (`0.96 cm` FIX), `8.28 cm` H kin (`1.40 cm` FIX) | Eval A & Eval B vs PRIDE PPP-AR truth | `phase14d_combined_validation_summary.json` + Report Tables 12A/12B | Yes (`0` discrepancies in Closure Audit §14) |
| Position Availability vs Guard FIX Availability | Pos Avail: `2,880/2,880` (`100.0%`) all 16 runs. Guard FIX (`est-stec` RTCM): `19.55%` (563, 2011 sta), `20.49%` (590, 2011 kin), `36.98%` (1,065, 2024 sta), `30.07%` (866, 2024 kin); `0.00%` (`brdc_saas`) | All 16 runs | `phase14d_scientific_closure_audit.md` §§11–12 | Yes (independent raw `.pos` recalculation) |
| `FalseFixGuard` performance | Blocked `49/49` (`100%`) true wrong-integer false fixes (up to `10.16 m` 3D); `0 / 6,191` accepted escapes; max accepted true error `4.45 cm` H / `15.92 cm` 3D | All 16 runs | `phase14d_scientific_closure_audit.md` §13 | Yes (independent post-hoc truth audit) |
| G04 Anomaly Forensics (`2024 brdc_saas`) | `0.32301 m` sta / `0.83017 m` kin diff; `ΔGF_raw = +0.050272 m` → `+0.049895 m` (MSM4 `0.5584 mm` LSB) → `+0.049838 m` (`convbin`); G04 alone `28.5%` sta / `39.9%` kin + 5 more crossings (`01:15–02:41Z`); sweep `0.045–0.100 m` degraded abs acc `0.968→1.881 m` sta → retain `0.050 m` | `2024_ekak_phri` (`brdc_saas`) | `phase14d_scientific_closure_audit_summary.json` + Audit §§6–10 | Yes (`4/4` bit-exact `.pos` SHA-256 repro) |
| Closure Recommendation | **B. ACCEPTED WITH DOCUMENTED LIMITATIONS** | Phase 14D Audit | `docs/research/phase14d_scientific_closure_audit.md` §19 | Yes (`27fb3b7`) |

---

### Slide 5 — Current Limitations & Phase 14E Status

| Claim / Metric | Value & Unit | Supporting Files / Artifacts | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|---|
| Phase 14E Git & test status | Uncommitted WIP (5 modified + 6 untracked files); `21/21` unit & API tests PASS (verified live 2026-12-04) | `git status`, `test_phase14e_multignss_realtime.py`, `apps/api/tests/test_v1_api.py` | Directly executed & verified | Not yet committed; no formal Phase 14E report or closure audit |
| Multi-GNSS RTCM `1006+1020+1074+1084+1094` | `1006 h=0.171 m` exact (`0.0 m` err); `ARP err 0.047–0.062 mm`; `convbin` phase RMS `0.168–0.173 mm`; `1230` honestly omitted | `multignss_rtcm.py`, `phase14e_validation_summary.json` (run `phase14e-20261203T142602Z-66d43c`) | Preliminary run verified in JSON | `1230` requires calibrated receiver bias metadata absent in RINEX 2.11 |
| 2011 `ABUZ→OSGF` (`235.623 km`) G vs G+R | Mean sats `7.09→12.02`; RTCM Guard FIX `58.06%→63.02%` sta & `52.47%→61.94%` kin (`0` escapes, `low_sats` `175→0`); `100%` completeness (`5,784` fr), `p95=12.931 ms` | `phase14e_validation_summary.json` (`2011_abuz_osgf_gr`) | Preliminary empirical run (uncommitted) | Awaits formal Phase 14E closure audit |
| Genuine ROTI & DOP monitoring | `ROTI` `p95=0.21–0.40`, max `2.61 TECU/min`; `2024` `G+E` mean PDOP `2.325→1.576` (`ABFC`, `-32.2%`) & `2.137→1.486` (`EKAK`, `-30.5%`) | `monitoring_metrics.py`, `phase14e_validation_summary.json` | Preliminary empirical run | GLONASS standalone RK orbit propagation for DOP not implemented; UI panel not wired |
| `str2str` & `rtkrcv` loopback integration | `str2str` pull (`95` fr, `0` CRC), push (`95` fr), reconnect (`891 B` recovered), `0` orphans. `rtkrcv` connected (`95` fr, `15` ep, `0` orphans) | `realtime_streaming.py`, `phase14e_validation_summary.json` (`streaming_realtime_suite`) | Preliminary loopback test | Unmodified `rtkrcv` calls `adjweek()` on CPU wall clock (`timeget()`), limiting historical replay accuracy |
| Open Issue 1: Unpaced burst drop | `2024` `8,662`-frame unpaced burst dropped to `65.66%` (`ABFC`) & `78.65%` (`PHRI`), `acceptance_passed=false` | `phase14e_validation_summary.json` (`ntrip_loopback_delivery`) | Directly verified failure in JSON | Requires bounded-queue backpressure / pacing fix |
| Open Issue 2: Galileo `rnx2rtkp` divergence | `2024 ABFC` `G+E` & `G+R+E` solved only `16–23 / 2,880` epochs (`0.56%–0.80%` avail, `10^6–10^7 m` error) | `phase14e_validation_summary.json` (`2024_ekak_abfc_gre`) | Directly verified failure in JSON | Upstream RTKLIB `v2.4.2-p13` Galileo nav/obs handling requires root-cause fix or solver upgrade |

---

### Slide 6 — Phase 14F: Rover Integration & Positioning Validation

| Claim | Status | Supporting Repository Files | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|---|
| Phase 14F is Planned / Not Started | `PLANNED (NOT STARTED)` | Repository search (`grep 14F`), `PROJECT_STATUS.md` (Phase 16 `Not Started`), `docs/operations/FIELD_VALIDATION_STATUS.md` | Directly verified absence in repo | Scope, departmental CORS availability, and rover hardware scheduling require supervisor direction |
| Stage 1–3 boundaries ("What It Proves / Does Not Prove") | Methodological design aligned with NLGCP validation hierarchy | `docs/research/VALIDATION_REGISTER.md`, `docs/operations/FIELD_VALIDATION_STATUS.md` | Governance-aligned proposal | Exact baseline distances and test durations depend on departmental station selection |

---

### Slide 7 — Publication Strategy

| Claim | Supporting Repository Files | Evidence Quality | Outstanding Uncertainties |
|---|---|---|---|
| Claim-to-evidence governance (`14` tracked claim chains) | `docs/research/PUBLICATION_EVIDENCE_MAP.md`, `research/archive/validation/publication_evidence_map.json` | Verified archive governance | Target journals, authorship order, and submission schedule require supervisor decision |
| Fixed-VRS / Network IAR evidence (`583/583` exact zero N1 triangle closures, cm-level guard-validated VRS FIX) | `docs/research/integer_preserving_fixed_vrs_synthesis.md`, `EVIDENCE_INDEX.md` | Independently validated on 2011 archives | Multi-day 2024 IGS20 verification blocked by missing per-day precise orbits (`docs/thesis/scientific-expansion-2024-evidence.md`) |

---

### Slide 8 — Deployment Architecture & Estimated Costs

| Claim / Cost Item | Value & Source | Verification Status | Outstanding Uncertainties |
|---|---|---|---|
| Existing containers vs missing `correction-service` Dockerfile & 7 open Phase 15 security findings (`SEC-01/02/06/08/10/12/13`) | `compose.yml`, `apps/{api,web}/Dockerfile`, `services/gnss-ingestor/Dockerfile`, `CURRENT_WORK.md`, `security_findings_register.json` | Directly verified in repo | Phase 15 hardening effort/timeline |
| Tier 1 Cloud Estimate (Hetzner CX32 + 1 TB Storage Box + Cloudflare `.com` + Let's Encrypt) | `~$13.50/mo` (`~₦18,685/mo` ESTIMATE) | Official provider pricing researched 2026-12-04 (`hetzner.com`, `cloudflare.com`) | EUR/USD & USD/NGN FX volatility; VAT/card FX fees excluded |
| Tier 2 Cloud Estimate (DigitalOcean 8GB+4GB Droplets + Managed PG + Spaces + Snapshots + Domain) | `~$98–$108/mo` (`~₦135.6k–₦149.5k/mo` ESTIMATE) | Official provider pricing researched 2026-12-04 (`digitalocean.com`, `cloudflare.com`) | Regional latency from EU/US DC to Nigeria; optional paid monitoring |
| Exchange Rate Used | CBN Official Central Rate `₦1,384.06 / USD` (2026-12-04; parallel `~₦1,450–1,460/USD`) | Official FX lookup 2026-12-04 | Daily FX fluctuations; international card settlement may track higher rates |
| GNSS Hardware, Field Validation, Internet/SIMs | Explicitly marked **QUOTATION REQUIRED** | Zero invented prices | Dependent on departmental equipment loan vs rental/purchase & site locations |

---

### Slides 9–12 — Departmental CORS Access, Proposed Field Validation, Support & Decisions

| Slide | Evidence Basis | Status | Outstanding Uncertainties |
|---|---|---|---|
| Slide 9 (Departmental CORS Access) | `docs/technical-baseline/v1.0/docs/04-nignet-and-data-source-assessment.md`, `b09_live_cors_integration_assessment.md`, `scientific-expansion-2024-evidence.md` | Proposed collaboration request (no access assumed) | Station identity, custodian, sampling rate, historical span, formal permission process |
| Slide 10 (Proposed Field Validation) | `docs/operations/FIELD_VALIDATION_STATUS.md`, `docs/technical-baseline/v1.0/docs/21-testing-validation-and-scientific-benchmarking.md` | Proposed protocol — **NOT YET EXECUTED** | Rover model, antenna calibration, test monument locations, cellular signal quality |
| Slide 11 (Support Required) | Derived from open technical, infrastructure, equipment, and budget blockers in repository audits | Requests for discussion (no prior commitment assumed) | Departmental budget, equipment schedule, and staff availability |
| Slide 12 (Decisions & Next Steps) | Synthesized from Phase 14D closure, Phase 14E WIP defects, Phase 14F plan, and publication strategy | Decision agenda for supervisor meeting | Sequencing and target timelines pending supervisor approval |
