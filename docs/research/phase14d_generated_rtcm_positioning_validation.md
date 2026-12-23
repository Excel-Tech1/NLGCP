# NLGCP Phase 14D — End-to-End Generated RTCM Correction and Positioning Validation Report

**Branch:** `phase14/generated-rtcm-positioning-validation`
**Origin Baseline:** `phase14/gnss-processing-integration` (`5e2f5c45c3993775dca8c42688c061e8ee5c6cd5`)
**Date:** 2026-12-03
**Operational Approval:** `FORBIDDEN` (`operational_approved = false`, `live_cors = false`, `127.0.0.1` loopback only)
**Validation Artifact Bundle:** `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json`

---

## 1. Executive Summary

Phase 14D established an independently verifiable, reproducible, end-to-end validation pathway for freshly generated Phase 14C RTCM 3.2 single-base corrections (`1005` physical reference-station ARP + `1074` GPS MSM4 L1/L2) across two authentic 24-hour Nigerian historical NIGNET baseline pairs:

- **Evaluation A (`2011_cggt_osgf`):** `2011-12-05`, `IGS08`, Base `CGGT` -> Rover `OSGF` (`216.291 km`, `2,880` common 30 s epochs).
- **Evaluation B (`2024_ekak_phri`):** `2024-01-26`, `IGS20`, Base `EKAK00NGA` -> Rover `PHRI00NGA` (`105.553 km`, `2,880` common 30 s epochs, staged read-only from raw Hatanaka `*.24D.Z` archives).

Both station pairs were scientifically verified prior to positioning and executed through the complete pipeline without bypassing NTRIP transport or reusing direct base RINEX in the RTCM-mediated path:

```
Raw Base RINEX -> Phase 14C RTCM 3.2 (1005 + 1074) -> Loopback LocalNtripCaster (127.0.0.1)
  -> Authenticated LocalNtripClient -> Byte-Exact Capture -> Independent 3-Stage Decode
  -> Unmodified RTKLIB convbin RINEX 3.02 Reconstruction -> Pinned RTKLIB v2.4.2-p13 rnx2rtkp
  -> Matched-Epoch ENU Comparison against Independent PRIDE PPP-AR Truth
```

### Separation of Validation Levels

| Validation Layer | Status | Observed Evidence |
|---|---|---|
| **Implemented Software Functionality** | **COMPLETE** | `rtcm_positioning_validation.py` (`phase14d-rtcm-positioning-validation-v1.0`), CLI `scripts/run_phase14d_rtcm_validation.py`, strict `mypy` (`299` files), Ruff clean |
| **Software-Level Unit & Negative Validation** | **PASS** | `924 passed, 0 skipped` full repo `RTKLIB_SOURCE` `pytest` (`906 passed, 18 skipped` sandboxed); `9/9` new Phase 14D unit/negative/reproducibility tests; `66/66` Vitest + ESLint `0` warnings |
| **Loopback NTRIP Transport Validation** | **PASS (Loopback Only)** | `2,881/2,881` frames byte-exact on both pairs (`541,872 B` 2011; `530,190 B` 2024), `0` CRC failures, `0` dropped frames, `0` interruptions (`127.0.0.1` only; NOT WAN/internet performance) |
| **Independent Protocol & Reconstruction Validation** | **PASS** | Phase 9 + clean-room `spec_decoder` (`2,881/2,881`, ARP ECEF error `0.047–0.062 mm`) + unmodified `convbin` (`2,880/2,880` RINEX 3.02 epochs, `100.0%` completeness, dual-freq `C1C/L1C/C2P/L2P`) |
| **Scientific Positioning Validation (Offline Historical)** | **VALIDATED (Single-Base GPS L1/L2)** | Under `long_baseline_est_stec`, RTCM-mediated positioning reproduced direct RINEX within **`0.57–2.52 mm` static** and **`1.52–5.31 mm` kinematic** horizontal RMS across `2,880` epochs (`0` false-fix escapes; `563`–`1,065` guard-validated FIX at `0.96–2.11 cm` H RMS). Under `standard_brdc_saas` (`ionoopt=brdc`), 2011 agreed to **`0.16 mm` static / `2.01 mm` kinematic**, whereas 2024 diverged by **`0.323 m` static / `0.830 m` kinematic** due to `G04` crossing RTKLIB's `0.050 m` GF slip threshold at `01:06:00 UTC` by ~`0.2 mm` MSM4 phase quantization |
| **Live CORS / Physical Commercial Rover / Operational Approval** | **BLOCKED / FORBIDDEN** | Live CORS `BLOCKED_EXTERNAL_ACCESS`; physical rover hardware `BLOCKED_HARDWARE_ACCESS`; `OPERATIONAL_APPROVED = FORBIDDEN` |

---

## 2. Phase 14C Baseline

Phase 14D originates directly from verified Phase 14C HEAD `phase14/gnss-processing-integration` (`5e2f5c45c3993775dca8c42688c061e8ee5c6cd5`), preserving every Phase 14A–14C deliverable and protected branch untouched:

- `phase14/gnss-processing-integration`: `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` (unchanged)
- `phase14/historical-replay-runtime`: `21c1bc9f411eebb020b6cff23967e41e3ca334b5` (unchanged)
- `integration/main-consolidation-pre-phase14`: `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f` (unchanged)
- `main`: `5b5217a0033191134effebe0027d4ee16f70de5f` (unchanged)

Phase 14C delivered `services/correction-service/src/nlgcp_correction_service/gnss_processing.py` (`GnssProcessingManager`, `encode_single_base_rinex_to_rtcm`, `validate_generated_rtcm_stream`), integrating raw historical Nigerian archives with Phase 4 QC, pinned `RTKLIB v2.4.2-p13`, Phase 11 RTCM 3.2 `1005`/`1074` encoders, independent `spec_decoder` + `convbin` validation, `BoundedEventBus`, loopback `LocalNtripCaster`, read-only `GET /api/v1/processing/status`, and Operations Centre `GnssProcessingPanel.tsx`. Phase 14C explicitly stopped short of validating whether rover positioning driven by its freshly generated and NTRIP-delivered RTCM streams preserves scientific positioning accuracy relative to direct RINEX processing and independent reference truth. Phase 14D addresses that exact gap without modifying or weakening Phase 14C.

---

## 3. Phase 14D Objectives

1. Verify scientific suitability (archive integrity, 24-hour epoch overlap, coordinate frame/epoch compatibility, truth uncertainty, baseline geometry, and navigation availability) of the two proposed historical evaluation pairs before running positioning.
2. Audit Phase 14C RTCM 3.2 (`1005` + `1074`) generation to confirm whether physical base-station observations can legitimately support independent rover positioning without relabelling or data leakage.
3. Construct and execute the complete end-to-end pathway: raw base RINEX -> Phase 14C RTCM 3.2 -> loopback `LocalNtripCaster` -> `LocalNtripClient` -> captured received stream -> independent decoding -> `convbin` observation reconstruction -> `rnx2rtkp` rover positioning -> matched-epoch ENU comparison against independent PRIDE PPP-AR reference truth.
4. Compare **Baseline A (Direct RINEX)** against **Baseline B (RTCM-Mediated)** under identical processing configurations (`standard_brdc_saas` and `long_baseline_est_stec`, both `static` and `kinematic`) on exact matched epochs.
5. Quantify loopback NTRIP transport integrity, byte-exactness, message inventories, latencies, and fault behavior.
6. Deliver comprehensive unit, negative, failure-injection, reproducibility, and regression test coverage alongside this 20-section scientific report.

---

## 4. Dataset Descriptions

Both proposed pairs passed pre-flight verification and were confirmed scientifically suitable for single-base GPS L1/L2 relative positioning evaluation:

### Evaluation A — Historical 2011 Dataset (`2011_cggt_osgf`)

- **Dataset ID:** `2011-12-05_igs08_raw_nignet`
- **Observation Date:** `2011-12-05` (DOY `339`), `00:00:00`–`23:59:30` UTC (`30.0 s` interval, `2,880` common epochs, `100.0%` overlap, `0` gaps)
- **Coordinate Reference Frame & Epoch:** `IGS08`, epoch `2011.93149` (B-04 4-day mean, DOY `339–342`, `docs/research/b04_station_coordinate_catalogue.csv` SHA-256 `6fbff92e0709626ae427ef61d64e28bdb2553845cac536f245608dca63bc5451`)
- **3D Baseline Length:** `216.291 km` (`CGGT` -> `OSGF`)
- **Base Station (`CGGT`):**
  - Verified ECEF (`IGS08`): `(6201032.26787, 995277.26572, 1113815.53117) m`
  - Receiver / Antenna: `TRIMBLE NETR8` / `TRM59800.00 NONE` (`DELTA H = 0.171 m`)
  - Reference Truth Source & Uncertainty: B-04 PRIDE PPP-AR `3.2.8` 4-day static **PPP (float)** solution (`IGS Final`); formal 1-sigma XYZ `(0.263, 0.158, 0.072) mm`; 4-day ENU repeatability `(0.756, 0.634, 2.228) mm`; 3D repeatability `2.437 mm` (`27,362` obs).
  - Phase 4 QC: `ACCEPT` (`100.0%` availability, `2,880` ep, obs types `L1 L2 C1 P1 C2 P2 S1 S2`, median `20.0` sats; `cggt3390.11o` SHA-256 `972f9b0db07ccee454afe4bb2d0eb8fc13f2c4a21dbecfac80ba8dee8a5cab9b`).
- **Evaluation Rover Station (`OSGF`):**
  - Verified ECEF (`IGS08`): `(6246471.24804, 820848.75467, 994267.94146) m`
  - Receiver / Antenna: `TRIMBLE NETR9` / `TRM59800.00 NONE` (`DELTA H = 0.171 m`)
  - Reference Truth Source & Uncertainty: B-04 PRIDE PPP-AR `3.2.8` 4-day static **PPP (float)** solution (`IGS Final`); formal 1-sigma XYZ `(0.286, 0.162, 0.075) mm`; 4-day ENU repeatability `(1.083, 0.551, 2.716) mm`; 3D repeatability `2.976 mm` (`25,529` obs).
  - Phase 4 QC: `ACCEPT` (`100.0%` availability, `2,880` ep, obs types `L1 L2 C1 P1 C2 P2 S1 S2`, median `18.0` sats; `osgf3390.11o` SHA-256 `a27ace30c5b866a60d0c282c5cc7ea12dcc5fd96f9106e571f1323f05893bb2b`).
- **Broadcast Navigation:** `brdc3390.11n.Z` (SHA-256 `7698d5ac05a3d1c0efadfd9632fc76dfe4cdd56b03a9d2c9a815f0c75a77875d`, staged `brdc3390.11n` `7bd4a34f…`).

### Evaluation B — Historical 2024 Dataset (`2024_ekak_phri`)

- **Dataset ID:** `2024-01-26_igs20_raw_nignet`
- **Observation Date:** `2024-01-26` (DOY `026`), `00:00:00`–`23:59:30` UTC (`30.0 s` interval, `2,880` common epochs, `100.0%` overlap, `0` gaps)
- **Coordinate Reference Frame & Epoch:** `IGS20`, epoch `2024-01-26T11:59:42Z` (`docs/research/igs20_2024_station_coordinate_catalogue.csv` SHA-256 `7e31d6a617a6f96561e9aea4eefabcb3f7f802e966c0eb479fa344fe42b10f5a`)
- **3D Baseline Length:** `105.553 km` (`EKAK00NGA` -> `PHRI00NGA`)
- **Base Station (`EKAK00NGA`):**
  - Verified ECEF (`IGS20`): `(6296841.32517, 875621.00415, 512343.12428) m`
  - Receiver / Antenna: `SEPT POLARX5` / `SEPCHOKE_B3E6 SPKE` (`DELTA H = 0.171 m`)
  - Reference Truth Source & Uncertainty: Phase 3 PRIDE PPP-AR `3.2.8` daily static **PPP-AR** (`WUM0MGXRAP`, `36` GPS + `23` Galileo fixed ambiguities, `62,223` obs); formal 1-sigma XYZ `(0.311, 0.096, 0.074) mm` (`pos_2024026_ekak` SHA-256 `6d1380ea…`).
  - Phase 4 QC: `ACCEPT` (`100.0%` availability, `2,880` ep, raw Hatanaka `EKAK0260.24D.Z` SHA-256 `66492fc6…` -> staged RINEX 2.11 `EKAK0260.24O` `57e1917a…`, obs types `C1 L1 L2 P2 P1 C2 C5 L5 C6 L6 C7 L7 C8 L8`, median `35.0` multi-GNSS sats; note absence of explicit `S1`/`S2` columns in raw RINEX).
- **Evaluation Rover Station (`PHRI00NGA`):**
  - Verified ECEF (`IGS20`): `(6308877.98392, 772269.10256, 530087.60603) m`
  - Receiver / Antenna: `TRIMBLE NETR9` / `TRM59900.00 NONE` (`DELTA H = 0.171 m`)
  - Reference Truth Source & Uncertainty: Phase 3 PRIDE PPP-AR `3.2.8` daily static **PPP-AR** (`WUM0MGXRAP`, `45` GPS fixed ambiguities, `26,065` obs); formal 1-sigma XYZ `(0.548, 0.161, 0.128) mm` (`pos_2024026_phri` SHA-256 `7f62d246…`).
  - Phase 4 QC: `ACCEPT` (`100.0%` availability, `2,880` ep, raw Hatanaka `PHRI0260.24D.Z` SHA-256 `1cf9b581…` -> staged RINEX 2.11 `PHRI0260.24O` `a2bae005…`, obs types `L1 L2 C1 P1 P2 S1 S2`, median `16.0` sats).
- **Broadcast Navigation:** `BRDC00IGS_R_20240260000_01D_MN.rnx.gz` (SHA-256 `a6418387…`, staged `.rnx` `0adad245…`).

---

## 5. Experimental Design

### Critical Scientific Audit of Phase 14C RTCM Output

Before implementing positioning, `encode_single_base_rinex_to_rtcm()` was audited:
1. **Reference-station representation:** Emits RTCM 3.2 `1005` with `reference_station_indicator=False` (truthfully flagging a physical reference station ARP) quantized to RTCM `0.1 mm` resolution, plus one `1074` GPS MSM4 frame per epoch carrying dual-frequency GPS L1 (`1C`) and L2 (`2P`) pseudorange, integer-cycle-aligned carrier phase, lock-time indicator (`DF402`), and CNR.
2. **Independent rover eligibility:** Both `OSGF` (216.291 km from `CGGT`) and `PHRI00NGA` (105.553 km from `EKAK00NGA`) are physically distinct, independently observed stations with verified same-frame PRIDE PPP-AR reference coordinates (`validate_pair_scientific_compatibility()` programmatically rejects `base == rover`, frame mismatches, unverified coordinates, and `< 1 m` baselines).
3. **Baseline A vs Baseline B symmetry:**
   - **Baseline A (Direct RINEX):** Raw staged base RINEX + raw staged rover RINEX + broadcast nav + verified catalogue base ECEF (`ant2-postype=xyz` + `-r`).
   - **Baseline B (RTCM-Mediated):** `convbin`-reconstructed base RINEX 3.02 (from the actual NTRIP-client-received `.rtcm3` bytes) + raw staged rover RINEX + broadcast nav + **exclusively the RTCM `1005`-decoded ARP ECEF**.
4. **Processing Matrix (16 Full-24h `rnx2rtkp` Runs):**
   - Two RTKLIB `v2.4.2-p13` strategies (`pos1-frequency=l1+l2`, `pos1-navsys=1` GPS-only, `pos1-elmask=15`, `pos1-soltype=forward`, `pos2-armode=continuous`, `pos2-arlockcnt=5`, `pos2-arelmask=20`, `pos2-maxage=30`):
     1. `standard_brdc_saas`: `ionoopt=brdc`, `tropopt=saas`, `arthres=3.0` (standard broadcast ionosphere / Saastamoinen troposphere — matches Phase 3 and B-02 baseline).
     2. `long_baseline_est_stec`: `ionoopt=est-stec`, `tropopt=est-ztd`, `arthres=5.0` (long-baseline slant ionospheric & zenith tropospheric estimation — matches B-03 verified physical-anchor baseline).
   - Two positioning modes: `static` and `kinematic`.
   - Every raw RTKLIB `Q=1` (`FIX`) stream is independently audited by the blind `FalseFixGuard` (`min_ratio=5.0`, `min_persistence_epochs=5`) so raw `Q=1` and guard-validated `FIX` are reported separately without conflation.

---

## 6. Scientific Assumptions

1. **Reference-Frame Alignment:** Within Evaluation A (`IGS08`, epoch `2011.93149`) and within Evaluation B (`IGS20`, epoch `2024-01-26`), base and rover truth coordinates share the exact same IGS frame and epoch; no cross-frame comparison is performed without an explicit transformation.
2. **Coordinate Transformation:** RTKLIB outputs ellipsoidal `(lat, lon, h)` on WGS84 (`out-solformat=llh`, `out-height=ellipsoidal`). Each epoch is converted via `geodetic_to_ecef()` (WGS84 `a=6378137.0 m`, `f=1/298.257223563`) and differenced against `truth_ecef` in ECEF before rotating into local `(East, North, Up)` at `ecef_to_geodetic(truth_ecef)` via `ecef_delta_to_enu()`.
3. **Antenna Height Handling:** Both stations in Evaluation A (`TRM59800.00 NONE`) and both stations in Evaluation B (`SEPCHOKE_B3E6 SPKE` and `TRM59900.00 NONE`) have uniform RINEX header `ANTENNA: DELTA H = 0.1710 m`. Because PRIDE PPP-AR reference coordinates are monument/ARP-referenced consistently across both stations (`base` and `rover` have identical `0.171 m` vertical offset) and `convbin` writes `ANTENNA: DELTA H = 0.0000` into the reconstructed RINEX header, Baseline A and Baseline B both pass explicit ECEF ARP coordinates via `-r` and `ant2-postype=xyz` (matching Phase 3 / B-02 / B-03 convention).
4. **GPS-Only Scope:** Phase 14C encodes RTCM `1074` (GPS MSM4 L1/L2) only. Both Baseline A and Baseline B therefore enforce `pos1-navsys=1` (GPS-only) for apples-to-apples comparability; GLONASS and Galileo observations present in the raw RINEX files are excluded from positioning.
5. **Solution-Type Taxonomy:** Single-point (`Q=5`), differential code (`Q=4`), float ambiguity (`Q=2`), raw RTKLIB fixed ambiguity (`Q=1`), `FalseFixGuard`-validated fixed ambiguity, `PPP` (`Q=6`), and `PPP-AR` (reference truth in 2024) are strictly distinguished and never conflated.
6. **Loopback Transport Boundary:** All NTRIP measurements are executed strictly on `127.0.0.1` loopback and do not represent cellular/WAN latency, jitter, or packet loss.

---

## 7. Architecture and Implementation

Phase 14D reuses existing validated NLGCP modules without duplicating any GNSS, RTCM, NTRIP, or coordinate engine:

- **Validation Engine:** `services/correction-service/src/nlgcp_correction_service/rtcm_positioning_validation.py` (`PHASE14D_VALIDATOR_VERSION = "phase14d-rtcm-positioning-validation-v1.0"`):
  - Reuses `gnss_processing.py` (`DEFAULT_RAW_GNSS_DATASETS`, `load_verified_catalogue_station`, read-only `_stage_observation_file`/`_stage_navigation_file`, `_run_phase4_qc`, `encode_single_base_rinex_to_rtcm`, `_assert_safe_output_dir`).
  - Reuses `LocalNtripCaster` (`caster.py`), `LocalNtripClient` (`client.py`), `experimental_vrs_mountpoint` (`mountpoints.py`).
  - Reuses Phase 9 `parse_stream`, Phase 11 `decode_rtcm_stream_independent_spec`, B-02 `convert_rtcm_to_rinex`/`locate_rnx2rtkp`/`rtklib_tool_provenance`, Phase 3 `geodetic_to_ecef`/`ecef_delta_to_enu`/`parse_solution_pos`, and B-03 `audit_rover_fix_stream` (`FalseFixGuard`).
  - Adds `EvaluationPairSpec`, `ReferenceTruthUncertainty`, `ValidationConfig`, `PositioningStrategy`, `validate_pair_scientific_compatibility`, `deliver_rtcm_over_loopback_ntrip`, `audit_reconstructed_rinex3`, `evaluate_solution_against_truth`, `compare_baselines_matched_epochs`, and `run_phase14d_validation`.
- **Reproducible CLI:** `scripts/run_phase14d_rtcm_validation.py` (registered in `pyproject.toml` mypy targets).
- **Test Suite:** `services/correction-service/tests/test_rtcm_positioning_validation.py` (`9` modular unit, transport, reconstruction, negative, and authentic reproducibility tests).
- **Operations Centre Frontend:** Intentionally NOT expanded (`apps/web` unchanged) per Section 11 guidance (*"Do not expand the frontend unnecessarily"*), avoiding static offline research files being presented as live telemetry or exposing internal paths; full frontend regression checks (`ESLint` + `66/66` Vitest) verified zero impact.

### Pinned Scientific Tool Provenance

- **RTKLIB:** `v2.4.2-p13`, commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`
- **`rnx2rtkp` SHA-256:** `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` (`matches_pinned=true`)
- **`convbin` SHA-256:** `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278`

---

## 8. RTCM Generation Results

| Metric | Evaluation A (`2011_cggt_osgf`, `CGGT`) | Evaluation B (`2024_ekak_phri`, `EKAK00NGA`) |
|---|---|---|
| Generation Start (UTC) | `2026-12-02T16:15:12.009463Z` | `2026-12-02T16:24:47.827954Z` |
| Generation Complete (UTC) | `2026-12-02T16:15:19.059592Z` | `2026-12-02T16:24:57.165430Z` |
| Generation Duration | `7.050 s` | `9.337 s` |
| Mode / Classification | `SINGLE_BASE_RESEARCH_GENERATED` / `RESEARCH_VALIDATION` | `SINGLE_BASE_RESEARCH_GENERATED` / `RESEARCH_VALIDATION` |
| RTCM Station ID | `1001` | `1001` |
| Frames Generated | `2,881` (`1` × `1005` + `2,880` × `1074`) | `2,881` (`1` × `1005` + `2,880` × `1074`) |
| Total Bytes Generated | `541,872 B` | `530,190 B` |
| Stream SHA-256 | `e15a9bced1a727f2346a2f93e6179db80023efcaad9e0eb69f7c4e0b9dc92fa5` | `495c122f7c04354e68bb4331e5edda742c74d1ef045895a25fa1c9eedb1f539e` |
| Epoch Span (UTC) | `2011-12-05T00:00:00Z` – `23:59:30Z` | `2024-01-26T00:00:00Z` – `23:59:30Z` |
| Integer Arc Offsets Initialized | `1,394` | `298` |
| Excluded Non-GPS Cells | `24,168` (GLONASS) | `66,115` (GLONASS / Galileo / SBAS) |
| Excluded Incomplete Dual-Freq GPS Cells | `573` (`1.77%` of GPS sat-epochs) | `2,302` (`6.90%` of GPS sat-epochs) |

---

## 9. NTRIP Delivery Results (Loopback `127.0.0.1` Only)

| Transport Metric | Evaluation A (`2011_cggt_osgf`) | Evaluation B (`2024_ekak_phri`) |
|---|---|---|
| Network Boundary | `127.0.0.1_LOOPBACK_ONLY` | `127.0.0.1_LOOPBACK_ONLY` |
| Mountpoint | `NLGCP_VRS_EXP` | `NLGCP_VRS_EXP` |
| Caster Connection Status | `RUNNING` | `RUNNING` |
| Client Connection Status / HTTP | `CONNECTED_OK` / `200` (NTRIP v2.0) | `CONNECTED_OK` / `200` (NTRIP v2.0) |
| Bytes Generated / Transmitted / Received | `541,872` / `541,872` / `541,872` | `530,190` / `530,190` / `530,190` |
| Frames Generated / Transmitted / Received | `2,881` / `2,881` / `2,881` | `2,881` / `2,881` / `2,881` |
| Message Counts Received | `1005: 1`, `1074: 2,880` | `1005: 1`, `1074: 2,880` |
| Byte-Exact SHA-256 Match | **`True`** (`e15a9bce…` == `e15a9bce…`) | **`True`** (`495c122f…` == `495c122f…`) |
| Invalid / Missing Frames | `0` / `0` | `0` / `0` |
| Caster / Client CRC Failures | `0` / `0` | `0` / `0` |
| Stream Interruptions / Reconnections | `0` / `0` | `0` / `0` |
| Publication / Delivery / E2E Duration | `1,920.304 ms` / `1,616.329 ms` / `3,718.415 ms` | `1,895.628 ms` / `2,083.068 ms` / `4,195.699 ms` |
| Loopback Throughput | `327.4 KB/s` | `248.6 KB/s` |

*Disclaimer: Byte-exact loopback transport validates local caster/client framing and queuing only; it does not characterize WAN/internet latency, jitter, TLS overhead, or cellular packet loss.*

---

## 10. RTCM Decoding Results

Byte-exact transport validation (`received_sha256 == generated_sha256`) was followed by independent semantic decoding of the **received NTRIP capture** across two independent parsers before `convbin` reconstruction:

| Decoder Stage | Evaluation A (`2011_cggt_osgf`) | Evaluation B (`2024_ekak_phri`) |
|---|---|---|
| Phase 9 Framing (`parse_stream`) | `2,881/2,881` frames, `0` CRC failures, `0` findings (`PASS`) | `2,881/2,881` frames, `0` CRC failures, `0` findings (`PASS`) |
| Clean-Room RTCM 10403.3 `spec_decoder` | `2,881/2,881` decoded (`1005: 1`, `1074: 2,880`), `0` CRC failures (`PASS`) | `2,881/2,881` decoded (`1005: 1`, `1074: 2,880`), `0` CRC failures (`PASS`) |
| Decoded `1005` `reference_station_indicator` | `False` (physical reference station) | `False` (physical reference station) |
| Decoded `1005` ARP ECEF (m) | `(6201032.2679, 995277.2657, 1113815.5312)` | `(6296841.3252, 875621.0042, 512343.1243)` |
| ARP ECEF Error vs Verified Truth | `0.000047 m` (`0.047 mm`, within `0.1 mm` RTCM LSB) | `0.000062 m` (`0.062 mm`, within `0.1 mm` RTCM LSB) |

---

## 11. Observation Reconstruction Results

Unmodified pinned `RTKLIB v2.4.2-p13 convbin` (`b575f81e…`) reconstructed RINEX `3.02` base observation files strictly from the NTRIP-client-received `.rtcm3` captures:

| Reconstruction Metric | Evaluation A (`2011_cggt_osgf`) | Evaluation B (`2024_ekak_phri`) |
|---|---|---|
| Reconstructed RINEX Version / SHA-256 | `3.02` / `4148db92…` | `3.02` / `b1d8850f…` |
| Reconstructed / Expected Epochs | `2,880 / 2,880` (`100.0%`) | `2,880 / 2,880` (`100.0%`) |
| GPS Observable Types | `C1C L1C S1C C2P L2P S2P` | `C1C L1C C2P L2P` |
| Dual-Frequency GPS L1/L2 Preserved | `True` (`31,856 / 31,856` sat-obs) | `True` (`31,046 / 31,046` sat-obs) |
| GPS Sats per Epoch (Min / Mean / Max) | `8` / `11.06` / `14` | `7` / `10.78` / `14` |
| Header Approx XYZ Error vs Truth | `0.000047 m` | `0.000062 m` |

Spot-audit of satellite-level reconstructed observables against raw `EKAK0260.24O` confirmed pseudorange fidelity within `±9 mm` (exact RTCM MSM4 15-bit fine pseudorange quantization) and fractional carrier-phase fidelity within `±0.001 cycles` (`~0.2 mm`, exact MSM4 22-bit fine phase quantization), with only `1` automatic arc rebase without raw LLI across the entire 24-hour day (`G20` at `11:00:00 UTC`). Raw `EKAK0260.24O` omits explicit `S1`/`S2` columns (carrying RINEX single-digit SSI only), so `S1C`/`S2P` are honestly absent in the reconstructed 2024 RINEX header.

---

## 12. Positioning Results

All 16 full-24-hour `rnx2rtkp` runs solved `2,880 / 2,880` valid epochs (`100.0%` availability, `0` rejected/unavailable epochs, `0` malformed rows, `0` SINGLE, `0` DGPS, `0` PPP).

### Table 12A — Evaluation A (`2011-12-05`, `IGS08`, `CGGT -> OSGF`, `216.291 km`, `n = 2,880`)

| Config & Baseline | E RMS (m) | N RMS (m) | U RMS (m) | H Mean / Std / RMS / p95 / Max (m) | V Mean / Std / RMS / p95 / Max (m) | 3D RMS (m) | Solution Breakdown (`FLOAT` / `Raw Q1` / `Guard FIX`) | Guard FIX H / V RMS (m), Escapes |
|---|---|---|---|---|---|---|---|---|
| `brdc_saas` Static — **Direct (A)** | 1.06955 | 0.37837 | 0.85013 | 0.59506 / 0.96592 / **1.13451** / 2.28785 / 7.22435 | 0.35220 / 0.77375 / **0.85013** / 2.28014 / 5.52138 | 1.41769 | `2874` / `6` / `0` | N/A, `0` |
| `brdc_saas` Static — **RTCM (B)** | 1.06953 | 0.37839 | 0.85011 | 0.59505 / 0.96591 / **1.13449** / 2.28799 / 7.22425 | 0.35218 / 0.77372 / **0.85011** / 2.28024 / 5.51688 | 1.41766 | `2874` / `6` / `0` | N/A, `0` |
| `brdc_saas` Kin — **Direct (A)** | 1.02977 | 0.96208 | 2.12415 | 1.16598 / 0.79152 / **1.40926** / 3.14623 / 6.39050 | 1.45608 / 1.54656 / **2.12415** / 4.32118 / 12.35528 | 2.54913 | `2873` / `7` / `0` | N/A, `0` |
| `brdc_saas` Kin — **RTCM (B)** | 1.02982 | 0.96209 | 2.12318 | 1.16601 / 0.79156 / **1.40931** / 3.14617 / 6.39229 | 1.45536 / 1.54590 / **2.12318** / 4.31600 / 12.36288 | 2.54834 | `2873` / `7` / `0` | N/A, `0` |
| `est_stec` Static — **Direct (A)** | 0.03608 | 0.01409 | 0.10817 | 0.01577 / 0.03537 / **0.03873** / 0.02333 / 0.53309 | 0.01752 / 0.10674 / **0.10817** / 0.05718 / 3.69598 | 0.11489 | `2191` / `689` / **`562`** | **0.01074 / 0.00631**, **`0`** |
| `est_stec` Static — **RTCM (B)** | 0.03611 | 0.01419 | 0.10799 | 0.01577 / 0.03545 / **0.03880** / 0.02331 / 0.53507 | 0.01747 / 0.10656 / **0.10799** / 0.05819 / 3.70808 | 0.11475 | `2190` / `690` / **`563`** | **0.01073 / 0.00609**, **`0`** |
| `est_stec` Kin — **Direct (A)** | 0.13197 | 0.05843 | 0.30615 | 0.08037 / 0.11988 / **0.14433** / 0.37150 / 1.14724 | 0.10593 / 0.28724 / **0.30615** / 0.37338 / 3.69598 | 0.33846 | `2151` / `729` / **`595`** | **0.02102 / 0.01982**, **`0`** |
| `est_stec` Kin — **RTCM (B)** | 0.13251 | 0.05813 | 0.30573 | 0.08058 / 0.12019 / **0.14470** / 0.37409 / 1.14871 | 0.10555 / 0.28693 / **0.30573** / 0.37061 / 3.70808 | 0.33824 | `2152` / `728` / **`590`** | **0.02108 / 0.01990**, **`0`** |

### Table 12B — Evaluation B (`2024-01-26`, `IGS20`, `EKAK00NGA -> PHRI00NGA`, `105.553 km`, `n = 2,880`)

| Config & Baseline | E RMS (m) | N RMS (m) | U RMS (m) | H Mean / Std / RMS / p95 / Max (m) | V Mean / Std / RMS / p95 / Max (m) | 3D RMS (m) | Solution Breakdown (`FLOAT` / `Raw Q1` / `Guard FIX`) | Guard FIX H / V RMS (m), Escapes |
|---|---|---|---|---|---|---|---|---|
| `brdc_saas` Static — **Direct (A)** | 0.94887 | 0.18995 | 0.58375 | 0.56725 / 0.78401 / **0.96770** / 0.89380 / 6.01504 | 0.44233 / 0.38094 / **0.58375** / 1.29444 / 2.07683 | 1.13014 | `2880` / `0` / `0` | N/A, `0` |
| `brdc_saas` Static — **RTCM (B)** | 0.99130 | 0.12017 | 0.68715 | 0.57193 / 0.81854 / **0.99855** / 1.85582 / 6.01516 | 0.49058 / 0.48116 / **0.68715** / 1.69123 / 2.50293 | 1.21214 | `2877` / `3` / `0` | N/A, `0` |
| `brdc_saas` Kin — **Direct (A)** | 0.96760 | 0.87935 | 2.18338 | 0.90698 / 0.94175 / **1.30748** / 2.86881 / 6.52495 | 1.11072 / 1.87974 / **2.18338** / 4.35189 / 20.24457 | 2.54492 | `2860` / `20` / `0` | N/A, `0` |
| `brdc_saas` Kin — **RTCM (B)** | 1.23685 | 0.89979 | 2.21423 | 0.90723 / 1.23140 / **1.52951** / 3.94927 / 6.52597 | 1.13504 / 1.90119 / **2.21423** / 4.35106 / 20.23647 | 2.69114 | `2880` / `0` / `0` | N/A, `0` |
| `est_stec` Static — **Direct (A)** | 0.02527 | 0.00567 | 0.03066 | 0.01113 / 0.02338 / **0.02590** / 0.03885 / 0.49297 | 0.02663 / 0.01519 / **0.03066** / 0.03503 / 0.34487 | 0.04013 | `1804` / `1076` / **`1062`** | **0.00923 / 0.02650**, **`0`** |
| `est_stec` Static — **RTCM (B)** | 0.02588 | 0.00589 | 0.03018 | 0.01192 / 0.02371 / **0.02654** / 0.04143 / 0.49582 | 0.02598 / 0.01537 / **0.03018** / 0.03453 / 0.35387 | 0.04019 | `1795` / `1085` / **`1065`** | **0.00955 / 0.02568**, **`0`** |
| `est_stec` Kin — **Direct (A)** | 0.07162 | 0.04247 | 0.26134 | 0.03984 / 0.07312 / **0.08327** / 0.24102 / 0.56047 | 0.09985 / 0.24151 / **0.26134** / 0.27325 / 2.90573 | 0.27429 | `1981` / `899` / **`888`** | **0.01390 / 0.05296**, **`0`** |
| `est_stec` Kin — **RTCM (B)** | 0.07124 | 0.04229 | 0.26054 | 0.03963 / 0.07275 / **0.08284** / 0.23911 / 0.56337 | 0.09891 / 0.24103 / **0.26054** / 0.26807 / 2.91043 | 0.27339 | `2003` / `877` / **`866`** | **0.01400 / 0.05324**, **`0`** |

Note: Baseline A (`2024_ekak_phri`, `standard_brdc_saas_static`: `0.96770 m` H / `0.58375 m` V / `1.13014 m` 3D) reproduces Phase 3 and B-02 to five decimal places; Baseline A (`long_baseline_est_stec_static`: `0.02590 m` H, `1,062` guard FIX) reproduces B-03 exactly.

---

## 13. Direct RINEX Versus RTCM-Mediated Comparison

All 8 paired comparisons had `2,880 / 2,880` exact matched epochs (`0` direct-only, `0` RTCM-only):

| Evaluation | Strategy & Mode | H RMS Delta (`B - A`, m) | V RMS Delta (`B - A`, m) | Epoch Diff H RMS (m) | Epoch Diff V RMS (m) | Epoch Diff 3D RMS (m) | Epoch Diff 3D Max (m) | Quality Code Agreement |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `2011_cggt_osgf` | `standard_brdc_saas` static | `-0.00002` | `-0.00003` | **`0.00016`** | `0.00033` | **`0.00037`** | `0.01046` | `100.00%` (`2880/2880`) |
| `2011_cggt_osgf` | `standard_brdc_saas` kinematic | `+0.00004` | `-0.00098` | **`0.00201`** | `0.01606` | **`0.01619`** | `0.41473` | `100.00%` (`2880/2880`) |
| `2011_cggt_osgf` | `long_baseline_est_stec` static | `+0.00007` | `-0.00018` | **`0.00057`** | `0.00112` | **`0.00126`** | `0.02021` | `99.97%` (`2879/2880`) |
| `2011_cggt_osgf` | `long_baseline_est_stec` kinematic | `+0.00037` | `-0.00042` | **`0.00152`** | `0.00324` | **`0.00358`** | `0.07194` | `99.90%` (`2877/2880`) |
| `2024_ekak_phri` | `standard_brdc_saas` static | `+0.03086` | `+0.10340` | `0.32301` | `0.11811` | `0.34392` | `1.70868` | `99.90%` (`2877/2880`) |
| `2024_ekak_phri` | `standard_brdc_saas` kinematic | `+0.22204` | `+0.03086` | `0.83017` | `0.81575` | `1.16388` | `4.98889` | `99.31%` (`2860/2880`) |
| `2024_ekak_phri` | `long_baseline_est_stec` static | `+0.00064` | `-0.00047` | **`0.00252`** | `0.00209` | **`0.00327`** | `0.08065` | `99.34%` (`2861/2880`) |
| `2024_ekak_phri` | `long_baseline_est_stec` kinematic | `-0.00042` | `-0.00080` | **`0.00531`** | `0.00764` | **`0.00930`** | `0.08379` | `99.24%` (`2858/2880`) |

---

## 14. Statistical Analysis & Root-Cause Investigation

1. **Millimetre-Level Information Preservation under Ionosphere-Estimated Long-Baseline Processing:** Across both historical datasets (`216.3 km` 2011 IGS08 and `105.6 km` 2024 IGS20), when slant ionospheric delay is properly estimated (`est-stec` + `est-ztd`), the freshly generated and NTRIP-delivered RTCM `1005` + `1074` stream reproduces direct raw RINEX positioning to **`0.57–2.52 mm` horizontal RMS in static** and **`1.52–5.31 mm` horizontal RMS in kinematic** over 24 full hours, with `99.24%–99.97%` epoch-by-epoch quality-code agreement and **`0` false-fix escapes** across `3,084` total RTCM-mediated guard-validated FIX epochs (`563 + 590 + 1,065 + 866`).
2. **Forensic Diagnosis of the 2024 `standard_brdc_saas` Divergence (`0.323 m` Static / `0.830 m` Kinematic):**
   - During the first `132` epochs (`00:00:00`–`01:05:30 UTC`), Baseline B matched Baseline A to **`0.3 mm`** (`dE = -0.0003 m`, `dN = 0.0000 m`, `dU = -0.0003 m`).
   - An independent `rnx2rtkp -x 3` trace isolated the exact onset at **`2024-01-26T01:06:00 UTC`**: in Baseline A (direct RINEX), satellite `G04` reported `slip detected (sat=4 GF_L1_L2=-11.412 -11.362)` (`|ΔGF| = 0.050 m`, right on RTKLIB's default `pos2-slipthres = 0.05 m` threshold), resetting `G04`'s float ambiguity state. In Baseline B (RTCM-mediated), RTCM MSM4 22-bit fine carrier-phase quantization (`±0.2 mm`) kept `|ΔGF|` ~`0.2 mm` below `0.050 m`, so `G04` did not trigger a GF slip reset at `01:06:00`.
   - Under `standard_brdc_saas` (which does not estimate the unmodeled equatorial ionospheric delay across the `105.6 km` baseline), a single float-state reset shifts the unmodeled-ionosphere float trajectory by decimetres (`0.968 m` vs `0.999 m` static, `1.307 m` vs `1.530 m` kinematic; both `0` guard-validated FIX). Under `long_baseline_est_stec`, where ionospheric states are estimated, the exact same stream stayed within `2.52 mm` static / `5.31 mm` kinematic RMS!
3. **Reference Truth Uncertainty Dominance:** Reference truth uncertainties (`2.44–2.98 mm` 3D repeatability in 2011; `< 0.6 mm` formal 1-sigma in 2024) are orders of magnitude below the `2.6–14.5 cm` full-day baseline positioning errors and well below the `1.0–5.3 cm` guard-validated FIX errors, confirming that reported ENU errors reflect genuine positioning accuracy rather than truth-coordinate noise.

---

## 15. Limitations

1. **GPS-Only L1/L2 RTCM Encoding:** Phase 14C `encode_single_base_rinex_to_rtcm` emits RTCM `1005` + `1074` (GPS MSM4 L1/L2) only; `24,168` GLONASS cells (2011) and `66,115` GLONASS/Galileo/SBAS cells (2024) were excluded.
2. **Incomplete Dual-Frequency GPS Skipping:** Phase 14C drops GPS satellite-epochs missing any of `(C1, P2/C2, L1, L2)` (`573` in 2011; `2,302` in 2024, mostly low-elevation single-frequency rising/setting tracks such as `G22`/`G30`).
3. **No Explicit `S1`/`S2` in Raw 2024 `EKAK`:** Reconstructed 2024 RINEX omits `S1C`/`S2P` because the raw `SEPT POLARX5` RINEX 2.11 file carries only single-digit SSI flags.
4. **Loopback Transport Only:** NTRIP validation ran on `127.0.0.1` loopback; real cellular/WAN jitter, dropouts, TLS, and concurrent load are not measured.
5. **Offline Post-Processed Historical Data Only:** Positioning used archived 30 s RINEX data replayed at batch rate, not 1 Hz real-time rover streaming (`str2str`/`rtkrcv`) or physical commercial rover hardware (`BLOCKED_HARDWARE_ACCESS`).
6. **Long Baseline Lengths (`105.6–216.3 km`):** Full-day `guard_validated_fix` availability remained `19.5%–37.0%` (`563–1,065 / 2,880` epochs) because Nigerian CORS spacing exceeds standard `< 30 km` single-base RTK limits.
7. **2011 `coordinate_epoch` Field Blank in Catalogue Loader:** `gnss_processing.load_verified_catalogue_station()` reads column `coordinate_epoch`, whereas `b04_station_coordinate_catalogue.csv` names the column `epoch_year` (`2011.93149`); Phase 14C was preserved unmodified and the exact epoch `2011.93149` is documented in `base_truth_uncertainty` and Section 4.

---

## 16. Failed or Inconclusive Experiments

- **Zero experiments failed unexpectedly.**
- **`standard_brdc_saas` Ambiguity Resolution (`INCONCLUSIVE / FLOAT-ONLY`):** As scientifically expected on `105.6–216.3 km` equatorial baselines without ionospheric estimation, both Baseline A and Baseline B achieved **`0` guard-validated FIX epochs** across all 4 `standard_brdc_saas` runs (`6–20` sporadic raw `Q=1` epochs were cleanly rejected by `FalseFixGuard`).
- **2024 `standard_brdc_saas` Direct-vs-RTCM Parity (`SENSITIVE TO GF SLIP THRESHOLD`):** As diagnosed in Section 14, `standard_brdc_saas` on `2024_ekak_phri` exhibited `0.323 m` (static) / `0.830 m` (kinematic) epoch-wise RMS divergence between Baseline A and Baseline B due to `G04` sitting on RTKLIB's `0.050 m` GF cycle-slip boundary at `01:06:00 UTC`. This is explicitly reported rather than masked.

---

## 17. Test Results

| Test Suite | Command | Result | Notes / Skipped Tests |
|---|---|---|---|
| Ruff Linter | `.venv/bin/python -m ruff check .` | **PASS** (`All checks passed!`) | `0` errors |
| Strict Mypy | `.venv/bin/python -m mypy` | **PASS** (`299` source files) | `0` issues |
| Full Repository `pytest` (with `RTKLIB_SOURCE` + archives) | `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -q -rs` | **PASS (`924 passed, 0 skipped, 0 failed`)** in `221.00 s` | Every unit, negative, RTKLIB native, gLAB, B-00..B-09, Phase 14B/14C/14D, and E2E test executed |
| Full Repository `pytest` (sandboxed, no external mounts) | `.venv/bin/python -m pytest -q` | **PASS (`906 passed, 18 skipped, 0 failed`)** in `60.67 s` | `18` skips exclusively due to absent `RTKLIB_SOURCE` (`12`) and unmounted external `/home/excellence/nlgcp-data` archives (`6`) inside sandbox |
| Focused Phase 14D + 14C + 14B + Day 6 + E2E (`RTKLIB_SOURCE`) | `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -v -rs services/correction-service/tests/test_{rtcm_positioning_validation,gnss_processing,historical_replay,day6_integration_assurance}.py tests/e2e/test_nlgcp_e2e_validation.py` | **PASS (`48 passed, 0 skipped`)** in `135.90 s` | Covers all 12 Section 10 test categories & all 8 negative/fault scenarios (incl. deterministic 2× run reproducibility and raw archive SHA-256 invariance) |
| Frontend Regression (`apps/web`) | `npm --prefix apps/web run lint && npm --prefix apps/web run test` | **PASS** (ESLint `0` warnings; Vitest `12` files / `66/66` PASS) | `apps/web` untouched; zero regressions |
| Research Archive Integrity | `.venv/bin/nlgcp archive verify --verify-nested` | **PASS (`exit 0`)** | `18/18` available datasets, `24/24` artifacts (`+311` nested B-02 outputs), `5/5` tools, `0` missing/mismatch |
| Git Hygiene | `git diff --check` & protected ref audit | **PASS (`exit 0`)** | All protected branches intact |

---

## 18. Reproducibility Instructions

From the repository root (`/home/excellence/NLGCP`) on branch `phase14/generated-rtcm-positioning-validation` with `/home/excellence/nlgcp-data` and `/home/excellence/RTKLIB` available:

```bash
# 1. Reproduce full 24-hour (2,880-epoch) Evaluation A & Evaluation B validation
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python scripts/run_phase14d_rtcm_validation.py \
  --evaluation all \
  --strategies standard_brdc_saas long_baseline_est_stec \
  --modes static kinematic \
  --output-dir /home/excellence/nlgcp-data/processed/phase14d-rtcm-validation

# 2. Run the Phase 14D unit, negative, fault, and quick-window reproducibility tests
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -v \
  services/correction-service/tests/test_rtcm_positioning_validation.py

# 3. Verify research archive immutability
.venv/bin/nlgcp archive verify --verify-nested
```

Primary output artifacts produced by the completed run:
- Combined summary: `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json`
- Evaluation A directory: `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/val14d-2011_cggt_osgf-20261202T161501Z-7237d3/` (generated & received `.rtcm3`, reconstructed RINEX 3.02, 8 `rnx2rtkp` configs/logs/`.pos` files, `validation_summary.json`)
- Evaluation B directory: `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/val14d-2024_ekak_phri-20261202T162432Z-c197e1/` (same complete artifact tree)

---

## 19. Remaining Technical Blockers

1. **Multi-GNSS RTCM Generation (`1084` + `1020` GLONASS, `1094` Galileo, `1006` Antenna Height):** Current Phase 14C single-base generation encodes GPS `1005` + `1074` only, discarding GLONASS and Galileo observations already present in raw NIGNET archives and omitting explicit `1006` antenna height (`0.171 m`).
2. **Real-Time 1 Hz Streaming & RTKRCV Integration:** Current validation executes offline 30 s batch `rnx2rtkp` against `convbin`-reconstructed RINEX; continuous real-time NTRIP-to-RTK rover streaming (`rtkrcv` / `str2str`) and latency-induced `age_s` degradation remain untested.
3. **External Live CORS Access (`BLOCKED_EXTERNAL_ACCESS`):** No authorized live Nigerian CORS credentials/streams exist in the environment.
4. **Physical Commercial Rover Interoperability (`BLOCKED_HARDWARE_ACCESS`):** No physical Trimble/Leica/Septentrio/u-blox rover hardware is available to verify over-the-air RTCM interoperability.
5. **Phase 15 Security & Production Hardening (`7` Open Findings):** `SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, and `SEC-13` remain open; TLS, production authentication, and non-loopback deployment remain deferred.

---

## 20. Recommendation for Phase 14E

Proceed to **Phase 14E (Multi-GNSS RTCM Generation Expansion & Real-Time Streaming Validation)** only after review and explicit approval of Phase 14D:

1. Extend the single-base RTCM encoder (reusing existing B-06 `1006`, `1020`, `1084`, `1094`, `1230` encoders) to emit GPS + GLONASS + Galileo MSM4 and explicit `1006` antenna height, then re-run the Phase 14D Baseline A vs Baseline B benchmark to quantify multi-GNSS FIX availability gains on Nigeria's `105–216 km` baselines.
2. Add a loopback real-time NTRIP-to-rover streaming test (measuring correction age, reconnection recovery during live positioning, and latency sensitivity) while maintaining strict `127.0.0.1` loopback isolation and `OPERATIONAL_APPROVED = FORBIDDEN`.
3. Optionally expose a strictly sanitized, read-only Phase 14D validation manifest summary in the Operations Centre once multi-run validation tracking is formally designed, without exposing local filesystem paths or fabricating live metrics.
