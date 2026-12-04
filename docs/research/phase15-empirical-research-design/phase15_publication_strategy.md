# Phase 15: Publication Strategy and Evidence Roadmap

**Document ID:** `NLGCP-P15-PUB-006`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Baseline Audited:** Committed Phase 14D Scientific Closure Audit `27fb3b7`  
**Date:** 2026-12-04  

---

## 1. Publication Philosophy and Anti-Fragmentation ("Anti-Salami-Slicing") Principle

An academically defensible publication strategy derives each manuscript from a **distinct scientific question, distinct methodological contribution, and non-overlapping primary dataset or experimental tier**—never by splitting one experiment into multiple thin papers merely to inflate publication count.

Accordingly, the NLGCP research programme maps cleanly onto **two core guaranteed-track manuscripts** (supported by Plan A: Minimum Viable Research, requiring zero physical rover hardware) and **two conditional specialist manuscripts** (strictly gated on distinct secondary experimental tiers):

```mermaid
flowchart LR
    LIT["Systematic Literature &\nTechnical Synthesis"] --> PUB1["PUB-1 (Core)\nCritical Review:\nDeveloping-Region GNSS\nCorrection Services"]
    P1612["Phase 16.1 Core +\nPhase 16.2 Multi-Season\nArchived CORS Corpus"] --> PUB2["PUB-2 (Core Flagship)\nMain Empirical Paper:\nNLGCP Architecture, RTCM Fidelity,\nFalseFixGuard & Nigerian Baselines"]
    P161N["Phase 16.1 Synthetic WAN\nImpairment + 1 Hz IGS +\nAudited Multi-GNSS (14E)"] -. "Conditional on 16.1-06/07,\n16.2-04 & 14E Closure" .-> PUB3["PUB-3 (Focused Systems)\nBandwidth Efficiency,\nNetwork Resilience &\nMulti-GNSS Trade-Offs"]
    P163["Phase 16.3 Physical\nCORS-to-Rover Field\nCampaign (ISO 17123-8)"] -. "Conditional on Plan B:\nHardware + CORS + Permits" .-> PUB4["PUB-4 (Field Validation)\nPhysical Nigerian CORS-to-Rover\nInteroperability & Surveyed Accuracy"]
```

---

## 2. Detailed Manuscript Blueprints

### Publication 1 (`PUB-1`): Critical Review of GNSS Correction Services in Developing Equatorial Regions
- **Working Title:** *Continuously Operating Reference Stations, RTCM/NTRIP Correction Delivery, and Network RTK Challenges in Developing Equatorial Regions: A Critical Review and Architectural Synthesis for Nigeria*
- **Role in Programme:** Establishes the scholarly baseline, taxonomy of NRTK/single-base/PPP-RTK architectures, equatorial ionospheric & sparse-CORS bottlenecks, and connectivity constraints motivating NLGCP.
- **Potential Research Contribution:** Synthesizes geodetic CORS/NRTK literature (Landau et al., 2002; Weber et al., 2005; Teunissen & Montenbruck, 2017) with West African / NIGNET operational and ionospheric literature (Jatau et al., 2010; Bolaji et al., 2012), exposing the specific research gap at the intersection of `>100 km` spacing, equatorial scintillation (`ROTI`), false-fix vulnerability, and low-bandwidth NTRIP transport.
- **Research Questions Addressed:** Framing context for **RQ-1** through **RQ-5** (systematic literature questions: What architectures exist? What failure modes dominate sparse equatorial CORS networks? What bandwidth/latency profiles are reported?).
- **Required Evidence:** Structured, reproducible literature search protocol (PRISMA-inspired screening across Scopus/Web of Science/IEEE Xplore/IGS/FIG), verified standards audit (RTCM 10403.3, RTCM 10410.1, ISO 17123-8, NOAA NGS), and synthesis of publicly documented African CORS deployments. *(Requires zero Phase 16 empirical outputs; can be drafted in parallel with Phase 16.1.)*
- **Relevant Experimental Subphases:** None (pre-experimental scholarly foundation).
- **Proposed Figures and Tables:**
  - *Fig. 1:* Taxonomy of differential GNSS correction architectures (Single-Base OSR, VRS/MAC/FKP NRTK, SSR/PPP-RTK) mapped against CORS spacing and bandwidth demand.
  - *Fig. 2:* Conceptual map of African/Nigerian CORS spacing vs. Equatorial Ionization Anomaly (EIA) error drivers.
  - *Table 1:* Comparative review of open-source and institutional GNSS correction platforms (RTKLIB, BKG BNC, SNIP/NTRIP, NLGCP design principles).
  - *Table 2:* Matrix of empirical accuracy, baseline length, and connectivity constraints reported in developing-region RTK/NRTK studies.
- **Candidate Target Venue Profiles:** *Survey Review*, *Journal of Spatial Science*, *Artificial Satellites*, or *GPS Solutions* (review/perspective track).
- **Outstanding Research Requirements:** Complete systematic bibliography screening and inclusion/exclusion log; verify up-to-date AFREF/NIGNET status citations.

---

### Publication 2 (`PUB-2` — Flagship Main Empirical Paper): Design, Implementation, and Empirical Evaluation of the NLGCP
- **Working Title:** *NLGCP: A Reproducible, Fail-Closed RTCM/NTRIP GNSS Correction Architecture for Sparse Equatorial CORS Networks — Empirical Evaluation on Archived Nigerian Baselines*
- **Role in Programme:** Core empirical paper translating NLGCP architecture, Phase 14D closure methodology, and the expanded Phase 16.1/16.2 archived-data evaluation into flagship peer-reviewed evidence.
- **Potential Research Contribution:**
  1. End-to-end open, auditable RTCM 3.2/NTRIP architecture separating control plane from correction transport;
  2. Empirical proof of millimeter-level RTCM-to-direct-RINEX fidelity (**H1**) alongside forensic diagnosis of MSM4 quantization boundary crossings (`pos2-slipthres = 0.050 m`) under equatorial night-time TEC gradients;
  3. Multi-season (`≥12` days across 2024 + 2011 baselines) empirical accuracy, baseline-scaling, and expected-epoch FIX availability comparison (`brdc_saas` vs. `est_stec` vs. Integer-Preserving Fixed-VRS; **H2**);
  4. Quantitative evaluation of blind `FalseFixGuard` false-fix suppression (**H3**) with autocorrelation-robust statistical inference (`STAT-02..05`) and denominator-explicit reporting.
- **Research Questions Addressed:** **RQ-1, RQ-2 (baseline bandwidth profile), RQ-3** (**H1, H2, H3**).
- **Required Evidence:**
  - Completed `EXP-16.1-01..04`, `EXP-16.1-08`, `EXP-16.1-09` (software integrity, loopback parity, baseline bandwidth, strategy matrix, `FalseFixGuard` audit);
  - Completed `EXP-16.2-01..03` (multi-season 2024 NIGNET expansion with `PRIDE PPP-AR` truth, `<30 km` to `>250 km` baseline scaling including IGS short-baseline control, diurnal/ROTI stratification);
  - Phase 17 statistical analysis (`STAT-01..05`, `STAT-07`).
- **Relevant Experimental Subphases:** **Phase 16.1 (core)** + **Phase 16.2 (core)**. *(Does NOT depend on Phase 16.3 physical hardware.)*
- **Proposed Figures and Tables:**
  - *Fig. 1:* NLGCP end-to-end system and experimental validation architecture (control plane vs. RTCM/NTRIP transport vs. blind `FalseFixGuard`).
  - *Fig. 2:* Matched-epoch Direct-vs-RTCM error CDFs and `G04`/knife-edge `|ΔGF| ≈ 0.050 m` quantization forensic zoom.
  - *Fig. 3:* Multi-season 2024 & 2011 horizontal/3D positioning RMSE and expected-epoch FIX availability across baseline lengths (`<30 km` to `470 km`) and 6h UTC / `ROTI` strata.
  - *Fig. 4:* `FalseFixGuard` operating-point trade-off (true false-fix rejection vs. true-FIX retention & worst-case accepted error distribution).
  - *Table 1:* Verified archived dataset & `PRIDE PPP-AR` ground-truth provenance catalogue (`IGS08`/`IGS20`).
  - *Table 2:* RTCM integrity, wire bandwidth (`bit/s`, `MB/24h`), and paired Direct-vs-RTCM non-inferiority (**H1**) results.
  - *Table 3:* Paired multi-season accuracy, expected-epoch FIX availability, and block-bootstrap / Wilcoxon (**H2, H3**) results.
- **Candidate Target Venue Profiles:** *GPS Solutions*, *Journal of Geodesy*, *Measurement*, or *Advances in Space Research* (GNSS section).
- **Outstanding Research Requirements:** Execute `EXP-16.2-01` (`PRIDE PPP-AR` verification on `12–16` additional 2024 NIGNET days already on disk) and acquire ≥1 public IGS `<30 km` equatorial/low-latitude control baseline (`EXP-16.2-02`).

---

### Publication 3 (`PUB-3` — Conditional Focused Systems Paper): Bandwidth Efficiency, Network Resilience, and Multi-GNSS Trade-Offs
- **Working Title:** *Bandwidth-Efficient and Fault-Resilient RTCM/NTRIP Delivery for Constrained Connectivity: Multi-GNSS and Synthetic Network Degradation Analysis*
- **Anti-Salami-Slicing Justification:** Proceeds as a standalone paper **ONLY IF** all three distinct pillars—(a) audited multi-GNSS RTCM (`1006+1020+1074+1084+1094`, **H5**), (b) authentic `1 Hz` high-rate streaming (`EXP-16.2-04` + audited `str2str`/`rtkrcv`), and (c) full factorial synthetic network degradation & outage-recovery survival modeling (**H4**, `EXP-16.1-06/07`)—yield rich, novel systems findings. If Phase 14E multi-GNSS or `1 Hz` datasets are unavailable, the lightweight bandwidth results fold into `PUB-2` rather than publishing a thin third paper.
- **Potential Research Contribution:** Quantifies the Pareto trade-off between multi-GNSS RTCM message payload growth (`G` vs. `G+R` vs. `G+E` vs. `G+R+E`), expected-epoch FIX availability gains, minimum sustainable bandwidth (`2–32 kbps`), and post-outage FIX survival/recovery curves under controlled synthetic packet loss, latency, and TCP disconnects.
- **Research Questions Addressed:** **RQ-2 (full multi-GNSS & `1 Hz` envelope), RQ-4** (**H4, H5**).
- **Required Evidence:** Completed `EXP-16.1-04` (multi-profile), `EXP-16.1-05` (`str2str`/`rtkrcv`), `EXP-16.1-06`, `EXP-16.1-07`, `EXP-16.1-10` (post-14E closure), and `EXP-16.2-04` (`1 Hz` authentic IGS archive), analyzed via `STAT-01`, `STAT-03`, `STAT-06`, `STAT-08`.
- **Relevant Experimental Subphases:** **Phase 16.1 (impairment & multi-GNSS)** + **Phase 16.2 (`1 Hz` high-rate)**.
- **Proposed Figures and Tables:**
  - *Fig. 1:* Bandwidth-vs-FIX-availability Pareto frontier across GPS-only and Multi-GNSS RTCM profiles at `30 s` and `1 Hz`.
  - *Fig. 2:* Response surfaces of correction age (`age_s`), FIX continuity, and kinematic H RMSE across synthetic latency (`0–2,000 ms`) and packet loss (`0–10%`).
  - *Fig. 3:* Kaplan-Meier post-outage FIX recovery survival curves for `15 s`, `30 s`, `60 s`, and `120 s` disconnections.
  - *Table 1:* Multi-GNSS (`G`, `G+R`, `G+E`, `G+R+E`) wire bitrate, 24h mobile data volume (`MB`), `low_sats` guard rejections, and paired Wilcoxon (**H5**) test table.
  - *Table 2:* Jonckheere-Terpstra monotonic trend tests (**H4**) and local compute/memory profiling (`M-RES-01..05`).
- **Candidate Target Venue Profiles:** *IEEE Access*, *Sensors* (GNSS Systems track), *Navigation: Journal of the Institute of Navigation*, or *Computer Networks / ICT Express* (applied telemetry focus).
- **Outstanding Research Requirements:** Formal commit and independent scientific closure audit of Phase 14E (`multignss_rtcm.py`, `realtime_streaming.py`); acquisition of authentic `1 Hz` IGS high-rate multi-GNSS RINEX files; deterministic loopback impairment proxy implementation.

---

### Publication 4 (`PUB-4` — Prospective Field Validation Paper): Physical Nigerian CORS-to-Rover Field Validation
- **Working Title:** *Over-the-Air Physical Rover Validation of the Nigeria GNSS Correction Platform (NLGCP) Against Independent Surveyed Control Monuments*
- **Anti-Salami-Slicing Justification:** Represents a fundamentally distinct empirical tier (**Phase 16.3**) involving physical multi-constellation commercial receivers, real Nigerian cellular networks, live authorized CORS streams, and ISO 17123-8 surveyed field repeatability—strictly impossible to obtain from offline archived data.
- **Potential Research Contribution:** First real-world hardware-in-loop and field accuracy/interoperability validation of an open Nigerian RTCM/NTRIP correction platform, bridging the gap between archived post-processing and operational geodetic surveying in West Africa.
- **Research Questions Addressed:** **RQ-5** (and external field verification of **RQ-1..RQ-4**).
- **Required Evidence:** Completed `EXP-16.3-01..04` (HIL short baseline, ISO 17123-8 multi-series static control monuments, live cellular interruption logs, kinematic stop-and-go traverses, independent 24h `PRIDE PPP-AR` monument truth, and—if subscribed—head-to-head commercial Nigerian NTRIP caster benchmark).
- **Relevant Experimental Subphases:** **Phase 16.3 (Field Validation — Plan B)**.
- **Proposed Figures and Tables:**
  - *Fig. 1:* Field campaign geometry map showing authorized CORS station(s), surveyed control monuments, and baseline vectors.
  - *Fig. 2:* ISO 17123-8 multi-series static horizontal/vertical repeatability & independent PPP-AR truth residuals across staggered baselines.
  - *Fig. 3:* Live Nigerian cellular RTT/packet-loss time series aligned with rover `age_s`, receiver `FIX`/`FLOAT`, and `FalseFixGuard` status.
  - *Table 1:* Hardware/firmware interoperability matrix across tested physical GNSS receivers and RTCM message families.
  - *Table 2:* Field TTFF, ISO 17123-8 repeatability, true accuracy vs. `PRIDE PPP-AR`, and comparison with archived Phase 16.2 predictions.
- **Candidate Target Venue Profiles:** *Survey Review*, *Journal of Surveying Engineering (ASCE)*, or *GPS Solutions*.
- **Outstanding Research Requirements:** Plan B funding/institutional support (physical RTK rover + antenna + tripod, authorized live Nigerian CORS access, security remediation `SEC-01`–`SEC-10` + superseding loopback ADR, fieldwork permits).

---

## 3. Publication Readiness & Decision Gates

| Paper | Minimum Plan Required | Hard Blockers Today | Earliest Realistic Submission Milestone |
|---|---|---|---|
| **PUB-1** (Literature Review) | **Plan A** | Systematic literature screening completion only | End of Phase 16.1 |
| **PUB-2** (Main Empirical) | **Plan A** | Execution of `EXP-16.1-01..04, 08, 09` & `EXP-16.2-01..03` + Phase 17 stats | End of Phase 18 (Core track) |
| **PUB-3** (Resilience & Multi-GNSS) | **Plan A+** (software + free `1 Hz` IGS) | Formal Phase 14E closure audit + impairment proxy + `1 Hz` IGS download | Post-PUB-2 (or merged into PUB-2 if 14E deferred) |
| **PUB-4** (Physical Rover Field) | **Plan B** (extended) | Hardware procurement/loan, live CORS auth, `SEC-01..10`, field permits | Post-Phase 16.3 (non-blocking to thesis/PUB-1/PUB-2) |
