# Phase 15: Empirical Research Design — Nigeria GNSS Correction Platform (NLGCP)

**Document ID:** `NLGCP-P15-RD-001`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Repository Baseline Audited:** Committed Phase 14D Scientific Closure Audit `27fb3b7` (`phase14d/scientific-closure-audit`, branched from verified Phase 14D HEAD `9950878`)  
**Phase 14D Closure Status:** **ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Operational Approval State:** `FORBIDDEN` (`OPERATIONAL_APPROVED = False`, `live_cors = False`, `127.0.0.1` loopback laboratory boundary)  
**Date:** 2026-12-04  

> **Epistemic Status Notice:** This document defines a *proposed* empirical research design for Phase 16 and subsequent analysis/publication phases. Existing evidence cited in Section 1 comes strictly from verified, committed repository artifacts up to commit `27fb3b7`. No Phase 16 experiment has been executed, no physical rover test has been conducted, and no operational approval is claimed.

---

## 1. Preliminary Repository and Research Audit (Actual Research Baseline)

Before specifying the Phase 15 research design, the repository source tree, Git history, automated tests, datasets, research archive, and Phase 14A–14D documentation were independently cross-checked.

### 1.1 Repository, Branch, and Working-Tree Cross-Check

- **Committed Verified Scientific Baseline (`27fb3b7`):** The latest committed scientific milestone is the independent **Phase 14D Scientific Closure Audit** (`phase14d/scientific-closure-audit`, commit `27fb3b7`, test commit `38758dc`), built directly on verified Phase 14D HEAD `9950878` (`phase14/generated-rtcm-positioning-validation`), Phase 14C HEAD `5e2f5c4` (`phase14/gnss-processing-integration`), Phase 14B HEAD `21c1bc9` (`phase14/historical-replay-runtime`), and pre-Phase-14 consolidation `51ef8e1`.
- **Uncommitted Working-Tree State Observed on `phase14/multignss-realtime-ntrip-validation`:** The active Git checkout (`phase14/multignss-realtime-ntrip-validation` pointing at `27fb3b7`) contains **uncommitted, unaudited Phase 14E draft work** (`services/correction-service/src/nlgcp_correction_service/{multignss_rtcm,realtime_streaming,monitoring_metrics,phase14e_validation}.py`, `scripts/run_phase14e_multignss_realtime_validation.py`, `services/correction-service/tests/test_phase14e_multignss_realtime.py`, and 5 unstaged modified files including `network_iar.py` adding `expected_epochs` to `audit_rover_fix_stream()`). **Governance rule:** Because this Phase 14E work is uncommitted and unaudited, it is classified as *Draft / Uncommitted* and is **not** counted as validated baseline evidence in Phase 15. Any Phase 16 experiment relying on multi-GNSS RTCM (`1006`/`1020`/`1084`/`1094`) or real-time `str2str`/`rtkrcv` streaming is explicitly gated on formal commit and independent audit of Phase 14E.
- **Documentation Currency Discrepancy Identified:** Several B-00 central summary documents (`docs/research/DATASET_CATALOGUE.md`, `LIMITATIONS_REGISTER.md`, `PUBLICATION_EVIDENCE_MAP.md`, `docs/project/RESEARCH_OBJECTIVES.md`, and `docs/operations/*.md`) were last updated on `2026-11-26` (prior to Milestones B-03–B-09, the Integer-Preserving Fixed-VRS Sprint, NLGCP-E2E-01, Phase 13, and Phases 14B–14D). Their claims (e.g., `FIX = 0.0%` globally or absent 2011 PPP verification) are superseded by later verified reports (`b04_coordinate_verification_report.md`, `b03_network_iar_validation.md`, `integer_preserving_fixed_vrs_synthesis.md`, `nlgcp_e2e_system_validation.md`, `phase14d_generated_rtcm_positioning_validation.md`, and `phase14d_scientific_closure_audit.md`). Per Phase 15 repository-safety rules, those existing files were not overwritten; proposed reconciliation updates are logged in the Phase 15 Completion Report.
- **Automated Test Verification (Read-Only Cross-Check):** In the sandboxed workspace (without mounted external `/home/excellence/nlgcp-data` or `RTKLIB_SOURCE`), the Phase 14 test subset executed `17 passed, 6 skipped` (all 6 skips explicitly due to unmounted external archive/audit files). The committed Phase 14D closure audit recorded `17 passed, 0 skipped` on Phase 14C/14D/audit with `RTKLIB_SOURCE`, `924 passed, 0 skipped` across the full repository `pytest` suite (Phase 14D), `66/66` Vitest frontend tests, Ruff clean, strict `mypy` clean (`301` files), and `.venv/bin/nlgcp archive verify --verify-nested` exit `0` (`18/18` datasets, `24/24` artifacts + `311` nested B-02 outputs, `5/5` hashed tools, `0` mismatches).

### 1.2 Seven-Category Baseline Classification Matrix

| Baseline Category | Verified Status in Repository (`27fb3b7`) | Primary Supporting Evidence |
|---|---|---|
| **1. Developed Software & Infrastructure** | Modular multi-language monorepo: Phase 2 station/manifest tooling; Phase 3 single-base RTKLIB `v2.4.2-p13` runner; Phase 4 GNSS QC engine (`nlgcp_gnss_qc`); Phase 5 offline NRTK; Phase 6 atmospheric/spatial error engine + B-05 causal filters (`CausalIonoFilter`, `CausalTropoZwdFilter`); Phase 7 experimental FLOAT VRS & Fixed-VRS (`fixed_vrs.py`, `network_iar.py` 2-ZWD IAR & `FalseFixGuard`); Phase 8 fail-closed hybrid decision engine; Phase 9 RTCM framing/replay (`CRC-24Q`); Phase 10 Go/Python ingestor + B-09 Stage A recorded ingestion; Phase 11/B-06 RTCM 3.2 encoders (`1005/1006/1007/1008/1020/1033/1074/1084/1094/1230`, `1124` declared only) & clean-room `spec_decoder.py`; Phase 12 loopback NTRIP v2/v1 caster/client (`127.0.0.1`); Phase 13 Operations Centre & Customer Portal frontends; Phase 14B historical RTCM replay; Phase 14C raw-RINEX-to-RTCM processing manager; Phase 14D end-to-end validation engine & closure audit runner; B-00 `nlgcp archive` provenance CLI. *(Uncommitted Phase 14E draft excluded from baseline.)* | `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `services/correction-service/`, `research/`, `apps/{api,web}/` |
| **2. Experimentally Demonstrated (Archived Authentic Data)** | (a) PRIDE PPP-AR `3.2.8` coordinate verification of `9/9` Mar 2011 (`IGS05`, 2-day rep `2.64–13.08 mm`), `8/9` Dec 2011 (`IGS08`, 4-day rep `1.35–2.98 mm`; `RUST` rejected for L2/P2=0%), and `4/4` Jan 2024 (`IGS20`, `<0.6 mm` formal 1-σ) Nigerian stations; (b) `583/583` (`100.0%`) exact zero narrow-lane integer triangle closures across 22 Nigerian triangles (2011); (c) Phase 14D single-base GPS L1/L2 RTCM `1005+1074` loopback pipeline on `2011_cggt_osgf` (`216.291 km`) and `2024_ekak_phri` (`105.553 km`): `100%` byte-exact (`2,881/2,881` frames, `541,872 B` / `530,190 B`), `0.047–0.062 mm` ARP error, `100%` (`2,880/2,880`) RINEX 3.02 reconstruction, **`0.57–2.52 mm` static / `1.52–5.31 mm` kinematic** matched-epoch H diff RMS vs direct RINEX under `est-stec` (`563–1,065` guard-validated FIX at `0.96–2.11 cm` H RMS, `19.514%–36.979%` FIX availability); (d) `FalseFixGuard` blocked `49/49` (`100%`) true wrong-integer false fixes (up to `10.16 m` 3D) with `0 / 6,191` accepted escapes (worst accepted error `4.45 cm` H / `15.92 cm` 3D); (e) First genuine cm VRS RTK FIX on 2011 interior hulls (`14–189` guard FIX, `2.31–4.68 cm` H, `0` escapes in primary configs, `0.5%–7.4%` full-day FIX); (f) Forensic causal proof of 6 knife-edge `|ΔGF| ≈ 0.050 m` MSM4 quantization crossings (`G04@01:06:00Z` + 5 subsequent crossings) driving 2024 `brdc_saas` float divergence (`0.323 m` sta / `0.830 m` kin). | `phase14d_generated_rtcm_positioning_validation.md`, `phase14d_scientific_closure_audit.md`, `b04_coordinate_verification_report.md`, `b03_network_iar_validation.md`, `integer_preserving_fixed_vrs_synthesis.md` |
| **3. Simulated or Replayed Only** | Loopback `127.0.0.1` NTRIP v2.0/v1.0 streaming (`NLGCP_TEST`, `NLGCP_VRS_EXP`, `248.6–342.6 KB/s`, `0` packet loss); Phase 14B historical RTCM stream replay (`0.1×–10000×`); synthetic unit/fault tests (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`) for RTCM `1006/1007/1008/1020/1033/1084/1094/1230`; Phase 14D closure audit synthetic-diagnostic perturbations (Configs C, D1, D2); Stage A recorded RTCM ingestion; E2E-01 local Compose stack (`PostGIS`, `NATS`, `Redis`, `gnss-ingestor`, `FastAPI`, `Next.js`) and failure-injection suite. | `phase14d_scientific_closure_audit.md` (§9), `nlgcp_e2e_system_validation.md`, `b06_multignss_rtcm_expansion.md`, `b09_live_cors_integration_assessment.md` |
| **4. Validated Using Archived Observations** | Offline `30 s` post-processing (`rnx2rtkp v2.4.2-p13`) on two verified historical anchor epochs (`2011-03-20/21`, `2011-12-05` `IGS05`/`IGS08`; `2024-01-26` `IGS20`) with independent PRIDE PPP-AR `3.2.8` truth coordinates and 3-decoder RTCM protocol verification (`spec_decoder.py`, `RTKLIB convbin/input_rtcm3`, `ESA gLAB v6.0.0` for `1005/1006/1008` + CRC-24Q). | `EVIDENCE_INDEX.md`, `b07_independent_protocol_validation.md`, `phase14d_scientific_closure_audit.md` |
| **5. Not Yet Tested with Physical GNSS Rover** | Commercial multi-constellation GNSS receiver RTCM ingestion & RTK ambiguity fixing (Trimble, Leica, Septentrio, u-blox, Tersus, ComNav); antenna phase-center offset/variation (`PCO`/`PCV`) verification in field; over-the-air cellular (3G/4G/5G) NTRIP correction delivery; dynamic kinematic rover trajectories; independent surveyed Nigerian geodetic control-monument ground truth; `1 Hz` continuous real-time positioning. Status: **`BLOCKED_HARDWARE_ACCESS` / `NOT_STARTED`**. | `docs/operations/FIELD_VALIDATION_STATUS.md`, `phase14d_scientific_closure_audit.md` (§16) |
| **6. Operationally Incomplete** | Live external Nigerian CORS ingestion (`NIGNET_OSGOF`, `SOGPOS_SACREDION`, `CORSLOCATE_NG` = `BLOCKED_EXTERNAL_ACCESS`); 7 open Phase 15 security items (`SEC-01` TLS, `SEC-02` auth/RBAC, `SEC-06` Compose/NATS/Redis auth, `SEC-08`, `SEC-10` containerization/scanning, `SEC-12`, `SEC-13` slow-consumer eviction); Customer Portal backend/provisioning; production deployment (`127.0.0.1` loopback boundary enforced); `OPERATIONAL_APPROVED = FORBIDDEN`; operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`. | `docs/operations/DEPLOYMENT_STATUS.md`, `SECURITY_STATUS.md`, `nlgcp_e2e_system_validation.md` |
| **7. Preserved Phase 14D Scientific Closure Limitations** | (1) RTCM-to-direct-RINEX parity (`0.57–5.31 mm`) proves *encoding/transport/reconstruction fidelity*, **not** standalone absolute positioning accuracy; (2) `100.0%` positioning availability counts all solved epochs (`FLOAT` + rejected `Q=1`), **not** `100%` FIX availability (`19.514%–36.979%` under `est-stec`; `0.000%` under `brdc_saas`); (3) GPS L1/L2 (`1005+1074`) single-base only (GLONASS/Galileo excluded, `1006` height excluded); (4) offline `30 s` batch via `convbin` RINEX 3.02 intermediate (not `1 Hz` live `rtkrcv`); (5) `105.6–216.3 km` spacing limits FIX availability; (6) `FalseFixGuard` lacked live `ROTI`/`DOP` inputs in Phase 14D, uses `len(epochs)` denominator in committed `27fb3b7`, incurs `120–150 s` retrospective latency at `30 s` (`min_persistence_epochs=5`), and empirically reduces—rather than mathematically guarantees absence of—sub-`25 cm` wrong-integer biases; (7) geographic & seasonal representativeness limited to two historical dates (`2011-12-05`, `2024-01-26`) plus exploratory `2011-03-20`. | `docs/research/phase14d_scientific_closure_audit.md` (§11–16, §19–20) |

---

## 2. Central Research Problem

### 2.1 Research Background

Precise centimeter-level Global Navigation Satellite System (GNSS) positioning via Real-Time Kinematic (RTK) and Network RTK (NRTK) depends on timely delivery of differential carrier-phase and pseudorange corrections—typically formatted in RTCM Standard 10403.3 (Version 3) and streamed over IP via NTRIP (RTCM Standard 10410.1; Weber et al., 2005; Landau et al., 2002; Teunissen & Montenbruck, 2017). In dense mid-latitude Continuously Operating Reference Station (CORS) networks (inter-station spacing `30–70 km`), commercial Virtual Reference Station (VRS) and single-base services routinely achieve rapid centimeter-level integer ambiguity resolution (FIX) over broadband cellular networks.

Nigeria operates a national CORS backbone—the Nigerian GNSS Reference Network (NIGNET), established by the Office of the Surveyor General of the Federation (OSGoF) as part of AFREF (Jatau et al., 2010)—alongside emerging commercial CORS deployments. However, positioning in Nigeria confronts four compounding technical and operational constraints:

1. **Sparse Reference-Station Geometry:** Verified inter-station baselines commonly span `105–520+ km` (e.g., `EKAK00NGA–PHRI00NGA` `105.6 km`, `CGGT–OSGF` `216.3 km`, `ABFC00NGA–MGBO00NGA` `>700 km`), well beyond conventional single-base RTK decorrelation limits (`<20–30 km`; Henning, 2014).
2. **Equatorial Ionospheric Dynamics & Tropical Tropospheric Gradients:** Nigeria lies beneath the low-latitude Equatorial Ionization Anomaly (EIA), experiencing steep spatial TEC gradients and severe post-sunset ionospheric irregularities/plasma bubbles (Bolaji et al., 2012; Pi et al., 1997; NLGCP Phase 6 observed `ROTI` surges up to `3.07 TECU/min` during `19:00–23:00 UTC`), coupled with a `~12.6 cm` coastal-to-Harmattan zenith wet delay (ZWD) gradient.
3. **Constrained Mobile Network Connectivity:** Field rovers in peri-urban and rural Nigeria frequently operate over bandwidth-constrained, variable-latency, lossy 2G/3G/4G links where oversized multi-GNSS correction streams or fragile reconnection handling degrade correction age (`age_s`) and induce ambiguity loss.
4. **False-Fix Vulnerability & Provenance Deficits:** Unmodeled long-baseline equatorial ionospheric gradients trigger wrong-integer ambiguity fixes (`Q=1` false fixes up to `10.16 m` 3D observed in Phase 14D `brdc_saas` runs) and subtle RTCM quantization threshold interactions (Phase 14D closure audit: 6 knife-edge `|ΔGF| ≈ 0.050 m` crossings).

The Nigeria GNSS Correction Platform (NLGCP) was engineered as an open, source-independent, fail-closed, auditable correction architecture separating control-plane observability from real-time RTCM/NTRIP correction transport. Following Phase 14D scientific closure (`ACCEPTED WITH DOCUMENTED LIMITATIONS`), the project requires a disciplined empirical research design to transition from engineering verification to publishable scientific evaluation.

### 2.2 Scoping of Research Dimensions (Primary vs. Secondary vs. Future Field)

Not every NLGCP capability belongs in the primary empirical study. Evaluating too many heterogeneous factors simultaneously would dilute statistical power and conflate distinct validation tiers. The 11 candidate dimensions are triaged as follows:

| Tier | Research Dimensions Included | Target Phase(s) | Target Output | Rationale |
|---|---|---|---|---|
| **Primary (Central to Main Empirical Study)** | (1) GNSS correction generation & delivery architecture (Direct RINEX vs. Single-Base RTCM vs. Integer-Preserving Fixed-VRS RTCM); (2) RTCM 3.x message integrity & observation reconstruction; (3) Correction delivery efficiency & bandwidth consumption; (4) Positioning performance (E/N/U/H/V/3D error) on Nigerian baselines; (5) FIX availability vs. positioning availability (strict denominator separation); (6) False-fix detection & protection (`FalseFixGuard`) | Phase 16.1 (core) & Phase 16.2 | Publication 2 (Main Empirical Research Paper) | Directly testable with verified NLGCP software, pinned `RTKLIB v2.4.2-p13`, independent `PRIDE PPP-AR` truth, and authentic archived Nigerian GNSS datasets without blocking on physical hardware. |
| **Secondary (Focused Systems & Multi-GNSS Evaluation)** | (7) Correction latency, jitter, packet loss & interrupted-connection recovery under controlled synthetic network impairment; (8) Multi-GNSS RTCM/processing capability (GPS + GLONASS + Galileo), *contingent on formal commit & audit of Phase 14E*; (9) Computational resource efficiency | Phase 16.1 (impairment & multi-GNSS sub-studies) | Publication 3 (Network Efficiency, Resilience & Multi-GNSS Study) | Synthetic WAN impairment (`tc/netem` / proxy fault injection) is methodologically distinct from archived GNSS observation processing and must not be conflated with authentic field connectivity. |
| **Field / Future Validation** | (10) Suitability for live Nigerian CORS infrastructure & physical rover applications (hardware receiver interoperability, over-the-air cellular NTRIP, surveyed monument accuracy) | Phase 16.3 | Publication 4 (Physical CORS-to-Rover Field Validation) | Requires external hardware, institutional CORS agreements, and surveyed benchmarks (`BLOCKED_HARDWARE_ACCESS`, `BLOCKED_EXTERNAL_ACCESS`); isolated so Phases 16.1–16.2 are never blocked. |
| **Explicitly Out of Scope (Phase 15–16)** | Production TLS/IAM security deployment (`SEC-01`–`SEC-13`), commercial billing/Customer Portal backend, national-scale concurrency claims, `OPERATIONAL_APPROVED` certification | Post-Phase 16 engineering | Engineering / Security deliverables | Separate engineering release track; never mixed with empirical GNSS research claims. |

### 2.3 Research Problem Statement

Despite the existence of national CORS monuments in Nigeria (NIGNET) and commercial RTCM/NTRIP technologies, there is a lack of rigorously verified, reproducible empirical evidence establishing whether an open, locally adapted GNSS correction service architecture can: (i) encode, transport, and reconstruct standards-compliant RTCM 3.x differential corrections with millimeter-level observation fidelity and low bandwidth overhead; (ii) sustain safe, false-fix-protected relative positioning and quantifiable FIX availability across Nigeria's sparse (`100–250+ km`) equatorial baselines; and (iii) maintain bounded degradation under constrained, lossy network conditions typical of developing-region connectivity. Existing studies rarely separate transport integrity from absolute positioning accuracy, frequently conflate positioning availability with validated FIX availability, overlook temporal autocorrelation in epoch-by-epoch GNSS error series, and lack transparent protection against wrong-integer false fixes under equatorial ionospheric gradients.

### 2.4 Research Aim

To design and execute a rigorous, reproducible empirical evaluation of the Nigeria GNSS Correction Platform (NLGCP) that quantifies its RTCM correction integrity, bandwidth efficiency, network resilience, false-fix protection, and positioning performance across software-controlled, archived Nigerian CORS, and (prospectively) physical rover validation tiers.

### 2.5 General Research Objective

To evaluate the technical feasibility, correction fidelity, bandwidth efficiency, false-fix resilience, and positioning performance of the NLGCP GNSS correction service architecture under Nigerian baseline geometry, equatorial atmospheric conditions, and constrained network profiles using reproducible empirical protocols.

### 2.6 Specific Research Objectives (Measurable)

- **SO-1 (RTCM Generation, Integrity & Reconstruction Fidelity):** To quantify byte-level transport integrity (CRC-24Q pass rate, frame loss), ARP coordinate fidelity (`mm`), observation reconstruction fidelity (`mm` pseudorange / `mm` carrier phase), and matched-epoch positioning parity (`mm` H/V/3D RMS difference vs. direct RINEX) of NLGCP-generated RTCM 3.2 streams across single-base and VRS configurations.
- **SO-2 (Bandwidth Efficiency & Correction Delivery Overhead):** To measure and compare correction stream bitrate (`bit/s`), bytes per epoch, daily session data volume (`MB/24 h`), and positioning-accuracy-per-kilobyte trade-offs across RTCM message profiles (MSM4 vs. alternative cadences/constellation subsets and VRS vs. single-base streams).
- **SO-3 (Positioning Accuracy, FIX Availability & False-Fix Protection on Archived Nigerian Baselines):** To evaluate horizontal, vertical, and 3D positioning errors (RMS, mean, SD, p95, max), denominator-explicit positioning availability and guard-validated FIX availability (`% of expected epochs`), and `FalseFixGuard` true-positive rejection rate and escape rate against independent `PRIDE PPP-AR` reference coordinates across archived Nigerian CORS baselines (`2011`, `2024`, and newly acquired Nigerian/IGS datasets).
- **SO-4 (Network Degradation Resilience & Multi-GNSS Sensitivity under Controlled Software Conditions):** To quantify the effect of controlled synthetic network impairments (bandwidth caps, added latency, packet loss, connection outages) on correction age (`age_s`), delivery continuity, FIX recovery time, and positioning error degradation, and—once Phase 14E is formally audited—to measure the effect of multi-GNSS (`GPS+GLONASS+Galileo`) vs. `GPS-only` RTCM streams on FIX availability and positioning accuracy.
- **SO-5 (Prospective Physical CORS-to-Rover Field Validation Protocol):** To define an ISO 17123-8–aligned, non-blocking field validation protocol for evaluating NLGCP live NTRIP correction delivery against independent surveyed control monuments using physical RTK-capable GNSS rovers once hardware and institutional CORS access are secured.

### 2.7 Research Questions

- **RQ-1:** To what extent does NLGCP's end-to-end RTCM 3.2 generation, loopback NTRIP delivery, and independent decoding/reconstruction preserve carrier-phase and pseudorange information relative to direct RINEX processing across Nigerian long baselines (`>100 km`), and under what processing configurations do RTCM quantization effects induce positioning divergence?
- **RQ-2:** How do RTCM message profile, update interval, and constellation configuration affect correction stream bandwidth consumption (`bit/s`, `MB/session`) and local computational overhead, and what minimum bandwidth envelope sustains uncompromised correction delivery?
- **RQ-3:** Across authentic archived Nigerian CORS baselines spanning distinct epochs, reference frames, geometries, and equatorial ionospheric regimes (`ROTI`), what positioning accuracy (`H/V/3D` RMS and p95), expected-epoch FIX availability, and false-fix protection performance (`FalseFixGuard` detection and escape rates) are achieved by NLGCP single-base and integer-preserving VRS correction streams compared with direct RINEX and standard broadcast-ionosphere baselines?
- **RQ-4:** Under controlled synthetic network impairments (latency `50–2,000 ms`, packet loss `0.5%–10%`, bandwidth throttling `2–32 kbps`, and `15–120 s` disconnections), how do NLGCP NTRIP delivery continuity, correction age (`age_s`), FIX continuity, recovery time, and positioning error degrade, and does multi-GNSS (`G+R+E`) RTCM expansion (post-Phase 14E closure) significantly improve FIX availability over GPS-only (`1074`) baselines?
- **RQ-5 (Prospective — Phase 16.3):** When connected to an authorized physical Nigerian CORS reference station and commercial RTK rover over operational cellular networks, does NLGCP achieve reproducible, guard-verified RTK positioning relative to independent static PPP-AR / surveyed control monuments in accordance with ISO 17123-8 field testing procedures?

### 2.8 Research Hypotheses (Where Statistically Appropriate)

Hypotheses are formulated only for comparative quantitative research questions where paired or factorial experimental data permit formal statistical testing (accounting for temporal autocorrelation via block resampling / HAC inference; see `phase15_statistical_analysis_plan.md`). Descriptive engineering characterization questions (e.g., byte-exact loopback integrity, resource profiling) are evaluated against explicit operational/protocol verification criteria rather than contrived null hypotheses.

- **H1 (RTCM-to-Direct-RINEX Non-Inferiority under `est-stec` — addresses RQ-1):**
  - $H_{0,1}$: Under ionosphere-estimated long-baseline processing (`est-stec + est-ztd`, `pos2-slipthres = 0.050 m`), the matched-epoch horizontal positioning RMS difference between NLGCP RTCM-mediated processing and direct RINEX processing exceeds a practical equivalence margin $\Delta_{\text{eq}} = 10\text{ mm}$ ($\text{RMS}_{\Delta H} \ge 0.010\text{ m}$).
  - $H_{1,1}$: $\text{RMS}_{\Delta H} < 0.010\text{ m}$ (millimeter-level non-inferiority across matched 24-hour epochs).
  - *Justification of $\Delta_{\text{eq}} = 10\text{ mm}$:* Derived from RTCM MSM4 quantization physics (`0.558 mm` fine phase LSB) and typical geodetic RTK horizontal noise floors (`10 mm + 1 ppm`; Henning, 2014; Teunissen & Montenbruck, 2017); Phase 14D observed `0.57–5.31 mm` on two baselines, providing empirical plausibility without circularly proving generalization to new datasets.
- **H2 (Ionospheric Modeling Strategy Effect on Long Nigerian Baselines — addresses RQ-3):**
  - $H_{0,2}$: On Nigerian baselines exceeding `100 km`, RTCM-mediated long-baseline `est-stec + est-ztd` processing produces no reduction in 3D positioning error and no increase in guard-validated FIX availability compared with `standard_brdc_saas`.
  - $H_{1,2}$: `est-stec + est-ztd` produces a statistically significant reduction in paired block-level 3D error and a significant increase in expected-epoch guard-validated FIX availability ($\alpha = 0.05$, Holm-Bonferroni adjusted).
- **H3 (`FalseFixGuard` False-Fix Risk Reduction — addresses RQ-3):**
  - $H_{0,3}$: Applying the blind `FalseFixGuard` filter to raw solver `Q=1` solutions does not reduce the empirical false-fix rate (proportion of accepted FIX epochs exceeding `0.25 m` H or `0.40 m` 3D truth error) relative to unguarded raw `Q=1`.
  - $H_{1,3}$: `FalseFixGuard` significantly reduces the accepted false-fix rate relative to unguarded `Q=1` while retaining verified true FIX epochs.
- **H4 (Network Impairment Degradation & Threshold Behavior — addresses RQ-4):**
  - $H_{0,4}$: Controlled synthetic packet loss (`0–10%`) and latency (`0–2,000 ms`) have no monotonic effect on correction age (`age_s`), FIX availability, or kinematic horizontal positioning error.
  - $H_{1,4}$: Increasing synthetic packet loss and latency monotonically increase correction age (`age_s`) and degrade kinematic positioning accuracy / FIX continuity, with a measurable inflection threshold tied to RTKLIB's `pos2-maxage` (`30 s`) and TCP retransmission dynamics.
- **H5 (Multi-GNSS vs. GPS-Only FIX Availability — addresses RQ-4, gated on Phase 14E closure):**
  - $H_{0,5}$: On Nigerian baselines where multi-constellation observations are available (`2024` and newly acquired multi-GNSS archives), multi-GNSS RTCM (`1006 + 1020 + 1074 + 1084 + 1094`) yields no increase in expected-epoch guard-validated FIX availability relative to GPS-only RTCM (`1005 + 1074`).
  - $H_{1,5}$: Multi-GNSS RTCM significantly increases expected-epoch guard-validated FIX availability (primarily by mitigating `low_sats` guard rejections) without increasing false-fix escapes.

### 2.9 Expected Research Contributions

1. **Methodological Contribution:** A reproducible, multi-tier GNSS correction evaluation protocol that explicitly decouples software/transport fidelity from archived geodetic accuracy and physical rover validation, enforces denominator-explicit FIX availability accounting, and addresses temporal autocorrelation (pseudoreplication) in epoch-level GNSS statistics.
2. **Empirical Geodetic Contribution:** Multi-epoch, multi-baseline empirical characterization of RTCM 3.2 correction fidelity, MSM4 quantization boundary sensitivity (`pos2-slipthres` under equatorial ionospheric gradients), bandwidth profiles, and `FalseFixGuard` false-fix suppression on sparse Nigerian CORS baselines (`105–250+ km`).
3. **Systems & Architectural Contribution:** Quantitative bandwidth-efficiency and synthetic network-resilience profiles for an open-source, fail-closed NTRIP/RTCM correction architecture tailored to constrained developing-region connectivity.
4. **Reproducibility Contribution:** Open, SHA-256-verified research archive conventions (`nlgcp archive`) and versioned experiment manifests linking every published figure and table directly to raw data digests, pinned `RTKLIB`/`PRIDE PPP-AR` binaries, and Git commits.

### 2.10 Research Significance

- **National Geodetic & Surveying Relevance (Nigeria/AFREF):** Provides OSGoF, Nigerian universities, and private CORS operators with evidence-based guidance on achievable RTK/NRTK performance, baseline spacing thresholds, and atmospheric estimation requirements for NIGNET and regional CORS networks.
- **Developing-Region GNSS Literature:** Addresses an under-researched operational regime—the intersection of sparse CORS spacing, low-latitude equatorial ionospheric irregularities, and constrained cellular networks—using open, reproducible tooling rather than proprietary black-box software.
- **Safety-Critical Positioning Integrity:** Quantifies wrong-integer false-fix risks and practical blind-guard mitigation strategies for surveying, mapping, precision agriculture, and infrastructure monitoring.

### 2.11 Research Scope, Delimitations, and Assumptions

- **Scope:** Software-based RTCM/NTRIP evaluation (`Phase 16.1`), archived authentic CORS/IGS evaluation (`Phase 16.2`), and a fully specified prospective physical rover field protocol (`Phase 16.3`).
- **Delimitations (Intentional Exclusions):**
  - Does not claim operational service readiness (`OPERATIONAL_APPROVED` remains `FORBIDDEN`).
  - Does not test production TLS/IAM security hardening or multi-tenant commercial billing (deferred to security engineering).
  - Does not include BeiDou MSM4 (`1124`) positioning unless authentic Nigerian BeiDou archives and audited encoders become available (`1124` is currently `DECLARED` only).
  - Does not substitute synthetic network impairment results for real Nigerian cellular network performance.
- **Core Scientific Assumptions:**
  1. **Reference-Frame Consistency:** All coordinate comparisons occur strictly within identical IGS realizations and epochs (`IGS05` within Mar 2011, `IGS08` within Dec 2011, `IGS20` within 2024; Altamimi et al., 2023), or via documented 14-parameter Helmert transformations where cross-epoch comparison is unavoidable.
  2. **Independent Ground Truth Dominance:** Reference coordinates derived from static `PRIDE PPP-AR` (`<1–3 mm` 3D uncertainty; Geng et al., 2019) are at least one order of magnitude more precise than the evaluated RTK/FLOAT errors (`1–150 cm`), ensuring residuals reflect rover positioning error rather than truth noise.
  3. **Antenna Height / ARP Consistency:** Base and rover antenna reference points (`DELTA H`, e.g., `0.1710 m` in NIGNET archives) are explicitly tracked and matched between direct and RTCM-mediated paths (`1005` + explicit ARP vs. `1006`).
  4. **Deterministic Software Execution:** Pinned binaries (`RTKLIB v2.4.2-p13` `rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`, `PRIDE PPP-AR 3.2.8`) behave deterministically given identical inputs and configuration hashes (verified bit-exact in Phase 14D closure audit).

---

## 3. Conceptual and Experimental Framework

### 3.1 Conceptual Framework Diagram

```mermaid
flowchart LR
    subgraph IV["Independent Variables (Experimental Factors)"]
        IV1["Correction Architecture\n(Direct RINEX | Single-Base RTCM | Fixed-VRS RTCM)"]
        IV2["RTCM Profile & Cadence\n(1005/1006 + 1074 | Multi-GNSS | 1s/5s/30s)"]
        IV3["Processing Strategy & Mode\n(brdc_saas vs est_stec | Static vs Kinematic)"]
        IV4["Network Condition\n(Clean Loopback | Synthetic BW/Latency/Loss/Outage)"]
        IV5["Baseline & Atmospheric Regime\n(Baseline Length km | Diurnal ROTI/ZWD)"]
    end

    subgraph SYS["NLGCP System Under Evaluation"]
        S1["Phase 4 QC &\nFrame/Coord Gate"]
        S2["Correction Generation\n(Phase 14C Single-Base /\nFixed-VRS 2-ZWD IAR)"]
        S3["RTCM 3.2 Encoding &\nNTRIP v2.0 Caster/Client"]
        S4["3-Stage Decode &\nPinned RTKLIB Solver"]
        S5["Blind FalseFixGuard\n(Multi-Gate Integrity)"]
        S1 --> S2 --> S3 --> S4 --> S5
    end

    subgraph CTRL["Control Variables (Held Constant)"]
        C1["Verified Same-Frame ARP Truth\n(PRIDE PPP-AR, WGS84 ENU)"]
        C2["Pinned RTKLIB v2.4.2-p13\n(elmask=15°, slipthres=0.050m)"]
        C3["Matched Observation Windows\n& Broadcast/Precise Orbits"]
    end

    subgraph DV["Dependent Variables (Measured Outcomes)"]
        DV1["RTCM Integrity\n(CRC-24Q, ARP err, Obs diff)"]
        DV2["Network & Resource Efficiency\n(Bitrate, MB/24h, Latency, CPU/RAM)"]
        DV3["Positioning Accuracy\n(E/N/U/H/V/3D RMS, p95, Max)"]
        DV4["FIX & Integrity Performance\n(Expected-Epoch FIX%, TTFF,\nFalse-Fix Det% & Escape Rate)"]
    end

    IV1 --> S2
    IV2 --> S3
    IV3 --> S4
    IV4 --> S3
    IV5 --> S1
    CTRL -.-> SYS
    S3 --> DV1
    S3 --> DV2
    S4 --> DV3
    S5 --> DV4
```

### 3.2 Variable Operationalization Tables

#### Table 3A — Independent Variables

| Var ID | Variable | Definition | Levels / Operational Range | Measurement / Assignment Method | Unit | Data Source | Experimental Control Method |
|---|---|---|---|---|---|---|---|
| `IV-01` | Correction delivery architecture | Source and pathway of differential corrections supplied to rover solver | `Direct RINEX (Baseline A)`, `Single-Base RTCM (Baseline B)`, `Fixed-VRS RTCM (Baseline C)` | Explicit experimental treatment assignment in versioned run config | Categorical | NLGCP pipeline config | Identical rover RINEX, nav, and `rnx2rtkp` config across paired arms |
| `IV-02` | RTCM message configuration | Set of RTCM 3.2 message types and broadcast intervals | `1005+1074` (GPS-only); `1006+1020+1074+1084+1094` (Multi-GNSS, post-14E); ARP cadence `10 s / 30 s / 60 s` | Programmatic encoder configuration; verified by `spec_decoder` inventory | Categorical / s | `gnss_processing.py`, `fixed_vrs.py` (`multignss_rtcm.py` post-14E) | Fixed station ID (`1001`), deterministic `config_sha256` |
| `IV-03` | GNSS constellation configuration | Active satellite constellations in both encoder and rover solver | `GPS-only (navsys=1)` (committed baseline); `G+R (5)`, `G+E (9)`, `G+R+E (13)` (post-14E) | `pos1-navsys` in `rtklib.conf` + encoder system mask | Categorical | Raw RINEX + `rtklib.conf` | Matched constellation mask across Baseline A and Baseline B |
| `IV-04` | Processing strategy & positioning mode | Atmospheric/ambiguity estimation strategy and rover kinematic model | `standard_brdc_saas` vs. `long_baseline_est_stec`; `static` vs. `kinematic` | Explicit `rtklib.conf` template (`ionoopt`, `tropopt`, `arthres`, `pos1-posmode`) | Categorical | Versioned `rtklib.conf` | Exact `config_sha256` verification; identical across paired runs |
| `IV-05` | Synthetic network bandwidth cap | Controlled egress/ingress throughput ceiling on loopback impairment proxy / `tc netem` | `Unlimited (baseline)`, `32`, `16`, `8`, `4`, `2` kbps | Configured token-bucket rate limiter (explicitly labelled `SYNTHETIC NETWORK IMPAIRMENT`) | `kbps` | Impairment controller log | Isolated loopback proxy; 5 deterministic repetitions per level |
| `IV-06` | Synthetic network latency & jitter | Added one-way propagation delay and jitter distribution | `0 ms (loopback)`, `100±20 ms`, `300±50 ms`, `800±150 ms`, `2,000±300 ms` | Controlled impairment proxy / `tc netem` with logged RNG seed | `ms` | Impairment controller log | Fixed PRNG seed per repetition; monotonic `perf_counter` check |
| `IV-07` | Synthetic packet loss & disconnection | Bernoulli/Gilbert-Elliott packet drop rate and forced TCP drop duration | Loss: `0%`, `0.5%`, `2%`, `5%`, `10%`; Outage: `0 s`, `15 s`, `30 s`, `60 s`, `120 s` | Deterministic drop schedule in loopback proxy | `%` / `s` | Impairment controller log | Applied strictly to transport layer; raw GNSS inputs unchanged |
| `IV-08` | Baseline distance & geometry class | 3D Euclidean ECEF separation between base (or nearest VRS anchor) and rover; interior hull vs. extrapolation | Short (`<30 km`, IGS/future), Medium (`30–110 km`, e.g., `105.6 km` `EKAK–PHRI`), Long (`110–250+ km`, e.g., `216.3 km` `CGGT–OSGF`); `INTERIOR_HULL` vs. `EXTRAPOLATION` | Computed from verified ECEF coordinates; convex-hull test in local ENU | `km` / Categorical | Verified station coordinate catalogues | Stratified analysis by baseline tier and hull containment |

#### Table 3B — Dependent Variables

| Var ID | Variable | Definition | Measurement Method | Unit | Data Source | Control / Validation Method |
|---|---|---|---|---|---|---|
| `DV-01` | Horizontal, vertical & 3D positioning error | Instantaneous and aggregate (RMS, mean, SD, p95, max) topocentric ENU discrepancies between rover solution and verified truth | `geodetic_to_ecef()` -> ECEF delta -> `ecef_delta_to_enu()` at truth geodetic origin | `m` (or `mm`/`cm`) | `solution.pos` vs. verified `PRIDE PPP-AR` truth | Independently recalculated from raw `.pos` files (Phase 14D audit script pattern) |
| `DV-02` | Direct-vs-RTCM matched-epoch parity error | Epoch-by-epoch H, V, 3D difference between Baseline B (RTCM) and Baseline A (Direct RINEX) | Exact UTC timestamp join (`compare_baselines_matched_epochs`) | `mm` / `m` | Paired Baseline A & B `.pos` files | Require `0` unmatched epochs or report exact overlap denominator |
| `DV-03` | Positioning availability | Fraction of expected session epochs producing a valid finite solver coordinate | $N_{\text{valid}} / N_{\text{expected}} \times 100\%$ | `%` | Raw `.pos` epoch grid audit | Always reported alongside `DV-04` so FLOAT availability is never conflated with FIX |
| `DV-04` | Guard-validated FIX availability | Fraction of **expected** session epochs passing both raw `Q=1` and blind `FalseFixGuard` | $N_{\text{FIX,guard}} / N_{\text{expected}} \times 100\%$ | `%` | `FalseFixGuard` audit on `.pos` | Explicit denominator check ($N_{\text{expected}} = T / \Delta t$), never `len(epochs)` alone |
| `DV-05` | Time to First FIX (TTFF) & FIX recovery time | Elapsed time from session start (or end of network outage) to first guard-validated FIX epoch | UTC timestamp difference from $t_0$ or $t_{\text{reconnect}}$ to first `FIXED_VALIDATED` epoch | `s` | Timestamped `.pos` + impairment event log | Censoring explicitly recorded if no FIX achieved within session |
| `DV-06` | `FalseFixGuard` detection & escape rates | True-positive block rate on raw `Q=1` with true error $>0.25\text{ m}$ H or $>0.40\text{ m}$ 3D; escape rate among guard-accepted FIX | Post-hoc truth comparison of blind guard accept/reject decisions | `%` & count | Blind guard output + independent truth | Blind execution strictly verified (no truth coordinate passed to guard) |
| `DV-07` | RTCM integrity & reconstruction fidelity | Byte-exact match (`SHA-256`), CRC-24Q pass rate, `1005/1006` ARP error, and `C1/L1/L2` sat-obs reconstruction delta | Phase 9 `parse_stream` + clean-room `spec_decoder` + `convbin` RINEX diff | `%`, `mm`, `cyc` | Captured `.rtcm3` + reconstructed RINEX | 3-stage independent decoding; zero silent frame drops |
| `DV-08` | Bandwidth consumption & session volume | Mean and peak stream bitrate (`bit/s`), bytes per epoch, and 24-hour rover session volume (`MB`) | Exact captured byte count divided by session/epoch duration | `bit/s`, `B/ep`, `MB/24h` | NTRIP client capture + frame log | Measured on wire-level NTRIP payload (including RTCM framing + HTTP chunking overhead where applicable) |
| `DV-09` | Correction delivery latency & continuity | End-to-end publisher-to-client frame latency (median, p95, p99), correction age (`age_s`), and uninterrupted delivery ratio | Monotonic `time.perf_counter()` deltas; solver `age` column; gap detection | `ms`, `s`, `%` | Caster/client telemetry + `.pos` `age` column | Loopback and synthetic-impairment latencies strictly segregated from field claims |
| `DV-10` | Computational resource efficiency | Process CPU time (`%` / `s`), peak resident set size (`RSS` MB), encoding latency (`ms/ep`), and artifact storage footprint | `psutil` / `/proc/self/status` `VmHWM` / `time.perf_counter()` sampling | `%`, `MB`, `ms/ep` | Runner telemetry log | Measured on documented pinned host hardware snapshot |

#### Table 3C — Control Variables

| Var ID | Control Variable | Fixed Value / Specification | Enforcement Mechanism |
|---|---|---|---|
| `CV-01` | Reference station & truth coordinates | Verified `PRIDE PPP-AR 3.2.8` catalogues (`IGS05`/`IGS08` 2011; `IGS20` 2024; future IGS SINEX/PPP-AR) | `validate_pair_scientific_compatibility()` + SHA-256 catalogue pinning |
| `CV-02` | Coordinate reference frame & ellipsoid | Same-frame per pair (`IGS08` or `IGS20`); WGS84 ellipsoid (`a=6378137.0 m`, `f=1/298.257223563`) for ENU rotation | Programmatic frame-equality assertion; fail-closed on mismatch |
| `CV-03` | Processing engine & binary version | Pinned unmodified `RTKLIB v2.4.2-p13` (`rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`) | Pre-run SHA-256 binary verification (`rtklib_tool_provenance()`) |
| `CV-04` | Observation sampling interval & elevation mask | `30.0 s` (`2,880` ep/day) for archived 2011/2024 NIGNET; `1.0 s` (`1 Hz`) where high-rate IGS/field data are used; `pos1-elmask = 15°`, `pos2-arelmask = 20°` | Immutable `rtklib.conf` template hashed via `config_sha256` |
| `CV-05` | Cycle-slip threshold & ambiguity lock | `pos2-slipthres = 0.050 m` (retained per Phase 14D closure audit), `pos2-armode = continuous`, `pos2-arlockcnt = 5`, `pos2-maxage = 30 s` | Locked in `rtklib.conf`; sensitivity variations isolated in dedicated sub-experiments |
| `CV-06` | Broadcast navigation ephemeris | Same validated broadcast nav file (`brdc3390.11n`, `BRDC00IGS_R_20240260000_01D_MN.rnx`, etc.) across paired arms | SHA-256 verified before staging; decompressed once to prevent parallel race |
| `CV-07` | Observation time window | Exact matched 24-hour UTC window (`00:00:00–23:59:30 UTC`) or matched sub-window | `compare_baselines_matched_epochs()` rejects mismatched grids |

#### Table 3D — Potential Confounding Variables and Mitigation

| Confounder | Mechanism of Bias | Control / Documentation Strategy |
|---|---|---|
| **Equatorial ionospheric irregularities (post-sunset scintillation / EIA gradients)** | Causes sudden `ROTI` surges (`18:00–24:00 UTC`), cycle slips, and `|ΔGF| ≈ 0.050 m` knife-edge crossings independent of NLGCP transport | Stratify all positioning and FIX metrics into four 6-hour UTC blocks (`00–06`, `06–12`, `12–18`, `18–24 UTC`) and co-report station `ROTI` (`TECU/min`); pair Baseline A and B on identical epochs. |
| **Receiver/antenna hardware heterogeneity & missing `S1/S2` columns** | E.g., `EKAK00NGA` (`SEPT POLARX5`) omits explicit `S1/S2` in RINEX 2.11 and exposes `RTKLIB v2.4.2-p13` band-6/7/8 `NFREQ=3` struct overflow on Galileo if unstripped | Audit RINEX header obs types via Phase 4 QC prior to admission; document receiver/antenna/firmware metadata in every manifest; apply read-only derived staging when required and log SHA-256. |
| **Incomplete dual-frequency GPS cell filtering** | Phase 14C drops rising/setting single-frequency GPS cells (`1.77%` in 2011; `6.90%` in 2024), slightly altering satellite counts vs. raw RINEX | Log exact excluded-cell counts and mean satellites-per-epoch (`ns`) for both Baseline A and Baseline B in every experiment. |
| **Loopback host OS scheduling jitter** | Background host CPU load can inflate measured loopback latency or encoding time | Record host snapshot (`CPU`, `RAM`, kernel, load average), run `N ≥ 5` repetitions for timing/impairment tests, report median + IQR + p95 rather than single-run means. |
| **Solar-cycle epoch difference (`2011` vs. `2024`)** | 2011 (rising Solar Cycle 24) and 2024 (near Solar Cycle 25 maximum) have substantially different background TEC and geomagnetic activity (`Kp`/`Dst`) | Never pool 2011 and 2024 results without explicit epoch stratification; record solar flux (`F10.7`) and geomagnetic `Kp` indices from NOAA/GFZ archives in Phase 16.2 dataset manifests. |

---

## 4. Master Traceability Matrix (Objectives → RQs → Hypotheses → Experiments → Publications)

| Objective | Research Question | Hypothesis | Phase 16 Experiments | Primary Metrics | Target Publication |
|---|---|---|---|---|---|
| **SO-1** | RQ-1 | H1 | `EXP-16.1-01`, `EXP-16.1-02`, `EXP-16.1-03`, `EXP-16.2-01` | `M-RTCM-01..06`, `M-POS-01..06` | PUB-2 (Main Empirical) |
| **SO-2** | RQ-2 | Descriptive / Trade-off | `EXP-16.1-04`, `EXP-16.1-10` | `M-NET-02..03`, `M-RES-01..05` | PUB-2 & PUB-3 |
| **SO-3** | RQ-3 | H2, H3 | `EXP-16.1-08`, `EXP-16.1-09`, `EXP-16.2-01..05` | `M-POS-01..10`, `M-FIX-01..08` | PUB-2 (Main Empirical) |
| **SO-4** | RQ-4 | H4, H5 | `EXP-16.1-05`, `EXP-16.1-06`, `EXP-16.1-07`, `EXP-16.1-10` (Multi-GNSS, gated) | `M-NET-01..07`, `M-FIX-01..06`, `M-POS-04..06` | PUB-3 (Resilience & Multi-GNSS) |
| **SO-5** | RQ-5 | Prospective (Field) | `EXP-16.3-01..04` | `M-POS-01..10`, `M-FIX-01..08`, `M-NET-01..07` | PUB-4 (Field Validation) |

---

## 5. Authoritative References

1. Altamimi, Z., Rebischung, P., Collilieux, X., Métivier, L., & Chanard, K. (2023). ITRF2020: an augmented reference frame refining the modeling of nonlinear station motions. *Journal of Geodesy*, 97, Article 47. https://doi.org/10.1007/s00190-023-01738-w
2. Bolaji, O. S., Adeniyi, J. O., Radicella, S. M., & Doherty, P. H. (2012). Variability of total electron content over an equatorial West African station during low solar activity. *Radio Science*, 47, RS1001. https://doi.org/10.1029/2011RS004812
3. Geng, J., Chen, X., Pan, Y., Mao, S., Li, C., Zhou, J., & Zhang, K. (2019). PRIDE PPP-AR: an open-source software for GPS PPP ambiguity resolution. *GPS Solutions*, 23, 91. https://doi.org/10.1007/s10291-019-0888-1
4. Henning, W. (2014). *User Guidelines for Single Base Real Time GNSS Positioning* (Version 3.1). National Oceanic and Atmospheric Administration (NOAA), National Geodetic Survey (NGS). https://geodesy.noaa.gov/
5. International Organization for Standardization (ISO). (2015). *ISO 17123-8:2015 — Optics and optical instruments — Field procedures for testing geodetic and surveying instruments — Part 8: GNSS field measurement systems in real-time kinematic (RTK)*. Geneva: ISO.
6. Jatau, B., Fernandes, R. M. S., Adebomehin, A., & Gonçalves, N. (2010). NIGNET—The New Permanent GNSS Network of Nigeria. *Proceedings of the FIG Congress 2010*, Sydney, Australia, 11–16 April 2010, Paper No. 4549. https://fig.net/resources/proceedings/fig_proceedings/fig2010/
7. Landau, H., Vollath, U., & Chen, X. (2002). Virtual Reference Station Systems. *Journal of Global Positioning Systems*, 1(2), 137–143. https://doi.org/10.5081/jgps.1.2.137
8. Odolinski, R., Teunissen, P. J. G., & Odijk, D. (2015). Combined BDS, Galileo, QZSS and GPS single-frequency RTK. *GPS Solutions*, 19(1), 151–163. https://doi.org/10.1007/s10291-014-0376-6
9. Pi, X., Mannucci, A. J., Lindqwister, U. J., & Ho, C. M. (1997). Monitoring of global ionospheric irregularities using the worldwide GPS network. *Geophysical Research Letters*, 24(18), 2283–2286. https://doi.org/10.1029/97GL02273
10. Radio Technical Commission for Maritime Services (RTCM). (2016/2021). *RTCM Standard 10403.3 — Differential GNSS (Global Navigation Satellite Systems) Services – Version 3*. Arlington, VA: RTCM Special Committee No. 104.
11. Radio Technical Commission for Maritime Services (RTCM). (2011). *RTCM Standard 10410.1 — Networked Transport of RTCM via Internet Protocol (NTRIP), Version 2.0 with Amendment 1*. Arlington, VA: RTCM Special Committee No. 104.
12. Takasu, T., & Yasuda, A. (2009). Development of the low-cost RTK-GPS receiver with an open source program package RTKLIB. *International Symposium on GPS/GNSS*, Jeju, Korea, 4–6 November 2009. Official repository: https://github.com/tomojitakasu/RTKLIB
13. Teunissen, P. J. G. (1995). The least-squares ambiguity decorrelation adjustment: a method for fast GPS integer ambiguity estimation. *Journal of Geodesy*, 70(1–2), 65–82. https://doi.org/10.1007/BF00863419
14. Teunissen, P. J. G., & Montenbruck, O. (Eds.). (2017). *Springer Handbook of Global Navigation Satellite Systems*. Cham: Springer. https://doi.org/10.1007/978-3-319-42928-1
15. Teunissen, P. J. G., & Verhagen, S. (2009). The GNSS ambiguity ratio-test revisited: a better way of using it. *Survey Review*, 41(312), 138–151. https://doi.org/10.1179/003962609X390058
16. Weber, G., Dettmering, D., & Gebhard, H. (2005). Networked Transport of RTCM via Internet Protocol (NTRIP). In F. Sansò (Ed.), *A Window on the Future of Geodesy* (IAG Symposia, Vol. 128, pp. 60–64). Berlin: Springer. https://doi.org/10.1007/3-540-27432-4_11
