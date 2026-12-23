# NLGCP Phase 14F — Experimental Protocol Draft

**Document Status:** `PLANNED / NOT EXECUTED` *(Draft Experimental Design Only — Zero Experiments Run Under This Protocol)*  
**Parent Baseline:** Phase 14E Run `phase14e-20261204T054439Z-ad9d64` (`phase14/multignss-realtime-ntrip-validation` @ `d1eef15c6ef72e53a0de532605abb1d30241434d`)  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Protocol Scope & Strict Execution Guardrail

This document defines the **draft experimental protocol** for Phase 14F (**Rover Integration and Positioning Validation**). It is strictly partitioned into:
- **Part I — Track A (Software Rover & Archived-Data Experiments):** Eligible to execute **only after** Gate 1 (ADR approval) and, for `<50 km` short-baseline studies, Gate 2 (verified Nigerian RINEX 3.04 archive). Strictly offline / `127.0.0.1` loopback.
- **Part II — Track B (Live CORS & Physical Rover Field Experiments):** **`BLOCKED`** — may NOT execute until Gate 3 (security closure) and Gate 4 (live CORS access + physical multi-GNSS rover hardware) are formally satisfied.

**None of the experiments described in this document have been executed.**

---

## 2. Research Questions & Testable Hypotheses

### Track A Research Questions (Software & Archived Data)

- **RQ-A1 (Engine Modernisation & PAR Trade-Off):** On identical verified Nigerian multi-GNSS baselines (`2011 235.6 km`, `2024 105.6 km`, `2024 487.6 km`, and any Gate-2-verified `<50 km` RINEX 3.04 baseline), how does a parallel modern RTKLIB engine (`MAXPRNGAL=36`, native RINEX 3.x/2.11 indexing, Partial Ambiguity Resolution) change horizontal/vertical/3D RMS, expected-epoch FIX availability, and blind `FalseFixGuard` escape rate relative to pinned `RTKLIB v2.4.2-p13`?
  - *H-A1a:* Recovering `E31, E33, E34, E36` (`MAXPRNGAL=36`) and enabling PAR increases `G+E` and `G+R+E` expected-epoch FIX availability relative to `v2.4.2-p13` full-vector LAMBDA (`4.06%–6.46%` on `487.6 km` `EKAK -> ABFC`) while maintaining **`0` blind `FalseFixGuard` escapes**.
  - *H-A1b:* Direct RINEX vs RTCM-mediated (`1006`, `1020`, `1074`, `1084`, `1094`) positioning parity remains within millimetres under `est-stec` across both engines once `MAXPRNGAL=36` eliminates `convbin` Galileo PRN truncation.
- **RQ-A2 (Short-Baseline Multi-GNSS & Authentic RTCM `1230`/`1124`):** On a Gate-2-verified `<50 km` Nigerian RINEX 3.04 baseline, what are the incremental positioning RMS and expected-epoch FIX availability gains of `G`, `G+R`, `G+E`, `G+R+E`, and (if tracked) `G+R+E+C`, and does authentic `GLONASS COD/PHS/BIS` (`1230`) enable zero-escape GLONASS AR?
  - *H-A2:* On `<50 km` equatorial Nigerian baselines, `G+E` and `G+R+E` achieve substantially higher expected-epoch FIX availability and lower kinematic RMS than `G`-only without degrading `FalseFixGuard` safety (`0` false-fix escapes).
- **RQ-A3 (Controlled Empirical ROTI/PDOP Guard Efficacy):** Because Phase 14E observed **`0` empirical ROTI/PDOP guard trigger events** across all `56` runs, under controlled disturbed-ionosphere epochs (high equatorial ROTI `> 0.5 TECU/min`) and degraded-geometry masks (elevated PDOP), do the `FalseFixGuard` ROTI/PDOP gates actively reject hazardous raw `Q=1` epochs without excessive false rejection of valid fixes?
  - *H-A3:* On disturbed or geometry-degraded real archived epochs, the ROTI/PDOP gates exhibit non-zero empirical trigger counts (`> 0`) and measurably reduce pre-guard false-fix exposure while keeping post-guard escapes at `0`.

### Track B Research Questions (Live CORS & Physical Rover — BLOCKED)

- **RQ-B1 (Hardware Rover Interoperability):** When NLGCP-generated multi-GNSS RTCM streams are delivered over TLS-authenticated NTRIP to a commercial physical multi-GNSS rover on a surveyed pillar, what are empirical TTFF, RTCM message acceptance rate, horizontal/vertical RMS, expected-epoch FIX availability, and false-fix rate compared with Direct CORS corrections?
- **RQ-B2 (Authentic WAN Latency & Outage Resilience):** Under real Nigerian WAN/cellular network conditions, how do end-to-end latency (`p50/p95/p99`), jitter, packet drops, and age-of-correction affect real-time kinematic positioning accuracy and reconnection recovery?

---

## 3. Experimental Variables & Factor Matrix

### Independent Variables (Factors)

| Factor | Track A Levels | Track B Levels *(BLOCKED)* |
|---|---|---|
| **Correction Path** | `Direct RINEX` vs `RTCM-Mediated` (`LocalNtripCaster` -> `LocalNtripClient`/`str2str` -> `convbin`) | `Direct Live CORS` vs `NLGCP-Generated RTCM via TLS NTRIP` |
| **Processing Engine** | Pinned `RTKLIB v2.4.2-p13` (baseline) vs Secondary Modern RTKLIB (`ADR-013` candidate) | Live `rtkrcv` (current GPS week) + Commercial Rover Firmware (e.g., ZED-F9P) |
| **Constellation Set** | `G`, `G+R`, `G+E`, `G+R+E` *(+ `G+R+E+C` if verified in RINEX 3.04)* | `G`, `G+R`, `G+E`, `G+R+E(+C)` |
| **Positioning Mode** | `Static` (`pos1-posmode=static`), `Kinematic` (`pos1-posmode=kinematic`) | `Static` (surveyed pillar) + `Dynamic/Kinematic` (controlled trajectory) |
| **Ionosphere / AR Policy** | `standard_brdc_saas` vs `est-stec` (`pos2-slipthres=0.05`); Full LAMBDA vs PAR (`ADR-013`); `gloarmode=off` vs `1230`-backed AR *(only with authentic RINEX 3.04 biases)* | Rover native RTK engine + `rtkrcv` real-time `est-stec`/PAR |
| **Baseline Class** | Existing `105.6 km`, `235.6 km`, `487.6 km` + Gate-2 `<50 km` Nigerian RINEX 3.04 | Live surveyed Nigerian CORS-to-rover baseline (`<50 km` target) |
| **Disturbance / Stress Regime** | Nominal full-24h vs Disturbed-ROTI nocturnal windows & controlled elevation-mask / geometry stress | Nominal WAN vs controlled cellular outage / reconnect injection |

### Dependent Variables (Mandatory Metrics)

1. **Positioning Accuracy (Relative to Independent PRIDE PPP-AR `IGS20` / `IGS08` Truth):**
   - Horizontal RMS (`H_RMS`, m), Vertical RMS (`V_RMS`, m), 3D RMS (`3D_RMS`, m), `p95` Horizontal & 3D error, Max 3D error.
   - Reported separately for: (a) all solved epochs, (b) raw `Q=1` epochs, and (c) **`FalseFixGuard`-accepted FIX epochs**.
   - Direct-vs-RTCM matched-epoch delta RMS (`H_diff_RMS`, `V_diff_RMS`, `3D_diff_RMS`).
2. **Ambiguity Resolution & Safety Accounting:**
   - **Expected-Epoch FIX Availability (%):** Strictly `guard_accepted_FIX_epochs / expected_epochs × 100` (e.g., `/ 2,880` for 24h `30 s` sessions) — never inflated by dividing only by solved epochs.
   - **Raw `Q=1` Count, Guard-Rejected Count, Guard-Accepted Count, and False-Fix Escape Rate:** Using the blind `FalseFixGuard` threshold (`3D error > 0.15 m` audit check against truth, strictly post-hoc and never fed into guard logic). Every `standard_brdc_saas` rejection total MUST be programmatically summed (avoiding prose transcription errors like Phase 14E's `174` vs reconciled `184`).
   - **Per-Gate Trigger Attribution:** Separate counters for `ratio_gate`, `continuity_gate`, `roti_gate`, and `pdop_gate` rejections to verify empirical ROTI/PDOP triggering (`RQ-A3`).
   - **Time-to-First-Fix (TTFF)** and post-outage re-convergence time (`s`).
3. **RTCM Protocol & Streaming Integrity:**
   - Frame counts by message type (`1006`, `1020`, `1074`, `1084`, `1094`, and `1124`/`1230` only where authentic), CRC-24Q pass rate (`100.0%` required), clean-room B-07 `spec_decoder.py` verification, and byte-exact stream completeness (%).
   - Satellite PRN survival table (input RINEX -> encoded RTCM -> decoded `convbin` -> solver-used) explicitly auditing `E31/E33/E34/E36`.
4. **Latency & Timing Provenance (Strictly Separated):**
   - **Track A Localhost Latency (`127.0.0.1`):** Reported strictly as `loopback_latency_ms` (`p50/p95/p99/max`), with `wan_latency_ms = "NOT_MEASURED_LOOPBACK_ONLY"`. Persisted raw capture files required for short, medium, and `str2str` server-push sessions (closing Phase 14E `EV-09` and `EV-11` partial-persistence notes).
   - **Track B WAN Latency (`BLOCKED`):** End-to-end network RTT, one-way/age-of-correction (`s`), jitter (`ms`), packet loss (%), and TLS handshake / reconnect recovery duration (`s`).
   - **Solver Runtime Provenance Fix:** Every solver run MUST record `reused_from_prior_run: bool`, `source_wall_s: float`, and `fresh_run_wall_s: float | null` (eliminating the Phase 14E `wall_s=0.0` `--resume-run-dir` ambiguity).

---

## 4. Statistical Treatment & Validity Controls

1. **Temporal Autocorrelation Handling:** GNSS epoch errors at `1 Hz`–`30 s` are strongly autocorrelated (multipath, ionosphere, Kalman state persistence). Uncertainty intervals for RMS and FIX availability comparisons MUST use **stationary/moving block bootstrap** (e.g., 15–30 minute blocks across 24-hour sessions, fixed PRNG seed) rather than naive i.i.d. standard errors.
2. **Paired Matched-Epoch Comparisons:** Direct vs RTCM and `v2.4.2-p13` vs Modern RTKLIB comparisons MUST compute deltas strictly over **matched UTC epochs** alongside explicit reporting of epoch-count differences.
3. **Stratification:** Stratify accuracy and guard triggers by local equatorial solar time (daytime vs post-sunset equatorial plasma-bubble window `19:00–02:00 LT`), ROTI regime (`<= 0.5` vs `> 0.5 TECU/min`), and PDOP quartiles.
4. **Blinded Guard Integrity:** `FalseFixGuard` parameters MUST be locked prior to running any evaluation dataset; post-hoc threshold tuning against ground-truth coordinates is strictly prohibited.
5. **Reproducibility Packaging:** Every experimental run writes an immutable run directory containing: raw input SHA-256 manifest, engine binary SHA-256 digests (`engine_provenance`), exact `.conf` files, raw `.rtcm3` captures, `.pos` outputs, structured JSON summary, and Git commit SHA.

---

## 5. Principal Threats to Validity & Planned Mitigations

| Threat to Validity | Scope | Mitigation in Protocol |
|---|---|---|
| **Silent solver-baseline drift** between `v2.4.2-p13` and modern RTKLIB | Track A | Mandatory parallel dual-engine execution (`ADR-013`) + exact Phase 14D `2024 EKAK->PHRI` regression parity check |
| **Overstating loopback streaming as WAN performance** | Track A | Hard schema separation (`loopback_latency_ms` vs `wan_latency_ms = "NOT_MEASURED_LOOPBACK_ONLY"`) |
| **Overfitting `FalseFixGuard` / PAR thresholds** | Track A & B | Pre-registered thresholds locked before execution; blind post-hoc false-fix audit (`> 0.15 m`) |
| **Denominator inflation of FIX availability** | Track A & B | Mandatory `expected_epochs` denominator audited programmatically on every run |
| **Resume-cache timing distortion (`wall_s=0.0`)** | Track A | Explicit `reused_from_prior_run` + `source_wall_s` provenance fields; timing benchmarks require fresh uncached runs |
| **Receiver/antenna heterogeneity & uncalibrated GLONASS IFBs** | Track A & B | Explicit `REC # / TYPE` & `ANT # / TYPE` metadata table; RTCM `1230` strictly fail-closed unless calibrated headers exist |
| **Equatorial single-day sampling bias** | Track A & B | Multi-day archive sampling where available + explicit Kp/Dst/F10.7 space-weather reporting |
