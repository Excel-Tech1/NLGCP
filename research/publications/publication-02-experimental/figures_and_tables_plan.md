# Publication 2: Figures and Tables Plan

**Strict Data Integrity Rule:** Zero fabricated numbers. Every populated figure/table draws directly from verified repository outputs; every currently unmeasured or unmounted value uses an explicit `[VALUE REQUIRED]` or `NOT MEASURED` placeholder.

---

## 1. Proposed Figures (Publication 2)

### Figure 1: Nigerian Verified Station Network, Baselines & Convex Hull Geometries
- **Purpose:** Two-panel geographic figure contrasting (a) the 2011 9-station network (`607,707–623,401 km²`, 4 interior targets `OSGF, ABUZ, CGGT, UNEC`, baselines `188–1,219 km`) and (b) the 2024 DOY 026 4-station perimeter hull (`181,177.5 km²`, 0 interior stations, baselines `105.6–1,029.0 km`) highlighting the exact three Phase 14E baselines (`105.6`, `235.6`, `487.6 km`).
- **Source Files:** `docs/research/b04_station_coordinate_catalogue.csv`, `docs/research/igs20_2024_station_coordinate_catalogue.csv`.

### Figure 2: Symmetric Direct-vs-RTCM Software-Rover Validation & 4-Decoder Audit Pipeline
- **Purpose:** Technical experimental flowchart showing Baseline A (Direct RINEX) vs. Baseline B (Phase 14C/14E RTCM 3.2 → `127.0.0.1` `LocalNtripCaster` → `LocalNtripClient` / `str2str` / `rtkrcv` → 4-decoder verification → `convbin` RINEX 3.02 → `rnx2rtkp` → blind `FalseFixGuard` → `PRIDE PPP-AR` ENU evaluation).
- **Source Files:** `rtcm_positioning_validation.py`, `realtime_streaming.py`, `phase14e_validation.py`, precursor `docs/reports/diagrams/fig07_software_rover_integration.png`.

### Figure 3: Phase 14D Direct-vs-RTCM Parity & `G04` MSM4 Quantization Forensic Zoom
- **Purpose:** Two-panel plot: (a) Matched-epoch Direct-vs-RTCM horizontal error CDF across `est-stec` (`0.57–5.31 mm` RMS) vs. `brdc_saas`; (b) `G04@01:06:00Z` `ΔGF` trajectory (`+0.050272 m` raw vs. `+0.049838 m` RTCM across the `0.050 m` `pos2-slipthres` line) paired with the `pos2-slipthres` sensitivity curve (`0.045–0.100 m`, showing Direct-vs-RTCM collapse vs. absolute error degradation `0.968 -> 1.881 m`).
- **Source Files:** `docs/research/phase14d_scientific_closure_audit.md`, external `${NLGCP_DATA_ROOT}/processed/phase14d-scientific-closure-audit/` (requires host mount to plot raw epoch time series).

### Figure 4: 6-Level NTRIP Validation Ladder & Loopback Streaming Latency/Bandwidth Profile
- **Purpose:** Visual staircase distinguishing Verified Levels 1–4 (`127.0.0.1` loopback, `100.0%` byte-exact, `str2str`, `rtkrcv`) from Unexecuted/Blocked Levels 5–6 (WAN & Live Nigerian CORS), paired with GPS-only (`530 KB/24h`) vs. `G+R` (`958 KB/24h`) vs. `G+R+E` (`1,214 KB/24h`) message composition bar chart and caster publish latency (`0.42–1.29 ms`, explicitly excluding Finding `F1` pacing bias).
- **Source Files:** `ntrip_validation.md`, `phase14e_multignss_realtime_ntrip_validation.md` §§11–12.

### Figure 5: Multi-GNSS Constellation Comparison (`G`, `G+R`, `G+E`, `G+R+E`) — Accuracy vs. FIX Availability & PDOP
- **Purpose:** Multi-panel grouped chart across the 3 Phase 14E baselines (`105.6`, `235.6`, `487.6 km`): (a) `est-stec` RTCM Static & Kinematic H/3D RMS (`2011 G+R` `-56.5%` 3D; `2024 ABFC` `-77.3%` `G+E` & `-83.0%` `G+R+E` kin H); (b) Guard-accepted FIX availability (`/2,880` denominator) highlighting the `487.6 km` accuracy-vs-FIX trade-off without PAR (`14.5%–22.2% -> 4.1%–6.5%`); (c) Mean PDOP reduction (`-30.5%` to `-32.2%` `G -> G+E`).
- **Source Files:** `multignss_results.md`, `phase14e_metric_reconciliation.md`.

### Figure 6: Comparative Nigerian Positioning Strategies Across Baselines (`brdc+saas`, Float VRS, Fixed-VRS, `est-stec`) & Diurnal ROTI
- **Purpose:** Synthesizes B-02/B-02 v2, Fixed-VRS, B-03, and Phase 14D/14E results showing why interior Float/Fixed VRS outperforms `brdc+saas` (`+56.2%–71.8%` with 95% block-bootstrap CIs) while physical-anchor `est-stec` dominates full-day at `200+ km`, alongside equatorial post-sunset ROTI diurnal surge (`19–23 UTC`).
- **Source Files:** `experiment_inventory.md`, `b02_offline_rover_positioning_benchmark.md`, `integer_preserving_fixed_vrs_synthesis.md`, `phase6_spatial_validation_report.md`.

---

## 2. Proposed Tables (Publication 2)

### Table 1: Verified Nigerian GNSS Datasets & Independent Reference Truth Provenance
- **Columns:** Dataset ID, Observation Date, Stations & Receiver/Antenna, Constellations Observed, Sampling / Epochs, Baseline Range (km), Coordinate Frame & Truth Tier, Truth Repeatability / Formal 1σ, Known Archive Anomalies.
- **Populated From:** `dataset_inventory.md` (`100%` populated for 2011 & 2024 DOY 026; future `<50 km` RINEX 3.04 row marked `[VALUE REQUIRED — PENDING PHASE 14F GATE 2]`).

### Table 2: RTCM 3.2 Message Family Implementation, Authentic Generation & 4-Decoder Audit (`1005`–`4095`)
- **Columns:** Message Type, Registry Status, Authentic vs. Synthetic Generation, Encoding Quantization (PR/Phase RMS), `spec_decoder`, `RTKLIB v2.4.2-p13`, `ESA gLAB v6.0.0`, `pyrtcm 1.2.1`, Commercial Receiver HIL (`NOT MEASURED`), Known Caveats (`MAXPRNGAL=30`, `F3`, `1124` declared-only).
- **Populated From:** `rtcm_validation.md` (`100%` populated).

### Table 3: Phase 14E Multi-GNSS Positioning Matrix (`56` Full-24h Runs, `est-stec` & `brdc_saas`)
- **Columns:** Baseline (`km`), Constellation (`freq`), Strategy, Mode, Solved (`/2,880`), Mean Sats (Dir/RTCM), RTCM Guard FIX (`/2,880`), Direct Guard FIX (`[VALUE REQUIRED — FROM UNMOUNTED JSON]`), Escapes (`0`), RTCM H / V / 3D RMS (m), Dir-vs-RTCM H Diff RMS (m), Cold-Start `wall_s` (`[VALUE REQUIRED FOR 25/56 RESUMED RUNS]`).
- **Populated From:** `multignss_results.md` (strictly keeping `[VALUE REQUIRED]` for fields in unmounted `phase14e_validation_summary.json` and the `25/56` `wall_s=0.0` runs).

### Table 4: NTRIP 6-Level Validation Ladder & Software-Rover Workflow Benchmark
- **Columns:** Level (`1`–`6`), Scope, Client/Rover Software, Frames / Bytes Delivered, Byte-Exact / CRC Fails, Caster Publish Latency (p50/p95 ms), Pure Socket Flight Latency (`[VALUE REQUIRED — POST-F1 FIX]`), WAN Latency/Loss (`NOT MEASURED`), Positioning Accuracy Status (`Measured Offline` vs. `NOT MEASURED` for `rtkrcv`/HW).
- **Populated From:** `ntrip_validation.md`, `software_rover_validation.md`, `accuracy_and_latency_assessment.md`.

### Table 5: `FalseFixGuard` Rejection Breakdown, ROTI/DOP Telemetry & Accuracy/Latency Completeness Ledger
- **Columns:** Metric / Guard Gate, Measured Value (or `NOT MEASURED`), Experiment Source, Empirical vs. Synthetic Status, Required Action Before Submission (`[VALUE REQUIRED]` for `CEP`, `p99`, Phase 14D/E `TTFF`, empirical ROTI/PDOP trigger rate, WAN latency, and multi-season `M >= 12` CIs).
- **Populated From:** `accuracy_and_latency_assessment.md`, `multignss_results.md`, `statistical_assessment.md`.

### Table 6: Cross-Strategy Benchmark Summary (Single-Base `brdc+saas` vs. `est-stec` vs. Float VRS vs. Fixed-VRS)
- **Columns:** Dataset / Geometry, Strategy, H RMS (m), V RMS (m), 3D RMS (m), Guard FIX (`%`), Escapes, `TTFF_g` (s), 95% Block-Bootstrap CI (or `Descriptive Only — [VALUE REQUIRED]` for 14E), Operational Promotion Status.
- **Populated From:** `experiment_inventory.md`, `statistical_assessment.md`.
