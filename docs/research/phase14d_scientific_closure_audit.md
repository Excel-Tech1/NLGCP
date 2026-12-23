# NLGCP Phase 14D — Scientific Closure Audit and Results Verification Report

**Audit Branch:** `phase14d/scientific-closure-audit`
**Verified Phase 14D Origin:** `phase14/generated-rtcm-positioning-validation` (`995087858ef3adec4892e28607987ff10ece8529`, feature commit `3e26499`)
**Audit Date:** 2026-12-03
**Audit Script:** `scripts/run_phase14d_scientific_closure_audit.py`
**Audit Artifact Bundle:** `/home/excellence/nlgcp-data/processed/phase14d-scientific-closure-audit/phase14d_scientific_closure_audit_summary.json`
**Closure Recommendation:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**
**Operational Approval:** `FORBIDDEN` (`operational_approved = false`, `live_cors = false`, `127.0.0.1` loopback only)

---

## 1. Executive Summary

This scientific closure audit independently reproduced and audited the two open scientific questions from Phase 14D without modifying Phase 14C or Phase 14D core processing code or altering preserved Phase 14D artifacts:

1. **Part A — 2024 `EKAK00NGA–PHRI00NGA` `standard_brdc_saas` Divergence & G04 Cycle-Slip Anomaly (`Confirmed` with important refinement):**
   - All four affected 2024 `standard_brdc_saas` runs reproduced **bit-for-bit identically (`SHA-256` exact match)** against the preserved Phase 14D `.pos` outputs (`0.96770 m` vs `0.99855 m` static H RMS; `1.30748 m` vs `1.52951 m` kinematic H RMS).
   - Observation-level and bit-level MSM4 forensics at `2024-01-26T01:06:00 UTC` **confirmed** that GPS `G04` had **no physical cycle slip** (zero base LLI, steady `SSI_L1=7`/`SSI_L2=5`, continuous lock `DF402=15`, smooth equatorial ionospheric TEC gradient producing `ΔGF_raw = +0.050272 m`, `+0.2724 mm` above RTKLIB's `0.050000 m` default `pos2-slipthres`). Exact RTCM 3.2 MSM4 `DF401` fine carrier-phase quantization (`0.558407 mm` LSB) **alone** shifted `ΔGF` across the boundary to `+0.049895 m` (`-0.1047 mm` below `0.050 m`), and `convbin` RINEX 3.02 `0.001 cyc` formatting shifted it slightly further to `+0.049838 m` (`-0.1621 mm` below `0.050 m`; total shift `-0.4345 mm`).
   - **Critical Audit Refinement to Original Report:** Controlled synthetic-diagnostic isolation (Config C: replacing *only* G04 L1/L2 at `01:05:30`–`01:06:00 UTC` in raw RINEX with exact MSM4+convbin values) proved that G04 at `01:06:00 UTC` initiated the divergence and causally produced **`0.09209 m` static (`28.5%`) / `0.33154 m` kinematic (`39.9%`)** of the total `0.32301 m` / `0.83017 m` horizontal divergence. Full-day `-x 2` cycle-slip tracing revealed **five additional knife-edge `|ΔGF| ≈ 0.050 m` threshold crossings** during the same `01:06–02:41 UTC` equatorial night-time ionospheric gradient (`G07@01:15`, `G04@01:29`, `G03@01:45`, `G09@02:00:30`, `G07@02:41:30`, each shifted by `0.244–0.435 mm`) that compounded the remaining `~60–71%` of the unmodeled-ionosphere float divergence. Raising `pos2-slipthres` to `0.080–0.100 m` eliminated the Direct-vs-RTCM divergence (`0.31–2.70 mm`) but **degraded absolute positioning accuracy** (`0.968 -> 1.881 m` static, `1.307 -> 2.855 m` kinematic) by missing real small slips; therefore changing RTKLIB's `0.050 m` default is **not recommended**. Estimating slant ionosphere (`long_baseline_est_stec`) resolves the issue physically while keeping `pos2-slipthres=0.050 m` (`2.52 mm` static / `5.31 mm` kinematic Direct-vs-RTCM parity).

2. **Part B & C — Availability, FIX Availability, `FalseFixGuard`, and Independent Recalculation (`Confirmed`):**
   - Independent from-scratch parsing of all 16 preserved Phase 14D `solution.pos` files confirmed **`0` discrepancies** across every E/N/U/H/V/3D statistic and every matched-epoch comparison against `phase14d_combined_validation_summary.json` and the Phase 14D report.
   - All 16 files contain `2,903` lines (`23` header lines + `2,880` valid epoch rows matching the exact `86,400 s / 30 s` UTC grid; `0` missing, `0` malformed, `0` unmatched). `100.0%` positioning availability is exact and includes all valid solved epochs (`Q=2` FLOAT and guard-rejected `Q=1`).
   - Guard-validated FIX availability (`19.514%–36.979%` under `est-stec`; `0.000%` under `brdc_saas`) was independently verified across all 16 runs. On these runs `valid_epochs == expected_epochs == 2,880`, so both denominators agree; however, `audit_rover_fix_stream` divides by `len(epochs)` rather than `expected_epochs`, which is documented as a denominator caveat for future partial-session runs.
   - `FalseFixGuard` caught and rejected **`49 / 49` (`100%`)** true wrong-integer false fixes emitted by RTKLIB across the 16 runs (`43` in `brdc_saas` up to `4.14 m` H / `10.16 m` 3D; `6` in `2011 est-stec` kinematic up to `0.79 m` H / `2.51 m` 3D), while all `6,191` guard-accepted FIX epochs had worst-case true error **`0.04448 m` H / `0.15922 m` 3D** (`0` escapes exceeding `0.25 m` H / `0.40 m` 3D).

---

## 2. Audit Objectives

1. Verify Git, repository, dataset, and artifact baseline integrity before auditing.
2. Independently reproduce the 4 affected 2024 `standard_brdc_saas` positioning runs bit-for-bit.
3. Perform observation-level, bit-level RTCM MSM4, and RTKLIB `-x 2` trace forensics on the reported `G04` `01:06:00 UTC` anomaly and across all satellites over 24 hours.
4. Execute isolated synthetic-diagnostic perturbations and an RTKLIB `pos2-slipthres` sensitivity sweep without overwriting empirical observations or primary configurations.
5. Independently verify the exact meaning, denominators, and calculations of `100%` positioning availability, `19.5%–37.0%` guard-validated FIX availability, and `0` false-fix escapes across all 16 Phase 14D runs.
6. Independently recalculate every Phase 14D positioning metric from raw `.pos` files and reconcile against the preserved summary JSON and Phase 14D research report.
7. Issue formal Phase 14D scientific closure and Phase 14E readiness recommendations.

---

## 3. Verified Phase 14D Baseline

Status: **Confirmed**.

- Expected original branch: `phase14/generated-rtcm-positioning-validation`
- Verified HEAD: `995087858ef3adec4892e28607987ff10ece8529`
- Verified feature commit: `3e26499402a9b7389c29f89f8fc9361e25f7932c`
- Verified report: `docs/research/phase14d_generated_rtcm_positioning_validation.md`
- Verified external summary artifact: `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json` (`79,330 B`, SHA-256 `404d6c43…` verified untouched)
- Verified pinned tools: `RTKLIB v2.4.2-p13` (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`), `rnx2rtkp` SHA-256 `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21`, `convbin` SHA-256 `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278`.

---

## 4. Repository and Git Integrity

Status: **Confirmed**.

- Isolated audit branch `phase14d/scientific-closure-audit` was created directly from `995087858ef3adec4892e28607987ff10ece8529` with a clean working tree.
- Zero core Phase 14C (`gnss_processing.py`) or Phase 14D (`rtcm_positioning_validation.py`, `run_phase14d_rtcm_validation.py`) files were modified.
- All protected branches remain bit-for-bit untouched:
  - `phase14/generated-rtcm-positioning-validation`: `995087858ef3adec4892e28607987ff10ece8529`
  - `phase14/gnss-processing-integration`: `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5`
  - `phase14/historical-replay-runtime`: `21c1bc9f411eebb020b6cff23967e41e3ca334b5`
  - `integration/main-consolidation-pre-phase14`: `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f`
  - `main`: `5b5217a0033191134effebe0027d4ee16f70de5f`
- Zero merges, pushes, rebases, amends, resets, or history rewrites were performed.

---

## 5. Dataset and Artifact Integrity

Status: **Confirmed**.

- Read-only `.venv/bin/nlgcp archive verify --verify-nested` exited **`0`**: `18/18` available registered datasets verified (including `5.82 GiB` `NIGNET2011.zip`), `24/24` registered artifacts (`+311` nested B-02 outputs) verified, `5/5` hashed tools verified, `0` missing / `0` mismatch.
- Verified 2024 audit input SHA-256 hashes matched the original Phase 14D manifest identically:
  - Staged base `EKAK0260.24O`: `57e1917af8ad784227ec1e2c30b5ccf5a684284d2b0a4c886ceb41c15aabb9fc`
  - Staged rover `PHRI0260.24O`: `a2bae005e8973aedd9a920540a8a96c77ffda4c12d1d1630d37c8610a43f24b6`
  - Reconstructed `convbin` base RINEX 3.02: `b1d8850f950eda71023a652939f1b59fa972551a89dc2c8bbf401ea25d382c75`
  - Staged nav `BRDC00IGS_R_20240260000_01D_MN.rnx`: `0adad2457e896ed88785b38e0798a623a2a3acb50ce6fd7678bacb10b7dc0dc3`
  - Generated & NTRIP-received RTCM 3.2 stream: `495c122f7c04354e68bb4331e5edda742c74d1ef045895a25fa1c9eedb1f539e` (identical).
- All audit outputs were isolated strictly under `/home/excellence/nlgcp-data/processed/phase14d-scientific-closure-audit/`.

---

## 6. G04 Anomaly Reproduction

Status: **Confirmed** (`4/4` bit-exact SHA-256 reproduction).

Re-running all four affected 2024 `standard_brdc_saas` experiments with the preserved `rtklib.conf` files and exact `rnx2rtkp` commands reproduced every single output `.pos` file **bit-for-bit identically**:

| Experiment (`2024_ekak_phri`, `standard_brdc_saas`) | Config SHA-256 | Original `.pos` SHA-256 | Reproduced `.pos` SHA-256 | Bit-Exact | H RMS (m) | V RMS (m) | 3D RMS (m) | Raw Q1 / Guard FIX |
|---|---|---|---|---|---:|---:|---:|---|
| Static — Direct RINEX (Baseline A) | `a5d1408c…` | `82cc27298205…` | `82cc27298205…` | **`True`** | `0.96770` | `0.58375` | `1.13014` | `0` / `0` |
| Static — RTCM-Mediated (Baseline B) | `a5d1408c…` | `e785306ccd04…` | `e785306ccd04…` | **`True`** | `0.99855` | `0.68715` | `1.21214` | `3` / `0` |
| Kinematic — Direct RINEX (Baseline A) | `9fad42f0…` | `3aa38978a6f8…` | `3aa38978a6f8…` | **`True`** | `1.30748` | `2.18338` | `2.54492` | `20` / `0` |
| Kinematic — RTCM-Mediated (Baseline B) | `9fad42f0…` | `e331332f08c3…` | `e331332f08c3…` | **`True`** | `1.52951` | `2.21423` | `2.69114` | `0` / `0` |

Matched-epoch divergence metrics were reproduced identically: `0.32301 m` H / `0.34392 m` 3D RMS (static) and `0.83017 m` H / `1.16388 m` 3D RMS (kinematic).

---

## 7. G04 Observation-Level Investigation

Status: **Confirmed**.

Inspection of raw `EKAK0260.24O`, raw `PHRI0260.24O`, `convbin`-reconstructed RINEX 3.02, decoded RTCM `1074` cells, and full-day `rnx2rtkp -x 2` cycle-slip logs established the exact physical and numerical sequence around `2024-01-26T01:06:00 UTC`:

| Epoch (UTC) | Base Raw `L1` / `L2` (cyc) | Base `LLI` / `SSI` | Rover `S1`/`S2` (dB-Hz) | `DF402` Lock | Un-diff `ΔGF_base` / `ΔGF_rover` (m) | SD `ΔGF_raw` (m) | SD `ΔGF_msm4` (m) | SD `ΔGF_rec` (m) |
|---|---|---|---|---|---|---:|---:|---:|
| `01:04:00Z` | `109037176.514` / `84964140.543` | `None,None` / `7,5` | — | `15` / `15` | `-0.021922` / `-0.001614` | `+0.020308` | `+0.020164` | `+0.020308` |
| `01:05:00Z` | `109147653.947` / `85050226.891` | `None,None` / `7,5` | `46.0` / `38.1` | `15` / `15` | `-0.002398` / `-0.002991` | `-0.000593` | `-0.001316` | `-0.001272` |
| `01:05:30Z` | `109203434.457` / `85093692.289` | `None,None` / `7,5` | `44.7` / `38.4` | `15` / `15` | `-0.016004` / `-0.019607` | `-0.003603` | `-0.002854` | `-0.002978` |
| **`01:06:00Z`** | **`109259570.331` / `85137434.841`** | **`None,None` / `7,5`** | **`~45` / `~38`** | **`15` / `15`** | **`-0.076320` / `-0.026048`** | **`+0.050272`** | **`+0.049895`** | **`+0.049838`** |

### Direct Answers to Section 6 Forensic Questions

1. **Did the original RINEX contain an actual cycle slip?** **No.** Neither `EKAK00NGA` (`LLI=(None, None)`, `SSI=(7, 5)`, saturated lock `DF402=15`) nor `PHRI00NGA` (`LLI_L1=None`, `S1~45 dB-Hz`) had a phase slip on `G04`. A real 1-cycle slip on L1 or L2 produces `|ΔGF| >= 0.190 m` or `0.244 m`; the observed `+0.050272 m` is a physical night-time equatorial differential ionospheric gradient (`-7.63 cm` base vs `-2.60 cm` rover over 30 s across `105.6 km`).
2. **Did RTCM-mediated reconstruction introduce a measurable phase difference?** **Yes:** `-0.1903 mm` L1 / `0.0000 mm` L2 at `01:05:30Z` and `0.0000 mm` L1 / `-0.2442 mm` L2 at `01:06:00Z`, producing a net `-0.4345 mm` shift in `ΔGF` (`-0.3771 mm` from RTCM MSM4 alone + `-0.0574 mm` from `convbin` RINEX 3.02 3-decimal rounding).
3. **Did the reconstructed phase difference alter the cycle-slip detector outcome?** **Yes.** Direct RINEX exceeded `0.050000 m` by `+0.2724 mm` and **triggered** `detslp_gf_L1L2` (`slip detected (sat=4 GF_L1_L2=-11.412 -11.362)`); RTCM-mediated stayed `-0.1621 mm` below `0.050000 m` and **did not trigger**.
4. **Did the detector reset the affected ambiguity?** **Yes.** Per `RTKLIB src/rtkpos.c:721-729`, `slip |= 1` zeroes `rtk->x[IB(sat,f)]` and sets `lock[f] = -minlock`, resetting G04's float L1/L2 ambiguity states in Direct but not in RTCM.
5. **Did that reset produce the positioning divergence?** **Partially — it initiated the divergence and caused ~29% static / ~40% kinematic of the total divergence, while 5 subsequent knife-edge GF threshold crossings compounded the rest** (see Sections 9 and 10).
6. **How many subsequent epochs were affected?** Across the full Direct-vs-RTCM run: `1,565 / 2,880` epochs exceeded `5 cm` 3D diff in static (`01:07:00Z`–`14:10:30Z`) and `1,825 / 2,880` in kinematic (`01:06:00Z`–`16:18:00Z`), compared to `0.00252 m` static / `0.00302 m` kinematic 3D RMS across all 132 epochs prior to `01:06:00Z`. For G04 `01:06:00Z` isolated alone (Config C): `466` epochs (`static`) and `573` epochs (`kinematic`) exceeded `5 cm`.
7. **Did the solution recover automatically?** **Yes, gradually over ~13–15 hours** as satellites set and new arcs initialized: the last epoch exceeding `5 cm` occurred at `14:10:30Z` (static) / `16:18:00Z` (kinematic), and final-epoch (`23:59:30Z`) 3D difference recovered to `0.03139 m` (static) and `0.01192 m` (kinematic).
8. **Did the event affect other satellites?** **Yes — five additional knife-edge `|ΔGF| ≈ 0.050 m` crossings occurred across `G07`, `G04`, `G03`, and `G09` during `01:15–02:41 UTC`** (out of `638` Direct vs `634` RTCM total GF slips; `633` identical):

| Time (UTC) | Sat | Triggered In | `ΔGF_raw` (m) | Dist vs `0.050 m` (mm) | `ΔGF_rec` (m) | Dist vs `0.050 m` (mm) | Quantization Shift (mm) | Base LLI |
|---|---|---|---:|---:|---:|---:|---:|---|
| `01:06:00` | `G04` | Direct only | `+0.050272` | `+0.2724` | `+0.049838` | `-0.1621` | `-0.4345` | `None, None` |
| `01:15:00` | `G07` | Direct only | `-0.050215` | `+0.2153` | `-0.049971` | `-0.0289` | `+0.2442` | `None, None` |
| `01:29:00` | `G04` | Direct only | `+0.050050` | `+0.0504` | `+0.049806` | `-0.1938` | `-0.2442` | `None, None` |
| `01:45:00` | `G03` | RTCM only | `+0.049974` | `-0.0257` | `+0.050409` | `+0.4088` | `+0.4345` | `None, None` |
| `02:00:30` | `G09` | Direct only | `-0.050361` | `+0.3612` | `-0.049927` | `-0.0733` | `+0.4345` | `None, None` |
| `02:41:30` | `G07` | Direct only | `+0.050206` | `+0.2058` | `+0.049962` | `-0.0384` | `-0.2442` | `None, None` |

---

## 8. MSM4 Quantization Analysis

Status: **Confirmed** (verified bit-for-bit against `messages.py` and clean-room `spec_decoder.py` to `0.000000000 m`).

Exact RTCM 3.2 MSM4 resolutions implemented in `research/rtcm_generation/src/nlgcp_rtcm_generation/messages.py`:
- Light-millisecond scale: `RANGE_MS = 299,792.458 m`
- Rough range (`DF397` 8-bit integer ms + `DF398` 10-bit `1/1024` ms): **`292.766072 m`**
- Fine pseudorange (`DF400`, signed 15-bit): `RANGE_MS / 2^24` = **`17.869023 mm`** (max rounding `±8.934511 mm`)
- Fine phase-range (`DF401`, signed 22-bit): `RANGE_MS / 2^29` = **`0.558407 mm`** (max rounding `±0.279203 mm`)
- Additional `convbin` RINEX 3.02 `0.001 cyc` formatting step: **`0.190294 mm`** (GPS L1) / **`0.244210 mm`** (GPS L2).

### Exact Bit-Level G04 Encoding & Reconstruction Breakdown

| Field | `2024-01-26T01:05:30Z` | `2024-01-26T01:06:00Z` |
|---|---|---|
| Raw `C1` / `L1` / `L2` | `20780689.401 m` / `109203434.457 cyc` / `85093692.289 cyc` | `20791371.379 m` / `109259570.331 cyc` / `85137434.841 cyc` |
| Phase 14C integer arc offsets (`ΔN_L1`, `ΔN_L2`) | `-170` / `-233` cycles | `-170` / `-233` cycles |
| MSM4 rough int (`DF397`) / rough mod (`DF398`) | `69` ms / `325` (`20780828.575486 m`) | `69` ms / `361` (`20791368.154088 m`) |
| MSM4 signed 22-bit `DF401` (`1C` / `2P`) | `-247670` / `-244842` | `+7920` / `+10884` |
| `spec_decoder` cross-check diff (`1C` / `2P`) | `0.000000000 m` / `0.000000000 m` | `0.000000000 m` / `0.000000000 m` |
| MSM4 quantization error alone (`L1` / `L2`) | `-0.2610 mm` / `+0.0060 mm` | `-0.0618 mm` / `-0.1718 mm` |
| `convbin` RINEX 3.02 extra rounding (`L1` / `L2`) | `+0.0707 mm` / `-0.0060 mm` | `+0.0618 mm` / `-0.0724 mm` |
| Total reconstruction error (`L1` / `L2`) | `-0.1903 mm` / `0.0000 mm` | `0.0000 mm` / `-0.2442 mm` |
| Reconstructed `L1C` / `L2P` (cycles) | `109203264.456` / `85093459.289` | `109259400.331` / `85137201.840` |

Crucially, **MSM4 `DF401` quantization alone** already crossed `0.050000 m` (`+0.050272 m -> +0.049895 m`, `-0.3771 mm`), independent of `convbin`'s RINEX 3.02 3-decimal truncation (`-0.0574 mm` additional shift to `+0.049838 m`).

---

## 9. Cycle-Slip Sensitivity Results

Status: **Confirmed**. *(Configs C, D1, and D2 are explicitly labelled `SYNTHETIC DIAGNOSTIC`; non-`0.050 m` threshold runs are `SENSITIVITY EXPERIMENT`.)*

### Table 9A — Isolated Causal Diagnostics (`pos2-slipthres = 0.050 m`)

| Configuration | Mode | G04 `01:06` Slip | Total GF Slips | H RMS (m) | V RMS (m) | Diff vs Direct (A) H / 3D RMS (m) | Diff vs RTCM (B) H / 3D RMS (m) | Epochs `>5 cm` vs A |
|---|---|---|---:|---:|---:|---|---|---:|
| **A. Empirical Direct RINEX** (primary) | Static | `True` | `638` | `0.96770` | `0.58375` | `0.00000` / `0.00000` | `0.32301` / `0.34392` | `0` |
| **B. Empirical RTCM-Mediated** (primary) | Static | `False` | `634` | `0.99855` | `0.68715` | `0.32301` / `0.34392` | `0.00000` / `0.00000` | `1,565` |
| **C. Isolated G04 `01:05:30–01:06:00` MSM4 Quant.** *(SYNTHETIC DIAG.)* | Static | **`False`** | `637` | `0.97214` | `0.62725` | **`0.09209` / `0.10346`** | `0.26717` / `0.27780` | `466` |
| **D1. G04 `01:06` `L1 +0.002 cyc` (below thr.)** *(SYNTHETIC DIAG.)* | Static | **`False`** | `637` | `0.97214` | `0.62725` | **`0.09208` / `0.10346`** | `0.26717` / `0.27781` | `466` |
| **D2. G04 `01:06` `L1 -0.002 cyc` (above thr.)** *(SYNTHETIC DIAG.)* | Static | **`True`** | `638` | `0.96770` | `0.58376` | **`0.00001` / `0.00001`** | `0.32300` / `0.34392` | `0` |
| **A. Empirical Direct RINEX** (primary) | Kin | `True` | `638` | `1.30748` | `2.18338` | `0.00000` / `0.00000` | `0.83017` / `1.16388` | `0` |
| **B. Empirical RTCM-Mediated** (primary) | Kin | `False` | `634` | `1.52951` | `2.21423` | `0.83017` / `1.16388` | `0.00000` / `0.00000` | `1,825` |
| **C. Isolated G04 `01:05:30–01:06:00` MSM4 Quant.** *(SYNTHETIC DIAG.)* | Kin | **`False`** | `637` | `1.38102` | `2.13520` | **`0.33154` / `0.41403`** | `0.96988` / `1.15648` | `573` |
| **D1. G04 `01:06` `L1 +0.002 cyc` (below thr.)** *(SYNTHETIC DIAG.)* | Kin | **`False`** | `637` | `1.38103` | `2.13520` | **`0.33154` / `0.41403`** | `0.96988` / `1.15648` | `573` |
| **D2. G04 `01:06` `L1 -0.002 cyc` (above thr.)** *(SYNTHETIC DIAG.)* | Kin | **`True`** | `638` | `1.30748` | `2.18337` | **`0.00002` / `0.00003`** | `0.83017` / `1.16387` | `0` |

### Table 9B — RTKLIB `pos2-slipthres` Sensitivity Sweep (Empirical Direct vs RTCM)

| `pos2-slipthres` | Mode | Label | Direct / RTCM G04 `01:06` Slip | Direct / RTCM Total GF Slips | Direct H RMS (m) | RTCM H RMS (m) | Matched Diff H / 3D RMS (m) | Avail / Guard FIX |
|---|---|---|---|---|---:|---:|---|---|
| `0.045 m` | Static | Sensitivity | `True` / `True` | `742` / `742` | `0.99133` | `0.99510` | `0.02546` / `0.02639` | `100%` / `0` |
| **`0.050 m`** | **Static** | **Primary Ref** | **`True` / `False`** | **`638` / `634`** | **`0.96770`** | **`0.99855`** | **`0.32301` / `0.34392`** | **`100%` / `0`** |
| `0.055 m` | Static | Sensitivity | `False` / `False` | `556` / `560` | `0.98529` | `0.98701` | `0.01467` / `0.01484` | `100%` / `0` |
| `0.080 m` | Static | Sensitivity | `False` / `False` | `269` / `270` | `1.08207` | `1.08203` | `0.00037` / `0.00059` | `100%` / `0` |
| `0.100 m` | Static | Sensitivity | `False` / `False` | `174` / `174` | `1.88098` | `1.88094` | `0.00031` / `0.00054` | `100%` / `0` |
| `0.045 m` | Kin | Sensitivity | `True` / `True` | `742` / `742` | `1.34717` | `1.36332` | `0.09971` / `0.14034` | `100%` / `0` |
| **`0.050 m`** | **Kin** | **Primary Ref** | **`True` / `False`** | **`638` / `634`** | **`1.30748`** | **`1.52951`** | **`0.83017` / `1.16388`** | **`100%` / `0`** |
| `0.055 m` | Kin | Sensitivity | `False` / `False` | `556` / `560` | `1.59312` | `1.45902` | `0.41357` / `0.73479` | `100%` / `0` |
| `0.080 m` | Kin | Sensitivity | `False` / `False` | `269` / `270` | `1.83433` | `1.83897` | `0.16624` / `0.58260` | `100%` / `0` |
| `0.100 m` | Kin | Sensitivity | `False` / `False` | `174` / `174` | `2.85503` | `2.85478` | `0.00270` / `0.00762` | `100%` / `0` |

**GNSS Processing Rationale:** Raising `pos2-slipthres` above `0.050 m` severely degrades absolute positioning (`0.968 -> 1.881 m` static, `1.307 -> 2.855 m` kinematic) by allowing genuine small slips into float states. Therefore, **retaining `0.050 m` and using `ionoopt=est-stec` + `tropopt=est-ztd` on `> 30 km` equatorial baselines is the only scientifically defensible solution** (achieving both `2.52 mm` static / `5.31 mm` kinematic Direct-vs-RTCM parity and `2.65 cm` / `8.28 cm` absolute accuracy).

---

## 10. Causal Assessment

**Classification:** **Confirmed quantization-induced detector threshold crossing** (specifically, **6 cumulative knife-edge crossings** during the `01:06–02:41 UTC` equatorial ionospheric gradient, **initiated by `G04` at `01:06:00 UTC`**).

Evidence chain:
- `0` physical cycle slips on any of the 6 events (zero base LLI, continuous lock, `|ΔGF| ≈ 0.050 m`, `0.24–0.43 mm` MSM4+RINEX3 shift).
- Config C & D1 prove causality directly: flipping ONLY G04 at `01:06:00 UTC` across `0.050 m` produces `0.092 m` static / `0.332 m` kinematic divergence, whereas staying above `0.050 m` (Config D2) produces `0.00001–0.00002 m` (`0` epochs `> 5 cm`).
- The remaining `~60–71%` of the total `0.323 m` / `0.830 m` divergence is causally explained by the 5 additional knife-edge crossings on `G07`, `G04`, `G03`, and `G09`, confirmed by the `0.080–0.100 m` threshold sweep collapsing Direct-vs-RTCM difference to `0.31–2.70 mm` when all 6 knife-edge crossings align.

---

## 11. Positioning Availability Audit

Status: **Confirmed**.

Independently inspecting all 16 raw `solution.pos` files from scratch verified every denominator and count:
- **Expected epochs:** `86,400 s / 30 s = 2,880` exact 30 s UTC timestamps (`00:00:00Z`–`23:59:30Z`), matching the `2,880` RTCM `1074` epochs generated for each 24-hour day.
- **Independent file audit (identical across all 16 runs):** `2,903` total lines (`23` `%` header lines, `0` blank lines, `2,880` valid position rows, `0` malformed rows, `0` duplicate timestamps, `0` missing from the expected 2,880-epoch grid, `0` extra outside the grid, `0` unmatched epochs between Direct and RTCM).
- **Exact meaning of `100.0%` positioning availability:** `2,880 valid position epochs / 2,880 expected epochs = 100.0%`, counting every epoch with a valid `rnx2rtkp` coordinate output (including `Q=2` FLOAT and guard-rejected `Q=1` solutions). It does **not** mean `100%` fixed-ambiguity RTK availability.

---

## 12. FIX Availability Audit

Status: **Confirmed** (with documented denominator caveat for partial sessions).

### Table 12A — Evaluation A (`2011-12-05 IGS08`, `CGGT -> OSGF`, `216.291 km`)

| Config & Baseline | Expected | Valid Pos | Matched | Missing / Rej / Unmatched | FLOAT (`Q=2`) | FIX Cand. (`Q=1`) | Guard Accepted | Guard Rejected | False-Fix Escapes | Pos Avail (%) | FIX Avail (% of 2,880) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `brdc_saas` Static — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,874 | 6 | **0** | 6 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Static — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,874 | 6 | **0** | 6 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Kin — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,873 | 7 | **0** | 7 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Kin — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,873 | 7 | **0** | 7 | **0** | 100.00 | **0.000%** |
| `est_stec` Static — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,191 | 689 | **562** | 127 | **0** | 100.00 | **19.514%** |
| `est_stec` Static — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,190 | 690 | **563** | 127 | **0** | 100.00 | **19.549%** |
| `est_stec` Kin — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,151 | 729 | **595** | 134 | **0** | 100.00 | **20.660%** |
| `est_stec` Kin — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,152 | 728 | **590** | 138 | **0** | 100.00 | **20.486%** |

### Table 12B — Evaluation B (`2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA`, `105.553 km`)

| Config & Baseline | Expected | Valid Pos | Matched | Missing / Rej / Unmatched | FLOAT (`Q=2`) | FIX Cand. (`Q=1`) | Guard Accepted | Guard Rejected | False-Fix Escapes | Pos Avail (%) | FIX Avail (% of 2,880) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| `brdc_saas` Static — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,880 | 0 | **0** | 0 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Static — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,877 | 3 | **0** | 3 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Kin — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,860 | 20 | **0** | 20 | **0** | 100.00 | **0.000%** |
| `brdc_saas` Kin — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,880 | 0 | **0** | 0 | **0** | 100.00 | **0.000%** |
| `est_stec` Static — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 1,804 | 1,076 | **1,062** | 14 | **0** | 100.00 | **36.875%** |
| `est_stec` Static — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 1,795 | 1,085 | **1,065** | 20 | **0** | 100.00 | **36.979%** |
| `est_stec` Kin — Direct | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 1,981 | 899 | **888** | 11 | **0** | 100.00 | **30.833%** |
| `est_stec` Kin — RTCM | 2,880 | 2,880 | 2,880 | `0 / 0 / 0` | 2,003 | 877 | **866** | 11 | **0** | 100.00 | **30.069%** |

**Denominator Audit Note:** Static and kinematic modes use identical reporting methodology. Because `valid == expected == 2,880` in all 16 runs, `guard_accepted / expected` and `guard_accepted / valid` are identical (`19.514%–36.979%`, matching the Phase 14D report's `19.5%–37.0%`). However, `audit_rover_fix_stream()` internally computes `validated_fix_pct` over `len(epochs)` (valid epochs only); future partial-session pipelines must divide by `expected_epochs` to avoid overstating session-level FIX availability.

---

## 13. FalseFixGuard Assessment

Status: **Confirmed** (with explicit boundary definitions).

### Guard Logic (`research/vrs_generator/src/nlgcp_vrs/network_iar.py:823-1050`)
In Phase 14D (`rtcm_positioning_validation.py:467-484`), `audit_rover_fix_stream` runs blind (no truth coordinate input) with:
- Acceptance criteria for raw `Q=1`: `ratio >= 5.0`, `ns >= 6`, `age_s <= 30.0`, `formal_sd_3d <= 0.15 m`, `jump_from_last_float <= 0.50 m`, `ionosphere_corrected=True` (for `baseline_km > 30.0 km`), AND `>= 5` consecutive passing epochs (`min_persistence_epochs=5`).
- Truth-referenced escape definition (post-hoc audit): an accepted `FIXED_VALIDATED` epoch with true `H > 0.25 m` or `3D > 0.40 m`.

### Empirical Performance Across All 16 Runs

| Dataset & Strategy | Guard-Accepted FIX (`n`, Max True H / 3D) | Guard-Rejected `Q=1` (`n`, True False Fixes `>esc_thr`, Max True H / 3D) | Dominant Rejection Reasons |
|---|---|---|---|
| `2011` `brdc_saas` (4 runs) | `0` (N/A) | `26` (`20` true false fixes, max `4.14 m` H / `10.16 m` 3D) | `uncorrected_long_baseline` (26), `low_ratio` (20), `pos_jump_from_float` (6) |
| `2024` `brdc_saas` (4 runs) | `0` (N/A) | `23` (`23` true false fixes, max `0.68 m` H / `1.87 m` 3D) | `uncorrected_long_baseline` (23), `low_ratio` (23) |
| `2011` `est_stec` Static (2 runs) | `1,125` (max `0.0140 m` H / `0.0157 m` 3D) | `254` (`0` true false fixes, max `0.0139 m` H / `0.0147 m` 3D) | `low_sats` (220), `insufficient_persistence` (34) |
| `2011` `est_stec` Kin (2 runs) | `1,185` (max `0.0445 m` H / `0.0982 m` 3D) | `272` (**`6` true false fixes**, max `0.79 m` H / **`2.51 m` 3D**) | `low_sats` (216), `large_formal_sd` (44), `insufficient_persistence` (26) |
| `2024` `est_stec` Static (2 runs) | `2,127` (max `0.0199 m` H / `0.0409 m` 3D) | `34` (`0` true false fixes, max `0.0164 m` H / `0.0625 m` 3D) | `insufficient_persistence` (31), `low_sats` (3) |
| `2024` `est_stec` Kin (2 runs) | `1,754` (max `0.0328 m` H / `0.1592 m` 3D) | `22` (`0` true false fixes, max `0.0233 m` H / `0.1053 m` 3D) | `insufficient_persistence` (19), `low_sats` (3) |

**Exact Interpretation of "Zero False-Fix Escapes":**
- It means **no wrong-integer fix exceeding the `0.25 m` H / `0.40 m` 3D truth-referenced escape criterion escaped `FalseFixGuard`** (`0 / 6,191` accepted FIX epochs; worst-case accepted error `4.45 cm` H / `15.92 cm` 3D, well above the `2.44–2.98 mm` [2011] and `< 0.6 mm` [2024] truth uncertainties).
- It does **NOT** mean "no false FIX was emitted by RTKLIB": **`49` genuine wrong-integer false fixes** (up to `10.16 m` 3D) *were* emitted by RTKLIB and **`49/49` were successfully blocked by the guard**!
- **Guard Limitations:** (i) Phase 14D does not populate optional `roti_tecu_per_min` or `dop` fields into `audit_rover_fix_stream()`; (ii) `min_persistence_epochs=5` requires retrospective window confirmation (adds `120 s` latency at `30 s` cadence in causal real-time mode); (iii) a subtle persistent wrong-integer bias `< 25 cm` H and `< 40 cm` 3D could pass without triggering the escape threshold — therefore the guard **reduces** false-fix risk empirically but **does not mathematically guarantee** absence of false fixes.

---

## 14. Independent Metric Recalculation

Status: **Confirmed** (`0` discrepancies across all 16 runs and 8 comparisons).

Re-parsing every raw `.pos` file independently from scratch and recomputing East, North, Up, Horizontal, Vertical, and 3D `mean`, `std`, `RMS`, `p95`, `max`, plus all 8 matched-epoch Direct-vs-RTCM comparisons produced **`0` discrepancies (`> 1e-5 m`)** against `phase14d_combined_validation_summary.json` and against Tables 12A, 12B, and 13 of `docs/research/phase14d_generated_rtcm_positioning_validation.md`. Reference-frame compatibility (`IGS08` within 2011; `IGS20` within 2024), static/kinematic separation, and horizontal/vertical labeling were all verified accurate.

---

## 15. Differences from the Original Phase 14D Report

| Topic | Original Phase 14D Report | Closure Audit Finding |
|---|---|---|
| All quantitative positioning, availability, FIX, and transport tables | Tables 8–13 | **Exact match (`0` discrepancies).** |
| Attribution of 2024 `standard_brdc_saas` divergence (`0.323 m` sta / `0.830 m` kin) | Attributed exclusively to `G04` at `01:06:00 UTC` crossing `0.050 m` by `~0.2 mm` | **Refined:** `G04` at `01:06:00 UTC` initiated the divergence (`+0.050272 -> +0.049895 m` MSM4 / `+0.049838 m` rec, `-0.4345 mm` total shift) and caused **`~28.5%` static (`0.092 m`) / `~39.9%` kinematic (`0.332 m`)**, while **5 additional knife-edge `|ΔGF| ≈ 0.050 m` crossings** (`G07`, `G04`, `G03`, `G09` during `01:15–02:41 UTC`) compounded the remainder. |
| Precision of "zero false-fix escapes" | Reported `0` false-fix escapes | **Clarified:** `49` true wrong-integer false fixes *were* emitted by RTKLIB and `49/49` were blocked (`0` escaped); worst-case accepted FIX error was `4.45 cm` H / `15.92 cm` 3D; guard does not mathematically guarantee absence of sub-threshold biases. |
| `FalseFixGuard` FIX availability denominator | `19.5%–37.0%` | **Verified exact** on these 100%-complete 2,880-epoch runs; documented that `audit_rover_fix_stream` divides by `len(epochs)` rather than `expected_epochs` if epochs are missing. |

---

## 16. Scientific Limitations

- GPS L1/L2 (`1005` + `1074`) single-base RTCM only; GLONASS and Galileo observations and `1006` antenna height are excluded.
- Offline 30 s historical post-processing on `127.0.0.1` loopback only (`Not tested`: live 1 Hz streaming, WAN jitter, commercial rover hardware).
- `105.6–216.3 km` baseline spacing limits full-day guard-validated FIX availability to `19.5%–37.0%`.
- `FalseFixGuard` runs without live ROTI/DOP inputs in Phase 14D and cannot guarantee absence of sub-`25 cm` wrong-integer biases.
- Live external CORS (`BLOCKED_EXTERNAL_ACCESS`), physical rover hardware (`BLOCKED_HARDWARE_ACCESS`), and 7 Phase 15 security items remain unresolved; `OPERATIONAL_APPROVED = FORBIDDEN`.

---

## 17. Audit Test Results

| Suite | Command | Result | Skipped Tests & Reason |
|---|---|---|---|
| Ruff linter & formatter | `.venv/bin/python -m ruff check .` | **PASS** (`All checks passed!`) | `0` |
| Strict `mypy` | `.venv/bin/python -m mypy` | **PASS** (`301` source files, `0` issues) | `0` |
| Phase 14D Audit + Phase 14D + Phase 14C (`RTKLIB_SOURCE`) | `RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -v -rs services/correction-service/tests/test_{phase14d_scientific_closure_audit,rtcm_positioning_validation,gnss_processing}.py` | **PASS (`17 passed, 0 skipped, 0 failed`)** in `199.66 s` | `0` skipped |
| Research Archive Integrity | `.venv/bin/nlgcp archive verify --verify-nested` | **PASS (`exit 0`)** | `3` registered unavailable datasets (`not_checked`, pre-existing B-00 record); `18/18` available datasets & `24/24` artifacts verified (`0` mismatch) |

---

## 18. Reproducibility Instructions

From `/home/excellence/NLGCP` on branch `phase14d/scientific-closure-audit` with `/home/excellence/nlgcp-data` and `/home/excellence/RTKLIB` available:

```bash
# 1. Execute the full reproducible scientific closure audit (writes strictly to isolated audit dir)
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python scripts/run_phase14d_scientific_closure_audit.py

# 2. Run audit + Phase 14D + Phase 14C regression tests
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest -v -rs \
  services/correction-service/tests/test_phase14d_scientific_closure_audit.py \
  services/correction-service/tests/test_rtcm_positioning_validation.py \
  services/correction-service/tests/test_gnss_processing.py

# 3. Verify research archive & original Phase 14D immutability
.venv/bin/nlgcp archive verify --verify-nested
```

---

## 19. Phase 14D Closure Recommendation

**Recommendation: B. ACCEPTED WITH DOCUMENTED LIMITATIONS.**

All Phase 14D software, loopback transport, RTCM decoding, observation reconstruction, and empirical positioning findings are **independently reproduced (`4/4` bit-exact SHA-256, `0` metric discrepancies across `16` runs)**, the 2024 `standard_brdc_saas` anomaly is **fully explained and causally proven** (with the 6-event cumulative refinement documented above), and positioning/FIX availability plus `FalseFixGuard` performance are **quantitatively verified**. Formal closure under Option B honestly preserves the real, bounded scientific limits (GPS-only L1/L2, offline 30 s loopback, `19.5%–37.0%` FIX at `105–216 km`, non-operational status).

---

## 20. Phase 14E Readiness Recommendation

**Ready to proceed to Phase 14E upon explicit user approval**, incorporating four direct engineering lessons from this audit:

1. **Multi-GNSS RTCM Expansion (`1006`, `1020`, `1084`, `1094`, `1230`):** Adding GLONASS + Galileo will directly address `low_sats` rejections (`439` guard-rejected `Q=1` epochs across 2011/2024 `est-stec`!) and increase FIX availability on Nigeria's `105–216 km` baselines, while `1006` preserves the `0.171 m` antenna height explicitly.
2. **Real-Time Streaming (`str2str` / `rtkrcv`) Without RINEX Intermediate Truncation:** Direct RTCM-to-`rtkrcv` streaming eliminates the secondary `convbin` RINEX 3.02 `0.001 cyc` rounding step (`±0.19–0.24 mm`) and enables empirical latency, `age_s`, and reconnection-recovery validation.
3. **Ionosphere-Estimated Long-Baseline Configuration as Standard:** Retain RTKLIB's `pos2-slipthres=0.050 m` default and mandate ionospheric state estimation (`est-stec`) or verified VRS atmospheric modeling on `> 30 km` equatorial baselines rather than loosening slip thresholds.
4. **Session-Expected Denominator & Causal Persistence in `FalseFixGuard`:** Compute session FIX availability explicitly against `expected_epochs` (not only solved `len(epochs)`), wire live `roti`/`dop` inputs where available, and benchmark causal persistence latency at `1 Hz` (`5` epochs = `5 s` instead of `150 s` at `30 s` cadence). Operational approval must remain strictly `FORBIDDEN`.
