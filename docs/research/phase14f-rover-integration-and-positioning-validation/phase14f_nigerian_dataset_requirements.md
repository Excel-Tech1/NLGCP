# NLGCP Phase 14F — Nigerian Multi-GNSS Archived Dataset Requirements

**Document Status:** `PLANNED / NOT STARTED` *(Qualification Specification Only — No New Dataset Acquired or Claimed)*  
**Relevant Baseline ADRs:** `ADR-003` (`pride-pppar-validation`), `ADR-009` (`immutable-raw-archive`), `ADR-011` (`fail-closed-integrity`)  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Rationale: Existing Archive Gap Documented by Phase 14E

The verified Nigerian archived datasets currently registered in NLGCP enabled rigorous Phase 14C–14E validation, but leave a clear scientific gap for single-base multi-GNSS RTK evaluation:

| Existing Verified Archive Baseline | Date & Frame | Baseline Length | RINEX Version | Observed Constellations | Documented Limitation for Phase 14F |
|---|---|---|---|---|---|
| `ABUZ -> OSGF` | `2011-12-05` (`IGS08`) | `235.623 km` | RINEX 2.11 | `G + R` | Ultra-long baseline; no Galileo (`E`) or BeiDou (`C`); legacy `IGS08` epoch |
| `EKAK00NGA -> PHRI00NGA` | `2024-01-26` (`IGS20`) | `105.553 km` | RINEX 2.11 | `G + R` *(no `E` on `PHRI`)* | Long baseline (`>100 km`); `PHRI00NGA` lacks Galileo; no BeiDou |
| `EKAK00NGA -> ABFC00NGA` | `2024-01-26` (`IGS20`) | `487.636 km` | RINEX 2.11 | `G + R + E` *(no `C`)* | Extreme equatorial baseline (`487.6 km`, severe ionospheric decorrelation); RINEX 2.11 lacks `GLONASS COD/PHS/BIS`; `R06/R10/R23` L1-only; triggers `v2.4.2-p13` `rinex.c:730` overflow |

**Scientific Consequence:** None of the currently verified Nigerian baselines represents a practical single-base RTK service radius (`< 50 km`) with modern native RINEX 3.04 multi-GNSS observations.

> **Honesty & Non-Fabrication Statement:** No `< 50 km` Nigerian RINEX 3.04 multi-GNSS dataset has been acquired, verified, or registered as of 2026-12-04. This document defines the **mandatory acceptance criteria** that any candidate dataset must satisfy before admission to Phase 14F Track A experiments.

---

## 2. Mandatory Qualification Criteria for a Phase 14F Nigerian Dataset

Any candidate archived Nigerian baseline submitted for Gate 2 approval MUST satisfy all criteria below (fail-closed per `ADR-011`):

### D1. Baseline Geometry & Regional Relevance
- **Station Location:** At least two static geodetic GNSS reference/CORS stations physically located in Nigeria (or one Nigerian CORS base paired with a verified static Nigerian rover/CORS station).
- **Preferred Baseline Length:** **`< 50 km`** (target band: **`10 km – 40 km`**), representative of practical single-base RTK coverage under equatorial ionospheric conditions.
- **Optional Secondary Tier:** If only a `50–80 km` verified pair is initially obtainable, it may be admitted only as an explicitly labelled *medium-baseline* supplement — never described as `<50 km`.

### D2. Observation Format & Signal Completeness
- **Preferred Format:** Native **RINEX 3.04** (or RINEX 3.02 / 3.03 minimum with explicit signal-code mapping) at **`30 s` or higher (`1 Hz`–`15 s`)** synchronous sampling across a full **24-hour UTC session** (`>= 2,880` epochs at `30 s`).
- **Required Constellations & Frequencies:**
  - **GPS (`G`):** Dual-frequency (`L1C` + `L2W`/`L2L`/`L2X` + `L5` where tracked) pseudorange, carrier phase, Doppler/SNR.
  - **GLONASS (`R`):** Dual-frequency (`L1C`/`L1P` + `L2C`/`L2P`) across active slots with complete `GLONASS SLOT / FRQ #` header table.
  - **Galileo (`E`):** Dual-frequency (`E1` + `E5a`/`E5b`/`E5ab`) on both base and rover stations (so `G+E` and `G+R+E` positioning can be tested without the single-station Galileo asymmetry seen on `EKAK–PHRI`).
  - **BeiDou (`C`, strongly desired where tracked):** Dual-frequency (`B1I`/`B1C` + `B2a`/`B2I`) to enable empirical (rather than declaration-only) RTCM `1124` testing.
- **Observation Continuity:** `>= 95%` epoch completeness across the 24-hour UTC window on both base and rover stations, with any data gaps explicitly logged and accounted for under the **`expected_epochs` denominator** (`guard_accepted_FIX_epochs / expected_epochs × 100`).

### D3. Authentic Calibration & Station Metadata
- **Reference Coordinates:** Independent, externally reproducible ground-truth ECEF `(X, Y, Z)` coordinates in **`IGS20`** (or explicit epoch-matched `ITRF2020`) verified by **PRIDE PPP-AR** (`ADR-003`) with documented formal precision / multi-day repeatability **`< 5 mm`** horizontal and **`< 15 mm`** vertical (or explicit uncertainty disclosure if single-day PPP-AR only).
- **Antenna & Eccentricity Metadata:** Exact IGS antenna type and radome (`ANT # / TYPE`, matched to official IGS `igs20.atx` ANTEX entries) plus verified `ANTENNA: DELTA H/E/N` (`h` required for exact RTCM `1006` antenna height encoding).
- **GLONASS Code-Phase Biases:** Native RINEX 3.04 `GLONASS COD/PHS/BIS` header records (or documented receiver-manufacturer calibration provenance) are **mandatory** before any authentic RTCM `1230` generation or GLONASS AR claim is permitted. If absent, RTCM `1230` MUST remain omitted (`OMITTED_UNVALIDATED`).
- **Receiver Identification:** Exact `REC # / TYPE / VERS` on both base and rover to determine homogeneous vs heterogeneous receiver pairing (essential for GLONASS IFB interpretation).

### D4. Ephemeris, Atmospheric & Auxiliary Products
- **Broadcast Ephemerides:** Matching merged multi-GNSS broadcast navigation file (`BRDM` / `BRDC` RINEX 3.04) covering `G`, `R`, `E` (and `C` if present) with zero missing constellation navigation epochs.
- **Precise Products (for PRIDE PPP-AR Ground Truth & Ionospheric Cross-Check):** Matching IGS/MGEX final or rapid orbits (`.sp3`), clocks (`.clk`), Earth orientation parameters (`.erp`), and observable-specific signal biases (`.bia` / OSBs).
- **Geomagnetic / Space-Weather Context:** Corresponding Kp / Dst / F10.7 solar-flux indices for the observation date so equatorial ionospheric activity (and expected ROTI disturbance levels) can be documented objectively.

### D5. Immutability, Licensing & Provenance Governance (`ADR-009`)
- **Legal & Institutional Provenance:** Clear public-archive source (e.g., IGS/CDDIS, SONEL, Nevada Geodetic Laboratory, UNR, or formally authorised OSGOF / NIGNET / Nigerian university CORS release) with explicit redistribution/research-use permissions recorded.
- **Immutable Archival:** Raw downloaded files stored strictly read-only outside the Git repository under `${NLGCP_DATA_ROOT}`, indexed in the archive manifest with **SHA-256 checksums** and verified via `nlgcp archive verify --verify-nested`.
- **Zero Synthetic Substitution:** Synthetic or simulated RINEX data may be used **only** for unit/fault-injection software tests (explicitly labelled `SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`) and MUST NEVER be substituted for missing Nigerian CORS observations.

---

## 3. Dataset Readiness & Fallback Policy

| Scenario | Permitted Phase 14F Track A Scope | Explicit Disclosure Required |
|---|---|---|
| **Scenario 1 (Target):** Verified `<50 km` Nigerian RINEX 3.04 `G+R+E(+C)` pair acquired & PRIDE PPP-AR verified | Full Track A short-baseline multi-GNSS, PAR, RTCM `1230`/`1124`, and `FalseFixGuard` benchmark | Full archive manifest, PRIDE PPP-AR residuals, and station provenance |
| **Scenario 2 (Interim Fallback):** No `<50 km` Nigerian RINEX 3.04 pair available yet | Track A modern RTKLIB (`ADR-013`) parallel benchmark **strictly limited** to existing verified `2011` (`235.6 km`) & `2024` (`105.6 km`, `487.6 km`) Nigerian archives | Explicitly state that `<50 km` short-baseline Nigerian validation remains **BLOCKED / PENDING DATASET ACQUISITION** |
| **Scenario 3 (Supplementary Method Check):** Verified non-Nigerian equatorial `<50 km` IGS/MGEX RINEX 3.04 baseline used purely for algorithm/PAR verification | Algorithm/software benchmark **only**; clearly separated from Nigerian regional results | Must never be reported as Nigerian CORS validation; regional transferability limits stated explicitly |
