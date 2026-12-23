# Phase 15: Validity, Research Limitations, and Ethical Considerations

**Document ID:** `NLGCP-P15-VAL-005`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Baseline Preserved:** Phase 14D Scientific Closure Audit (`27fb3b7`) — **ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Date:** 2026-12-04  

---

## 1. Formal Validity Assessment and Mitigation Framework

### 1.1 Internal Validity
*Core Question: Can the experimental design rigorously establish that observed differences in positioning accuracy, FIX availability, or delivery continuity resulted from the evaluated NLGCP component or independent variable rather than confounding factors?*

| Threat to Internal Validity | Risk Level | Concrete NLGCP Example | Mitigation Built into Phase 15 Protocol |
|---|---|---|---|
| **Uncontrolled atmospheric / satellite-geometry differences between runs** | High | Comparing Baseline A and Baseline B on different UTC windows or elevation masks | Strict **matched-epoch paired design** (`EXP-16.1-03`, `16.2-01`) with identical rover RINEX, nav file, `rtklib.conf` (`config_sha256`), and `0` unmatched epochs. |
| **Target / ground-truth data leakage** | High | Using rover truth coordinates to position a VRS virtual station or train an atmospheric model | Programmatic fail-closed `assert_no_rover_leakage()`; autonomous epoch-0 SPP GGA for VRS placement; strict blind execution of `FalseFixGuard` (zero truth input). |
| **Non-linear solver bifurcation (`pos2-slipthres` knife-edge)** | High | Phase 14D closure audit proved 6 `|ΔGF| ≈ 0.050 m` MSM4 quantization crossings (`0.24–0.43 mm`) drove `0.323–0.830 m` `brdc_saas` float divergence | Retain `pos2-slipthres = 0.050 m`; test **H1** on physically appropriate `est-stec`; run automatic `-x 2` slip forensics on every matched divergence `> 5 cm`. |
| **Incomplete dual-frequency cell filtering asymmetry** | Medium | Phase 14C drops rising/setting single-frequency GPS cells (`1.77%` in 2011, `6.90%` in 2024) | Log exact excluded cell counts and compare mean `ns` between Baseline A and Baseline B in every run. |
| **Pseudoreplication in epoch-level inference** | High | Treating `2,880` autocorrelated Kalman-filter epochs as independent observations | Enforce block-bootstrap (`STAT-02`), daily-summary Wilcoxon (`STAT-03`), and arc-level escape bounds (`STAT-05`); report $N_{\text{eff}}$ alongside $N$. |
| **Guard threshold overfitting** | Medium | Tuning `FalseFixGuard` on 2011/2024 anchor days and claiming universal zero escapes | Lock Phase 14D `FalseFixGuardConfig` defaults before evaluating newly acquired Phase 16.2 hold-out datasets; report ablations separately. |
| **RTKLIB upstream RINEX 2.11 band-6/7/8 overflow** | Medium | Unmodified `RTKLIB v2.4.2-p13` (`src/rinex.c:730`) corrupts `obs->P[0]` on multi-band Galileo RINEX 2.11 (`EKAK00NGA`) | Document read-only derived staging (band 1/2/5 preservation) with SHA-256 verification and disclose explicitly in any post-14E multi-GNSS run. |

### 1.2 External Validity
*Core Question: To what extent can empirical results from the selected datasets and laboratory configurations be generalized to the wider Nigerian CORS infrastructure and real-world rover operations?*

| Dimension of Generalization | Current Limitation | Protocol Mitigation & Honest Claim Boundary |
|---|---|---|
| **Temporal & Seasonal Generalization** | Phase 14D evaluated only 2 dry-season/Harmattan days (`2011-12-05`, `2024-01-26`); equatorial TEC and wet troposphere peak sharply during equinoxes (Mar/Sep) and wet-season monsoons (Jun–Sep) | `EXP-16.2-01` expands to `≥12–16` stratified 2024 NIGNET days across all four Nigerian atmospheric seasons using already-archived local observations (`1,290` station-days). Claims remain explicitly bounded to observed seasons and solar-cycle epochs. |
| **Geographic & Baseline-Spacing Generalization** | Existing verified pairs span `105.6 km` (`EKAK–PHRI`) and `216.3 km` (`CGGT–OSGF`) — sparse compared to `<30 km` urban CORS clusters yet not covering all 36 Nigerian states | `EXP-16.2-02` incorporates IGS short-baseline (`<30 km`) equatorial controls and ultra-long (`470.9 km`) Nigerian pairs to characterize baseline scaling; regional extrapolation beyond observed baseline geometries is explicitly disclaimed. |
| **Static-Station-as-Kinematic Proxy** | Archived CORS rovers (`OSGF`, `PHRI00NGA`) sit on geodetic monuments with open-sky choke-ring antennas and zero physical motion, unlike handheld/vehicle rovers under canopy/urban multipath | Explicitly label archived kinematic runs as *static-monument kinematic-mode benchmarks* (isolating solver/atmospheric dynamics from multipath); separate from genuine dynamic trajectories (`EXP-16.2-05` and Phase 16.3). |
| **Loopback & Synthetic Impairment vs. Nigerian Cellular Networks** | Loopback `127.0.0.1` and synthetic `tc netem`/proxy impairments do not replicate real Nigerian GSM/3G/4G/5G carrier NAT timeouts, tower handovers, or bursty RF fading | Strictly label `EXP-16.1-06/07` as `SYNTHETIC NETWORK IMPAIRMENT — NOT REAL-WORLD FIELD OBSERVATIONS`; reserve field connectivity claims strictly for Phase 16.3 (`EXP-16.3-03`). |
| **Single-Engine (`RTKLIB`) vs. Commercial Rover Firmware** | Offline positioning uses solely `RTKLIB v2.4.2-p13`; commercial Trimble/Leica/Septentrio/u-blox engines use proprietary ambiguity resolution and cycle-slip algorithms | Protocol cross-checks RTCM decoding across 3 decoder families (`spec_decoder`, `RTKLIB`, `ESA gLAB` for `1005/1006`) and truth coordinates via independent `PRIDE PPP-AR`, while reserving commercial rover interoperability claims strictly for Phase 16.3 (`EXP-16.3-01`). |

### 1.3 Construct Validity
*Core Question: Do the chosen metrics genuinely measure the theoretical constructs (positioning accuracy, correction fidelity, FIX availability, integrity, bandwidth efficiency) without distortion?*

- **Accuracy vs. Parity Separation:** RTCM-to-direct-RINEX matched-epoch difference (`DV-02`) measures *pipeline encoding/transport fidelity* ONLY. Absolute positioning accuracy (`DV-01`) is measured strictly against independent `PRIDE PPP-AR` / IGS SINEX truth (`<3 mm` uncertainty). The two constructs are NEVER conflated.
- **FIX Availability vs. Positioning Availability Separation:** `M-FIX-01` ($N_{\text{FIX,guard}} / N_{\text{expected}}$) is ALWAYS reported side-by-side with `M-FIX-03` ($N_{\text{valid}} / N_{\text{expected}}$) and raw $N_{Q1,\text{raw}} / N_{\text{expected}}$. `100%` positioning availability is NEVER described as `100%` FIX availability.
- **Receiver FIX Status ≠ Positioning Accuracy:** Even in Phase 16.3, a commercial receiver reporting `RTK FIXED` is treated only as an *unverified solver claim* until compared against independent 24h static `PRIDE PPP-AR` / surveyed monument truth.
- **Expected-Epoch Denominator Integrity:** Fixes the Phase 14D closure audit caveat (`audit_rover_fix_stream` dividing by `len(epochs)` in committed `27fb3b7`) by mandating explicit `N_expected` denominators across all Phase 16 availability calculations.
- **Bandwidth Construct Alignment:** Wire-level NTRIP bytes (`M-NET-03`) include RTCM3 framing and HTTP chunking overhead, and `30 s` archive bitrates are strictly separated from `1 Hz` real-time bitrates (`EXP-16.2-04`).

### 1.4 Reliability and Reproducibility
*Core Question: Can an independent GNSS researcher execute the documented protocol and obtain numerically equivalent results?*

- Enforced via pinned binary SHA-256 digests (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`), immutable raw archive hashes verified by `nlgcp archive verify --verify-nested`, deterministic `config_sha256`, clean-Git-tree gating, fixed statistical RNG seeds (`B = 5,000`), and script-generated tables/figures with zero manual transcription.

---

## 2. Formal Register of Preserved Research Limitations

All Phase 14D Scientific Closure Audit limitations (`27fb3b7`) and structural research constraints are explicitly preserved below and MUST appear in every resulting thesis chapter and journal manuscript:

1. **Historical Datasets Do Not Represent the Entire Nigerian GNSS Environment:** Existing `2011` and `2024-01-26` datasets represent two historical dry-season dates across a small subset of NIGNET monuments and cannot by themselves generalize across Nigeria's full geographic, climatic, and solar-cycle diversity.
2. **Geographic & Baseline-Spacing Limitation:** Verified Nigerian archives exhibit `105–520+ km` spacing; sparse 2024 geometry (`4` stations on DOY `026`) forces exterior extrapolation (`BLOCKED_INVALID_GEOMETRY` for VRS), restricting interior-hull VRS validation to 2011 until denser modern Nigerian clusters are acquired.
3. **GPS-Only Baseline Cannot Establish Multi-GNSS Performance:** Committed Phase 14D (`27fb3b7`) validates GPS L1/L2 (`1005+1074`) single-base RTCM only (`24,168` GLONASS cells in 2011 and `66,115` GLONASS/Galileo/SBAS cells in 2024 excluded; `1006` height excluded). Multi-GNSS claims remain strictly unavailable until the uncommitted Phase 14E draft is formally committed, audited, and evaluated (`EXP-16.1-10`).
4. **Offline Post-Processing Does Not Establish Live Real-Time Operational Performance:** `30 s` batch `rnx2rtkp` via `convbin` RINEX 3.02 intermediate files introduces a secondary `0.001 cyc` (`0.19–0.24 mm`) rounding step and does not test continuous `1 Hz` real-time `rtkrcv`/rover operation, clock steering, or long-running daemon stability.
5. **Loopback RTCM Delivery Does Not Establish Public-Network Performance:** All Phase 14B–14D NTRIP deliveries ran on `127.0.0.1` loopback (`0%` loss, `<2 ms` local RTT); they validate framing and caster queuing only, not WAN/cellular performance.
6. **Software-Based Network Simulation Does Not Establish Field-Network Performance:** Phase 16.1 synthetic impairments (`EXP-16.1-06/07`) provide reproducible stress-response curves, not empirical measurements of Nigerian GSM/3G/4G/5G carrier networks.
7. **Receiver / Solver FIX Status Does Not Independently Establish Accuracy:** Wrong-integer false fixes up to `10.16 m` 3D occurred under `Q=1` in Phase 14D; `FalseFixGuard` blocked `49/49` (`100%`) in Phase 14D (`0` escapes) but empirically reduces rather than mathematically eliminates sub-`25 cm` wrong-integer risk, lacked live `ROTI`/`DOP` inputs in committed `27fb3b7`, and introduces `120–150 s` retrospective latency at `30 s` cadence (`min_persistence_epochs=5`).
8. **Physical Validation Blocked Until Hardware, CORS Access, and Control Points Are Secured:** Live external Nigerian CORS (`BLOCKED_EXTERNAL_ACCESS`), commercial rover hardware (`BLOCKED_HARDWARE_ACCESS`), and 7 open security items (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain unresolved; **`OPERATIONAL_APPROVED` remains strictly `FORBIDDEN`**.
9. **Single Independent MSM4 Semantic Decoder Limitation:** `ESA gLAB v6.0.0` verifies CRC-24Q and `1005/1006/1008` only (MSM4 unsupported); MSM4 observation decoding relies on clean-room `spec_decoder.py` plus unmodified `RTKLIB convbin`/`input_rtcm3` until a third-party open MSM4 decoder (e.g., BKG `BNC` or `pyrtcm`) or commercial receiver (`EXP-16.3-01`) is integrated.

---

## 3. Ethical, Legal, and Institutional Governance Considerations

Although NLGCP is a geodetic/engineering study involving no human clinical trials or personal medical data, rigorous academic and legal compliance is required across six domains:

| Governance Area | Concrete Requirement & Risk | Compliance Protocol |
|---|---|---|
| **1. Authorized CORS Infrastructure Access** | Connecting to NIGNET (OSGoF), SOGPOS (Sacredion), CORSLocate, or university NTRIP casters without authorization violates terms of service and Nigerian cybersecurity law (*Cybercrimes Act 2015*, amended 2024) | Enforce strict fail-closed `BLOCKED_EXTERNAL_ACCESS` (ADR-001 / B-09). Never probe, scan, or connect to external casters without written institutional MoU or paid commercial subscription; store credentials strictly in runtime env vars, never in Git or logs. |
| **2. Permission & Attribution for Archived GNSS Datasets** | Archived NIGNET (OSGoF), IGS, BKG, CDDIS, and CODE/WUM products carry attribution and redistribution restrictions | Document exact provenance and data-sharing terms in every `NLGCP-DATA-*.json` manifest; acknowledge OSGoF/NIGNET, IGS, BKG, and Wuhan University (PRIDE/WUM) explicitly in all manuscripts; never redistribute restricted third-party raw RINEX files publicly without written permission (share manifests, hashes, and analysis scripts instead). |
| **3. Data Ownership & Intellectual Property** | Clarify ownership of newly collected field observations, derived NLGCP code, and joint-institution datasets | Establish written data-sharing & authorship agreements (CRediT contributor roles) prior to multi-institution collaborations with OSGoF or university partners. |
| **4. Fieldwork Authorization & Site Access (Phase 16.3)** | Erecting tripods/antennas on public roads, government survey monuments, or private land without permission creates legal and safety liabilities | Obtain formal site access letters from OSGoF/state surveyor-general or university campus authorities prior to Phase 16.3; respect monument preservation rules (zero physical alteration to geodetic brass plaques). |
| **5. Institutional Research Ethics & Safety Review** | Verify whether host university requires an ethics exemption/clearance certificate for non-human-subject geodetic fieldwork and location-data publication | Submit Phase 15 protocol summary to supervisor and institutional research ethics committee for formal *exempt/minimal-risk* confirmation prior to Phase 16.3 fieldwork; anonymize any incidental private property coordinates if field trajectories pass non-public land. |
| **6. Scientific Integrity & Responsible Safety Claims** | Overclaiming centimeter RTK operational readiness in Nigeria could mislead surveyors or engineers into unsafe cadastral/construction decisions | Preserve `OPERATIONAL_APPROVED = FORBIDDEN`, report negative/inconclusive results transparently (e.g., `0%` FIX under `brdc_saas`, low sparse-VRS FIX availability, `0.323–0.830 m` GF slip sensitivity), and explicitly mark every synthetic fixture. |
