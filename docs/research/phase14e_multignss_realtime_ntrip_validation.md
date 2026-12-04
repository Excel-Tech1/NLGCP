# NLGCP Phase 14E — Multi-GNSS Integration and Real-Time NTRIP Streaming Validation Report

**Development Branch:** `phase14/multignss-realtime-ntrip-validation`  
**Verified Origin Commit:** `27fb3b787745efeec75c7d3140edf7da7f72be44` (`phase14d/scientific-closure-audit` HEAD)  
**Validation Date:** 2026-12-04  
**Validation Engine:** `services/correction-service/src/nlgcp_correction_service/phase14e_validation.py` (`phase14e-multignss-realtime-v1.0`)  
**CLI Runner:** `scripts/run_phase14e_multignss_realtime_validation.py`  
**Empirical Artifact Bundle:** `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/phase14e_validation_summary.json` (`run_id = phase14e-20261204T054439Z-ad9d64`)  
**Operational Approval:** `FORBIDDEN` (`operational_approved = false`, `live_cors = false`, `127.0.0.1` loopback only)  
**Physical Receiver Validation:** `NOT_PERFORMED` (`BLOCKED_HARDWARE_ACCESS`)  
**Live External CORS Access:** `NOT_PERFORMED` (`BLOCKED_EXTERNAL_ACCESS`)

---

## Validation Maturity Taxonomy

To prevent conflation of software execution, loopback transport, historical replay, and field readiness, every capability in this report is classified under seven explicit tiers:

| Maturity Tier | Meaning in Phase 14E | Achieved in Phase 14E? |
|---|---|---|
| **Implemented** | Code written, typed (strict `mypy`), linted (Ruff), and integrated on isolated branch | Yes (`1005/1006`, `1020`, `1074`, `1084`, `1094`, `1230` optional; streaming/`str2str`/`rtkrcv`; ROTI/DOP; `/api/v1/validation/phase14e/status`) |
| **Unit-tested** | Verified with deterministic, boundary, negative, and security tests using labelled synthetic fixtures (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`) | Yes (`945 passed, 0 skipped, 0 failed` across full `RTKLIB_SOURCE` suite) |
| **Independently decoded** | Cross-decoded with clean-room `spec_decoder.py` + unmodified `RTKLIB v2.4.2-p13 convbin` (and Phase 9 CRC-24Q framing) | Yes (`5,784/5,784` 2011 frames and `8,662/8,662` 2024 frames, `0` CRC failures) |
| **Transport-validated** | Streamed byte-exact over local `127.0.0.1` TCP/NTRIP (`LocalNtripCaster`, `LocalNtripClient`, `str2str`, `rtkrcv`) | Yes (`100.0%` byte-exact across short/medium/full sessions, `str2str` pull/push/reconnect, `rtkrcv` live connect/shutdown; **loopback only, NOT WAN**) |
| **Archived-data validated** | Evaluated on authentic verified Nigerian NIGNET archives (`2011-12-05 IGS08`, `2024-01-26 IGS20`) against independent PRIDE PPP-AR truth | Yes (`56` full-24h `rnx2rtkp` runs across 3 Nigerian baselines: `105.6 km`, `235.6 km`, `487.6 km`) |
| **Real-time replay validated** | Paced controlled historical replay with monotonic latency & continuity profiling on `127.0.0.1` | Yes (controlled historical replay only — **NOT live CORS**) |
| **Physically validated** | Over-the-air live GNSS receivers, live Nigerian CORS casters, and commercial rover hardware | **NO — `BLOCKED_EXTERNAL_ACCESS` / `BLOCKED_HARDWARE_ACCESS`** |

---

## 1. Executive Summary

Phase 14E extended NLGCP's single-base correction generation and local streaming pipeline from GPS-only (`1005` + `1074`) to multi-constellation **GPS + GLONASS + Galileo** RTCM 3.2 (`1005`/`1006`, `1020`, `1074`, `1084`, `1094`, plus fail-closed optional `1230`), integrated unmodified `RTKLIB v2.4.2-p13` **`str2str`** and **`rtkrcv`** on strictly local loopback (`127.0.0.1`), corrected the `FalseFixGuard` FIX availability denominator to `guard_accepted_FIX_epochs / expected_epochs × 100`, implemented non-fabricated **ROTI** and **DOP** monitoring, and executed **`56` full-24-hour (`2,880`-epoch) empirical positioning runs** across three verified Nigerian baselines (`105.553 km`, `235.623 km`, `487.636 km`).

Key observed results:

1. **Authentic Multi-GNSS RTCM 3.2 Generation & Independent Reconstruction (`Independently decoded`, `Archived-data validated`):**
   - `2011-12-05 IGS08` (`ABUZ`): `5,784` frames (`958,450 B`: `1×1006` at exact `0.1710 m`, `23×1020` authentic GLONASS FCNs, `2,880×1074`, `2,880×1084`; `0` CRC failures). Reconstructed `2,880/2,880` RINEX 3.02 epochs with pseudorange RMS `5.168 mm` (`G`) / `5.166 mm` (`R`) and carrier-phase fractional RMS `0.1693 mm` (`G`) / `0.1676 mm` (`R`).
   - `2024-01-26 IGS20` (`EKAK00NGA`): `8,662` frames (`1,214,247 B`: `1×1006` at exact `0.1710 m`, `21×1020`, `2,880×1074`, `2,880×1084`, `2,880×1094` Galileo E1 `1C`/E5a `5Q`; `0` CRC failures). Reconstructed `2,880/2,880` epochs with pseudorange RMS `5.157–5.181 mm` and carrier-phase RMS `0.1679–0.1726 mm` across all three constellations.
   - RTCM `1230` (GLONASS code-phase biases) was unit/spec-decoder validated on labelled synthetic fixtures and **honestly omitted** from authentic historical streams (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`) because RINEX 2.11 observation files do not carry calibrated GLONASS code-phase biases.
2. **Real-Time Loopback NTRIP, `str2str`, and `rtkrcv` (`Transport-validated`, `Real-time replay validated`):**
   - Controlled historical replay passed all pre-defined local loopback acceptance criteria (`>=99.5%` epoch completeness, `0` CRC/duplicate/out-of-order errors, `p95 <= 500 ms`, `0` orphan processes) across short (`30 ep`, `95/95` frames, `p95 = 13.101 ms`), medium (`120 ep`, `366/366` frames, `p95 = 8.063 ms`), and all three full-24-hour sessions (`5,784/5,784` frames `p95 = 4.519 ms`; `8,662/8,662` frames `p95 = 3.972 ms` and `3.723 ms`; `100.0%` byte-exact).
   - Unmodified pinned `RTKLIB str2str` (`fe60cfeed9c5…`) passed loopback NTRIP client pull (`11,451/11,451 B` RTCM byte-exact), NTRIP server push (`95/95` frames byte-exact), forced caster outage + automatic reconnection (`891 B` recovered), credential redaction, and zero-orphan cleanup.
   - Isolated `RTKLIB rtkrcv` (`2b1f2e52a856…`) connected simultaneously to loopback NTRIP base (`95` frames, `rspntrip_c: response ok`) and TCP rover (`6,978 B`), emitted `15` epochs (`2` FLOAT + `13` SINGLE), removed ephemeral credential configs, and exited with zero orphans. Forensically documented unmodified `RTKLIB v2.4.2-p13` `adjweek()` CPU wall-clock stamping (`rtcm3.c:117`) on live TCP/NTRIP streams.
3. **Multi-GNSS Positioning, Upstream RTKLIB Forensic Finding, and `FalseFixGuard` (`Archived-data validated`):**
   - **Exact Phase 14D Regression Parity (`2024 EKAK00NGA -> PHRI00NGA`, `105.553 km`, `G`):** Static `est-stec` `0.0259 m` Direct vs `0.0265 m` RTCM (`2.52 mm` H diff RMS, `36.979%` guard FIX, `0` escapes); Kinematic `0.0833 m` vs `0.0828 m` (`5.31 mm` H diff RMS, `30.069%` guard FIX, `0` escapes). Adding GLONASS (`G+R`) reduced static RTCM H RMS to `0.0232 m` (`37.083%` guard FIX) and cut `standard_brdc_saas` kinematic RTCM H RMS from `1.5295 m` to `1.1142 m`.
   - **2011 `ABUZ -> OSGF` (`235.623 km`, `G` vs `G+R`):** Adding GLONASS (`1020+1084`) lifted `est-stec` guard-validated FIX availability (using the corrected `expected_epochs = 2,880` denominator) from `58.056%` to **`63.021%`** (static, `+4.97 pp`) and `52.465%` to **`61.944%`** (kinematic, `+9.48 pp`, cutting kinematic 3D RMS by **`-56.5%`**, `0.2518 -> 0.1096 m`, with `0` false-fix escapes).
   - **2024 `EKAK00NGA -> ABFC00NGA` (`487.636 km`, `G` vs `G+E` vs `G+R+E`):** Uncovered and documented a real upstream C buffer-overflow bug in unmodified `RTKLIB v2.4.2-p13` (`src/rinex.c:730` + `rtklib.h:486-487`), where RINEX 2.11 Galileo `L6` (`frq=4 -> p=3`) writes `obs->L[3]` directly into `obs->P[0]` (E1 pseudorange), causing `10,595 km` SPP divergence. Stripping band-6/7/8 columns into a derived staged RINEX 2.11 copy (leaving raw archives and pinned `rnx2rtkp` completely untouched) and using `l1+l2+l5` for Galileo E1/E5a unlocked `100.0%` (`2,880/2,880`) availability and cut `est-stec` kinematic RTCM H RMS from **`0.3939 m` (`G`) -> `0.0893 m` (`G+E`, `-77.3%`) -> `0.0671 m` (`G+R+E`, `-83.0%`)**, while honestly observing lower full-vector LAMBDA FIX availability on this `487.6 km` baseline without Partial AR (`4.06%–6.46%` vs `14.51%–22.19%` for `G`).
   - **Zero False-Fix Escapes:** Across all `56` full-24-hour runs, `FalseFixGuard` recorded **`0` false-fix escapes** while rejecting every `standard_brdc_saas` raw `Q=1` false fix and every low-satellite / low-persistence / high-SD candidate.
4. **ROTI & DOP Monitoring (`Archived-data validated`):** Genuine GPS phase-derived ROTI achieved `99.83%` (`2,875/2,880`) epoch coverage (catching `1.20%–3.30%` disturbed equatorial samples `>0.5 TECU/min`, peak `2.61 TECU/min`). Adding Galileo cut mean PDOP by **`30.5%–32.2%`** (`ABFC00NGA`: `2.325 -> 1.576`; `EKAK00NGA`: `2.137 -> 1.486`) while honestly marking `G+E` DOP `UNAVAILABLE` where Galileo is absent.
5. **Security & Operations Boundaries:** All `7` previously open Phase 15 security findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain explicitly `OPEN`. `OPERATIONAL_APPROVED = FORBIDDEN`.

---

## 2. Phase 14D Scientific Baseline

Phase 14E builds directly upon the verified Phase 14C, Phase 14D, and Phase 14D Scientific Closure Audit baselines, all of which remain completely preserved and unmodified:

| Protected Baseline Branch | Verified Commit Hash | Scientific Status |
|---|---|---|
| `phase14/gnss-processing-integration` (Phase 14C) | `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` | Preserved untouched |
| `phase14/generated-rtcm-positioning-validation` (Phase 14D) | `995087858ef3adec4892e28607987ff10ece8529` | Preserved untouched |
| `phase14d/scientific-closure-audit` (Phase 14D Audit) | `27fb3b787745efeec75c7d3140edf7da7f72be44` | **Origin of Phase 14E branch** |

Phase 14D scientific closure decision: **ACCEPTED WITH DOCUMENTED LIMITATIONS** (`docs/research/phase14d_scientific_closure_audit.md`). Key Phase 14D constraints carried forward verbatim into Phase 14E:

- Primary cycle-slip threshold preserved at **`pos2-slipthres = 0.0500 m`** (never loosened to artificially inflate Direct-vs-RTCM agreement).
- Primary long-baseline processing strategy **`long_baseline_est_stec`** (`est-stec`, `est-ztd`, `pos2-arthres = 5.0`) evaluated alongside **`standard_brdc_saas`** (`brdc`, `saas`, `pos2-arthres = 3.0`).
- Blind **`FalseFixGuard`** (`min_ratio = 5.0`, `min_persistence_epochs = 5`) kept strictly active on all runs, now upgraded with the Phase 14D audit recommendation to divide FIX availability by `expected_epochs` rather than `len(observed_epochs)`.
- Pinned unmodified `RTKLIB v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`): `rnx2rtkp` SHA-256 `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21`, `convbin` SHA-256 `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278`.

---

## 3. Architecture Inventory

Pre-implementation architectural audit verified existing validated modules across the repository to guarantee reuse without duplication:

| Component Category | Existing Validated Module(s) | Phase 14E Reuse / Extension |
|---|---|---|
| RTCM 3.2 bit-level encoders (Phase 11 & B-06) | `research/rtcm_generation/src/nlgcp_rtcm_generation/{messages,encoder,registry,bitstream}.py` | Reused `ReferenceStation1005`, `ReferenceStation1006`, `GlonassEphemeris1020`, `GlonassCodePhaseBias1230`, `Msm4Message` (`1074`/`1084`/`1094`), and `MsmSystem` directly; zero duplicate bit-packers created |
| Clean-room RTCM decoder & RTKLIB `convbin` bridge (B-07) | `research/rtcm_generation/src/nlgcp_rtcm_generation/{spec_decoder,independent_decoder}.py` | Reused `decode_rtcm_stream_independent_spec()` and `decode_with_convbin()` directly |
| RTCM CRC-24Q framing (Phase 9) | `research/rtcm_replay/src/nlgcp_rtcm_replay/framing.py` | Reused `encode_payload_frame()` and `parse_stream()` directly |
| Single-base GPS RTCM pipeline & staging (Phase 14C) | `services/correction-service/src/nlgcp_correction_service/gnss_processing.py` | Preserved `encode_single_base_rinex_to_rtcm()` untouched; reused `DEFAULT_RAW_GNSS_DATASETS`, `VerifiedStationMeta`, `_stage_observation_file`, `_stage_navigation_file`, `load_verified_catalogue_station`, `_assert_safe_output_dir` |
| Positioning validation engine (Phase 14D) | `services/correction-service/src/nlgcp_correction_service/rtcm_positioning_validation.py` | Reused `PositioningStrategy`, `compare_baselines_matched_epochs`, `deliver_rtcm_over_loopback_ntrip`, `epoch_enu_errors`, `validate_pair_scientific_compatibility`; passed `expected_epochs` to `audit_rover_fix_stream` |
| Loopback NTRIP caster & client (Phase 12) | `services/correction-service/src/nlgcp_correction_service/{caster,client,config,mountpoints,publisher,auth}.py` | Reused `LocalNtripCaster`, `LocalNtripClient`, `MountpointRegistry`, `experimental_vrs_mountpoint` strictly on `127.0.0.1` |
| Historical replay runtime (Phase 14B) | `services/correction-service/src/nlgcp_correction_service/historical_replay.py` | Preserved untouched |
| `FalseFixGuard` & Network IAR (B-03 / Fixed-VRS) | `research/vrs_generator/src/nlgcp_vrs/{network_iar,rtcm_bridge}.py` | Added optional `expected_epochs` parameter to `audit_rover_fix_stream()` (backward-compatible) and reused `IntegerArcOffset` |
| Ionosphere ROTI & Broadcast Orbit Geometry (Phase 6) | `research/atmospheric_spatial_model/src/nlgcp_atmospheric_model/{observations,ionosphere_estimation,satellite_geometry}.py` | Reused `read_rinex2_observations`, `estimate_station_ionosphere`, `parse_gps_nav_auto`, `geometry_table`, `broadcast_position`, `elevation_azimuth_deg` |
| RTKLIB tool provenance & solution parser (Phase 3 / B-02) | `research/rover_benchmark/src/nlgcp_rover_benchmark/rtklib_pipeline.py`, `research/single_base_rtk/src/nlgcp_single_base/{coordinates,solution}.py` | Reused `locate_rnx2rtkp`, `rtklib_tool_provenance`, `parse_solution_pos`, `geodetic_to_ecef` |
| Control-plane API & Operations Centre (B-08 / Phase 13–14C) | `apps/api/src/nlgcp_api/v1_router.py`, `apps/web/` | Added strictly read-only, path-free, credential-free `GET /api/v1/validation/phase14e/status` (no unnecessary dashboard built) |
| **New Phase 14E modules** | `services/correction-service/src/nlgcp_correction_service/{multignss_rtcm,realtime_streaming,monitoring_metrics,phase14e_validation}.py`, `scripts/run_phase14e_multignss_realtime_validation.py` | Multi-GNSS encoder/reconstruction auditor, real-time loopback/`str2str`/`rtkrcv` runner, ROTI/DOP monitor, and unified Phase 14E validator |

---

## 4. Dataset Readiness Assessment

Inspection of the registered historical archives (`nlgcp archive verify --verify-nested` exit `0`, `18/18` verified datasets) established the exact multi-GNSS readiness of each candidate Nigerian dataset and station pair:

| Dataset ID | Date & Frame | Station | Receiver / Antenna | `DELTA H` (m) | Observed Constellations & Dual-Freq Completeness | Broadcast Navigation Availability | Known Limitations |
|---|---|---|---|---:|---|---|---|
| `2011-12-05_igs08_raw_nignet` | `2011-12-05` (`IGS08`, B-04 PRIDE PPP-AR `1.4–3.0 mm` 3D rep) | `ABUZ` (Base), `OSGF` (Rover), `CGGT` (`216.3 km` Phase 14D ref) | `TRIMBLE NETR8/NETR9` / `TRM59800.00 NONE` | `0.1710` | **GPS (`G`)**: `29/29` sats dual-freq `1C/2P` (`31,514` obs, `100.0%` ep). **GLONASS (`R`)**: `23/23` slots dual-freq `1C/2P` (`23,475` obs, `100.0%` ep). **Galileo (`E`)**: `0` (absent in 2011). **BeiDou (`C`)**: `0` | `brdc3390.11n.Z` (GPS) + validated `brdc3390.11g.Z` (GLONASS with 23 authentic FCNs) | `RUST` excluded (authentic L2/P2=0% outage). First 16 epochs (`00:00:00–00:07:30`) unsolved in `G+R` due to `brdc3390.11g.Z` ephemeris window (`2,864/2,880` = `99.44%`). No Galileo; no GLONASS 1230 bias calibration |
| `2024-01-26_igs20_raw_nignet` | `2024-01-26` (`IGS20`, Phase 3 PRIDE PPP-AR `<0.6 mm` formal 1-sigma) | `EKAK00NGA` (Base, raw `*.24D.Z`) | `SEPT POLARX5 5.5.0` / `SEPCHOKE_B3E6 SPKE` | `0.1710` | **GPS (`G`)**: `30/30` sats `1C/2P` (`31,046` obs, `100.0%` ep). **GLONASS (`R`)**: `24` observed, **`21` dual-freq `1C/2C`** (`13,604` obs, `100.0%` ep; `R06/R10/R23` L1-only, `10,902` L1-only obs skipped). **Galileo (`E`)**: `23/23` sats `1C/5Q` (`22,471` obs, `100.0%` ep). **BeiDou (`C`)**: `0` | `BRDC00IGS_R_20240260000_01D_MN.rnx.gz` (RINEX 3.04 mixed: GPS, GLONASS with FCNs, Galileo, BeiDou, QZSS, IRNSS, SBAS) | RINEX 2.11 carries 14 obs types (`C1..L8`), triggering `RTKLIB v2.4.2-p13` `rinex.c:730` overflow on `C6/L6/C7/L7/C8/L8` unless band 6/7/8 stripped in derived staged copy. Note: full-file audit supersedes earlier B-06 table that reported `0` GLONASS on `EKAK00NGA` |
| `2024-01-26_igs20_raw_nignet` | `2024-01-26` (`IGS20`) | `ABFC00NGA` (Rover, `487.636 km` from `EKAK00NGA`) | `SEPT POLARX5S 5.5.0` / `TRM59800.00 NONE` | `0.1710` | **GPS (`G`)** + **GLONASS (`R`)** + **Galileo (`E`)** (E1/E5a/E5b/E6/E5ab), `2,880` epochs (`30 s`) | Same 2024 merged RINEX 3.04 BRDC | Ultra-long `487.636 km` baseline (longest verified multi-GNSS pair with simultaneous G+R+E on both ends); same RINEX 2.11 14-obs `C6..L8` characteristic |
| `2024-01-26_igs20_raw_nignet` | `2024-01-26` (`IGS20`) | `PHRI00NGA` (Rover, `105.553 km` from `EKAK00NGA`, Phase 14D regression benchmark) | `TRIMBLE NETR9 5.03` / `TRM59900.00 NONE` | `0.1710` | **GPS (`G`)** + **GLONASS (`R`)**, `2,880` epochs (`30 s`); **`0` Galileo**, `0` BeiDou | Same 2024 merged RINEX 3.04 BRDC | Cannot support Galileo positioning (`PHRI00NGA` tracks GPS + GLONASS only); preserved as exact Phase 14D GPS regression + `G+R` baseline |

### Selected Validation Matrix

1. **Experiment 1 (`2011_abuz_osgf_gr`):** `2011-12-05 IGS08`, `ABUZ -> OSGF` (`235.623 km`), encoding `G+R` (`1006+1020+1074+1084`), comparing `G` vs `G+R`.
2. **Experiment 2 (`2024_ekak_abfc_gre`):** `2024-01-26 IGS20`, `EKAK00NGA -> ABFC00NGA` (`487.636 km`), encoding `G+R+E` (`1006+1020+1074+1084+1094`), comparing `G` vs `G+E` vs `G+R+E`, plus full real-time replay (`short`, `medium`, `full`), `str2str`, and `rtkrcv` loopback suite.
3. **Experiment 3 (`2024_ekak_phri_regression`):** `2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA` (`105.553 km`), encoding `G+R+E`, comparing `G` (exact Phase 14D regression benchmark) vs `G+R`.

---

## 5. Multi-GNSS Implementation

Implemented in `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py` (`phase14e-multignss-rtcm-v1.0`), preserving Phase 14C `encode_single_base_rinex_to_rtcm()` untouched:

| RTCM Message | Purpose | Phase 14E Implementation Status | Supported Signals / Rules |
|---|---|---|---|
| **1005** | Reference station ARP ECEF (no antenna height) | `Archived-data validated` (Phase 14C/D) & `Unit-tested` fallback | Emitted automatically when `use_1006=False` or verified `antenna_delta_h_m` is absent or out of `[0.0, 6.5535] m`; antenna height is **never fabricated** |
| **1006** | Reference station ARP ECEF + antenna height (`0.0001 m` LSB) | `Independently decoded` & `Archived-data validated` | Emitted when `use_1006=True` and verified finite `antenna_delta_h_m` is present (`0.1710 m` exact for both 2011 `ABUZ` and 2024 `EKAK00NGA`); sets `gps/glonass/galileo_indicator` flags strictly from actually encoded constellations |
| **1074** | GPS MSM4 observations | `Independently decoded` & `Archived-data validated` | GPS PRN `1..32`; dual-frequency L1 C/A (`1C`, sig ID `2`) + L2 P(Y)/C (`2P`, sig ID `9`); integer-cycle arc alignment (`IntegerArcOffset`) |
| **1084** | GLONASS MSM4 observations | `Independently decoded` & `Archived-data validated` | GLONASS slots `1..24`; exact FDMA wavelengths $\lambda_{1,k}=c/(1602+0.5625k\text{ MHz})$, $\lambda_{2,k}=c/(1246+0.4375k\text{ MHz})$ for $k\in[-7,+6]$; date-accurate GPS-UTC leap seconds (`15 s` in 2011, `18 s` in 2024) for GLONASS UTC+3 `DOW(3b)|TOD_ms(27b)` epoch; `1C` (sig ID `2`) + `2P` (sig ID `9`, 2011) or `2C` (sig ID `8`, 2024). **Fail-closed:** skips any slot lacking authentic FCN |
| **1094** | Galileo MSM4 observations | `Independently decoded` & `Archived-data validated` | Galileo PRN `1..36`; E1 (`1C`, sig ID `2`) + E5a (`5Q`, sig ID `23`, default) or E5b (`7Q`, sig ID `15`, unit-tested); exact E1/E5a/E5b wavelengths and GST/GPST millisecond-of-week epoch |
| **1020** | GLONASS broadcast ephemeris (FCN transport) | `Independently decoded` & `Archived-data validated` | Parsed read-only from authentic RINEX 2.11 `.11g.Z` or RINEX 3.04 `.rnx.gz` via `parse_glonass_ephemerides_from_rinex()`, carrying exact FCN (`-7..+6`) so unmodified `convbin` reconstructs GLONASS carrier phase without external FCN hacks |
| **1230** | GLONASS L1/L2 code-phase biases | `Implemented`, `Unit-tested`, `Independently decoded` (synthetic only) | Emitted **strictly** when caller supplies a validated `GlonassCodePhaseBias1230` object; omitted (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`) on authentic RINEX 2.11 historical runs |

Multi-message epoch synchronization (`DF393` `multiple_message` flag) is set strictly to `1` on all preceding constellation MSM4 frames within an epoch (`1074`, `1084`) and `0` on the final constellation frame (`1084` for `G+R`, `1094` for `G+R+E`).

---

## 6. RTCM Message Validation

All generated streams passed three independent verification layers: (1) Phase 9 RTCM 3.x framing + CRC-24Q (`parse_stream`), (2) B-07 clean-room bit-level specification decoder (`decode_rtcm_stream_independent_spec`), and (3) unmodified `RTKLIB v2.4.2-p13 convbin` (`b575f81e…`) RINEX 3.02 decoding:

| Experiment | Total Frames | Stream Size & SHA-256 | Message Histogram | Phase 9 CRC Fails | Clean-Room Spec Decoder | Decoded ARP Error (mm) | Decoded `1006` Height / Err (m) | Decoded `1020` FCNs | `convbin` RINEX 3.02 Epochs |
|---|---:|---|---|---:|---|---:|---|---:|---:|
| `2011_abuz_osgf_gr` (`ABUZ`) | `5,784` | `958,450 B` (`f30cb4c7…`) | `1006:1`, `1020:23`, `1074:2880`, `1084:2880` | `0` | `5,784 / 5,784` (`PASS`) | `0.047` | `0.1710` / `0.0000` | `23` | `2,880 / 2,880` |
| `2024_ekak_abfc_gre` (`EKAK00NGA`) | `8,662` | `1,214,247 B` (`174dd006…`) | `1006:1`, `1020:21`, `1074:2880`, `1084:2880`, `1094:2880` | `0` | `8,662 / 8,662` (`PASS`) | `0.062` | `0.1710` / `0.0000` | `21` | `2,880 / 2,880` |
| `2024_ekak_phri_regression` (`EKAK00NGA`) | `8,662` | `1,214,247 B` (`174dd006…`) | `1006:1`, `1020:21`, `1074:2880`, `1084:2880`, `1094:2880` | `0` | `8,662 / 8,662` (`PASS`) | `0.062` | `0.1710` / `0.0000` | `21` | `2,880 / 2,880` |

### Field Resolutions and Quantization Behaviour

- **RTCM `1005`/`1006` ARP ECEF:** `0.0001 m` (`0.1 mm`) per axis -> observed 3D ARP quantization error `0.047 mm` (`ABUZ`) and `0.062 mm` (`EKAK00NGA`). Antenna height (`DF028`): `0.0001 m` LSB -> `0.0000 m` error on `0.1710 m`.
- **RTCM MSM4 (`1074`/`1084`/`1094`) Pseudorange (`DF400`):** $2^{-24}$ ms light-time $\approx 17.87\text{ mm}$ LSB (half-LSB `8.93 mm`, uniform RMS $\approx 5.16\text{ mm}$).
- **RTCM MSM4 (`1074`/`1084`/`1094`) Fine Phase Range (`DF401`):** $2^{-29}$ ms light-time $\approx 0.5584\text{ mm}$ LSB (plus `convbin` RINEX 3.02 `0.001 cyc` rounding $\approx 0.19\text{–}0.25\text{ mm}$), yielding observed RMS `0.168–0.173 mm` and max `0.241–0.255 mm`.
- **Phase 14D `G04` Cycle-Slip Threshold Sensitivity Preserved:** `pos2-slipthres` remains `0.0500 m`. As shown in Section 13, Experiment 3 (`2024_ekak_phri_regression` `G` `standard_brdc_saas`) reproduces the exact Phase 14D `0.32301 m` static / `0.83017 m` kinematic knife-edge threshold-crossing divergence, confirming zero silent parameter tampering.

---

## 7. Observation Reconstruction Results

Reconstructed `convbin` RINEX 3.02 base observations (decoded strictly from NTRIP-received bytes) were compared epoch-by-epoch and satellite-by-satellite against the original raw RINEX observations:

| Dataset / Station | Const. | Expected Sats | Encoded Sats | Spec-Decoded Sats | `convbin` Reconstructed Sats | Missing / Dropped Sats & Root Cause | Encoded / Rejected Obs | Valid Epochs | Supported Signals | PR Samples / RMS / Max (m) | Carrier-Phase Samples / RMS / Max (mm) |
|---|---|---:|---:|---:|---:|---|---:|---:|---|---|---|
| `2011-12-05` `ABUZ` | **G** | `29` | `29` | `29` | `29` | None | `31,514` / `416` (incomplete dual-freq) | `2,880` (`100%`) | `1C`, `2P` | `62,957` / `0.005168` / `0.009000` | `63,028` / `0.1693` / `0.2442` |
| `2011-12-05` `ABUZ` | **R** | `23` | `23` | `23` | `23` | None | `23,475` / `61` (incomplete dual-freq) | `2,880` (`100%`) | `1C`, `2P` | `46,950` / `0.005166` / `0.009000` | `46,950` / `0.1676` / `0.2412` |
| `2024-01-26` `EKAK00NGA` | **G** | `30` | `30` | `30` | `30` | None | `31,046` / `2,302` (incomplete dual-freq) | `2,880` (`100%`) | `1C`, `2P` | `62,092` / `0.005180` / `0.009000` | `62,092` / `0.1697` / `0.2442` |
| `2024-01-26` `EKAK00NGA` | **R** | `24` | `21` | `21` | `21` | `R06, R10, R23` (L1-only in raw `EKAK0260.24O`; zero L2/C2) | `13,604` / `10,902` (L1-only skipped) | `2,880` (`100%`) | `1C`, `2C` | `27,208` / `0.005181` / `0.009000` | `27,208` / `0.1679` / `0.2412` |
| `2024-01-26` `EKAK00NGA` | **E** | `23` | `23` | `23` | `19` | `E31, E33, E34, E36` encoded & spec-decoded, but dropped by `RTKLIB v2.4.2-p13` (`MAXPRNGAL = 30`) | `22,471` / `4,436` (incomplete dual-freq) | `2,880` (`100%`) | `1C`, `5Q` | `36,862` / `0.005157` / `0.009000` | `36,862` / `0.1726` / `0.2548` |

*Note on Doppler & CNR:* MSM4 does not transport Doppler (MSM5/MSM7 would be required); SNR/CNR (`DF403`, `1 dB-Hz` LSB) is reconstructed by `convbin` on 2011 (`S1C`/`S2P`) and omitted from 2024 RINEX 2.11 where Septentrio SNR columns are not separate `S*` obs types. Epoch preservation is `2,880/2,880` (`100.0%`) across all stations and constellations.

---

## 8. NTRIP Streaming Architecture

Implemented in `services/correction-service/src/nlgcp_correction_service/realtime_streaming.py`, reusing Phase 12 `LocalNtripCaster` (`127.0.0.1` loopback), `LocalNtripClient`, and `MountpointRegistry` (`NLGCP_TEST` + `NLGCP_VRS_EXP`):

```text
Verified Raw Historical RINEX (read-only)
  -> Multi-GNSS RTCM 3.2 Encoder (1006 + 1020 + 1074 + 1084 + 1094)
  -> Controlled Loopback Epoch Scheduler (paced 127.0.0.1 replay, NOT live CORS)
  -> LocalNtripCaster (127.0.0.1, NTRIP v2.0/v1, bounded 4,096-frame queue, Basic Auth)
  -> [Path A] LocalNtripClient -> Phase 9 + spec_decoder + convbin -> rnx2rtkp -> FalseFixGuard
  -> [Path B] RTKLIB str2str (NTRIP client pull, NTRIP server push, outage reconnect)
  -> [Path C] RTKLIB rtkrcv (live loopback NTRIP base + TCP rover ingestion & lifecycle)
```

Every streaming response payload and API envelope explicitly tags:
- `stream_source_classification = "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS"`
- `network_boundary = "127.0.0.1_LOOPBACK_ONLY"`
- `live_cors = False`
- `operational_approved = False`

**Backpressure Engineering Finding Resolved During Phase 14E:** An initial unthrottled firehose replay of `8,662` frames (`1.21 MB`) into the bounded `4,096`-frame per-client caster queue caused queue overflow (`65.66%` / `78.65%` delivery). Adding controlled yielding (`yield_every=16`, `18 ms` sleep) kept the strict `4,096`-frame bound intact while achieving `100.0%` (`8,662/8,662`) byte-exact delivery, and Baseline B fails closed if received bytes ever diverge from generated bytes.

---

## 9. `str2str` Integration

Validated using unmodified pinned `RTKLIB v2.4.2-p13 str2str` (`/home/excellence/RTKLIB/app/str2str/gcc/str2str`, SHA-256 `fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8`, `str2str_matches_pinned = True`) on `2024_ekak_abfc_gre` multi-GNSS RTCM (`95` frames = `1×1006 + 4×1020 + 30×1074 + 30×1084 + 30×1094`, `11,451 B`):

| `str2str` Validation Scenario | Observed Result | Timing / Integrity |
|---|---|---|
| **1. NTRIP Client Pull** (`ntrip://user:[REDACTED]@127.0.0.1:<port>/NLGCP_VRS_EXP` -> `file://`) | `PASS` — `11,478 B` captured (`27 B` NTRIP v1 response prefix + **`11,451/11,451 B` exact RTCM**) | `282.3 ms`; `95/95` frames spec-decoded; `0` CRC failures |
| **2. NTRIP Server Push** (`tcpcli://127.0.0.1:<port>` -> `ntrips://:[REDACTED]@127.0.0.1:<port>/NLGCP_TEST` -> `LocalNtripClient`) | `PASS` — **`95/95` frames (`11,451/11,451 B`) byte-exact** received by `LocalNtripClient` | `1,163.0 ms`; `byte_exact_match = True` |
| **3. Caster Outage & Automatic Reconnection** (`str2str -r 500` started while caster offline, then caster launched) | `PASS` — `reconnected_after_outage = True`, `891 B` recovered automatically | Clean `SIGINT` shutdown; `clean_termination = True` |
| **4. Process Lifecycle, Working Directory & Security** | `zero_orphan_processes = True`; `credentials_redacted_in_logs = True`; `cwd = work_dir` (no repo-root trace files) | Zero leaked secrets in captured stderr |

---

## 10. `rtkrcv` Integration

Validated using an isolated build of unmodified `RTKLIB v2.4.2-p13 rtkrcv` (`/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/bin/rtkrcv_build/gcc/rtkrcv`, SHA-256 `2b1f2e52a856538dfbc8b869a23e83808e345fb5e9d12332256e6968f97fe8d0`):

- **Configuration:** `inpstr1 = tcpcli://127.0.0.1:<rover_port>` (`rtcm3`, `6,978 B` rover stream from `ABFC00NGA`), `inpstr2 = ntripcli://[REDACTED]@127.0.0.1:<caster_port>/NLGCP_VRS_EXP` (`rtcm3`, `95` base frames `11,451 B` from `EKAK00NGA`), `pos1-posmode = kinematic`, `pos1-frequency = l1+l2`, `pos1-elmask = 15`, `pos1-navsys = 13` (`G+R+E`), `pos2-slipthres = 0.05`, `ant2-postype = xyz` (exact `EKAK00NGA` IGS20 ARP). Configuration file written `0600` and unconditionally deleted in `finally`.
- **Observed Lifecycle Results:**
  - `base_ntrip_connected = True`, `base_ntrip_response_ok_in_trace = True` (`rspntrip_c: response ok`), `caster_frames_transmitted_to_rtkrcv = 95`.
  - `rover_tcp_connected = True`, `rover_bytes_streamed = 6,978 B`.
  - `solution_epochs_output = 15` (`Q1_fix = 0`, `Q2_float = 2`, `Q5_single = 13`), `rtcm_types_observed_in_trace = ["1094"]`.
  - `clean_shutdown_zero_orphans = True`, `temp_credential_config_cleaned = True`, `credentials_redacted = True`, `elapsed_ms = 3,036.2 ms`.
- **Documented Architectural Finding (`adjweek()` Wall-Clock Constraint):** Unmodified `RTKLIB v2.4.2-p13 rtkrcv` calls `adjweek()` against the host CPU wall clock (`rtcm3.c:117 timeget()`) when decoding live TCP/NTRIP RTCM3 streams, stamping historical 2011/2024 MSM4 TOWs into the current GPS week rather than the archived observation date. Therefore, live `rtkrcv` validates real-time NTRIP/TCP stream ingestion, RTCM3 parsing, process control, and clean shutdown, while scientifically synchronized historical positioning accuracy is evaluated through `convbin -> rnx2rtkp` (with explicit historical reference date).

---

## 11. Stream Continuity Results

Pre-test acceptance criteria for local `127.0.0.1` controlled historical replay (`LOOPBACK_REALTIME_ACCEPTANCE_CRITERIA`):
- `min_epoch_completeness_pct >= 99.5%`
- `max_crc_failures == 0`
- `max_out_of_order_epochs == 0`
- `max_duplicate_epochs == 0`
- `max_p95_end_to_end_local_ms <= 500.0 ms`
- `max_orphan_processes == 0`

*Disclaimer:* These thresholds validate local `127.0.0.1` controlled replay integrity only and are **NOT** claims of internet/WAN or operational real-time performance.

| Session | Pacing | Expected Epochs | Generated / Tx / Rx / Decoded Frames | Decoded Obs Epochs | Missing / Dup / OOO Epochs | Incomplete / CRC Fails | Interruptions / Reconnects | Byte-Exact | Completeness | Criteria Pass |
|---|---|---:|---|---:|---|---|---|---|---:|---|
| `2024_ekak_abfc_gre` **Short** | `10 ms/fr` | `30` | `95 / 95 / 95 / 95` | `30` | `0 / 0 / 0` | `0 / 0` | `0 / 0` | `True` | `100.0%` | **`PASS`** |
| `2024_ekak_abfc_gre` **Medium** | `5 ms/fr` | `120` | `366 / 366 / 366 / 366` | `120` | `0 / 0 / 0` | `0 / 0` | `0 / 0` | `True` | `100.0%` | **`PASS`** |
| `2011_abuz_osgf_gr` **Full 24h** | Controlled yield | `2,880` | `5,784 / 5,784 / 5,784 / 5,784` | `2,880` | `0 / 0 / 0` | `0 / 0` | `0 / 0` | `True` | `100.0%` | **`PASS`** |
| `2024_ekak_abfc_gre` **Full 24h** | Controlled yield | `2,880` | `8,662 / 8,662 / 8,662 / 8,662` | `2,880` | `0 / 0 / 0` | `0 / 0` | `0 / 0` | `True` | `100.0%` | **`PASS`** |
| `2024_ekak_phri_reg` **Full 24h** | Controlled yield | `2,880` | `8,662 / 8,662 / 8,662 / 8,662` | `2,880` | `0 / 0 / 0` | `0 / 0` | `0 / 0` | `True` | `100.0%` | **`PASS`** |

---

## 12. Latency and Throughput Results

All timings were collected with monotonic `time.perf_counter()` clocks, explicitly separating caster publication latency, RTCM decode latency, and combined local loopback pipeline latency. **WAN latency is explicitly `NOT_MEASURED_LOOPBACK_ONLY`.**

| Session | Data Volume | Caster Pub Median / p95 (ms) | RTCM Decode Mean (ms/fr) | E2E Local Mean / p95 / Max (ms) | Session Wall (s) | Loopback Throughput (KB/s) | Epoch Delivery Rate (Hz) | WAN Latency |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `2024` Short (`30 ep`, `10 ms` paced) | `11,451 B` | `0.678` / `1.190` | `1.169` | `12.615` / `13.101` / `13.604` | `1.253` | `11.0` | `23.90` | `NOT_MEASURED_LOOPBACK_ONLY` |
| `2024` Medium (`120 ep`, `5 ms` paced) | `44,994 B` | `0.693` / `1.126` | `1.092` | `7.644` / `8.063` / `8.736` | `2.255` | `20.5` | `53.18` | `NOT_MEASURED_LOOPBACK_ONLY` |
| `2011` Full 24h (`2,880 ep`, `G+R`) | `958,450 B` | `0.492` / `1.290` | `1.367` | `3.939` / `4.519` / `32.367` | `10.895` | `86.9` | `264.35` | `NOT_MEASURED_LOOPBACK_ONLY` |
| `2024` `ABFC` Full 24h (`2,880 ep`, `G+R+E`) | `1,214,247 B` | `0.424` / `1.074` | `1.232` | `3.426` / `3.972` / `24.987` | `14.623` | `82.1` | `196.95` | `NOT_MEASURED_LOOPBACK_ONLY` |
| `2024` `PHRI` Full 24h (`2,880 ep`, `G+R+E`) | `1,214,247 B` | `0.536` / `1.015` | `0.997` | `3.282` / `3.723` / `16.542` | `14.847` | `80.0` | `193.98` | `NOT_MEASURED_LOOPBACK_ONLY` |

*(Exact per-session sub-millisecond breakdowns are preserved in `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/phase14e_validation_summary.json`.)*

---

## 13. Positioning Evaluation

All `56` full-24-hour `rnx2rtkp` runs were evaluated against independent PRIDE PPP-AR station truth (B-04 `IGS08` for 2011; Phase 3 `IGS20` for 2024), preserving `pos2-slipthres = 0.0500 m` and `pos2-gloarmode = off` (GLONASS float-only, GPS/Galileo continuous AR). Static and kinematic results are reported separately.

### Critical Upstream Software Forensic Discovery (`RTKLIB v2.4.2-p13` Galileo RINEX 2.11 Buffer Overflow)

Initial execution of `G+E` and `G+R+E` on raw 14-observable RINEX 2.11 files (`ABFC0260.24O`, `EKAK0260.24O`: `C1 L1 L2 P2 P1 C2 C5 L5 C6 L6 C7 L7 C8 L8`) diverged `pntpos()` to `10,595 km` (`16/2,880` epochs) on **both** Direct RINEX and RTCM-Mediated baselines. Tracing `rnx2rtkp -x 4` and auditing `/home/excellence/RTKLIB/src/rinex.c:730` + `src/rtklib.h:486-487` revealed an upstream C struct overflow in unmodified `RTKLIB v2.4.2-p13`:

- `obsd_t` lays out `double L[NFREQ+NEXOBS]` (`NFREQ=3, NEXOBS=0`) immediately before `double P[NFREQ+NEXOBS]`.
- For RINEX `ver <= 2.11`, `rinex.c:730` assigns `p[i] = ind->frq[i] - 1` without checking `p[i] < NFREQ`.
- Galileo `L6X` (`frq = 4 -> p[i] = 3`) writes `obs->L[3] = val[i]`, directly overwriting `obs->P[0]` (Galileo E1 pseudorange) with `~108,000,000` cycles (`~108,000 km`).

**Clean Scientific Mitigation:** Raw archives and pinned `rnx2rtkp` (`b4a96cd0…`) were kept **100% unmodified**. For Galileo-enabled (`navsys & 8`) cases only, `_stage_rnx211_without_band678()` writes a derived staged RINEX 2.11 copy retaining verbatim bands 1, 2, and 5 (`C1 L1 L2 P2 P1 C2 C5 L5`), and sets `pos1-frequency = l1+l2+l5` (since Galileo `1094` carries E1 `1C` + E5a `5Q` = `L1 + L5`). All `G` and `G+R` cases retain exact Phase 14D `l1+l2` and unmodified staged RINEX 2.11 files.

### Table 13A — Experiment 1: `2011-12-05 IGS08`, `ABUZ -> OSGF` (`235.623 km`, `G` vs `G+R`)

| Const. | Strategy | Mode | Baseline | Solved / Exp (%) | Mean Sats | H RMS (m) | V RMS (m) | 3D RMS (m) | H p95 (m) | Max 3D (m) | Direct vs RTCM Diff H / 3D RMS (m) | Q Agree |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| **G** | `est-stec` | Static | Direct | `2880/2880 (100.0%)` | `7.09` | `0.0436` | `0.0729` | `0.0850` | `0.0303` | `2.4128` | `0.00112` / `0.00223` | `99.79%` |
| **G** | `est-stec` | Static | **RTCM** | `2880/2880 (100.0%)` | `7.09` | **`0.0433`** | `0.0729` | `0.0848` | `0.0290` | `2.4040` | — | — |
| **G** | `est-stec` | Kinematic | Direct | `2880/2880 (100.0%)` | `7.09` | `0.1034` | `0.2306` | `0.2527` | `0.1811` | `3.1810` | `0.00195` / `0.00419` | `99.72%` |
| **G** | `est-stec` | Kinematic | **RTCM** | `2880/2880 (100.0%)` | `7.09` | **`0.1036`** | `0.2295` | `0.2518` | `0.1812` | `3.1585` | — | — |
| **G** | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `7.09` | `0.9642` / `0.9643` | `0.8513` / `0.8512` | `1.2862` / `1.2863` | `2.1395` / `2.1398` | `6.9932` / `6.9976` | `0.00023` / `0.00051` | `100.0%` |
| **G** | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `7.09` | `1.5349` / `1.5357` | `1.6979` / `1.6932` | `2.2888` / `2.2859` | `2.7769` / `2.7792` | `11.1232` / `11.1177` | `0.00792` / `0.01292` | `100.0%` |
| **G+R** | `est-stec` | Static | Direct | `2864/2880 (99.44%)` | `12.02` | `0.0716` | `0.0365` | `0.0803` | `0.0270` | `1.7427` | `0.04787` / `0.05365` | `99.37%` |
| **G+R** | `est-stec` | Static | **RTCM** | `2864/2880 (99.44%)` | `12.02` | **`0.0490`** | `0.0559` | **`0.0744`** | `0.0248` | `1.9785` | — | — |
| **G+R** | `est-stec` | Kinematic | Direct | `2864/2880 (99.44%)` | `12.02` | `0.1218` | `0.0978` | `0.1562` | `0.0750` | `1.7427` | `0.08660` / `0.11246` | `99.13%` |
| **G+R** | `est-stec` | Kinematic | **RTCM** | `2864/2880 (99.44%)` | `12.02` | **`0.0851`** | **`0.0691`** | **`0.1096`** | `0.0481` | `1.9785` | — | — |
| **G+R** | `brdc_saas` | Static | Direct / RTCM | `2864/2880 (99.44%)` | `12.02` | `0.8593` / `0.8612` | `0.3679` / `0.3658` | `0.9348` / `0.9357` | `1.8259` / `1.8324` | `5.5963` / `5.5258` | `0.01115` / `0.01349` | `100.0%` |
| **G+R** | `brdc_saas` | Kinematic | Direct / RTCM | `2864/2880 (99.44%)` | `12.02` | `1.0023` / **`1.0023`** | `0.8940` / `0.8929` | `1.3431` / `1.3423` | `1.8519` / `1.8534` | `5.0292` / `5.0043` | `0.02293` / `0.02600` | `99.97%` |

### Table 13B — Experiment 2: `2024-01-26 IGS20`, `EKAK00NGA -> ABFC00NGA` (`487.636 km`, `G` vs `G+E` vs `G+R+E`)

| Const. (Freq) | Strategy | Mode | Baseline | Solved / Exp (%) | Mean Sats | H RMS (m) | V RMS (m) | 3D RMS (m) | H p95 (m) | Max 3D (m) | Direct vs RTCM Diff H / 3D RMS (m) | Q Agree |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| **G** (`l1+l2`) | `est-stec` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `7.55` / `7.54` | `0.0416` / **`0.0414`** | `0.1054` / `0.1049` | `0.1133` / `0.1128` | `0.0711` / `0.0712` | `1.1095` / `1.1416` | `0.00086` / `0.00247` | `99.90%` |
| **G** (`l1+l2`) | `est-stec` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `7.55` / `7.54` | `0.3334` / `0.3939` | `0.3074` / `0.3007` | `0.4535` / `0.4956` | `0.9474` / `1.1103` | `3.9708` / `4.1258` | `0.07038` / `0.12195` | `99.93%` |
| **G** (`l1+l2`) | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `7.55` / `7.54` | `1.2016` / `1.2019` | `1.8000` / `1.7998` | `2.1642` / `2.1643` | `1.7215` / `1.7214` | `4.6237` / `4.6234` | `0.00161` / `0.00175` | `100.0%` |
| **G** (`l1+l2`) | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `7.55` / `7.54` | `2.3119` / `2.3406` | `3.6716` / `3.5897` | `4.3389` / `4.2854` | `4.1175` / `4.1238` | `22.1722` / `21.9850` | `0.25976` / `0.34745` | `99.97%` |
| **G+E** (`l1+l2+l5`*) | `est-stec` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `12.83` / `12.68` | `0.0520` / **`0.0505`** | `0.1031` / `0.0976` | `0.1154` / `0.1099` | `0.0424` / `0.0505` | `1.1790` / `1.0983` | `0.00898` / `0.01723` | `97.29%` |
| **G+E** (`l1+l2+l5`*) | `est-stec` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `12.83` / `12.68` | `0.1588` / **`0.0893`** | `0.3304` / `0.1781` | `0.3666` / **`0.1992`** | `0.2754` / `0.1471` | `3.7729` / `1.2829` | `0.10392` / `0.30198` | `95.94%` |
| **G+E** (`l1+l2+l5`*) | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `12.83` / `12.68` | `1.2943` / `1.2595` | `1.8278` / `1.7669` | `2.2397` / `2.1699` | `3.0349` / `2.7609` | `5.4187` / `5.4865` | `0.20480` / `0.22644` | `100.0%` |
| **G+E** (`l1+l2+l5`*) | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `12.83` / `12.68` | `2.2824` / `2.2941` | `3.7843` / `3.5038` | `4.4192` / `4.1881` | `4.7035` / `4.7788` | `14.2539` / `13.6969` | `0.26514` / `0.70102` | `100.0%` |
| **G+R+E** (`l1+l2+l5`*) | `est-stec` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `18.07` / `16.70` | `0.0400` / **`0.0421`** | `0.1174` / `0.1132` | `0.1240` / `0.1208` | `0.0425` / `0.0460` | `0.9388` / `0.8738` | `0.00953` / `0.02351` | `98.09%` |
| **G+R+E** (`l1+l2+l5`*) | `est-stec` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `18.07` / `16.70` | `0.0745` / **`0.0671`** | `0.1619` / **`0.1591`** | `0.1782` / **`0.1727`** | `0.1771` / **`0.1428`** | `0.8863` / `0.8738` | `0.01701` / `0.03156` | `96.15%` |
| **G+R+E** (`l1+l2+l5`*) | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `18.07` / `16.70` | `1.3871` / `1.3500` | `1.5003` / `1.6552` | `2.0432` / `2.1360` | `3.2912` / `3.2696` | `6.2803` / `6.0263` | `0.25072` / `0.37382` | `100.0%` |
| **G+R+E** (`l1+l2+l5`*) | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `18.07` / `16.70` | `1.9648` / **`1.9233`** | `3.2037` / `3.8601` | `3.7583` / `4.3127` | `4.0694` / `4.0618` | `9.8994` / `20.5261` | `0.54112` / `1.56720` | `100.0%` |

*\*`rtklib_v242_rnx211_band678_sanitized = True` on derived staged RINEX 2.11 copies to bypass upstream `src/rinex.c:730` overflow; `G+R+E` RTCM tracks `16.70` vs `18.07` mean sats because dual-freq RTCM `1084` omits L1-only GLONASS slots `R06/R10/R23`.*

### Table 13C — Experiment 3: `2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA` (`105.553 km`, Phase 14D Regression & `G+R`)

| Const. | Strategy | Mode | Baseline | Solved / Exp (%) | Mean Sats | H RMS (m) | V RMS (m) | 3D RMS (m) | H p95 (m) | Max 3D (m) | Direct vs RTCM Diff H / 3D RMS (m) | Q Agree |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| **G** | `est-stec` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `8.06` / `8.05` | `0.0259` / `0.0265` | `0.0307` / `0.0302` | `0.0401` / `0.0402` | `0.0388` / `0.0414` | `0.5123` / `0.5183` | `0.00252` / `0.00327` | `99.34%` |
| **G** | `est-stec` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `8.06` / `8.05` | `0.0833` / `0.0828` | `0.2613` / `0.2605` | `0.2743` / `0.2734` | `0.2410` / `0.2390` | `2.9227` / `2.9277` | `0.00531` / `0.00930` | `99.24%` |
| **G** | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `8.06` / `8.05` | `0.9677` / `0.9986` | `0.5838` / `0.6872` | `1.1301` / `1.2121` | `0.8937` / `1.8549` | `6.0502` / `6.0503` | `0.32301` / `0.34392` | `99.90%` |
| **G** | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `8.06` / `8.05` | `1.3075` / `1.5295` | `2.1834` / `2.2142` | `2.5449` / `2.6911` | `2.8687` / `3.9492` | `21.2701` / `21.2627` | `0.83017` / `1.16388` | `99.31%` |
| **G+R** | `est-stec` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `13.47` / `12.18` | `0.0270` / **`0.0232`** | `0.0374` / `0.0347` | `0.0462` / **`0.0417`** | `0.0417` / `0.0423` | `0.7373` / `0.7383` | `0.01248` / `0.01437` | `99.93%` |
| **G+R** | `est-stec` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `13.47` / `12.18` | `0.0912` / `0.1005` | `0.2924` / `0.2890` | `0.3063` / `0.3060` | `0.1712` / `0.1991` | `5.6180` / `5.4637` | `0.03549` / `0.04532` | `99.76%` |
| **G+R** | `brdc_saas` | Static | Direct / RTCM | `2880/2880 (100.0%)` | `13.47` / `12.18` | `0.7729` / **`0.8381`** | `0.4239` / `0.6016` | `0.8815` / `1.0316` | `0.8491` / `1.2563` | `4.2769` / `5.2545` | `0.30676` / `0.37470` | `100.0%` |
| **G+R** | `brdc_saas` | Kinematic | Direct / RTCM | `2880/2880 (100.0%)` | `13.47` / `12.18` | `1.3194` / **`1.1142`** | `1.0337` / `1.3491` | `1.6761` / `1.7497` | `3.5693` / `2.8298` | `10.5946` / `15.1321` | `0.87227` / `1.09746` | `99.97%` |

---

## 14. FIX Availability

Corrected `audit_rover_fix_stream()` in `research/vrs_generator/src/nlgcp_vrs/network_iar.py` and `evaluate_solution_against_truth()` in `rtcm_positioning_validation.py` so FIX availability strictly uses expected session epochs:

$$\text{FIX availability} = \frac{\text{guard\_accepted\_FIX\_epochs}}{\text{expected\_epochs}} \times 100$$

Unit test `test_false_fix_guard_incomplete_session_expected_epochs_denominator` explicitly proves that `40` validated FIX epochs out of `100` expected epochs reports `validated_fix_pct = 40.0%` (while preserving `validated_fix_pct_of_observed = 100.0%` as a separate diagnostic). On empirical `2011_abuz_osgf_gr` `G+R` (`2,864` solved of `2,880` expected epochs), dividing by `2,880` instead of `2,864` prevents a `+0.35 pp` artificial inflation.

### RTCM-Mediated `long_baseline_est_stec` FIX Availability Summary (`expected_epochs = 2,880`)

| Experiment (Baseline) | Const. | Mode | Valid Pos Epochs | FLOAT Epochs | Raw `Q=1` Candidates | Guard-Accepted FIX | Guard-Rejected FIX | False-Fix Escapes | Pos Avail. | **FIX Avail. (`/2880`)** | Guard FIX H RMS (cm) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `2011 ABUZ->OSGF` (`235.6 km`) | **G** | Static | `2,880` | `1,015` | `1,865` | `1,672` | `193` | **`0`** | `100.0%` | `58.056%` | `0.96` |
| `2011 ABUZ->OSGF` (`235.6 km`) | **G+R** | Static | `2,864` | `1,031` | `1,833` | **`1,815`** | `18` | **`0`** | `99.44%` | **`63.021%`** | `0.98` |
| `2011 ABUZ->OSGF` (`235.6 km`) | **G** | Kinematic | `2,880` | `1,172` | `1,708` | `1,511` | `197` | **`0`** | `100.0%` | `52.465%` | `1.51` |
| `2011 ABUZ->OSGF` (`235.6 km`) | **G+R** | Kinematic | `2,864` | `1,062` | `1,802` | **`1,784`** | `18` | **`0`** | `99.44%` | **`61.944%`** | `1.49` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G** | Static | `2,880` | `2,452` | `428` | `418` | `10` | **`0`** | `100.0%` | `14.514%` | `2.11` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G+E** | Static | `2,880` | `2,763` | `117` | `117` | `0` | **`0`** | `100.0%` | `4.062%` | `2.48` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G+R+E** | Static | `2,880` | `2,737` | `143` | `142` | `1` | **`0`** | `100.0%` | `4.931%` | `2.48` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G** | Kinematic | `2,880` | `2,231` | `649` | `639` | `10` | **`0`** | `100.0%` | `22.188%` | `3.58` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G+E** | Kinematic | `2,880` | `2,692` | `188` | `186` | `2` | **`0`** | `100.0%` | `6.458%` | `3.01` |
| `2024 EKAK->ABFC` (`487.6 km`) | **G+R+E** | Kinematic | `2,880` | `2,726` | `154` | `150` | `4` | **`0`** | `100.0%` | `5.208%` | `2.96` |
| `2024 EKAK->PHRI` (`105.6 km`) | **G** | Static | `2,880` | `1,795` | `1,085` | `1,065` | `20` | **`0`** | `100.0%` | `36.979%` | `0.96` |
| `2024 EKAK->PHRI` (`105.6 km`) | **G+R** | Static | `2,880` | `1,795` | `1,085` | **`1,068`** | `17` | **`0`** | `100.0%` | **`37.083%`** | `0.96` |
| `2024 EKAK->PHRI` (`105.6 km`) | **G** | Kinematic | `2,880` | `2,003` | `877` | `866` | `11` | **`0`** | `100.0%` | `30.069%` | `1.40` |
| `2024 EKAK->PHRI` (`105.6 km`) | **G+R** | Kinematic | `2,880` | `2,002` | `878` | `871` | `7` | **`0`** | `100.0%` | `30.243%` | `1.41` |

*All `28` `standard_brdc_saas` runs recorded `0.000%` guard-validated FIX availability (`0` accepted FIX, `0` false-fix escapes).*

---

## 15. `FalseFixGuard` Performance

The blind `FalseFixGuard` (`min_ratio = 5.0`, `min_persistence_epochs = 5`, `min_sats`, `max_roti_tecu_per_min = 0.5`, `max_dop = 4.0`, `ionosphere_corrected` gate on long baselines) remained strictly active on all `56` runs without weakening or bypass:

- **Escape Count:** **`0` false-fix escapes** across every single one of the `56` full-day runs (`100%` of guard-accepted FIX epochs stayed within `<= 0.25 m` H and `<= 0.40 m` 3D; RTCM guard FIX horizontal RMS was `0.96–3.58 cm`).
- **False-Fix Rejection (`standard_brdc_saas`):** Rejected `100%` (`174/174`) of raw `Q=1` false-fix candidates emitted by RTKLIB under uncorrected broadcast ionosphere across all 3 baselines (`uncorrected_long_baseline`, `low_ratio`, `low_sats`, `pos_jump_from_float`).
- **Low-Satellite & Persistence Screening (`est-stec`):** In `2011_abuz_osgf_gr`, GPS-only `est-stec` had `175` static / `168` kinematic `low_sats` guard rejections (`ns < 6`), which dropped to **`0`** under `G+R` (`mean_sats = 12.02`), directly explaining why `G+R` improved guard-validated FIX availability by `+5.0–9.5 pp`!
- **ROTI & DOP Integration:** Genuine per-epoch rover ROTI and PDOP were attached to `FalseFixGuard` on all `56` empirical runs and verified with dedicated unit tests (`test_false_fix_guard_rejects_high_roti_and_poor_dop`).
- **Honest Caveat:** As documented in Phase 14D, `FalseFixGuard` is a blind statistical defense-in-depth screen — it does **not** mathematically guarantee zero incorrect positions under all future field conditions.

---

## 16. ROTI and DOP Monitoring

Implemented in `services/correction-service/src/nlgcp_correction_service/monitoring_metrics.py`, returning explicit `status = "UNAVAILABLE"` whenever broadcast navigation or dual-frequency carrier-phase continuity is missing (zero fabricated placeholder values):

- **ROTI Methodology:** Reuses Phase 6 `estimate_station_ionosphere()` (Melbourne–Wübbena + geometry-free cycle-slip screening, dual-frequency GPS L1/L2 ambiguity-free 30 s ROT, 300 s rolling ROTI, `15°` elevation mask).
- **DOP Methodology:** Computes exact topocentric design matrix $H = [-\cos\text{el}\sin\text{az},\ -\cos\text{el}\cos\text{az},\ -\sin\text{el},\ 1]$ and $Q = (H^T H)^{-1}$ above `15°` elevation for GPS (`G`) and GPS+Galileo (`G+E`, parsed from RINEX 3.04 Galileo Keplerian ephemerides). Explicitly distinguishes geometric availability (`ns >= 4`, non-singular $H^T H$) from positioning solution availability. Standalone GLONASS RK4 orbit propagation for DOP is explicitly noted as not implemented in Phase 14E (`glonass_dop_note`).

| Station (Date) | ROTI Status & Coverage | ROTI Mean / p95 / Max (TECU/min) | Disturbed (`>0.5 TECU/min`) | `G` Geom. Avail. | `G` Mean GDOP / PDOP / HDOP / VDOP | `G+E` Status & Mean GDOP / PDOP / HDOP / VDOP | PDOP Reduction (`G -> G+E`) |
|---|---|---:|---:|---:|---|---|---:|
| `OSGF` (`2011-12-05`) | `AVAILABLE` (`99.83%`, `2,875/2,880`) | `0.0743` / `0.2118` / `2.6146` | `1.20%` (`248`) | `100.0%` | `2.959` / `2.550` / `1.172` / `2.254` | `UNAVAILABLE` (no Galileo in 2011) | N/A |
| `ABUZ` (`2011-12-05`) | `AVAILABLE` (`99.83%`, `2,875/2,880`) | `0.0703` / `0.2463` / `1.6654` | `1.26%` (`277`) | `100.0%` | `2.728` / `2.366` / `1.093` / `2.088` | `UNAVAILABLE` (no Galileo in 2011) | N/A |
| `ABFC00NGA` (`2024-01-26`) | `AVAILABLE` (`99.83%`, `2,875/2,880`) | `0.1018` / `0.4037` / `2.3610` | `3.18%` (`713`) | `100.0%` | `2.675` / `2.325` / `1.059` / `2.059` | **`AVAILABLE`** (`100.0%`): `1.804` / **`1.576`** / `0.730` / `1.394` | **`-32.2%`** |
| `EKAK00NGA` (`2024-01-26`) | `AVAILABLE` (`99.83%`, `2,875/2,880`) | `0.0908` / `0.3315` / `2.2974` | `2.53%` (`591`) | `100.0%` | `2.437` / `2.137` / `1.013` / `1.875` | **`AVAILABLE`** (`100.0%`): `1.687` / **`1.486`** / `0.706` / `1.306` | **`-30.5%`** |
| `PHRI00NGA` (`2024-01-26`) | `AVAILABLE` (`99.83%`, `2,875/2,880`) | `0.0977` / `0.3738` / `1.5989` | `3.30%` (`763`) | `100.0%` | `2.499` / `2.189` / `1.045` / `1.915` | `UNAVAILABLE` (`PHRI00NGA` has `0` Galileo) | N/A |

### Read-Only Operations Centre API Integration

Added strictly read-only `GET /api/v1/validation/phase14e/status` in `apps/api/src/nlgcp_api/v1_router.py` (`POST` returns `405 Method Not Allowed`), projecting only sanitized experiment metadata, constellation/message counts, continuity/streaming pass flags, ROTI/DOP status, and positioning summaries. Verified by API tests (`apps/api/tests/test_v1_api.py`) to expose **zero internal file paths**, **zero credentials**, and explicit `CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS` / `OPERATIONAL_APPROVED = FORBIDDEN` notices.

---

## 17. Security Assessment

### Outstanding Pre-Existing Security Register Items (Unchanged — Explicitly `OPEN`)

All seven outstanding findings carried from Phase 14D (`research/archive/validation/security_findings_register.json`) were reviewed and **remain explicitly `OPEN`** (none silently marked resolved):

| Security ID | Severity | Summary | Phase 14E Status |
|---|---|---|---|
| **SEC-01** | CRITICAL | Plaintext HTTP Basic Auth / NTRIP v1 SOURCE without TLS | **OPEN** (mitigated in lab by strict `127.0.0.1` loopback bind) |
| **SEC-02** | CRITICAL | Static in-memory plaintext credentials; unauthenticated `/api/v1` | **OPEN** (ephemeral per-session lab secrets only; read-only API on `127.0.0.1`) |
| **SEC-06** | HIGH | Compose `POSTGRES_PASSWORD=CHANGE_ME`; unauthenticated NATS/Redis | **OPEN** (local loopback containers only) |
| **SEC-08** | MEDIUM | Unauthenticated NTRIP sourcetable disclosure by default | **OPEN** (loopback only) |
| **SEC-10** | MEDIUM | `services/correction-service` lacks Dockerfile/CI vuln scanning | **OPEN** |
| **SEC-12** | LOW | `fetch_sourcetable()` malformed response error accounting | **OPEN** |
| **SEC-13** | LOW | Stalled subscriber frame drop vs eviction policy | **OPEN** |

### Phase 14E Security & Reliability Controls Verified

- **Zero public services / strict loopback boundary:** All `LocalNtripCaster`, `str2str`, and `rtkrcv` bindings remain strictly on `127.0.0.1` with ephemeral ports and random per-session passwords (`secrets.token_hex`).
- **Credential redaction:** `redact_secrets()` scrubs all NTRIP passwords from `str2str` and `rtkrcv` logs/traces (`credentials_redacted = True`, unit-tested).
- **Safe temporary file handling & cleanup:** Ephemeral `rtkrcv` config files containing loopback credentials are created `0600` and unlinked in `finally` (`temp_credential_config_cleaned = True`). A stray repo-root `str2str.trace` from early prototyping was removed and `cwd=str(work_dir)` enforced on all `str2str` subprocesses.
- **Process timeouts & zero orphans:** All subprocesses enforce explicit timeouts (`2400 s` `rnx2rtkp`, `6 s` `str2str`, `3 s` `rtkrcv`) and `SIGINT -> SIGTERM -> SIGKILL` cleanup (`zero_orphan_processes = True`).
- **Fail-closed stream & auth validation:** Verified corrupt RTCM CRC rejection and unauthorized NTRIP credential `401` rejection (`test_corrupt_rtcm_stream_and_unauthorised_ntrip_rejected`).
- **Operational gate preserved:** `OPERATIONAL_APPROVED = FORBIDDEN`.

---

## 18. Software Test Results

| Verification Check | Command | Result |
|---|---|---|
| Full Python test suite (with `RTKLIB_SOURCE` + `/opt/gLAB`) | `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -q -rs` | **PASS — `945 passed, 0 failed, 0 skipped`** (`284.88 s`), including `16` new Phase 14E tests (`test_phase14e_multignss_realtime.py`) and updated read-only API test (`test_v1_api.py`) |
| Python linting | `.venv/bin/ruff check .` | **PASS — `All checks passed!`** |
| Strict static typing | `.venv/bin/mypy --config-file pyproject.toml` | **PASS — `Success: no issues found in 307 source files`** |
| Frontend ESLint | `npm --prefix apps/web run lint` | **PASS — `0` errors, `0` warnings** |
| Frontend Vitest regression | `npm --prefix apps/web run test` | **PASS — `12` files, `66 / 66` tests passed** |
| Read-only research archive integrity | `.venv/bin/nlgcp archive verify --verify-nested` | **PASS — exit `0`** (`18/18` datasets, `24/24` artifacts, `5/5` tools, `0` mismatches; raw archives immutable) |

*Skipped tests:* **`0` skipped** under `RTKLIB_SOURCE=/home/excellence/RTKLIB`.

---

## 19. Scientific Limitations

1. **Controlled Historical Loopback Replay Only:** All NTRIP, `str2str`, and `rtkrcv` measurements reflect `127.0.0.1` loopback replay of archived 2011/2024 Nigerian RINEX data. WAN jitter, cellular backhaul drops, mobile network NAT, and real-time CORS caster latency are **not measured**.
2. **No Physical Receiver or Live CORS Validation:** Commercial GNSS rover hardware (`BLOCKED_HARDWARE_ACCESS`) and live Nigerian CORS networks (`BLOCKED_EXTERNAL_ACCESS`) were not tested.
3. **RTKLIB `v2.4.2-p13` Upstream Multi-GNSS Constraints:**
   - `MAXPRNGAL = 30` drops modern Galileo PRNs `E31, E33, E34, E36` (`4/23` satellites) during `convbin` and `rnx2rtkp` processing.
   - `src/rinex.c:730` overflows `obs->L[3] -> obs->P[0]` on RINEX 2.11 files carrying band-6/7/8 observables (`C6/L6/C7/L7/C8/L8`), requiring band-1/2/5 derived staging for Galileo RINEX 2.11 inputs.
   - Full-vector LAMBDA without Partial Ambiguity Resolution (PAR) lowers multi-GNSS `G+E`/`G+R+E` FIX availability on ultra-long `487.6 km` equatorial baselines (`4.06%–6.46%`) despite cutting kinematic RMS error by `77%–83%`.
   - `rtkrcv` `adjweek()` wall-clock timestamping prevents historical replay positioning directly inside `rtkrcv` without wall-clock-matched live ephemerides.
   - `rnx2rtkp` does not fix GLONASS FDMA ambiguities (`pos2-gloarmode = off`) because inter-frequency biases (`1230`) are absent in RINEX 2.11 archives and unsupported in `RTKLIB v2.4.2-p13`.
4. **Partial 2024 GLONASS Dual-Frequency Coverage:** `EKAK0260.24O` lacks L2/C2 on `R06, R10, R23` and partially on other slots (`10,902` L1-only observations skipped by dual-freq `1084`), causing `1.29–1.37` fewer tracked satellites in RTCM vs Direct RINEX.
5. **Constellation Availability Gaps:** `2011` lacks Galileo; `2024 PHRI00NGA` lacks Galileo; all inspected Nigerian archives contain `0` BeiDou observations (`1124` remains `DECLARED` only).
6. **Standalone DOP Coverage:** Standalone DOP covers GPS and GPS+Galileo; GLONASS RK4 standalone DOP propagation is not implemented (GLONASS geometry is evaluated inside `rnx2rtkp`).

---

## 20. Outstanding Blockers

1. **External CORS Access (`BLOCKED_EXTERNAL_ACCESS`):** Authorized credentials and network access to live Nigerian CORS networks (e.g., OSGoF NIGNET / commercial partners) are required for real-time Stage B ingestion.
2. **Physical Rover Hardware (`BLOCKED_HARDWARE_ACCESS`):** Physical multi-GNSS rover receivers (u-blox ZED-F9P, Septentrio, Trimble, etc.) are required to validate commercial RTCM interoperability, antenna PCV/ARP `1006` handling, and field RTK accuracy.
3. **Phase 15 Security Controls (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`):** TLS termination, hashed/rotated authentication, per-mountpoint ACLs, authenticated API/NATS/Redis, and containerized security scanning remain hard blockers before any non-loopback deployment.
4. **Modern Multi-GNSS Positioning Engine:** Upgrading or validating a secondary modern RTK engine (e.g., RTKLIB `demo5` / `v2.4.3-b34` with `MAXPRNGAL=36`, RINEX 3/4 native support, RTCM `1230`, and Partial Ambiguity Resolution) is blocked pending explicit ADR approval so pinned `v2.4.2-p13` baselines remain reproducible.

---

## 21. Reproducibility Instructions

From repository root (`/home/excellence/NLGCP`) on branch `phase14/multignss-realtime-ntrip-validation`:

```bash
# 1. Verify read-only research archive integrity
.venv/bin/nlgcp archive verify --verify-nested

# 2. Run full empirical 24h Phase 14E validation suite (outputs isolated under /home/excellence/nlgcp-data/processed/)
RTKLIB_SOURCE=/home/excellence/RTKLIB \
  .venv/bin/python scripts/run_phase14e_multignss_realtime_validation.py

# Optional fast smoke check (30 epochs)
RTKLIB_SOURCE=/home/excellence/RTKLIB \
  .venv/bin/python scripts/run_phase14e_multignss_realtime_validation.py \
  --max-epochs 30 \
  --output-dir /home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/smoke_repro

# 3. Run full regression, lint, strict typing, and frontend suites
.venv/bin/ruff check .
.venv/bin/mypy --config-file pyproject.toml
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -q -rs
npm --prefix apps/web run lint
npm --prefix apps/web run test
```

---

## 22. Phase 14F Recommendations

Subject to explicit user review and approval (do not start automatically):

1. **Modern Multi-GNSS Solver ADR (`RTKLIB demo5` / `v2.4.3-b34` Parallel Benchmark):** Author an ADR to benchmark a modern RTKLIB branch *alongside* pinned `v2.4.2-p13` to resolve `MAXPRNGAL=30` (`E31–E36`), `rinex.c:730` RINEX 2.11 band-6/7/8 overflow, RTCM `1230` consumption, and Partial Ambiguity Resolution (PAR) for multi-GNSS `G+R+E` FIX availability on long equatorial baselines.
2. **MSM5/MSM7 & Shorter-Baseline Multi-GNSS Archive Acquisition:** Acquire a `<50 km` multi-GNSS (`G+R+E+C`) Nigerian RINEX 3.04 baseline with verified IGS20 coordinates so multi-GNSS `G+R+E` FIX availability and BeiDou (`1124`) can be empirically evaluated without `487 km` equatorial ionospheric decorrelation.
3. **Phase 15 Security Hardening Prerequisite:** Address `SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, and `SEC-13` (TLS, hashed auth/ACLs, authenticated control plane) before any controlled non-loopback NTRIP trials.
4. **Live CORS Stage B & Controlled Hardware Bench Test:** Once credentials and a physical ZED-F9P / multi-GNSS receiver become available, execute live `rtkrcv` wall-clock-synchronized trials and commercial receiver RTCM interoperability testing.
