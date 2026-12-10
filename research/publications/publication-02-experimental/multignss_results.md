# Publication 2: Multi-GNSS Experimental Results & Phase 14E Scientific Audit

**Authoritative Run ID:** `phase14e-20261204T054439Z-ad9d64` (Branch `phase14/multignss-realtime-ntrip-validation`, implementation `ba2f3e8`, report `d1eef15`, closure records `7345899`)  
**Formal Closure Decision:** **`CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`**  
**Phase 14F Status:** **`PLANNED / NOT STARTED`**  
**Statistical Classification:** **Strictly descriptive** (`n = 1` day per station pair across `2` historical dates; `0` confidence intervals or hypothesis tests computed in Phase 14E).

---

## 1. Processing Engine & Common Experimental Configuration

- **Engine:** Unmodified pinned `RTKLIB v2.4.2-p13` (`71db0ffa…`; `rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`).
- **Fixed Solver Controls Across All `56/56` `.conf` Files (`phase14e_validation.py:181-244`):** `pos2-slipthres = 0.0500 m`, `pos2-gloarmode = off`, `pos1-elmask = 15°`, `pos1-soltype = forward`, `pos2-armode = continuous`, `pos2-arlockcnt = 5`, `pos2-arelmask = 20°`, `pos2-maxage = 30 s`, `stats-eratio1 = 100`.
- **Strategies:** `long_baseline_est_stec` (`est-stec`, `est-ztd`, `arthres = 5.0`) vs. `standard_brdc_saas` (`brdc`, `saas`, `arthres = 3.0`).
- **Frequencies:** `l1+l2` for `G` (`navsys=1`) and `G+R` (`navsys=5`); `l1+l2+l5` with non-destructive derived band-6/7/8 stripping (`_stage_rnx211_without_band678`, mitigating upstream `src/rinex.c:730` `10,595 km` Galileo `L6` overflow) for `G+E` (`navsys=9`) and `G+R+E` (`navsys=13`).
- **FIX Availability Denominator:** `guard_accepted_FIX / 2880 × 100` (`expected_epochs = 2,880` for 24 h at `30 s`), guarded by blind `FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5)` (`H > 0.25 m` or `3D > 0.40 m` post-hoc escape definition).
- **External Vault Note:** `${NLGCP_DATA_ROOT}` (`phase14e_validation_summary.json`, SHA-256 prefix `440c40afae9f…`) is unmounted in the current sandbox; all values below are transcribed verbatim from the signed independent recalculation (`0` discrepancies across all `56` `.pos` files in `phase14e_metric_reconciliation.md`), with fields stored only inside the unmounted JSON marked `[IN UNMOUNTED JSON]` rather than interpolated.

---

## 2. Constellation-by-Constellation Empirical Results (`56` Full-24h Runs)

### 2.1 Experiment 1: `2011_abuz_osgf_gr` (`2011-12-05 IGS08`, `ABUZ -> OSGF`, `235.623 km`, `G` vs. `G+R`, `16` runs)
*All `16` runs reused via `--resume-run-dir` (`wall_s = 0.0`). `G+R` solved `2,864/2,880` (`99.44%`) due to `brdc3390.11g.Z` starting at `00:08:00 UTC`; dividing by `2,880` avoided `+0.35 pp` artificial inflation.*

| Constellation | Strategy | Mode | Baseline | Mean Sats | Raw `Q=1` | Guard FIX (`/2880`) | Escapes | H RMS (m) | V RMS (m) | 3D RMS (m) | H p95 (m) | Dir vs RTCM Diff H / 3D (m) [Q Agree] |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| **`G`** | `est-stec` | Static | Direct / RTCM | `7.09 / 7.09` | `[JSON] / 1,865` | `[JSON]` / **`1,672 (58.056%)`** [FIX H `0.96 cm`] | `0 / 0` | `0.0436 / 0.0433` | `0.0729 / 0.0729` | `0.0850 / 0.0848` | `0.0303 / 0.0290` | **`0.00112 / 0.00223`** [`99.79%`] |
| **`G`** | `est-stec` | Kinematic | Direct / RTCM | `7.09 / 7.09` | `[JSON] / 1,708` | `[JSON]` / **`1,511 (52.465%)`** [FIX H `1.51 cm`] | `0 / 0` | `0.1034 / 0.1036` | `0.2306 / 0.2295` | `0.2527 / 0.2518` | `0.1811 / 0.1812` | **`0.00195 / 0.00419`** [`99.72%`] |
| **`G`** | `brdc_saas` | Static | Direct / RTCM | `7.09 / 7.09` | `33 / 33` | `0 / 0 (0.000%)` | `0 / 0` | `0.9642 / 0.9643` | `0.8513 / 0.8512` | `1.2862 / 1.2863` | `2.1395 / 2.1398` | `0.00023 / 0.00051` [`100.0%`] |
| **`G`** | `brdc_saas` | Kinematic | Direct / RTCM | `7.09 / 7.09` | `2 / 2` | `0 / 0 (0.000%)` | `0 / 0` | `1.5349 / 1.5357` | `1.6979 / 1.6932` | `2.2888 / 2.2859` | `2.7769 / 2.7792` | `0.00792 / 0.01292` [`100.0%`] |
| **`G+R`** | `est-stec` | Static | Direct / RTCM | `12.02 / 12.02` | `[JSON] / 1,833` | `[JSON]` / **`1,815 (63.021%)`** [FIX H `0.98 cm`] | `0 / 0` | `0.0716 / 0.0490` | `0.0365 / 0.0559` | `0.0803 / 0.0744` | `0.0270 / 0.0248` | `0.04787 / 0.05365` [`99.37%`] |
| **`G+R`** | `est-stec` | Kinematic | Direct / RTCM | `12.02 / 12.02` | `[JSON] / 1,802` | `[JSON]` / **`1,784 (61.944%)`** [FIX H `1.49 cm`] | `0 / 0` | `0.1218 / 0.0851` | `0.0978 / 0.0691` | `0.1562 / 0.1096` | `0.0750 / 0.0481` | `0.08660 / 0.11246` [`99.13%`] |
| **`G+R`** | `brdc_saas` | Static | Direct / RTCM | `12.02 / 12.02` | `18 / 18` | `0 / 0 (0.000%)` | `0 / 0` | `0.8593 / 0.8612` | `0.3679 / 0.3658` | `0.9348 / 0.9357` | `1.8259 / 1.8324` | `0.01115 / 0.01349` [`100.0%`] |
| **`G+R`** | `brdc_saas` | Kinematic | Direct / RTCM | `12.02 / 12.02` | `18 / 17` | `0 / 0 (0.000%)` | `0 / 0` | `1.0023 / 1.0023` | `0.8940 / 0.8929` | `1.3431 / 1.3423` | `1.8519 / 1.8534` | `0.02293 / 0.02600` [`99.97%`] |

**Key Finding (`2011 G+R`):** Adding GLONASS raised mean tracked satellites `7.09 -> 12.02`, eliminated `low_sats` guard rejections (`175` static / `168` kin → `0`), lifted `est-stec` guard FIX availability (`+4.97 pp` static, `+9.48 pp` kinematic), and cut kinematic RTCM 3D RMS **`-56.5%`** (`0.2518 -> 0.1096 m`).

### 2.2 Experiment 2: `2024_ekak_abfc_gre` (`2024-01-26 IGS20`, `EKAK00NGA -> ABFC00NGA`, `487.636 km`, `G` vs. `G+E` vs. `G+R+E`, `24` runs)
*All `24` runs solved `2,880/2,880` (`100.0%`). `9` runs (`G` all 8 + `G+E brdc sta dir`) had `wall_s = 0.0`; `15` ran fresh. RTCM `1084` skipped `10,902` L1-only GLONASS obs (`R06/R10/R23`), yielding `16.70 vs. 18.07` mean sats (`G+R+E`); `MAXPRNGAL=30` dropped `E31/E33/E34/E36`.*

| Constellation | Strategy | Mode | Baseline | Mean Sats | Raw `Q=1` | Guard FIX (`/2880`) | Escapes | H RMS (m) | V RMS (m) | 3D RMS (m) | H p95 (m) | Dir vs RTCM Diff H / 3D (m) [Q Agree] |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| **`G`** | `est-stec` | Static | Direct / RTCM | `7.55 / 7.54` | `[JSON] / 428` | `[JSON]` / **`418 (14.514%)`** [FIX H `2.11 cm`] | `0 / 0` | `0.0416 / 0.0414` | `0.1054 / 0.1049` | `0.1133 / 0.1128` | `0.0711 / 0.0712` | **`0.00086 / 0.00247`** [`99.90%`] |
| **`G`** | `est-stec` | Kinematic | Direct / RTCM | `7.55 / 7.54` | `[JSON] / 649` | `[JSON]` / **`639 (22.188%)`** [FIX H `3.58 cm`] | `0 / 0` | `0.3334 / 0.3939` | `0.3074 / 0.3007` | `0.4535 / 0.4956` | `0.9474 / 1.1103` | `0.07038 / 0.12195` [`99.93%`] |
| **`G`** | `brdc_saas` | Sta / Kin | Direct / RTCM | `7.55 / 7.54` | Sta `9/9`, Kin `0/1` | `0 (0.000%)` all | `0` | Sta `1.202/1.202`, Kin `2.312/2.341` | Sta `1.800/1.800`, Kin `3.672/3.590` | Sta `2.164/2.164`, Kin `4.339/4.285` | Sta `1.72`, Kin `4.12` | Sta `0.0016`, Kin `0.2598` |
| **`G+E`** | `est-stec` | Static | Direct / RTCM | `12.83 / 12.68` | `[JSON] / 117` | `[JSON]` / **`117 (4.062%)`** [FIX H `2.48 cm`] | `0 / 0` | `0.0520 / 0.0505` | `0.1031 / 0.0976` | `0.1154 / 0.1099` | `0.0424 / 0.0505` | `0.00898 / 0.01723` [`97.29%`] |
| **`G+E`** | `est-stec` | Kinematic | Direct / RTCM | `12.83 / 12.68` | `[JSON] / 188` | `[JSON]` / **`186 (6.458%)`** [FIX H `3.01 cm`] | `0 / 0` | `0.1588 / 0.0893` | `0.3304 / 0.1781` | `0.3666 / 0.1992` | `0.2754 / 0.1471` | `0.10392 / 0.30198` [`95.94%`] |
| **`G+E`** | `brdc_saas` | Sta / Kin | Direct / RTCM | `12.83 / 12.68` | `0 / 0` | `0 (0.000%)` all | `0` | Sta `1.294/1.260`, Kin `2.282/2.294` | Sta `1.828/1.767`, Kin `3.784/3.504` | Sta `2.240/2.170`, Kin `4.419/4.188` | Sta `3.03/2.76`, Kin `4.70/4.78` | Sta `0.2048`, Kin `0.2651` |
| **`G+R+E`** | `est-stec` | Static | Direct / RTCM | `18.07 / 16.70` | `[JSON] / 143` | `[JSON]` / **`142 (4.931%)`** [FIX H `2.48 cm`] | `0 / 0` | `0.0400 / 0.0421` | `0.1174 / 0.1132` | `0.1240 / 0.1208` | `0.0425 / 0.0460` | `0.00953 / 0.02351` [`98.09%`] |
| **`G+R+E`** | `est-stec` | Kinematic | Direct / RTCM | `18.07 / 16.70` | `[JSON] / 154` | `[JSON]` / **`150 (5.208%)`** [FIX H `2.96 cm`] | `0 / 0` | `0.0745 / 0.0671` | `0.1619 / 0.1591` | `0.1782 / 0.1727` | `0.1771 / 0.1428` | `0.01701 / 0.03156` [`96.15%`] |
| **`G+R+E`** | `brdc_saas` | Sta / Kin | Direct / RTCM | `18.07 / 16.70` | `0 / 0` | `0 (0.000%)` all | `0` | Sta `1.387/1.350`, Kin `1.965/1.923` | Sta `1.500/1.655`, Kin `3.204/3.860` | Sta `2.043/2.136`, Kin `3.758/4.313` | Sta `3.29/3.27`, Kin `4.07/4.06` | Sta `0.2507`, Kin `0.5411` |

**Critical Trade-Off Finding (`2024 ABFC 487.6 km`):** Adding Galileo & GLONASS slashed kinematic `est-stec` RTCM H RMS by **`-77.3%` (`G+E`)** and **`-83.0%` (`G+R+E`)** and cut kinematic max 3D error from `4.13 m` (`G`) to `0.87 m` (`G+R+E`), **but reduced full-vector LAMBDA guard FIX availability** (`14.51%/22.19%` → `4.06%–6.46%`) because enlarging the integer ambiguity vector without Partial Ambiguity Resolution (PAR) lowers the global ratio test on `487.6 km` equatorial baselines.

### 2.3 Experiment 3: `2024_ekak_phri_regression` (`2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA`, `105.553 km`, `G` vs. `G+R`, `16` runs)
*All `16` runs ran fresh (`wall_s > 0`, `2,880/2,880` solved). `PHRI00NGA` tracks `0` Galileo.*

| Constellation | Strategy | Mode | Baseline | Mean Sats | Raw `Q=1` | Guard FIX (`/2880`) | Escapes | H RMS (m) | V RMS (m) | 3D RMS (m) | Dir vs RTCM Diff H / 3D (m) [Q Agree] |
|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---|
| **`G`** | `est-stec` | Static | Direct / RTCM | `8.06 / 8.05` | `[JSON] / 1,085` | `[JSON]` / **`1,065 (36.979%)`** [FIX H `0.96 cm`] | `0 / 0` | `0.0259 / 0.0265` | `0.0307 / 0.0302` | `0.0401 / 0.0402` | **`0.00252 / 0.00327`** [`99.34%`] *(Exact 14D parity)* |
| **`G`** | `est-stec` | Kinematic | Direct / RTCM | `8.06 / 8.05` | `[JSON] / 877` | `[JSON]` / **`866 (30.069%)`** [FIX H `1.40 cm`] | `0 / 0` | `0.0833 / 0.0828` | `0.2613 / 0.2605` | `0.2743 / 0.2734` | **`0.00531 / 0.00930`** [`99.24%`] *(Exact 14D parity)* |
| **`G`** | `brdc_saas` | Sta / Kin | Direct / RTCM | `8.06 / 8.05` | Sta `0/3`, Kin `20/0` | `0 (0.000%)` all | `0` | Sta `0.968/0.999`, Kin `1.308/1.530` | Sta `0.584/0.687`, Kin `2.183/2.214` | Sta `1.130/1.212`, Kin `2.545/2.691` | Sta `0.32301`, Kin `0.83017` *(Exact 14D parity)* |
| **`G+R`** | `est-stec` | Static | Direct / RTCM | `13.47 / 12.18` | `[JSON] / 1,085` | `[JSON]` / **`1,068 (37.083%)`** [FIX H `0.96 cm`] | `0 / 0` | `0.0270 / 0.0232` | `0.0374 / 0.0347` | `0.0462 / 0.0417` | `0.01248 / 0.01437` [`99.93%`] |
| **`G+R`** | `est-stec` | Kinematic | Direct / RTCM | `13.47 / 12.18` | `[JSON] / 878` | `[JSON]` / **`871 (30.243%)`** [FIX H `1.41 cm`] | `0 / 0` | `0.0912 / 0.1005` | `0.2924 / 0.2890` | `0.3063 / 0.3060` | `0.03549 / 0.04532` [`99.76%`] |
| **`G+R`** | `brdc_saas` | Sta / Kin | Direct / RTCM | `13.47 / 12.18` | Sta `0/0`, Kin `0/1` | `0 (0.000%)` all | `0` | Sta `0.773/0.838`, Kin `1.319/1.114` | Sta `0.424/0.602`, Kin `1.034/1.349` | Sta `0.882/1.032`, Kin `1.676/1.750` | Sta `0.30676`, Kin `0.87227` |

---

## 3. BeiDou (`C`) Availability & Limitations

- **Observation Availability:** **`0` BeiDou observations** exist in any inspected 2011 (`NIGNET2011.zip`) or 2024 (`PHRI`, `EKAK`, `ABFC`, `MGBO` DOY 026) Nigerian RINEX 2.11 file, despite `1,080` BeiDou ephemeris records in `BRDC00IGS_R_20240260000_01D_MN.rnx.gz`.
- **Code Status:** RTCM `1124` is strictly `DECLARED` (`encoder_key = None`) in `registry.py`; `encode_multignss_single_base_rinex_to_rtcm()` explicitly rejects `C` fail-closed. BeiDou positioning performance is **`NOT MEASURED`**.

---

## 4. Phase 14E Closure Audit Reconciliations (Mandatory Provenance Disclosures)

1. **`184/184` vs. `174/174` `standard_brdc_saas` False-Fix Rejections (`EV-17`):** Independent sum across all `28` `brdc_saas` runs is **`184/184` (`100%`)** (`141` in 2011 + `19` in 2024 `ABFC` + `24` in 2024 `PHRI`, `0` escapes), reconciling the `-10` arithmetic error in the original `d1eef15` prose (`174/174`) without modifying the original report. Full 56-run `FalseFixGuard` rejection histogram: `low_sats = 716`, `insufficient_persistence = 273`, `uncorrected_long_baseline = 184`, `low_ratio = 136`, `large_formal_sd = 118`, `pos_jump_from_float = 8`, `disturbed_iono_roti = 0`, `poor_geometry_dop = 0`.
2. **`25/56` `wall_s = 0.0` Resume-Run Provenance:** Reused `.pos` files via `--resume-run-dir` (`16` 2011 + `8` 2024 `ABFC G` + `1` `ABFC G+E brdc sta dir`) after expanding timeout `600 s -> 2,400 s` for 3-frequency Galileo. `total_wall_s = 1,795.119 s` reflects only the resumed `31` fresh runs + RTCM/streaming/monitoring. Positioning accuracy is 100% unaffected.
3. **ROTI & PDOP Monitoring vs. Guard Trigger Status (`EV-18`):**
   - **Empirical Monitoring (`AVAILABLE`):** ROTI covered `99.83%` (`2,875/2,880` ep) across all 5 stations (`1.20%–3.30%` disturbed `>0.5 TECU/min`, max `1.60–2.61 TECU/min`). `G+E` cut mean PDOP **`-32.2%`** on `ABFC00NGA` (`2.325 -> 1.576`) and **`-30.5%`** on `EKAK00NGA` (`2.137 -> 1.486`); `G+E` DOP is honestly `UNAVAILABLE` where Galileo is absent (`OSGF`, `ABUZ`, `PHRI00NGA`).
   - **Empirical Guard Triggers:** **`0` `disturbed_iono_roti` and `0` `poor_geometry_dop` triggers** across all `56` runs (`6+6` rejections verified strictly on synthetic unit tests in `test_false_fix_guard_rejects_high_roti_and_poor_dop`).
