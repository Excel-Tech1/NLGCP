# Phase 15: Detailed Experimental Protocol (Phases 16.1, 16.2, and 16.3)

**Document ID:** `NLGCP-P15-EP-002`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Baseline Audited:** Committed Phase 14D Scientific Closure Audit `27fb3b7` (`ACCEPTED WITH DOCUMENTED LIMITATIONS`)  
**Execution Status:** **PROPOSED PROTOCOL — DO NOT EXECUTE PHASE 16 WITHOUT EXPLICIT AUTHORIZATION**  
**Date:** 2026-12-04  

---

## 1. Experimental Programme Architecture and Sequencing Governance

The NLGCP empirical evaluation is structured into **three sequential, evidentially isolated subphases** so that hardware or external-access dependencies never block software or archived-data science:

```mermaid
flowchart TD
    P15["Phase 15: Research Design & Protocol\n(Complete before Phase 16)"]
    P161["Phase 16.1: Software-Based Evaluation\n(No physical GNSS hardware required)\nEXP-16.1-01 .. EXP-16.1-10"]
    P162["Phase 16.2: Archived CORS & Rover Evaluation\n(Authentic 2011/2024 + expanded archives)\nEXP-16.2-01 .. EXP-16.2-05"]
    P163["Phase 16.3: Physical CORS & Rover Field Evaluation\n(PROPOSED — gated on hardware + CORS + permits)\nEXP-16.3-01 .. EXP-16.3-04"]
    P17["Phase 17: Statistical Analysis & Synthesis\n(Subphase-segregated evidence)"]

    P15 --> P161
    P15 --> P162
    P161 --> P17
    P162 --> P17
    P162 -. "Non-blocking gate:\nHardware + CORS Auth + Field Permit" .-> P163
    P163 -. "Independent Field Evidence Tier" .-> P17
```

### Mandatory Evidential Separation Rules

1. **Independence of 16.1 and 16.2 from 16.3:** Phase 16.1 and Phase 16.2 execute completely with existing NLGCP software, pinned `RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, and authentic archived observations. Phase 16.3 is strictly a proposed future field study and MUST NOT block Phases 16.1, 16.2, or Publication 2.
2. **Strict Authentic vs. Synthetic Demarcation:** Authentic GNSS observation processing (`AUTHENTIC_ARCHIVED_CORS`) is NEVER conflated with synthetic transport/network impairment (`SYNTHETIC_NETWORK_IMPAIRMENT — NOT REAL-WORLD FIELD OBSERVATIONS`) or synthetic protocol unit fixtures (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`).
3. **Operational Flag Preservation:** Throughout Phases 16.1 and 16.2, `OPERATIONAL_APPROVED` remains `False` (`FORBIDDEN`), and NTRIP transport remains bound strictly to `127.0.0.1` loopback unless a superseding Architecture Decision Record (ADR) and security remediation (`SEC-01`–`SEC-13`) explicitly authorize controlled-network testing for Phase 16.3.
4. **Uncommitted Phase 14E Gate:** Any experiment invoking multi-GNSS RTCM (`1006`/`1020`/`1084`/`1094`) or real-time `str2str`/`rtkrcv` streaming (`EXP-16.1-05`, `EXP-16.1-10`, and multi-GNSS arms of `EXP-16.2-03`) requires formal commit, test verification, and independent scientific audit of the currently uncommitted Phase 14E draft branch before execution.

---

## 2. Phase 16.1: Software-Based Experimental Evaluation

**Scope:** Controlled laboratory evaluation using NLGCP software, pinned `RTKLIB v2.4.2-p13`, generated RTCM 3.2 streams, deterministic loopback NTRIP transport, and controlled synthetic network impairment. **Zero physical GNSS hardware required.**

### EXP-16.1-01 — RTCM 3.2 Generation and Message Integrity Audit
- **Research Question Addressed:** RQ-1.
- **Objective:** Quantify deterministic RTCM 3.2 frame generation success, CRC-24Q validity, ARP coordinate precision, and bit-level encoding fidelity across single-base (`1005+1074`) and Fixed-VRS (`1005/1006+1074`) pathways.
- **Experimental Setup:** Local workstation running NLGCP `.venv`, `encode_single_base_rinex_to_rtcm()` (Phase 14C) and `encode_fixed_vrs_to_rtcm()` (Fixed-VRS sprint), audited by Phase 9 `parse_stream`, clean-room `spec_decoder.py`, unmodified `RTKLIB convbin` (`b575f81e…`), and unmodified `ESA gLAB v6.0.0` (for `1005/1006/1008` + CRC-24Q).
- **Input Datasets:** Verified authentic base RINEX (`2011-12-05 CGGT`, `2024-01-26 EKAK00NGA`, `2011-03-20` 8-ref quad/dense sets) + negative/corrupt synthetic fixtures (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`) for fail-closed checks.
- **Independent Variables:** `IV-01` (Single-Base vs. Fixed-VRS encoder), `IV-02` (`1005` vs. `1006` antenna height).
- **Dependent Variables:** `DV-07` (`M-RTCM-01..06`: generation success, CRC-24Q pass rate, ARP error `mm`, sat-obs reconstruction delta `mm`/`cyc`), `DV-10` (encoding latency `ms/ep`).
- **Control Variables:** `CV-01..07` (same verified coordinates, `RTKLIB v2.4.2-p13`, identical 24h UTC windows).
- **Procedure:** (1) Verify input SHA-256 checksums via `nlgcp archive verify`; (2) generate 24h RTCM streams twice independently to verify byte-level determinism (`SHA-256` match); (3) decode via all three independent decoder families; (4) compute ARP ECEF residual and satellite-level pseudorange/phase quantization residuals against raw RINEX; (5) execute fail-closed negative tests (corrupt CRC, truncated frame, unverified ARP, `RUST` L2=0 outage).
- **Number of Repetitions:** `3` identical deterministic runs per dataset (asserting `SHA-256` bit-identity) + `1` full negative-fault suite.
- **Measurement Instruments / Software:** `gnss_processing.py`, `fixed_vrs.py`, `parse_stream`, `spec_decoder.py`, `RTKLIB convbin`, `ESA gLAB v6.0.0`, Python `hashlib`/`time.perf_counter`.
- **Expected Output Artifacts:** Generated `.rtcm3` files, `spec_decoder` JSON audits, `convbin` RINEX 3.02 files, satellite-level diff CSV, `exp_16_1_01_integrity_summary.json`.
- **Acceptance Criteria:** `100.0%` CRC-24Q pass on valid streams (`0` failures); `SHA-256` bit-identical across all 3 runs; ARP ECEF error $\le 0.1\text{ mm}$ (RTCM `1005/1006` LSB; RTCM 10403.3); fine pseudorange residual $\le 9.0\text{ mm}$ (`DF400` half-LSB = `8.93 mm`); fine carrier-phase residual $\le 0.30\text{ mm}$ before RINEX3 rounding (`DF401` half-LSB = `0.279 mm`); `100%` fail-closed rejection on negative fixtures.
- **Threats to Validity:** Single-decoder dependence for MSM4 semantics (`gLAB v6.0.0` does not decode MSM4; mitigated by combining `spec_decoder.py` + `RTKLIB convbin` + `input_rtcm3` native C decoder).

### EXP-16.1-02 — Loopback NTRIP Transmission and Observation Reconstruction Integrity
- **Research Question Addressed:** RQ-1.
- **Objective:** Verify byte-exact loopback NTRIP v2.0 transport (`LocalNtripCaster -> LocalNtripClient`) and completeness of `convbin` RINEX 3.02 observation reconstruction from wire-captured streams.
- **Experimental Setup:** Loopback `127.0.0.1` `LocalNtripCaster` serving `NLGCP_VRS_EXP`, authenticated `LocalNtripClient` writing raw received bytes to isolated output directory, followed by `convbin` reconstruction.
- **Input Datasets:** Generated authentic 24h RTCM streams from `EXP-16.1-01` (`2011_cggt_osgf`, `2024_ekak_phri`, `2011_quad4_fixed_vrs`).
- **Independent Variables:** `IV-01` (Single-Base vs. Fixed-VRS stream), concurrent loopback clients (`1`, `5`, `10` subscribers on `127.0.0.1`).
- **Dependent Variables:** `DV-07` (byte-exact SHA-256 match, frame completeness, reconstructed epoch completeness `%`, sat-obs count), `DV-09` (loopback delivery duration, throughput `KB/s`), `DV-10` (caster CPU/RAM).
- **Control Variables:** `127.0.0.1` loopback interface, bounded client queues, pinned `convbin`.
- **Procedure:** (1) Start `LocalNtripCaster` on ephemeral loopback port; (2) connect `k ∈ {1, 5, 10}` authenticated `LocalNtripClient` instances; (3) publish full 24h stream; (4) compare every client capture's `SHA-256` against source `.rtcm3`; (5) run `convbin` and audit reconstructed epochs, observable codes, and sat-obs parity against raw RINEX.
- **Number of Repetitions:** `5` repetitions per concurrency level (`k = 1, 5, 10`).
- **Measurement Instruments / Software:** `LocalNtripCaster`, `LocalNtripClient`, `audit_reconstructed_rinex3()`, `psutil`.
- **Expected Output Artifacts:** Per-client capture SHA-256 table, `convbin` completeness audit JSON, caster concurrency telemetry CSV.
- **Acceptance Criteria:** `100%` byte-exact SHA-256 match across all clients and repetitions; `0` CRC failures, `0` dropped frames, `100.0%` reconstructed epoch parity vs. generated frames. *(Explicitly labelled `LOOPBACK TRANSPORT ONLY — NOT WAN PERFORMANCE`.)*
- **Threats to Validity:** Loopback TCP has near-zero RTT and no congestion; results establish broker/framing correctness only, never public-internet readiness.

### EXP-16.1-03 — Paired Direct RINEX vs. RTCM-Mediated Positioning Parity & Quantization Sensitivity
- **Research Question Addressed:** RQ-1 (Tests **H1**).
- **Objective:** Quantify matched-epoch positioning equivalence between Baseline A (Direct RINEX) and Baseline B (NTRIP-received RTCM-mediated) and map sensitivity to RTKLIB's `pos2-slipthres` around equatorial ionospheric gradients.
- **Experimental Setup:** Identical `rnx2rtkp v2.4.2-p13` execution on matched 24h observation windows comparing Baseline A (staged raw base RINEX + catalogue ARP) vs. Baseline B (`convbin` reconstructed base RINEX + RTCM `1005/1006` decoded ARP only).
- **Input Datasets:** `2011_cggt_osgf` (`216.3 km`), `2024_ekak_phri` (`105.6 km`), plus additional verified pairs admitted in Phase 16.2.
- **Independent Variables:** `IV-01` (Baseline A vs. Baseline B), `IV-04` (`standard_brdc_saas` vs. `long_baseline_est_stec`; `static` vs. `kinematic`), plus sensitivity sub-arm `pos2-slipthres ∈ {0.045, 0.050, 0.055, 0.080, 0.100} m` (labelled `SENSITIVITY EXPERIMENT`).
- **Dependent Variables:** `DV-01` (absolute E/N/U/H/V/3D errors), `DV-02` (matched-epoch H/V/3D diff RMS, p95, max), `DV-03`, `DV-04`, quality-code agreement (`%`), GF cycle-slip count (`-x 2` trace).
- **Control Variables:** `CV-01..07`, identical rover RINEX, identical broadcast nav, identical `config_sha256`.
- **Procedure:** (1) Run paired Baseline A and B across all strategy × mode combinations; (2) independently parse raw `.pos` files; (3) compute block-bootstrap 95% CIs on matched-epoch H/V/3D differences to test **H1** ($\Delta_{\text{eq}} = 10\text{ mm}$); (4) trace `-x 2` GF slip events whenever matched-epoch 3D diff exceeds `5 cm`.
- **Number of Repetitions:** `2` runs per deterministic `rnx2rtkp` configuration (confirming bit-exact `.pos` SHA-256 reproducibility).
- **Measurement Instruments / Software:** `rtcm_positioning_validation.py`, `run_phase14d_scientific_closure_audit.py` forensic parser, pinned `rnx2rtkp`.
- **Expected Output Artifacts:** Paired `.pos` files, matched-epoch diff time series CSV, slip-trace audit JSON, H1 equivalence test output.
- **Acceptance Criteria:** Bit-exact `.pos` determinism (`2/2`); under `long_baseline_est_stec`, upper 95% block-bootstrap CI of matched-epoch $\text{RMS}_{\Delta H} < 0.010\text{ m}$ (**H1**); `0` silent divergences (any divergence $>5\text{ cm}$ forensically traced). *(Internal parity is explicitly distinguished from absolute positioning accuracy.)*
- **Threats to Validity:** `convbin` intermediate RINEX 3.02 introduces `0.001 cyc` (`0.19–0.24 mm`) secondary rounding beyond MSM4 `DF401`; mitigated by recording both MSM4-alone and MSM4+`convbin` deltas and comparing against direct `rtkrcv` once Phase 14E is closed.

### EXP-16.1-04 — Bandwidth Consumption and Message-Profile Efficiency Analysis
- **Research Question Addressed:** RQ-2.
- **Objective:** Measure exact wire-level bitrate (`bit/s`), bytes per epoch, 24h session data volume (`MB`), and resource cost across RTCM message profiles, ARP repetition intervals, and update cadences.
- **Experimental Setup:** Controlled encoder and loopback NTRIP byte-accounting harness measuring RTCM frame payload + 6-byte RTCM3 framing overhead + HTTP/1.1 NTRIP v2.0 chunked-transfer framing overhead.
- **Input Datasets:** `2011_cggt_osgf`, `2024_ekak_phri`, `2011_quad4_fixed_vrs` (`30 s` authentic archives; plus `1 Hz` scaling projections explicitly labelled *derived rate scaling* unless `1 Hz` authentic IGS files are ingested in Phase 16.2).
- **Independent Variables:** `IV-02` (ARP interval: once/session, every `10` ep, every `1` ep; GPS-only `1005+1074` vs. Fixed-VRS `1006+1074` vs. Multi-GNSS `1006+1020+1074+1084+1094` post-14E; sampling interval `30 s`, `15 s`, `5 s`, `1 s` on `1 Hz` data).
- **Dependent Variables:** `DV-08` (`M-NET-02`, `M-NET-03`: mean/peak `bit/s`, `B/ep`, `MB/24h`, framing overhead `%`), `DV-10` (`M-RES-01..05`: CPU `%`, peak RSS `MB`, encoding time `ms/ep`).
- **Control Variables:** Identical station ID, identical NTRIP v2.0 chunk framing, documented host hardware.
- **Procedure:** (1) Generate and stream each profile over loopback NTRIP; (2) capture exact TCP payload bytes and RTCM payload bytes; (3) compute empirical bytes-per-satellite-cell, mean/peak `bit/s`, and 24-hour volume; (4) map positioning error vs. data volume (Pareto efficiency frontier).
- **Number of Repetitions:** `5` repetitions per profile for CPU/RAM/timing stability.
- **Measurement Instruments / Software:** NLGCP RTCM encoders, `LocalNtripCaster`/`LocalNtripClient` wire byte counters, `psutil`.
- **Expected Output Artifacts:** Bandwidth profile comparison CSV, per-message-type byte breakdown JSON, Pareto trade-off dataset.
- **Acceptance Criteria:** Exact byte accounting (`wire_bytes == rtcm_bytes + chunk_overhead`, `0` unaccounted bytes); empirical verification of minimum viable bandwidth envelope (comparing against typical constrained Nigerian 2G/EDGE `30–60 kbps` and degraded 3G `16–64 kbps` link profiles).
- **Threats to Validity:** `30 s` archival cadence understates real-time `1 Hz` bandwidth by ~`30×`; therefore `30 s` measurements MUST NEVER be reported as `1 Hz` measurements without acquiring genuine `1 Hz` GNSS datasets or clearly separating measured vs. analytically scaled figures.

### EXP-16.1-05 — Correction Delivery Latency & Real-Time Loopback Streaming Benchmark *(Gated on Phase 14E Closure)*
- **Research Question Addressed:** RQ-2, RQ-4.
- **Objective:** Measure end-to-end publisher-to-client correction latency (median, p95, p99), `str2str` relay latency, and `rtkrcv` live correction age (`age_s`) on clean loopback before introducing synthetic WAN impairments.
- **Experimental Setup:** Loopback `127.0.0.1` paced RTCM replay (`HistoricalReplayOrchestrator` / `realtime_streaming.py` once audited) -> `LocalNtripCaster` -> `LocalNtripClient` / `str2str` -> `rtkrcv`.
- **Input Datasets:** Authentic 24h RTCM streams replayed at `1×` (or controlled accelerated rates with explicit pacing factor recorded).
- **Independent Variables:** Pacing rate (`1×`, `10×`, `30×`), consumer type (`LocalNtripClient`, `RTKLIB str2str`, `RTKLIB rtkrcv`).
- **Dependent Variables:** `DV-09` (publisher-to-client latency `ms`, `age_s`, out-of-order/duplicate epoch count), `DV-10` (CPU/RAM, orphan subprocess count).
- **Control Variables:** `127.0.0.1` loopback, monotonic `time.perf_counter()` clock, pinned `str2str`/`rtkrcv` binaries.
- **Procedure:** (1) Verify binary SHA-256 checksums; (2) stream timestamped RTCM epochs with monotonic send/receive logs; (3) verify zero out-of-order/duplicate frames and zero orphan processes upon shutdown.
- **Number of Repetitions:** `5` sessions per consumer configuration.
- **Measurement Instruments / Software:** `realtime_streaming.py` (post-audit), `str2str`, `rtkrcv`, monotonic clock logger.
- **Expected Output Artifacts:** Per-frame latency CSV, percentile summary JSON, process-cleanup audit log.
- **Acceptance Criteria:** Pre-registered loopback baseline thresholds (consistent with Phase 14E draft spec): `≥99.5%` epoch completeness, `0` CRC failures, `0` out-of-order/duplicate epochs, `p95` local latency `≤500 ms`, `0` orphaned subprocesses. *(Labelled `LOCAL LOOPBACK BASELINE ONLY`.)*
- **Threats to Validity:** Cannot proceed until Phase 14E is formally committed and audited; loopback latency measures software/queueing overhead only, not cellular propagation delay.

### EXP-16.1-06 — Synthetic Network Degradation: Bandwidth Throttling & Latency/Jitter Sweep
- **Research Question Addressed:** RQ-4 (Tests **H4**).
- **Objective:** Quantify how controlled synthetic bandwidth caps and elevated latency/jitter degrade correction age (`age_s`), delivery continuity, FIX availability, and kinematic positioning error.
- **Experimental Setup:** **Explicitly labelled `SYNTHETIC NETWORK IMPAIRMENT — NOT REAL-WORLD FIELD OBSERVATIONS`.** Loopback `LocalNtripCaster` -> deterministic Python/Linux `tc netem` impairment proxy on `127.0.0.1` -> `LocalNtripClient` -> timestamped stream capture -> rover positioning (respecting actual arrival timestamps so delayed frames exceeding `pos2-maxage = 30 s` are dropped/aged identically to real-time reception).
- **Input Datasets:** Authentic `2011_cggt_osgf` and `2024_ekak_phri` RTCM streams (and authentic `1 Hz` IGS stream if acquired in 16.2).
- **Independent Variables:** `IV-05` (`Unlimited`, `32`, `16`, `8`, `4`, `2` kbps), `IV-06` (`0 ms`, `100±20 ms`, `300±50 ms`, `800±150 ms`, `2,000±300 ms`).
- **Dependent Variables:** `DV-09` (effective throughput, p95 latency, `age_s` distribution, delivery continuity `%`), `DV-04` (guard-validated FIX `%`), `DV-01` (kinematic H/V/3D RMS, p95).
- **Control Variables:** Identical GNSS observations, identical `long_baseline_est_stec` kinematic config, fixed PRNG seeds per repetition.
- **Procedure:** (1) Run clean `0 ms / Unlimited` control; (2) sweep each bandwidth and latency level with logged PRNG seed; (3) reconstruct time-aged correction stream preserving frame arrival timestamps; (4) run `rnx2rtkp` (or audited `rtkrcv`) and evaluate against independent truth; (5) test monotonic trend (**H4**) via Spearman rank correlation / Jonckheere-Terpstra test across impairment levels.
- **Number of Repetitions:** `5` independent seeded repetitions per impairment cell.
- **Measurement Instruments / Software:** Loopback impairment proxy (or Linux `tc netem`), `LocalNtripCaster`, `LocalNtripClient`, pinned `RTKLIB`.
- **Expected Output Artifacts:** Impairment schedule manifests, arrival-timestamped captures, latency/age/error response curves CSV, `exp_16_1_06_degradation_summary.json`.
- **Acceptance Criteria:** Zero unhandled caster/client crashes across all cells; exact logging of every delayed/stale frame; monotonic degradation curve quantified with 95% confidence bands.
- **Threats to Validity:** Synthetic token-bucket/Gaussian jitter cannot capture non-stationary Nigerian cellular RF fading or NAT timeouts; clearly scoped as controlled sensitivity stress-testing.

### EXP-16.1-07 — Synthetic Packet Loss, Connection Interruption, and Reconnection Recovery
- **Research Question Addressed:** RQ-4 (Tests **H4**).
- **Objective:** Measure NTRIP client reconnection behavior, frame-loss recovery, `age_s` excursion, FIX continuity, and Time-to-FIX-Recovery after controlled packet loss and TCP connection drops.
- **Experimental Setup:** **`SYNTHETIC NETWORK IMPAIRMENT — NOT REAL-WORLD FIELD OBSERVATIONS`.** Loopback `LocalNtripCaster` -> fault-injecting proxy injecting deterministic packet drops (`0.5%`, `2%`, `5%`, `10%`) and forced TCP RST/FIN outages (`15 s`, `30 s`, `60 s`, `120 s` scheduled during active FIX windows and quiet FLOAT windows) -> `LocalNtripClient` (bounded exponential backoff).
- **Input Datasets:** Authentic `2011_cggt_osgf` and `2024_ekak_phri` RTCM streams.
- **Independent Variables:** `IV-07` (packet loss `%`; outage duration `s`; outage timing: during active FIX vs. FLOAT).
- **Dependent Variables:** `DV-09` (client reconnection time `s`, dropped frames, delivery continuity `%`), `DV-05` (FIX recovery time `s`, censored count), `DV-01` (peak kinematic H/3D error during and post-outage).
- **Control Variables:** Identical client backoff config, `pos2-maxage = 30 s`, identical `long_baseline_est_stec` kinematic solver, `FalseFixGuard`.
- **Procedure:** (1) Identify verified continuous FIX intervals from clean control run; (2) inject packet loss and forced disconnects at deterministic offsets inside those intervals; (3) record client reconnection timestamps, CRC-24Q quarantine counts on partial frames, and rover re-convergence trajectory; (4) verify `FalseFixGuard` blocks any transient post-outage false fixes.
- **Number of Repetitions:** `5` seeded repetitions per loss/outage condition.
- **Measurement Instruments / Software:** Fault-injecting loopback proxy, `LocalNtripClient` diagnostics, `FalseFixGuard`, pinned `RTKLIB`.
- **Expected Output Artifacts:** Fault-injection event log, reconnection latency CSV, FIX recovery Kaplan-Meier / censored survival table, `exp_16_1_07_recovery_summary.json`.
- **Acceptance Criteria:** `100%` automatic client reconnection without memory/socket leaks; `0` corrupt/partial frames forwarded past CRC-24Q framing; `0` post-outage false-fix escapes passing `FalseFixGuard`.
- **Threats to Validity:** `30 s` observation cadence limits sub-30 s outage granularity (`15 s` outage may fall entirely between two 30 s epochs); full resolution of `15 s`/`30 s` outage dynamics requires `1 Hz` datasets in Phase 16.2.

### EXP-16.1-08 — Controlled Software-Based Positioning Strategy & VRS vs. Single-Base Comparison
- **Research Question Addressed:** RQ-3 (Tests **H2**).
- **Objective:** Systematically compare single-base RTCM (`standard_brdc_saas` vs. `long_baseline_est_stec`), geometry-only VRS, causal B-05 FLOAT VRS, and integer-preserving Fixed-VRS (`planar_lcm`, `idw2`) across identical software controls and static/kinematic modes.
- **Experimental Setup:** Reproducible zero-leakage positioning harness (`assert_no_rover_leakage()`, epoch-0 autonomous SPP GGA virtual ARP for VRS) using identical `rnx2rtkp v2.4.2-p13` and `FalseFixGuard`.
- **Input Datasets:** `2011-12-05` (`IGS08`, 4-ref enclosing quad `ABUZ–BKFP–CGGT–UNEC` -> `OSGF`), `2011-03-20` (`IGS05`, 8-ref dense hull -> `OSGF`), `2024-01-26` (`IGS20`, `EKAK00NGA -> PHRI00NGA`, confirming fail-closed hull block for VRS).
- **Independent Variables:** `IV-01` (Single-Base vs. Float-VRS vs. Fixed-VRS), `IV-04` (`brdc_saas` vs. `est_stec` vs. `ionoopt=off` on VRS; `static` vs. `kinematic`).
- **Dependent Variables:** `DV-01` (E/N/U/H/V/3D RMS, p95, max), `DV-03`, `DV-04` (expected-epoch FIX `%`), `DV-06` (false-fix rejections & escapes).
- **Control Variables:** `CV-01..07`, zero truth leakage, identical 6-hour UTC diurnal stratification.
- **Procedure:** (1) Execute all strategy × architecture arms on matched 24h windows; (2) compute paired moving-block bootstrap 95% CIs on H/V/3D RMS differences (testing **H2**); (3) stratify by 6h UTC blocks and `ROTI` regime (`ROTI < 0.5` vs. `ROTI ≥ 0.5 TECU/min`).
- **Number of Repetitions:** `2` deterministic runs per arm (asserting bit-exact `.pos` SHA-256).
- **Measurement Instruments / Software:** `rtcm_positioning_validation.py`, `fixed_vrs.py`, `run_fixed_vrs_validation.py`, pinned `rnx2rtkp`.
- **Expected Output Artifacts:** Master strategy comparison matrix CSV, 6h diurnal & ROTI stratified tables, block-bootstrap CI JSON.
- **Acceptance Criteria:** Bit-exact determinism; zero target-coordinate leakage (`assert_no_rover_leakage()` PASS); honest reporting of regimes where single-base `est-stec` outperforms sparse VRS (preserving Fixed-VRS sprint findings).
- **Threats to Validity:** Limited to 2011/2024 geometries until Phase 16.2 adds new baselines; `2024` 4-station exterior geometry cannot support interior VRS (fail-closed `BLOCKED_INVALID_GEOMETRY` preserved).

### EXP-16.1-09 — `FalseFixGuard` Sensitivity, Ablation, and ROC/Operating-Point Evaluation
- **Research Question Addressed:** RQ-3 (Tests **H3**).
- **Objective:** Evaluate the blind `FalseFixGuard` (`network_iar.py`) across all raw `Q=1` candidate epochs, quantifying true-positive false-fix blocking, false-negative escape rate, false-positive true-fix sacrifice rate, gate-by-gate ablation, and causal persistence latency trade-offs.
- **Experimental Setup:** Post-hoc truth-referenced audit of blind `audit_rover_fix_stream()` outputs across all positioning runs from `EXP-16.1-03`, `EXP-16.1-06..08`, and `EXP-16.2-01..05`.
- **Input Datasets:** All `.pos` streams generated in Phases 16.1 and 16.2 containing raw `Q=1` epochs (spanning both `brdc_saas` high-false-fix regimes and `est_stec`/Fixed-VRS mixed regimes).
- **Independent Variables:** Guard configuration ablations: `min_ratio ∈ {3.0, 5.0, 8.0}`, `min_satellites ∈ {5, 6, 7}`, `min_persistence_epochs ∈ {1, 3, 5, 10}`, `max_roti ∈ {disabled, 0.50}`, `max_dop ∈ {disabled, 4.0}`, plus causal vs. retrospective persistence accounting.
- **Dependent Variables:** `DV-06` (`M-FIX-07` false-fix rate, `M-FIX-08` false-fix detection rate, precision/recall/F1 on wrong-integer detection, true-FIX retention `%`, causal latency `s`), `DV-04` (expected-epoch FIX `%`).
- **Control Variables:** Fixed truth-referenced escape criterion (`H > 0.25 m` or `3D > 0.40 m`, plus sensitivity check at `H > 0.10 m`), strict blind guard execution (zero truth coordinate passed to guard), expected-epoch denominator ($N_{\text{expected}}$).
- **Procedure:** (1) Run blind guard across baseline and ablated configs; (2) classify every raw `Q=1` epoch against independent truth as True Fix (error $\le$ threshold) or True False Fix (error $>$ threshold); (3) construct 2×2 confusion matrices per config; (4) test **H3** comparing guarded vs. unguarded false-fix proportions (McNemar's test / clustered bootstrap); (5) quantify causal persistence delay (`(k - 1) * Δt`).
- **Number of Repetitions:** Deterministic audit over full multi-run corpus (`≥16` full-24h runs in 16.1, expanding in 16.2).
- **Measurement Instruments / Software:** `audit_rover_fix_stream()`, independent closure-audit verification script.
- **Expected Output Artifacts:** Guard confusion matrices CSV, ablation trade-off Pareto table, worst-case accepted error distribution JSON.
- **Acceptance Criteria:** Explicit demonstration of statistically significant false-fix reduction (**H3**); transparent reporting of both true-fix sacrifice (`low_sats` / `insufficient_persistence`) and sub-threshold worst-case accepted error; explicit statement that the guard empirically reduces risk rather than mathematically guaranteeing zero escapes.
- **Threats to Validity:** Tuning guard thresholds on the same datasets used to report escape rates would cause overfitting; mitigated by separating Phase 14D/2011–2024 development evidence from newly acquired Phase 16.2 hold-out datasets.

### EXP-16.1-10 — Multi-GNSS RTCM Expansion Evaluation (`G` vs. `G+R` vs. `G+E` vs. `G+R+E`) *(Gated on Phase 14E Closure)*
- **Research Question Addressed:** RQ-2, RQ-4 (Tests **H5**).
- **Objective:** Quantify the impact of expanding single-base RTCM generation from GPS-only (`1005+1074`) to multi-GNSS (`1006 + 1020 + 1074 + 1084 + 1094`) on bandwidth consumption, satellite count (`ns`), `low_sats` guard rejections, expected-epoch FIX availability, and positioning accuracy.
- **Experimental Setup:** **GATED:** Executes ONLY after the uncommitted Phase 14E branch (`multignss_rtcm.py`, `phase14e_validation.py`) is formally committed, verified, and independently audited. Reuses `RTKLIB v2.4.2-p13` (with documented read-only band-6/7/8 staging for `EKAK00NGA` RINEX 2.11 to avoid upstream `src/rinex.c:730` `NFREQ=3` overflow) and `FalseFixGuard`.
- **Input Datasets:** `2011-12-05` (`CGGT -> OSGF`, `GPS+GLONASS`, `brdc3390.11n` + `brdc3390.11g`), `2024-01-26` (`EKAK00NGA -> PHRI00NGA`, `GPS+GLONASS+Galileo`, `BRDC00IGS_R_20240260000_01D_MN.rnx`), and newly acquired multi-GNSS RINEX 3/4 datasets in Phase 16.2.
- **Independent Variables:** `IV-03` (`G` [`navsys=1`], `G+R` [`5`], `G+E` [`9`], `G+R+E` [`13`]), `IV-01` (Direct RINEX vs. RTCM-mediated).
- **Dependent Variables:** `DV-08` (bandwidth `bit/s`, `MB/24h`), `DV-04` (expected-epoch FIX `%`), `DV-01` (H/V/3D RMS, p95), `DV-02` (Direct-vs-RTCM parity), `DV-06` (`low_sats` rejection count & escapes).
- **Control Variables:** Identical `long_baseline_est_stec` config, `pos2-slipthres = 0.050 m`, identical truth coordinates, explicit `1006` antenna height (`0.1710 m`), fail-closed omission of `1230` unless authentic GLONASS code-phase biases exist.
- **Procedure:** (1) Verify Phase 14E audit closure prerequisite; (2) run paired Direct vs. RTCM for each constellation mask; (3) test **H5** comparing `G+R+E` vs. `G` FIX availability and `H/3D` error via paired block bootstrap; (4) compute bandwidth penalty (`Δ bit/s`) per percentage point of FIX availability gained.
- **Number of Repetitions:** `2` deterministic runs per constellation arm.
- **Measurement Instruments / Software:** Audited `multignss_rtcm.py`, `spec_decoder.py`, `convbin`, `rnx2rtkp`, `FalseFixGuard`.
- **Expected Output Artifacts:** Multi-GNSS parity & FIX availability table CSV, bandwidth-vs-FIX trade-off JSON, `exp_16_1_10_multignss_summary.json`.
- **Acceptance Criteria:** `0` CRC failures; exact GLONASS FCN transport via `1020`; Direct-vs-RTCM parity within **H1** ($\le 10\text{ mm}$ H RMS under `est-stec`); statistically verified evaluation of **H5** with `0` false-fix escapes.
- **Threats to Validity:** `PHRI00NGA` 2024 raw RINEX may have fewer Galileo/GLONASS signals than `EKAK00NGA` (`median 16` vs. `35` sats), capping common-view multi-GNSS gain; GLONASS IFPB/uncalibrated `1230` limits GLONASS AR to `autocal` or float-assisted mode in RTKLIB.

---

## 3. Phase 16.2: Archived CORS and Rover Data Evaluation

**Scope:** Empirical evaluation using **authentic archived GNSS observations** spanning multiple dates, baseline lengths, geometries, and atmospheric regimes, with independent `PRIDE PPP-AR` or official IGS SINEX truth coordinates. **Zero physical GNSS hardware required.**

### 3.1 Inventory and Suitability Audit of Existing vs. Required Archived Datasets

| Dataset Source | Current Availability | Stations / Baselines | Sampling & Constellations | Coordinate Truth Status | Suitability & Gaps |
|---|---|---|---|---|---|
| **Existing 2011 NIGNET Archive (`NLGCP-DATA-2011-001`)** | On `${NLGCP_DATA_ROOT}` (`5.82 GiB`, SHA-256 `8ccb0045…`, `3,018` RINEX files, `11` stations) | `ABUZ, BKFP, CGGT, CLBR, FUTY, GEMB, MDGR, OSGF, RUST, ULAG, UNEC` (`197–520+ km`); interior hulls (`OSGF`, `CGGT`, `ABUZ`, `UNEC`) | `30 s`, GPS + GLONASS (`P1=0%` on some, `RUST` Dec L2=0%) | `9/9` Mar 2011 (`IGS05`, `2.6–13.1 mm` rep) & `8/9` Dec 2011 (`IGS08`, `1.4–3.0 mm` rep) verified via B-04 `PRIDE PPP-AR` | **Historical baseline only.** Valuable for multi-station interior hull geometry (`8` refs), but 15 years old, GPS+GLO only, `30 s` only, rising Solar Cycle 24. |
| **Existing 2024 NIGNET Archive (`NLGCP-DATA-2024-001`)** | On `${NLGCP_DATA_ROOT}` (`1,290` canonical station-days, `8` stations, `220` BKG BRDC navs) | `ABFC00NGA, EKAK00NGA, MGBO00NGA, PHRI00NGA` (`105.6–1,029 km`) + 4 other stations | `30 s`, GPS + GLONASS + Galileo (station-dependent; `0` BeiDou) | **Only DOY `2024/026` (`2024-01-26`) has verified `IGS20` `PRIDE PPP-AR` coords (`<0.6 mm` formal 1-σ)** | **Under-utilized existing asset!** `198` days in 2024 already have `≥4` stations and `220` BRDC navs on disk—running `PRIDE PPP-AR` on `10–20` additional seasonal 2024 days unlocks multi-season Nigerian evaluation immediately without new field campaigns! |
| **Public IGS / AFREF West & Central African CORS Archives** | **External acquisition required** (public IGS/CDDIS/BKG/IGN archives; free registration) | E.g., `BJCO` (Cotonou, Benin, `~115 km` from Lagos), `NKLG` (Libreville), `DAKR` (Dakar), `YKRO` (Yamoussoukro), plus any public `1 Hz` high-rate IGS short-baseline pairs (`<30 km` global equatorial/low-latitude controls) | `30 s` daily & `1 Hz` (`15 min` high-rate files where available); multi-GNSS RINEX 3/4 | Official IGS weekly SINEX (`IGS20`, `<2 mm` accuracy) + independent `PRIDE PPP-AR` | **Critical for external validity & `<30 km` / `1 Hz` control.** Provides short-baseline control (`<30 km`), `1 Hz` real-time cadence, and independent cross-border West African equatorial verification. |
| **Additional Nigerian Institutional / Commercial Archives** | **Not yet acquired** (requires formal MoU / academic data request to OSGoF, Nigerian universities, or SOGPOS/CORSLocate) | Target: denser regional clusters (`20–80 km` spacing in Lagos/Ogun, Abuja/FCT, Rivers/Delta) + archived rover kinematic tracks | Target: `1 Hz` and `30 s`, multi-GNSS (GPS+GLO+GAL+BDS), Rinex 3/4 | Requires `PRIDE PPP-AR` 24h static processing + antenna PCO/PCV metadata | **High external validity value.** Directly closes the `20–80 km` baseline gap and provides real rover dynamics (not static-station-as-kinematic proxies). |

> **External Validity Guardrail:** The existing `2011-12-05` and `2024-01-26` datasets serve as **historical anchor baselines** for backward comparability with Phase 14D. They MUST NOT be presented as representative of the entire Nigerian GNSS environment (only 2 dry-season/Harmattan dates, 2 baseline pairs, `30 s` cadence, static CORS stations processed in kinematic mode). Expanding to multi-season 2024 NIGNET days (`≥12` days spanning Harmattan, March/September equinoxes, and wet-season June–August) plus IGS `1 Hz`/short-baseline controls is mandatory for strong external validity.

### 3.2 Eleven-Criterion Dataset Selection Protocol

Every candidate dataset for Phase 16.2 MUST pass all 11 documented admission gates before entering positioning experiments:

1. **Geographic Distribution:** Document station latitude/longitude, climatic zone (coastal humid south vs. central savanna vs. northern Sahel/Harmattan), and geomagnetic latitude relative to the Equatorial Ionization Anomaly (EIA).
2. **Baseline Distance Stratification:** Assign each pair to a pre-defined tier: Short (`<30 km`, control), Medium (`30–110 km`), Long (`110–250 km`), Ultra-Long (`>250 km`), plus hull classification (`INTERIOR_HULL` vs. `EXTRAPOLATION`).
3. **Observation Duration:** Require full `24 h` UTC sessions (`86,400 s`) for daily static/kinematic benchmarks (or `≥2 h` continuous segments for `1 Hz` high-rate bursts).
4. **Sampling Interval:** Strictly separate `30 s` daily archives (`2,880` ep/day) from `1 Hz` high-rate archives (`3,600` ep/h); never mix intervals inside a single paired comparison.
5. **Satellite Visibility & Data Completeness:** Must achieve Phase 4 QC `ACCEPT` (`≥95%` epoch completeness, zero prolonged single-frequency L2/P2 dropouts such as 2011 Dec `RUST`).
6. **Constellation Availability:** Audit per-station common-view GPS, GLONASS, Galileo, and BeiDou dual-frequency signal availability before assigning to GPS-only or Multi-GNSS arms.
7. **Coordinate Reference Frame & Epoch:** Enforce identical IGS frame and epoch between base, rover, and truth (e.g., `IGS20` at observation epoch); zero unverified provisional coordinates admitted to primary accuracy tables.
8. **Reference Coordinate Quality:** Independent static `PRIDE PPP-AR` (`≥24 h` daily or multi-day mean) or official IGS SINEX with documented 3D uncertainty `<5 mm` (at least `10×` below target positioning error).
9. **Broadcast & Precise Products:** Validated SHA-256 broadcast navigation (`BRDC`) for RTKLIB positioning and independent `IGS/WUM/CODE` final or rapid `SP3/CLK/BIA/ERP` strictly for offline `PRIDE PPP-AR` truth generation (never leaked into RTKLIB real-time-representative runs unless testing precise-orbit sensitivity).
10. **Atmospheric & Space-Weather Stratification:** Tag every selected date with station `ROTI` (`TECU/min`), coastal-to-inland `ZWD` gradient, geomagnetic `Kp` index, and solar `F10.7` flux to ensure coverage across both quiet (`Kp < 3`) and disturbed/equinoctial (`ROTI > 0.5`) conditions.
11. **Dataset Age, Relevance, and Provenance:** Preserve raw archives strictly immutable (`SHA-256` hashed, registered in `research/archive/datasets/`), prioritizing 2024–2026 modern multi-GNSS data alongside 2011 historical baselines.

### 3.3 Phase 16.2 Experimental Suite (`EXP-16.2-01` – `EXP-16.2-05`)

| Exp ID | RQ / Hyp | Objective & Design | Target Datasets | Key Outputs & Acceptance |
|---|---|---|---|---|
| **`EXP-16.2-01`** | RQ-1, RQ-3 (**H1, H2, H3**) | **Multi-Season 2024 Nigerian NIGNET Expansion:** Run `PRIDE PPP-AR 3.2.8` coordinate verification on `12–16` stratified 2024 NIGNET days already on `${NLGCP_DATA_ROOT}` (covering Jan Harmattan, Mar Equinox, Jun/Jul Wet Season, Sep Equinox) across `ABFC/EKAK/MGBO/PHRI` (and any additional QC-`ACCEPT` 2024 stations), then execute full paired Baseline A (Direct) vs. Baseline B (RTCM) across `brdc_saas` and `est_stec` (static & kinematic). | Existing `2024` NIGNET archive (`1,290` station-days already archived locally) + acquired `WUM/IGS` precise products for PPP truth | Multi-season accuracy, FIX availability, `FalseFixGuard` performance, and H1/H2/H3 inference across `≥12` independent days (eliminating single-day DOY 026 limitation). |
| **`EXP-16.2-02`** | RQ-1, RQ-3 (**H1, H2**) | **Baseline-Length Scaling Benchmark (`<30 km` to `>250 km`):** Evaluate how NLGCP RTCM parity, positioning RMSE, and expected-epoch FIX availability scale with baseline distance across Short (`<30 km` IGS/low-latitude control), Medium (`105.6 km` `EKAK–PHRI`), Long (`216.3 km` `CGGT–OSGF`), and Ultra-Long (`470.9 km` `ABFC–PHRI`) pairs. | 2011 & 2024 NIGNET pairs + public IGS short-baseline (`<30 km`) equatorial/low-latitude pair | Empirical error-vs-distance (`a + b·km`) and FIX-availability-vs-distance regression curves; isolates Nigerian spacing penalty from NLGCP software overhead. |
| **`EXP-16.2-03`** | RQ-3 (**H2, H3**) | **Diurnal & Equatorial Ionospheric Stratification (`ROTI` / Equinox vs. Harmattan):** Stratify all Phase 16.2 positioning, FIX continuity, GF cycle-slip crossings, and `FalseFixGuard` rejections across 6h UTC windows (`00–06`, `06–12`, `12–18`, `18–24 UTC`) and `ROTI` quartiles, testing whether `est-stec` and `FalseFixGuard` preserve integrity during post-sunset plasma bubbles. | `EXP-16.2-01` multi-season 2024 corpus + `2011-03-20/21` (equinox) & `2011-12-05..08` (Harmattan) | Diurnal/ROTI error & false-fix profiles; empirical evaluation of `ROTI` gate inside `FalseFixGuard`. |
| **`EXP-16.2-04`** | RQ-2, RQ-4 (**H4**) | **High-Rate (`1 Hz`) Archived Data & Bandwidth/Outage Fidelity:** Acquire public `1 Hz` IGS/CORS dual-frequency observations (e.g., `2–6 h` continuous sessions), generate `1 Hz` RTCM 3.2 streams through NLGCP, measure true `1 Hz` wire bitrate (`bit/s`) and `1 Hz` causal `FalseFixGuard` persistence latency (`5 s` vs. `150 s`), and re-run `15 s`/`30 s`/`60 s` synthetic outage recovery (`EXP-16.1-07`). | Public `1 Hz` IGS high-rate RINEX 3/4 observations (`15 min` concatenated to `≥2 h`) | First authentic `1 Hz` empirical bandwidth, TTFF, and outage-recovery evidence without physical rover hardware. |
| **`EXP-16.2-05`** | RQ-3 (**H2, H3**) | **Archived Kinematic Rover Trajectory Evaluation (Conditional on Acquisition):** If authentic archived dynamic rover RINEX trajectories near a Nigerian CORS or public benchmark dataset (with independent post-processed kinematic/PPP-AR or dual-antenna truth) are obtained, evaluate NLGCP RTCM corrections under genuine rover motion rather than static-station-as-kinematic proxies. | External open GNSS kinematic benchmark + Nigerian university/OSGoF archived rover data (if obtained) | Dynamic rover ENU accuracy, FIX continuity during turns/obstructions, and comparison vs. static-as-kinematic proxy. |

### 3.4 Standardized Archived-Data Evaluation Procedure

Every Phase 16.2 run executes the exact 7-step deterministic workflow:
1. **Immutable Staging & Checksum Verification:** Hash raw archives (`SHA-256`), decompress read-only into isolated derived staging (`${NLGCP_DATA_ROOT}/processed/phase16/...`), never writing inside `data/raw/`.
2. **Phase 4 QC & Independent Truth Generation:** Run `nlgcp_gnss_qc` (`ACCEPT` gate) and generate/verify same-frame static `PRIDE PPP-AR` truth coordinates (`<5 mm` uncertainty) using independent `IGS/WUM` precise products.
3. **Correction Generation:** Generate RTCM 3.2 corrections (`1005/1006 + 1074`, plus Fixed-VRS where interior hull exists, plus multi-GNSS post-14E) from base/network observations strictly excluding rover observations (`assert_no_rover_leakage()`).
4. **Loopback NTRIP Delivery & Capture:** Stream corrections through `LocalNtripCaster` -> `LocalNtripClient` (clean control or impaired proxy), verifying byte-exactness and CRC-24Q integrity.
5. **Independent Decoding & Observation Reconstruction:** Decode received capture via Phase 9 `parse_stream`, clean-room `spec_decoder.py`, and pinned `RTKLIB convbin` (or direct audited `rtkrcv`).
6. **Paired Positioning & Blind Guard Screening:** Run pinned `rnx2rtkp` on Baseline A (Direct RINEX) and Baseline B (RTCM-mediated) with identical `rtklib.conf`, then screen raw `Q=1` streams via blind `FalseFixGuard` using `expected_epochs`.
7. **Independent Metric Recalculation & Archival:** Independently parse raw `.pos` files from scratch, compute WGS84 ENU residuals against `PRIDE PPP-AR` truth, run statistical scripts, and register manifests in `research/archive/`.

---

## 4. Phase 16.3: Prospective Physical CORS and Rover Field Evaluation

> **EXPLICIT STATUS: PROPOSED FUTURE PROTOCOL — NOT CONDUCTED.**  
> Phase 16.3 has NOT been executed. No physical GNSS rover, live Nigerian CORS stream, or surveyed field benchmark has been tested. Execution requires external equipment procurement/loan, written institutional/commercial CORS authorization, security remediation (`SEC-01`–`SEC-10`) for non-loopback operation, and fieldwork permits.

### 4.1 Hardware, Infrastructure, and Institutional Prerequisites

| Category | Required Specification / Deliverable | Verification Requirement |
|---|---|---|
| **Reference Station / CORS Access** | Written authorization and NTRIP credentials for ≥1 verified Nigerian CORS (`NIGNET_OSGOF`, `SOGPOS_SACREDION`, or university CORS with verified `IGS20` monument coords + calibrated antenna `PCO`/`PCV`), OR temporary dedicated geodetic base station erected on a surveyed OSGoF control monument | Documented station log sheet, IGS20 coordinate certificate, antenna model & slant/vertical height measurement (`±1 mm`) |
| **Physical GNSS Rover** | Dual/multi-frequency RTK-capable geodetic receiver (e.g., Septentrio Mosaic-X5 / PolaRx5, u-blox ZED-F9P, Trimble R10/R12, Leica GS18, or Tersus Oscar) supporting RTCM 3.2/3.3 MSM4/MSM7, NTRIP v2.0 client (or companion controller/smartphone app), and simultaneous raw RINEX/binary observation logging at `1 Hz` | Firmware version recorded; antenna IGS ANTEX calibration verified; zero-baseline laboratory pre-check passed |
| **Field Survey Equipment** | Calibrated tripod with optical/laser plummet, tribrach, fixed-height `2.000 m` survey pole with calibrated circular bubble, steel tape for slant-height verification, backup Li-ion power banks | Calibration certificates & height measurement log (start and end of every session) |
| **Connectivity & NLGCP Server** | Dual-SIM Nigerian mobile broadband router/modem (e.g., MTN + Airtel 4G/3G with external signal logger capturing RSSI/RSRP/RTT) + security-hardened NLGCP NTRIP caster (TLS 1.3 / remediated `SEC-01`–`SEC-10`, superseding loopback ADR) | Pre-field connectivity soak test; continuous `ping`/TCP telemetry log alongside GNSS logs |
| **Independent Ground Truth** | ≥3 open-sky, unobstructed geodetic control points at staggered baselines from CORS (e.g., `<15 km`, `30–60 km`, `>100 km`), each independently established via **24-hour static dual-frequency observation processed in `PRIDE PPP-AR 3.2.8` (`IGS20`)** AND cross-checked against OSGoF official control coordinates where available | Independent truth 3D uncertainty `<5 mm`; **receiver-reported `FIX` status is NEVER accepted as ground truth** |
| **Observation & Logging Software** | Receiver raw logger (`.ubx`/`.sbf`/`.t02` -> RINEX 3.04), NMEA-0183 (`GGA`, `GST`, `GSA`, `RMC`) + RTCM wire capture (`str2str` or controller logger), synchronized UTC NTP timestamping | Continuous raw + NMEA + RTCM binary logs archived with `SHA-256` immediately post-session |
| **Field Safety & Institutional Approvals** | Institutional research approval, OSGoF / landowner site access authorization, field safety checklist (weather/lightning, traffic visibility vests, buddy system, equipment security, emergency contacts) | Signed authorization letters and completed pre-field safety briefing form |

### 4.2 Practical Field Experiment Protocol (`EXP-16.3-01` – `EXP-16.3-04`, ISO 17123-8 Aligned)

Aligned with **ISO 17123-8:2015** (GNSS RTK field procedures) and **NOAA NGS Single-Base RT GNSS Guidelines** (Henning, 2014):

1. **`EXP-16.3-01` — Laboratory Zero/Short-Baseline Hardware-in-Loop (HIL) Verification:** Connect NLGCP caster to physical rover over local controlled Wi-Fi/LAN on a `<50 m` open-sky baseline (antenna splitter or adjacent roof pillars). Confirm commercial receiver parses NLGCP RTCM `1005/1006 + 1074 (+ 1084/1094)` natively, resolves `FIX`, logs zero RTCM decode errors, and matches independent static baseline vector within `≤15 mm` H / `≤25 mm` V.
2. **`EXP-16.3-02` — Static Control-Monument Accuracy & Repeatability Campaign (ISO 17123-8):**
   - Connect NLGCP to authorized Nigerian CORS (Step 1) and configure physical rover with NTRIP v2.0 credentials (Steps 2–4).
   - At each independently surveyed control monument (`≥3` sites across staggered baseline distances), execute **3 independent observation series** separated by `≥2 hours` (ensuring independent satellite geometry and atmospheric decorrelation per ISO 17123-8 / Henning, 2014).
   - Within each series, perform `5` independent cold re-initializations (power-cycle / RTK reset), recording TTFF, raw `FIX`/`FLOAT` status, receiver `GST` formal sigma, `age_s`, and `180 s` of `1 Hz` epoch positions (Steps 5–7), plus simultaneous raw RINEX for post-hoc `FalseFixGuard` auditing and independent `PRIDE PPP-AR` check (Step 8).
3. **`EXP-16.3-03` — Controlled Over-the-Air Cellular Connectivity & Interruption Field Test:** In a safe, static tripod setup over a surveyed monument, record live cellular throughput, RTT, and natural dropouts over `2 hours`, followed by `5` controlled, safe RF/SIM disconnection interruptions (`15 s`, `30 s`, `60 s`) measuring live NTRIP reconnection, `age_s`, FIX re-acquisition time, and post-reconnection accuracy (Step 9).
4. **`EXP-16.3-04` — Kinematic Stop-and-Go & Dynamic Trajectory Evaluation:** Execute repeatable closed-loop stop-and-go traverses across ≥4 surveyed ground-control markers (morning low-TEC vs. late-afternoon/post-sunset high-TEC sessions; Step 10), comparing live NLGCP RTK positions against post-processed tightly-coupled/PPP-AR kinematic reference and static marker truth.

---

## 5. Baselines and Comparison Methods

### 5.1 Three-Tier Validation Taxonomy

To maintain rigorous academic claims, every comparison in Phase 16 is classified into exactly one of three tiers:

| Tier | Name | What It Establishes | What It Does **NOT** Establish |
|---|---|---|---|
| **Tier 1** | **Internal System Validation** | Whether NLGCP's RTCM encoding, NTRIP transport, and decoding preserve input observations without introducing software defects (`Baseline B vs. Baseline A Direct RINEX`). | Does **not** establish absolute positioning superiority over external systems or field readiness. |
| **Tier 2** | **Comparative Experimental Evaluation** | Controlled head-to-head performance differences across NLGCP architectures and configurations (`Single-Base brdc_saas` vs. `Single-Base est_stec` vs. `Float VRS` vs. `Fixed-VRS`; `GPS-only` vs. `Multi-GNSS`; `Clean` vs. `Impaired Network`; `Raw Q=1` vs. `FalseFixGuard`) against independent `PRIDE PPP-AR` truth. | Does **not** benchmark against proprietary commercial NRTK services (e.g., Trimble VRS Now, Leica SmartNet) unless live access is acquired. |
| **Tier 3** | **External Benchmarking** | Performance relative to external authoritative geodetic software/standards (independent `PRIDE PPP-AR 3.2.8` truth, unmodified `RTKLIB v2.4.2-p13`, unmodified `ESA gLAB v6.0.0`, and—in Phase 16.3—an existing commercial Nigerian NTRIP caster such as SOGPOS/CORSLocate if subscribed, evaluated against ISO 17123-8 / NOAA NGS criteria). | Not available for live commercial Nigerian casters during Phases 16.1–16.2 (`BLOCKED_EXTERNAL_ACCESS`). |

### 5.2 Comparative Baseline Specification Matrix

| Baseline ID | Baseline System / Method | Validation Tier | Why Appropriate | What It Measures | Required Input Data | Configuration Requirements | Expected Limitations | Implementable with Existing Resources? |
|---|---|---|---|---|---|---|---|---|
| **BL-01** | **Direct RINEX Processing (`rnx2rtkp`)** | Tier 1 (Internal Parity Reference) | Eliminates RTCM quantization and NTRIP transport; serves as theoretical upper bound on observation fidelity | End-to-end information loss introduced by NLGCP RTCM encoding, NTRIP delivery, and `convbin` reconstruction | Staged raw base + rover RINEX, broadcast nav, verified base ARP | Identical `rtklib.conf` (`config_sha256` match) as RTCM-mediated arm | Shares identical `RTKLIB` positioning engine with BL-02 (internal parity, not independent engine truth) | **Yes (Available now)** |
| **BL-02** | **NLGCP Single-Base RTCM (`1005/1006 + 1074` [+ Multi-GNSS])** | Tier 1 & Tier 2 (Primary System Under Test) | Core NLGCP operational-candidate pathway validated in Phase 14D | Practical RTCM-mediated single-base positioning, bandwidth, latency, and FIX performance | Raw base RINEX -> Phase 14C RTCM -> loopback NTRIP -> `convbin`/`rtkrcv` | Same `rtklib.conf`; uses strictly RTCM-decoded ARP (`1005/1006`) | Long Nigerian baselines (`>100 km`) constrain FIX availability without dense CORS or multi-GNSS | **Yes (GPS-only now; Multi-GNSS post-14E audit)** |
| **BL-03** | **NLGCP Integer-Preserving Fixed-VRS RTCM (`fixed_vrs.py`)** | Tier 2 (Comparative NRTK Architecture) | Tests whether network-level 2-ZWD IAR & atmospheric synthesis improves over single-base on multi-station hulls | Network-RTK error reduction, interior-hull VRS FIX availability, and network bandwidth overhead | `≥3` verified enclosing reference stations + rover + broadcast nav | `require_interior_hull=True`, 2-ZWD IAR, `planar_lcm`/`idw2`, `ionoopt=off` or `est-stec` | Requires enclosing convex hull (`2011` only unless denser `2024+` stations acquired); low full-day FIX (`0.5%–7.4%`) at `200–520 km` spacing | **Yes (on 2011 hulls now; future dense clusters in 16.2)** |
| **BL-04** | **Standard RTKLIB `brdc_saas` vs. `long_baseline_est_stec`** | Tier 2 (Algorithmic Control) | Contrasts default short-baseline RTKLIB settings against equatorial long-baseline atmospheric estimation | Sensitivity to unmodeled equatorial ionosphere, false-fix rates, and MSM4 `pos2-slipthres` crossings | Same paired base/rover RINEX or RTCM streams | `ionoopt=brdc, tropopt=saas, arthres=3.0` vs. `ionoopt=est-stec, tropopt=est-ztd, arthres=5.0` | `brdc_saas` yields `0%` guard-validated FIX on `>100 km` Nigerian baselines (expected negative control) | **Yes (Available now)** |
| **BL-05** | **Uncorrected SPP (`Q=5`) & Code-Differential DGPS (`Q=4`)** | Tier 2 (Lower-Bound Reference) | Establishes baseline positioning accuracy without carrier-phase RTK corrections | Marginal value of NLGCP differential carrier-phase corrections over standalone/code-only GNSS | Rover RINEX (+ base RINEX for DGPS) + broadcast nav | `pos1-posmode=single` / `dgps`, identical `elmask=15°` | Meter-level accuracy; serves strictly as lower-bound reference | **Yes (Available now)** |
| **BL-06** | **Independent `PRIDE PPP-AR 3.2.8` & Commercial NTRIP Caster (Phase 16.3)** | Tier 3 (External Benchmark) | `PRIDE PPP-AR` uses an independent codebase, precise orbits/clocks, and PPP-AR physics; commercial caster benchmarks field NTRIP | Absolute geodetic accuracy (`mm`-level ground truth) in 16.1–16.2; head-to-head commercial field parity in 16.3 | Dual-freq RINEX + IGS/WUM precise products (16.2); paid commercial NTRIP subscription (16.3) | Pinned `PRIDE PPP-AR 3.2.8`; same physical rover/antenna splitter in 16.3 | Commercial Nigerian caster (`SOGPOS`/`CORSLocate`) is **`BLOCKED_EXTERNAL_ACCESS`** until Phase 16.3 | **`PRIDE PPP-AR`: Yes; Commercial NTRIP: Phase 16.3 only** |

---

## 6. Comprehensive Performance Metrics Framework

All metrics are mathematically defined below. **Universal arbitrary thresholds are NOT invented;** reference benchmarks are cited explicitly to RTCM 10403.3 quantization physics, ISO 17123-8, NOAA NGS guidelines (Henning, 2014), or Phase 14D empirical closure boundaries.

### Category A — Positioning Performance Metrics

Let $\mathbf{p}_i^{\text{ECEF}} \in \mathbb{R}^3$ be the estimated rover ECEF coordinate at epoch $i \in \{1,\dots,N_{\text{valid}}\}$ and $\mathbf{p}_{\text{truth}}^{\text{ECEF}}$ the verified same-frame reference truth. Rotating $\Delta\mathbf{p}_i = \mathbf{p}_i^{\text{ECEF}} - \mathbf{p}_{\text{truth}}^{\text{ECEF}}$ into local topocentric ENU at $\mathbf{p}_{\text{truth}}$ yields $(e_i, n_i, u_i)$. Define $h_i = \sqrt{e_i^2 + n_i^2}$, $v_i = |u_i|$, and $d_i = \sqrt{e_i^2 + n_i^2 + u_i^2}$.

| Metric ID | Metric Name | Mathematical Formula | Unit | Measurement Method & Required Data | Reporting Format | Interpretation & Reference Basis |
|---|---|---|---|---|---|---|
| `M-POS-01` | Easting error | $e_i = [\mathbf{R}_{\text{ENU}} \Delta\mathbf{p}_i]_E$ | `m` (`mm`) | `ecef_delta_to_enu()` on `.pos` vs. truth | Mean, SD, RMS, p95, Max (5 dec `m`) | Directional zonal bias/scatter (sensitive to equatorial longitudinal TEC gradients) |
| `M-POS-02` | Northing error | $n_i = [\mathbf{R}_{\text{ENU}} \Delta\mathbf{p}_i]_N$ | `m` (`mm`) | Same as `M-POS-01` | Mean, SD, RMS, p95, Max | Directional meridional bias/scatter (sensitive to EIA latitudinal crest) |
| `M-POS-03` | Vertical error | $u_i = [\mathbf{R}_{\text{ENU}} \Delta\mathbf{p}_i]_U$, $v_i = |u_i|$ | `m` (`mm`) | Same as `M-POS-01` | Signed Mean/SD of $u_i$; RMS/p95/Max of $v_i$ | Height accuracy (strongly coupled to tropospheric ZWD & antenna `DELTA H`) |
| `M-POS-04` | Horizontal error | $h_i = \sqrt{e_i^2 + n_i^2}$ | `m` (`cm`) | Computed per valid epoch from $(e_i, n_i)$ | Mean, SD, RMS, p95, Max | Primary 2D planimetric accuracy (NOAA NGS / ISO 17123-8 focus) |
| `M-POS-05` | 3D positioning error | $d_i = \sqrt{e_i^2 + n_i^2 + u_i^2}$ | `m` (`cm`) | Computed per valid epoch from $(e_i, n_i, u_i)$ | Mean, SD, RMS, p95, Max | Composite spatial error combining horizontal and vertical components |
| `M-POS-06` | Root Mean Square (RMS) error | $\text{RMS}(x) = \sqrt{\frac{1}{N}\sum_{i=1}^{N} x_i^2}$ | `m` | Applied to $e, n, u, h, d$ and matched-epoch $\Delta_{B-A}$ | Point estimate + 95% block-bootstrap CI | Total accuracy combining systematic bias and random dispersion ($\text{RMS}^2 = \mu^2 + \sigma^2$) |
| `M-POS-07` | Mean error (Bias) | $\bar{x} = \frac{1}{N}\sum_{i=1}^{N} x_i$ | `m` | Signed mean for $e, n, u$; magnitude mean for $h, v, d$ | Mean $\pm$ block-bootstrap SE | Isolates systematic coordinate, antenna-height, or atmospheric bias |
| `M-POS-08` | Standard deviation (Precision) | $s_x = \sqrt{\frac{1}{N-1}\sum_{i=1}^{N}(x_i - \bar{x})^2}$ | `m` | Computed on demeaned series | SD (`m`) | Random repeatability independent of constant datum offset |
| `M-POS-09` | 95th percentile error (`p95`) | $Q_{0.95}(x) = \inf\{q : \hat{F}_N(q) \ge 0.95\}$ | `m` | Linear interpolation empirical quantile (`h_i`, `v_i`, `d_i`) | `p95` (`m`) + bootstrap CI | Robust tail bound aligned with 95% geodetic accuracy reporting (Henning, 2014) |
| `M-POS-10` | Maximum error (`Max`) | $\max_{1 \le i \le N} x_i$ | `m` | Exact supremum over all valid epochs | `Max` (`m`) + UTC timestamp of peak | Exposes worst-case outliers (e.g., scintillation/PDOP spikes or false fixes) |

### Category B — FIX and Integrity Performance Metrics *(Explicit Denominator Governance)*

Let $N_{\text{expected}} = \lfloor (t_{\text{end}} - t_{\text{start}}) / \Delta t \rfloor + 1$ be the **session expected epoch count** (e.g., `2,880` for a 24h `30 s` day; `86,400` for a 24h `1 Hz` day). Let $N_{\text{valid}}$ be epochs with a finite `.pos` coordinate, $N_{Q1,\text{raw}}$ be solver-reported `Q=1` epochs, $N_{\text{FIX,guard}}$ be blind `FalseFixGuard`-accepted epochs, and $N_{\text{FLOAT}}$ be `Q=2` epochs (plus guard-demoted `Q=1` when reporting guarded solution state).

| Metric ID | Metric Name | Mathematical Formula | Unit | Denominator & Data | Reporting Format | Interpretation |
|---|---|---|---|---|---|---|
| `M-FIX-01` | Guard-validated FIX availability | $A_{\text{FIX}} = \frac{N_{\text{FIX,guard}}}{N_{\text{expected}}} \times 100\%$ | `%` | **Explicitly $N_{\text{expected}}$** (also report $N_{\text{FIX,guard}} / N_{\text{valid}}$ in footnote if $N_{\text{valid}} < N_{\text{expected}}$) | `%` (3 dec) + exact fraction (`k / N_exp`) | True session-level validated FIX availability; NEVER conflated with `M-FIX-03` |
| `M-FIX-02` | FLOAT availability | $A_{\text{FLOAT}} = \frac{N_{Q=2}}{N_{\text{expected}}} \times 100\%$ | `%` | $N_{\text{expected}}$ from `.pos` quality column | `%` (3 dec) + count | Fraction of expected session in float-ambiguity state |
| `M-FIX-03` | Positioning availability | $A_{\text{POS}} = \frac{N_{\text{valid}}}{N_{\text{expected}}} \times 100\%$ | `%` | $N_{\text{expected}}$ from `.pos` UTC grid audit | `%` (2 dec) + exact missing/malformed counts | Any valid coordinate output (`Q ∈ {1,2,4,5}`); explicitly distinguished from FIX |
| `M-FIX-04` | Time to First FIX (TTFF) | $\text{TTFF} = t_{\text{first FIX,guard}} - t_{\text{start}}$ | `s` | Timestamps of session start and first `FIXED_VALIDATED` epoch | Median, IQR, Min, Max (`s`); censored count if unfixed | Convergence speed; must note sampling cadence ($\Delta t = 30\text{ s}$ vs. $1\text{ s}$) |
| `M-FIX-05` | FIX continuity | $C_{\text{FIX}} = \frac{\sum_{j} \mathbf{1}(s_j=\text{FIX} \land s_{j-1}=\text{FIX})}{\sum_{j} \mathbf{1}(s_{j-1}=\text{FIX})} \times 100\%$ | `%` (and mean run length `s`) | Consecutive `FIXED_VALIDATED` epoch transitions | `%` + mean/median uninterrupted FIX run duration (`s`) | Stability of locked integer ambiguities without cycle-slip resets |
| `M-FIX-06` | FIX recovery time | $T_{\text{rec}} = t_{\text{first post-event FIX,guard}} - t_{\text{event end}}$ | `s` | Outage/slip end timestamp to next `FIXED_VALIDATED` epoch | Median, p95 (`s`) + censored % | Re-convergence speed after network drop or ionospheric slip |
| `M-FIX-07` | Empirical false-fix escape rate | $\text{FFR}_{\text{esc}} = \frac{|\{i \in \text{FIX}_{\text{guard}} : h_i > 0.25\text{ m} \lor d_i > 0.40\text{ m}\}|}{\max(1, N_{\text{FIX,guard}})} \times 100\%$ | `%` & count | Blind guard-accepted epochs audited post-hoc against truth (also compute raw $\text{FFR}_{\text{raw}}$ over $N_{Q1,\text{raw}}$) | Exact count `e / N_guard` (`%`) + worst-case accepted H/3D error | Residual false-fix risk after guard screening (Phase 14D closure definition; sensitivity also reported at `0.10 m` H) |
| `M-FIX-08` | `FalseFixGuard` false-fix detection rate (Sensitivity) | $\text{DR}_{\text{FF}} = \frac{|\{i \in \text{Rej}_{\text{guard}} : h_i > 0.25\text{ m} \lor d_i > 0.40\text{ m}\}|}{|\{i \in Q1_{\text{raw}} : h_i > 0.25\text{ m} \lor d_i > 0.40\text{ m}\}|} \times 100\%$ | `%` & count | True wrong-integer `Q=1` epochs blocked vs. total emitted by solver | Exact fraction `b / T_FF` (`%`) + true-FIX retention rate | Efficacy of blind integrity screening (Phase 14D baseline: `49/49 = 100%`) |

### Category C — RTCM Integrity Metrics

| Metric ID | Metric Name | Mathematical Formula | Unit | Measurement Method | Reporting Format | Interpretation |
|---|---|---|---|---|---|---|
| `M-RTCM-01` | Message generation success | $\frac{N_{\text{gen,valid}}}{N_{\text{gen,expected}}} \times 100\%$ | `%` | Encoder manifest vs. expected epoch/message schedule | `%` + per-message-type counts | Completeness of RTCM generation pipeline |
| `M-RTCM-02` | CRC-24Q validation rate | $\frac{N_{\text{CRC\_OK}}}{N_{\text{frames,parsed}}} \times 100\%$ | `%` & fail count | Phase 9 `parse_stream` + `spec_decoder` + `gLAB` | `%` (`0` fails required on clean streams) | Bit-level transport and framing integrity (RTCM 10403.3 CRC-24Q) |
| `M-RTCM-03` | Frame completeness | $\frac{N_{\text{frames,received}}}{N_{\text{frames,generated}}} \times 100\%$ | `%` | Client received frame count vs. generated count | `%` + missing/duplicate count | Measures frame loss across caster/network |
| `M-RTCM-04` | Message reconstruction success | $\frac{N_{\text{ep,reconstructed}}}{N_{\text{ep,encoded}}} \times 100\%$ | `%` | `convbin` reconstructed RINEX epoch count vs. encoded MSM4 epochs | `%` + sat-obs count | End-to-end decoder interoperability |
| `M-RTCM-05` | Byte-level integrity | $\mathbf{1}[\text{SHA256}(\text{rx}) = \text{SHA256}(\text{tx})]$ | Boolean (`0/1`) | Cryptographic digest comparison on captured `.rtcm3` | `True/False` + truncated SHA-256 | Exact lossless delivery verification (clean loopback) |
| `M-RTCM-06` | Observation & ARP reconstruction difference | $\Delta_{\text{ARP}} = \|\hat{\mathbf{x}}_{1005} - \mathbf{x}_{\text{ref}}\|_2$; $\Delta C_1 = \hat{C}_1 - C_1^{\text{raw}}$; $\Delta \Phi = \lambda(\hat{L} - L^{\text{raw}} - \Delta N)$ | `mm` | Clean-room `spec_decoder` & `convbin` RINEX vs. raw RINEX | Max & RMS (`mm`) vs. RTCM half-LSB (`0.1`, `8.93`, `0.279 mm`) | Verifies quantization matches RTCM 10403.3 bit resolution without bias |

### Category D — Network Performance Metrics

| Metric ID | Metric Name | Mathematical Formula | Unit | Measurement Method | Reporting Format | Interpretation |
|---|---|---|---|---|---|---|
| `M-NET-01` | Correction delivery latency | $L_k = t_{\text{rx},k} - t_{\text{tx},k}$ (monotonic clock); solver $\text{age}_i$ | `ms` (`s` for `age_s`) | `time.perf_counter()` send/recv pairs; `.pos` `age` column | Median, IQR, p95, p99, Max | End-to-end transport delay (`loopback` and `synthetic impairment` tagged separately) |
| `M-NET-02` | Effective throughput | $\Theta = \frac{8 \cdot B_{\text{rx}}}{T_{\text{session}}}$ (or `KB/s`) | `bit/s` / `KB/s` | Total valid bytes received over elapsed wall time | Mean, Peak (`kbps` / `KB/s`) | Sustained transport capacity |
| `M-NET-03` | Bandwidth consumption | $R_{\text{bw}} = \frac{8 \cdot B_{\text{wire}}}{T_{\text{obs}}}$; $V_{24h} = \frac{B_{\text{wire}}}{1024^2} \cdot \frac{86400}{T_{\text{obs}}}$ | `bit/s`, `B/ep`, `MB/24h` | Wire byte counter per RTCM profile | Mean/Peak `bit/s`, `B/ep`, `MB/24h` | Core efficiency metric for Nigerian mobile data cost & 2G/3G link feasibility |
| `M-NET-04` | Empirical packet / frame loss rate | $p_{\text{loss}} = \left(1 - \frac{N_{\text{frames,valid,rx}}}{N_{\text{frames,tx}}}\right) \times 100\%$ | `%` | Sent vs. CRC-valid received frame log | `%` + absolute dropped count | Transport reliability under impairment or field cellular links |
| `M-NET-05` | Connection interruption count | $N_{\text{disc}}$ (TCP EOF/RST/timeout events) | count / session | `LocalNtripClient` state transition log | Count + total downtime (`s`) | Stability of persistent NTRIP HTTP/1.1 streaming session |
| `M-NET-06` | Reconnection recovery time | $T_{\text{reconn}} = t_{\text{first valid frame post-drop}} - t_{\text{drop detected}}$ | `s` | Client reconnect diagnostics | Median, p95, Max (`s`) | Responsiveness of bounded exponential backoff & re-authentication |
| `M-NET-07` | Data delivery continuity | $C_{\text{deliv}} = \frac{|\{i : \text{age}_i \le \text{age}_{\max}\}|}{N_{\text{expected}}} \times 100\%$ | `%` | Fraction of expected epochs receiving timely corrections (`age_max = 30 s` per `pos2-maxage`) | `%` (2 dec) | Operational usefulness of correction stream for continuous RTK |

### Category E — Resource Efficiency Metrics

| Metric ID | Metric Name | Mathematical Formula | Unit | Measurement Method | Reporting Format | Interpretation |
|---|---|---|---|---|---|---|
| `M-RES-01` | CPU utilization | $\bar{u}_{\text{CPU}} = \frac{t_{\text{user}} + t_{\text{sys}}}{t_{\text{wall}}} \times 100\%$ | `%` (and CPU-s/day) | `psutil.Process.cpu_times()` / `resource.getrusage()` | Mean, Peak `%` + CPU-s per 24h session | Compute cost for low-power/edge CORS deployment in Nigeria |
| `M-RES-02` | Peak memory consumption | $\text{RSS}_{\max} = \max_t \text{RSS}(t)$ | `MB` | `/proc/self/status` `VmHWM` / `psutil` | Peak `MB` | RAM footprint of encoder, caster, and processing manager |
| `M-RES-03` | Storage requirement | $S_{\text{dir}} = \sum_{f \in \text{run}} \text{size}(f)$ | `MB` / station-day | Directory size audit separated into Raw / Staged / RTCM / Outputs | `MB` per station-day | Archival and operational disk sizing |
| `M-RES-04` | Processing / encoding time | $T_{\text{enc}} = t_{\text{end}} - t_{\text{start}}$, $\bar{\tau}_{\text{ep}} = T_{\text{enc}} / N_{\text{ep}}$ | `s` (`ms/ep`) | Monotonic `time.perf_counter()` | Total `s` + `ms/epoch` | Real-time headroom check ($\bar{\tau}_{\text{ep}} \ll \Delta t$) |
| `M-RES-05` | Data volume per rover session | $V_{\text{sess}} = B_{\text{wire,rx}} / 1024^2$ | `MB` / session (1h, 8h, 24h) | Exact captured client bytes | `MB` per 1h / 8h / 24h rover shift | Practical mobile data cost estimate for Nigerian field surveyors |
