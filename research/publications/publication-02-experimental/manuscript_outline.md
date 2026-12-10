# Publication 2: Detailed Academic Manuscript Outline

**Working Title:** *"Experimental Evaluation of Multi-GNSS Correction Processing and RTCM-Based Positioning Workflows for a Nigerian GNSS Correction Platform."*  
**Document Role:** Manuscript planning blueprint (NOT the full manuscript).  
**Target Venue Profile (Subject to Author Selection):** *GPS Solutions*, *Measurement*, *Sensors* (GNSS track), or *Navigation: Journal of the Institute of Navigation* (strongly strengthened after closing Phase 14F Track A / multi-season 2024 gaps).

---

## Research Questions Addressed by Publication 2

- **RQ2.1 (RTCM Fidelity & Quantization):** Does freshly generated RTCM 3.2 (`1005/1006`, `1020`, `1074`, `1084`, `1094`) delivered over NTRIP preserve millimetre-level positioning parity against direct raw RINEX processing on long equatorial baselines, and how does MSM4 carrier-phase quantization interact with RTKLIB's cycle-slip detector (`pos2-slipthres = 0.050 m`)?
- **RQ2.2 (Multi-GNSS Accuracy vs. Ambiguity Trade-Off):** How do `GPS`, `GPS+GLONASS`, `GPS+Galileo`, and `GPS+GLONASS+Galileo` configurations affect solution availability, geometric DOP, horizontal/vertical/3D accuracy, and full-vector LAMBDA FIX availability across `105.6–487.6 km` Nigerian baselines under `brdc+saas` and `est-stec` strategies?
- **RQ2.3 (False-Fix Integrity & Equatorial Monitoring):** How effectively does blind `FalseFixGuard` reject wrong-integer false fixes across long equatorial baselines (`184/184` in Phase 14E; `49/49` in Phase 14D; `7/7` in B-02 v2), and what empirical coverage vs. trigger gaps exist for ROTI and PDOP monitoring?
- **RQ2.4 (NTRIP & Software-Rover Workflow Integrity):** What levels of NTRIP transport reliability, multi-decoder protocol compliance, and software-rover interoperability (`LocalNtripClient`, `str2str`, `rtkrcv`, `convbin -> rnx2rtkp`) are achieved in controlled loopback replay, and what empirical gaps separate software-level evaluation from physical Nigerian field validation?
- **RQ2.5 (Single-Base vs. NRTK/VRS Empirical Trade-Off at `105–520 km` Spacing):** How do offline atmospheric Float VRS, integer-preserving Fixed-VRS (`583/583` N1 closures), and physical-anchor `est-stec` compare quantitatively on sparse Nigerian station geometries?

---

## Proposed Manuscript Section-by-Section Plan

### Section 1: Introduction & Experimental Motivation
- **Intended Technical Discussion:** Need for empirical, truth-referenced evaluation of multi-GNSS RTCM/NTRIP correction workflows in low-latitude, sparse-CORS environments (`105–488 km` baselines, post-sunset equatorial scintillation, Harmattan ZWD gradients); why protocol compliance or raw `Q=1` FIX flags alone cannot substantiate positioning accuracy; brief reference to Publication 1 for platform architecture and statement of RQs 2.1–2.5.
- **Relevant Source Files:** `docs/research/phase14d_generated_rtcm_positioning_validation.md`, `docs/research/phase14e_multignss_realtime_ntrip_validation.md`, `docs/research/phase15-empirical-research-design/phase15_research_design.md`.
- **References Required:** `VREF-01..09`, `RVREF-03`, `RVREF-08`, `RVREF-09`.

### Section 2: Experimental Environment, Datasets & Independent Reference Truth
- **Intended Technical Discussion:** Pinned unmodified software toolchain (`RTKLIB v2.4.2-p13` `71db0ffa…` SHA-256s, `PRIDE PPP-AR 3.2.8` `4907bfe5…`, `ESA gLAB v6.0.0`, `pyrtcm 1.2.1`, `CRX2RNX 4.2.0`); verified Nigerian NIGNET datasets (`2011-03-20 IGS05`, `2011-12-05 IGS08`, `2024-01-26 IGS20`); station hardware/antennas (`DELTA H = 0.1710 m`), baseline distances (`105.6–1,029.0 km`), PRIDE truth uncertainties (`1.35–13.08 mm` 2011 PPP-FLOAT; `<0.6 mm` formal 1σ 2024 PPP-AR; `6.44 mm` 12-yr Abuja monument continuity); transparent inventory of archive anomalies (`RUST` `L2=0%`, `EKAK` L1-only `R06/R10/R23`, `0%` BeiDou, single-day 2024 coverage).
- **Relevant Source Files:** `research/archive/datasets/*.json`, `docs/research/{b04_station_coordinate_catalogue,igs20_2024_station_coordinate_catalogue}.csv`, `docs/research/b04_coordinate_verification_report.md`, `dataset_inventory.md`.
- **Proposed Figures/Tables:** **Fig. 1:** *Map of Verified Nigerian Stations, Baseline Lengths & 2011 Interior vs. 2024 Exterior Hull Geometries*; **Table 1:** *Verified Nigerian GNSS Datasets, Station Metadata, Baselines & Independent `PRIDE PPP-AR` Truth Provenance*.

### Section 3: Experimental Methodology & Evaluation Protocol
- **Intended Technical Discussion:** Direct RINEX (Baseline A) vs. RTCM-Mediated NTRIP-Delivered (Baseline B) symmetric protocol; fixed solver parameters (`pos2-slipthres=0.050 m`, `pos2-gloarmode=off`, `brdc+saas` vs. `est-stec`); non-destructive derived RINEX band-6/7/8 staging for `RTKLIB v2.4.2-p13` `src/rinex.c:730`; blind `FalseFixGuard` specification and corrected `expected_epochs = 2,880` denominator; WGS84 ENU evaluation; separation of within-day moving-block bootstrap CIs (B-02/B-05/Fixed-VRS) from single-day descriptive metrics (Phase 14D/14E).
- **Relevant Source Files:** `services/correction-service/src/nlgcp_correction_service/{rtcm_positioning_validation,phase14e_validation,multignss_rtcm,monitoring_metrics}.py`, `research/vrs_generator/src/nlgcp_vrs/network_iar.py`.
- **Proposed Figures:** **Fig. 2:** *Symmetric Direct-vs-RTCM Software-Rover Validation & Multi-Decoder Audit Workflow*.

### Section 4: RTCM 3.2 Encoding Fidelity, Multi-Decoder Cross-Validation & Quantization Analysis
- **Intended Technical Discussion:** 12-message status breakdown (`1005/06/20/74/84/94` authentic vs. `1007/08/33/1230/4095` synthetic-only vs. `1124` declared-only); 4-decoder results (`spec_decoder`, `RTKLIB convbin`+`input_rtcm3`, `ESA gLAB v6.0.0` incl. MSM4 non-support & `input.c:864` bug, `pyrtcm 1.2.1`); authentic reconstruction metrics (`5.16–5.18 mm` PR RMS, `0.17 mm` phase RMS, `0.047–0.062 mm` ARP, `h=0.1710 m` exact, `1020+1084` resolving GLONASS FDMA phase); Phase 14D forensic `G04` knife-edge cycle-slip quantization audit (`pos2-slipthres` sweep `0.045–0.100 m`); disclosure of `MAXPRNGAL=30` (`E31/33/34/36` dropped) and Finding `F3` (`DF110` 1-yr DOY).
- **Relevant Source Files:** `rtcm_validation.md`, `docs/research/phase14d_scientific_closure_audit.md`, `docs/research/b06_*.md`, `b07_*.md`.
- **Proposed Figures/Tables:** **Fig. 3:** *Phase 14D Direct-vs-RTCM Matched-Epoch Error & `G04` `|ΔGF| ≈ 0.050 m` Quantization Forensic Zoom (plus `pos2-slipthres` Sensitivity Sweep)*; **Table 2:** *12-Message RTCM 3.2 Implementation, Authentic Generation & 4-Decoder Validation Matrix*.

### Section 5: NTRIP Delivery & Software-Rover Workflow Evaluation
- **Intended Technical Discussion:** Explicit 6-level NTRIP validation ladder (Levels 1–4 verified byte-exact on `127.0.0.1` across `2,641–8,662` frames, `0` CRC fails; Level 5 WAN `NOT MEASURED`; Level 6 Live Nigerian CORS `BLOCKED_EXTERNAL_ACCESS`); loopback latency & throughput (honestly disclosing Finding `F1` pacing bias and `4,096`-frame backpressure fix); `RTKLIB str2str` pull/push/outage-reconnect (`11,451/11,451 B`, `891 B` recovered); isolated `RTKLIB rtkrcv` live NTRIP+TCP ingestion (`95` fr, `15` ep) and forensic analysis of `adjweek()` wall-clock timestamping (`rtcm3.c:117`) explaining why live `rtkrcv` accuracy is `NOT MEASURED`.
- **Relevant Source Files:** `ntrip_validation.md`, `software_rover_validation.md`, `realtime_streaming.py`.
- **Proposed Figures/Tables:** **Fig. 4:** *6-Level NTRIP Validation Ladder & Loopback Software-Rover Pathways (`LocalNtripClient`, `str2str`, `rtkrcv`, `convbin -> rnx2rtkp`)*; **Table 3:** *Loopback NTRIP Continuity, Latency (`p50/p95/Max`), Bandwidth & `str2str`/`rtkrcv` Benchmark Summary*.

### Section 6: Multi-GNSS Positioning Performance & Ambiguity-Resolution Evaluation
- **Intended Technical Discussion:**
  - *6.1 Single-Base & Multi-GNSS (`56` Phase 14E Runs):* Full analysis of `2011 ABUZ->OSGF` (`235.6 km`, `G` vs. `G+R`), `2024 EKAK->ABFC` (`487.6 km`, `G` vs. `G+E` vs. `G+R+E`), and `2024 EKAK->PHRI` (`105.6 km`, `G` vs. `G+R` & exact 14D parity); mechanistic analysis of the `487.6 km` kinematic accuracy (`-83.0%`) vs. full-vector LAMBDA FIX (`4.06%–6.46%`) trade-off without PAR; `G+E` PDOP reduction (`-30.5%` to `-32.2%`); BeiDou absence.
  - *6.2 Blind `FalseFixGuard` & Equatorial ROTI/DOP Audit:* `0` escapes across `24,750` guard FIX epochs; reconciled `184/184` `brdc_saas` false-fix rejections (`141+19+24`); full rejection histogram; transparent separation of empirical ROTI/DOP calculation (`99.83%` cov) from `0` empirical guard triggers (synthetic-only verification).
  - *6.3 Comparison with Atmospheric Modelling & Offline VRS Benchmarks (Phases 5–7, B-02, B-05, Fixed-VRS):* Concise empirical synthesis contrasting interior Float VRS (`+56.2%–57.8%` FLOAT H, `0%` FIX, block-bootstrap CIs), `583/583` N1 triangle closures, first cm Fixed-VRS FIX (`2.31–4.68 cm` H, `0.5–7.4%` avail, 4 escape clusters), and why physical-anchor `est-stec` remains superior full-day at `200+ km` spacing.
- **Relevant Source Files:** `multignss_results.md`, `experiment_inventory.md`, `accuracy_and_latency_assessment.md`.
- **Proposed Figures/Tables:** **Fig. 5:** *Multi-GNSS Constellation Comparison (`G`, `G+R`, `G+E`, `G+R+E`) — Horizontal/3D RMS vs. Guard-Accepted FIX Availability & PDOP Across `105.6–487.6 km` Baselines*; **Fig. 6:** *Single-Base `est-stec` vs. Float VRS vs. Integer-Preserving Fixed-VRS Performance Across Nigerian Baseline Lengths*; **Table 4:** *Phase 14E Multi-GNSS Positioning Metrics (`G`, `G+R`, `G+E`, `G+R+E`, Direct vs. RTCM, Guard FIX, Escapes)*; **Table 5:** *Master Accuracy, Latency, Processing Duration & `NOT MEASURED` Audit Ledger*.

### Section 7: Statistical Assessment, Audit Provenance & Reproducibility
- **Intended Technical Discussion:** Distinction between within-day moving-block bootstrap inference (B-02/B-05/Fixed-VRS) and single-day descriptive evidence (Phase 14D/14E); epoch autocorrelation/pseudoreplication risks; transparent Phase 14E closure audit disclosures (`184/184` vs `174/174`, `25/56` `wall_s=0.0` resume-run provenance, `F1`–`F5`, `4/4` bit-exact 14D `.pos` & `0/56` 14E `.pos` discrepancies, preservation of original `d1eef15` & `440c40afae9f…` JSON); Phase 14E formal closure (`ACCEPTED WITH DOCUMENTED LIMITATIONS`).
- **Relevant Source Files:** `statistical_assessment.md`, `docs/research/phase14e-independent-closure-audit/`.
- **Proposed Tables:** **Table 6:** *Statistical Validity & Reproducibility Audit Summary (Implemented vs. Planned Phase 15 SAP `STAT-01`–`STAT-08`)*.

### Section 8: Experimental Limitations & Outstanding Validation Requirements
- **Intended Technical Discussion:** Explicit enumeration of unresolved gaps — single-day 2024 scope (`219/220` days unverified), absence of `<50 km` RINEX 3.04 and `1 Hz` datasets, `0%` BeiDou, `RTKLIB v2.4.2-p13` (`MAXPRNGAL=30`, absent PAR, `1230`, `adjweek()`), loopback-only NTRIP (`WAN = NOT MEASURED`), `0` empirical ROTI/PDOP guard triggers, `BLOCKED_EXTERNAL_ACCESS`, and `BLOCKED_HARDWARE_ACCESS` — mapped cleanly to **Phase 14F (`PLANNED / NOT STARTED`)**, Phase 15 security/stats, and Phase 16 ISO 17123-8 field validation.
- **Relevant Source Files:** `docs/research/phase14f-rover-integration-and-positioning-validation/`, `docs/reports/appendices/Appendix_D_Outstanding_Limitations_Register.md`.

### Section 9: Conclusion
- **Intended Technical Discussion:** Balanced summary of demonstrated multi-GNSS, RTCM fidelity, loopback NTRIP, and zero-escape false-fix guarding evidence versus concrete empirical prerequisites before operational or field accuracy claims.
