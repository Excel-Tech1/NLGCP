# Integer-Preserving Fixed-VRS Synthesis Research Report

**Project:** Nigeria GNSS Localised Correction Platform (NLGCP)  
**Research Sprint:** Integer-Preserving Fixed-VRS Synthesis  
**Date:** 2026-11-27  
**Branch:** `research/nlgcp-14-day-beta-sprint` (above `cca758e`)  
**Authoritative Classification:**
- **Implementation:** `IMPLEMENTED` ([fixed_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py), [network_iar.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/network_iar.py), [run_fixed_vrs_validation.py](file:///home/excellence/NLGCP/scripts/run_fixed_vrs_validation.py))
- **Unit & Synthetic Integration Testing:** `UNIT_TESTED` / `SYNTHETIC_VALIDATED` (`10/10` synthetic unit, multi-GNSS, fail-closed, 3-decoder, and end-to-end `Fixed-VRS -> RTCM -> RTKLIB` tests in [test_fixed_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/tests/test_fixed_vrs.py))
- **Authentic-Data Positioning Validation:** `AUTHENTIC_DATA_VALIDATED` / `INDEPENDENTLY_VALIDATED` (pinned unmodified `RTKLIB v2.4.2-p13` `rnx2rtkp` + `convbin` on preserved 2011 `IGS08`/`IGS05` and 2024 `IGS20` Nigerian NIGNET archives)
- **RTCM Protocol Cross-Decoding:** `INDEPENDENTLY_VALIDATED` across 3 independent decoder families (unmodified `RTKLIB v2.4.2-p13` `convbin` + native `input_rtcm3`, unmodified ESA/gAGE-UPC `gLAB v6.0.0`, NLGCP clean-room [spec_decoder.py](file:///home/excellence/NLGCP/research/rtcm_generation/src/nlgcp_rtcm_generation/spec_decoder.py)) — *protocol correctness does not imply positioning or ambiguity correctness*
- **Commercial Rover Hardware Interoperability:** `BLOCKED_HARDWARE_ACCESS` (not verified)
- **Operational Approval:** `NOT_APPROVED` (`OPERATIONAL_APPROVED = FORBIDDEN`; operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY` strictly preserved)
- **Machine-Readable Evidence Archive:** `/home/excellence/nlgcp-data/processed/rover-benchmark/fixed-vrs-validation/fixed_vrs_validation_summary.json`

---

## 1. Executive Summary

This sprint investigated why NLGCP's existing `ANCHOR_RELATIVE_FLOAT` Virtual Reference Station (VRS) synthesis ([experimental_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/experimental_vrs.py)) produced **`0` genuine RTK FIX epochs** across all prior B-02, B-02 v2, and B-03 evaluations — even when RTKLIB's `est-stec + est-ztd` estimator was enabled — and developed, implemented, and rigorously validated an independently selectable **Network-IAR-derived Integer-Preserving Fixed-VRS** synthesis engine (`nlgcp-fixed-vrs-v1.0`).

### Key Verified Findings

1. **Six Quantified Root Causes of Existing `ANCHOR_RELATIVE_FLOAT` VRS Failure (Audit Before Coding):**
   - Per-arc median subtraction destroys the arc-mean differential slant ionosphere (`dd_code_iono_rms_m = 1.1359–1.1903 m`), injecting unmodeled non-integer fractional offsets into carrier-phase double differences (DDs).
   - Unmodified `RTKLIB v2.4.2-p13` (`src/rtkpos.c:507`) scales `est-stec` ionospheric state variance proportionally to baseline length (`bl / 1e4`), collapsing VRS STEC process/prior noise to `~2.3 µm` on a `0.78 m` virtual baseline and making `vrs_ipp_est_stec` and `vrs_ipp_brdc` emit **identical** trace diagnostics (`ep=361, Q1=0, max_ratio=1.40, slip_GF=10, large_res=305`).
   - Unflagged auxiliary-subset transitions injected `10` spurious `slip_GF` events in a single 3-hour window (`06–09 UTC`).
   - `experimental_vrs.py` omitted the Keplerian relativistic satellite clock correction and per-station receiver-clock transmit-time separation (`2024 EKAK00NGA` receiver clock `-0.2819 ms` introduces `14–23 cm` geometric range error on inter-station baselines when ignored).
   - B-03's single-`delta_ZWD` narrow-lane solver collapsed asymmetric coastal-to-inland wet delays across `400–520 km` baselines (`CGGT->UNEC` `445.9 km`: `0/12` windows under 1-ZWD vs `11/12` under 2-ZWD).
   - Multi-GNSS frequency/constellation separation and GLONASS FDMA FCN/IFPB controls were absent.

2. **Network-Level Integer Narrow-Lane Verification (`583 / 583 = 100.0%` Exact Zero Triangle Closures):**
   - Upgrading network IAR to two independent station ZWDs ([solve_if_narrowlane_two_zwd](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/network_iar.py#L565-L779)) and per-station clock-consistent light-time geometry unlocked **`52/72`** (`2011-12-05 OSGF` withheld), **`46/72`** (`2011-12-05 CGGT` withheld), and **`52/84`** (`2011-03-20 OSGF` withheld) fixed baseline windows, with **`583 / 583` (`100.00%`) exact zero narrow-lane integer triangle closures (`N_AB + N_BC - N_AC == 0`)** across `115/115` checked triangle windows and `22` distinct Nigerian triangles (`197–650 km`), and **`0` cross-window mismatches**.
   - On solar-maximum `2024-01-26` (`IGS20`, `PHRI00NGA` withheld), clock-consistent two-ZWD IAR increased fixed reference windows from `0/13` (B-03) to **`10/24`**, while the strict convex-hull gate properly blocked extrapolation (`BLOCKED_INVALID_GEOMETRY`).

3. **First Genuine Centimetre-Level Guard-Validated VRS RTK FIX on Authentic Nigerian Data (Zero Escapes in Primary Configurations):**
   - **`2011-12-05 OSGF` (`IGS08`, 4-ref enclosing quad `ABUZ–BKFP–CGGT–UNEC`, `planar_lcm`, short-baseline `ionoopt=off`):**
     - **Static (`fixed_vrs_quad4_planar_sta_off_t5`):** Full-day H RMSE = **`0.3194 m`** (statistically significant improvements of **`+71.84%`** vs physical anchor `brdc` `1.1345 m` `[+0.381, +1.279] m`, **`+58.82%`** vs existing offline Float VRS `0.7757 m` `[+0.076, +0.782] m`, and **`+60.79%`** vs causal B-05 VRS `0.8147 m` `[+0.039, +0.908] m`). All `59/59` raw `Q=1` epochs were genuinely accurate (`H = 6.63 cm`, `0` raw false fixes), with **`14` guard-validated FIX epochs (`0` escapes, `H RMSE = 4.68 cm`, `V RMSE = 1.68 cm`, `max H = 5.66 cm`)**.
     - **Kinematic (`fixed_vrs_quad4_planar_kin_off_t5`):** Full-day H RMSE = **`1.2943 m`** (`median H = 0.4336 m`, `p95 H = 1.7300 m`), beating anchor `brdc` (`+8.16%`, `78.1%` epoch wins), offline Float VRS (`+27.67%`, `64.1%` wins), and statistically significantly beating causal B-05 VRS (`+39.46%`, 95% CI `[+0.017, +1.677] m`), with **`25` guard-validated FIX epochs (`0` escapes, `H RMSE = 14.77 cm`, `V RMSE = 18.25 cm`)**.
   - **`2011-03-20 OSGF` (`IGS05`, equinox + scintillation, 8-ref `dense8`):**
     - **`mar_fixed_vrs_planar_kin_est_stec_t5`:** **`189` guard-validated FIX epochs (`6.56%`, `0` escapes, `H RMSE = 2.31 cm`, `V RMSE = 11.74 cm`, `max H = 4.96 cm`)**.
     - **`mar_fixed_vrs_idw2_kin_off_t5` (pure `ionoopt=off`):** **`99/99` (`100%`) genuine FIX epochs (`3.44%`, `0` escapes, `H RMSE = 3.94 cm`, `V RMSE = 22.11 cm`, `max H = 5.96 cm`)**.

4. **Critical Honest Negative Findings & Practical Limits at 200–520 km Nigerian CORS Spacing:**
   - **Low Full-Day VRS FIX Availability (`0.5%–7.4%`):** Across `200–520 km` equatorial baselines, non-linear spatial ionospheric curvature exceeds planar/IDW linear predictability outside quiet morning/pre-dawn windows, and strict fail-closed dropping of unfixed satellites reduces mean satellites/epoch by `1.5–1.7` (`7.12 -> 5.63`), causing kinematic FLOAT/SINGLE spikes during post-sunset scintillation (`2011-12-05 quad4_idw2` had a `442 m` 4-satellite PDOP spike; `2011-03-20 dense8_planar` full-day kinematic H RMSE was `1.9813 m` vs `0.6397 m` for offline Float VRS despite `213` cm-level FIX epochs).
   - **Four Observed False-Fix Escape Clusters:** Explicitly dissected in Section 10: (a) vertical ZTD-height coupling (`17` escapes, `V = 37–47 cm`, `H = 14–26 cm`) on `quad4_planar_kin_est_stec_t5`; (b) unmodeled vertical bias (`12` escapes, `V = 57–62 cm`, `H = 13.7–14.4 cm`) at `03:19–03:24 UTC` on `mar_planar_kin_off_t5`; and (c) **genuine wrong-integer horizontal false-fix escapes (`H = 58.4–59.5 cm`)** at `17:31–17:33 UTC` when `min_fixed_aux_refs` was deliberately weakened to `1` (`anchor_handover`: `5` escapes; `sparse_1aux_idw2`: `3` escapes) — empirically proving why `min_fixed_aux_refs >= 2` is mandatory.
   - **Physical Anchor `est-stec + est-ztd` Remains Strictly Superior at Current Station Density:** At `197–216 km` spacing, verified physical-anchor `est-stec + est-ztd` (`arthres=5.0`) achieved `19.6%–36.2%` guard-validated FIX (`565–1,041` epochs, **`0` escapes** across all 3 campaigns) and `3.87 cm` static / `7.67–15.17 cm` kinematic full-day H RMSE, beating Fixed-VRS on full-day RMSE by `>700%`. Integer-preserving Fixed-VRS works mathematically and produces real centimetre fixes on authentic data, but **operationally useful full-day Fixed-VRS availability in Nigeria requires substantially denser CORS spacing (`<50–80 km`) and continuous-epoch Kalman network IAR**.

---

## 2. Existing VRS Architecture

Prior to this sprint, NLGCP contained two distinct, segregated VRS modules:

1. **Operational / Reviewed Phase 7 Geometry-Only VRS** ([pipeline.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/pipeline.py), native C [geometry.c](file:///home/excellence/NLGCP/research/vrs_generator/native/geometry.c)):
   - Operates strictly in `ZERO / VRS_GEOMETRY_ONLY` mode (promoted spatial model = `NONE`, operational approval = `FORBIDDEN`).
   - Translates nearest-anchor observations via exact RTKLIB-matched light-time + Sagnac + relativistic geometric range difference without atmospheric interpolation.
   - **Preserved completely untouched by this sprint.**

2. **Experimental Phase 7 Observation-Based VRS** ([experimental_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/experimental_vrs.py), [rtcm_bridge.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/rtcm_bridge.py)):
   - Uses an `ANCHOR_RELATIVE_FLOAT` ambiguity policy (`line 277`): selects the nearest reference station $A$ as anchor and shifts each dual-frequency GPS observation `(C1, P2, L1, L2)` to the autonomous epoch-0 SPP virtual location $V$:
     $$\tilde{P}_{k,V}^s = P_{k,A}^s + \Delta\rho_{A \to V}^s + \Delta T_{A \to V}^s + \gamma_k \widehat{\Delta I}_{1,A \to V}^{\text{float},s}, \qquad \tilde{L}_{k,V}^s = L_{k,A}^s + \frac{\Delta\rho_{A \to V}^s + \Delta T_{A \to V}^s - \gamma_k \widehat{\Delta I}_{1,A \to V}^{\text{float},s}}{\lambda_k}$$
     where $\gamma_1 = 1$, $\gamma_2 = (f_1/f_2)^2 \approx 1.646944$.
   - The differential ionospheric field $\widehat{\Delta I}_{1,A \to r}^{\text{float},s}$ comes from either Phase 6 offline `common_arc_sd_l1_iono()` (geometry-free phase minus per-arc median) or B-05 strictly causal `CausalNetworkDiffIonoTracker` (code-leveled + CODE DCB/IONEX calibrated).
   - Encodes virtual observations via [rtcm_bridge.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/rtcm_bridge.py) into RTCM 1005 + GPS MSM4 1074 with exact integer-cycle per-arc rebasing (`IntegerArcOffset`).
   - **Preserved completely untouched by this sprint** for exact backward compatibility and side-by-side benchmarking.

---

## 3. Original Technical Failure Analysis

Before modifying any source code, a forensic audit was performed directly on the preserved B-02 v2 (`2011-03-20 OSGF`), B-02 (`2024-01-26 PHRI00NGA`), and B-03 outputs, combined with line-by-line inspection of `experimental_vrs.py`, `rtcm_bridge.py`, `network_iar.py`, and unmodified `RTKLIB v2.4.2-p13` (`/home/excellence/RTKLIB/src/rtkpos.c`).

### 3.1 Forensic Observable & RTKLIB Trace Evidence (Phase 1 Audit)

| Observable Stream | Baseline (m) | Mean Common Sats | `dd_code_iono_rms` (m) | `dd_mw_frac_med` (cyc) | `sd_gf > 5 cm` Unflagged Steps | `dd_i1` Epoch Step RMS (mm) | Base Clock Offset (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `2011` Physical Anchor `CGGT` | 216,290.62 | 11.28 | 1.1790 | 0.2286 | 396 | 16.09 | 0.0000 |
| `2011` `vrs_zero_geom_only` | 0.78 | 6.02 | 1.2305 | 0.2287 | 287 | 16.31 | 0.0000 |
| `2011` `vrs_offline_ipp_idw2` | 0.78 | 6.01 | 1.1359 | 0.2291 | 170 | 14.95 | 0.0000 |
| `2011` `vrs_causal_b05_ipp` | 0.78 | 6.00 | 1.1698 | 0.2288 | 152 | 14.55 | 0.0000 |
| `2024` Physical Anchor `EKAK` | 105,552.66 | 9.32 | 1.1948 | 0.2322 | 603 | 22.74 | **-0.2819** |
| `2024` `vrs_zero_geom_only` | 4.56 | 6.08 | 1.1903 | 0.2363 | 227 | 14.49 | **-0.2819** |
| `2024` `vrs_offline_idw2` | 4.56 | 5.64 | 1.1636 | 0.2343 | 222 | 14.21 | **-0.2819** |
| `2024` `vrs_causal_b05_idw2` | 4.56 | 5.61 | 1.1618 | 0.2340 | 212 | 13.92 | **-0.2819** |

**RTKLIB `v2.4.2-p13` Level-3 Trace Diagnostic (`2011-03-20 OSGF`, `06:00–09:00 UTC`, `361` epochs):**

| Run Configuration | Epochs | Raw `Q=1` | Max Ratio | Median Ratio | `slip_GF` | `slip_LLI` | `large_res` | `amb_fail` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `anchor_est_stec` (`216.3 km`) | 361 | **112** | **9.10** | **3.10** | **0** | 43 | **0** | 248 |
| `vrs_zero_est_stec` (`0.78 m`) | 361 | 0 | 1.30 | 1.00 | 0 | 47 | 1,086 | 360 |
| `vrs_ipp_est_stec` (`0.78 m`) | 361 | 0 | 1.40 | 1.10 | **10** | 47 | **305** | 360 |
| `vrs_ipp_brdc` (`0.78 m`) | 361 | 0 | 1.40 | 1.10 | **10** | 47 | **305** | 360 |

### 3.2 Synthesis of the Six Root Causes

1. **Arc-Mean Ionospheric Removal Breaks Integer Ambiguities:** In `common_arc_sd_l1_iono()`, subtracting the per-arc median forces each satellite arc's time-mean $\widehat{\Delta I}_{1,A \to r}^s$ to zero. While this reduces temporal dispersion variance (helping FLOAT solutions), it leaves `>1.1 m` (`~6` L1 cycles) of unmodeled differential slant ionosphere in the carrier phases. Worse, any float-leveled bias error $\delta\hat{I}_1^s$ shifts rover DD L1 and L2 carrier-phase ambiguities by non-integer amounts $-\delta\hat{I}_1^s / \lambda_1$ and $-\gamma\delta\hat{I}_1^s / \lambda_2$, destroying the integer property of $\nabla\Delta N_1, \nabla\Delta N_2$ (even though Melbourne-Wübbena stays invariant because $\Delta P$ and $\Delta L$ carry opposite signs).
2. **RTKLIB `est-stec` Baseline-Length Variance Clamp (`src/rtkpos.c:507`):** In `udion()`, RTKLIB initializes and propagates per-satellite ionospheric states with $\sigma_I \propto \text{bl} / 10^4$. On the `216.3 km` physical anchor, `est-stec` freely absorbs `~2 m` of differential slant ionosphere (`0` `large_res`, `112` `Q=1`, `max_ratio=9.10`). On the `0.78 m` VRS baseline, RTKLIB clamps $\sigma_I \approx 2.3\,\mu\text{m}$, forcing STEC identically to zero and making `vrs_ipp_est_stec` and `vrs_ipp_brdc` produce bit-identical diagnostics (`large_res=305`, `Q=1=0`). Therefore, a short-baseline VRS **must** remove differential slant ionosphere to well below half a cycle (`< 5–8 cm`) *before* transmission — the rover cannot fix float-leveled VRS errors via `est-stec`.
3. **Unflagged Reference-Subset Discontinuities (`10` `slip_GF` Events):** When an auxiliary station enters or leaves a satellite's interpolation set at epoch $t$, its distinct arc median / receiver DCB causes a step jump in $\widehat{\Delta I}_{1,A \to V}^s$ without setting `LLI |= 1` or resetting RTCM MSM4 `lock_time_s = 0`. RTKLIB flags `slip_GF` (`10` times in 3 hours), resetting rover ambiguities.
4. **Missing Relativistic Clock & Per-Station Receiver-Clock Transmit Time:** `experimental_vrs.py` evaluated broadcast orbits without the IS-GPS-200 Keplerian relativistic clock term ($F e \sqrt{a} \sin E_k$, up to `~13 m` absolute, `~1–2 mm` differential across `200 km`) and ignored per-station receiver clock offsets in signal transmit time ($t_{\text{tx},B} = t_{\text{rx}} - P_{1,B}/c - \delta t^s$). On `2024-01-26`, `EKAK00NGA` had a `-0.2819 ms` receiver clock offset, creating `0.2819 ms × 500–800 m/s = 14–23 cm` geometric range error on inter-station baselines when both stations shared one transmit time — directly preventing narrow-lane LAMBDA resolution (`\lambda_{NL} = 10.7 cm`).
5. **Single-`delta_ZWD` Approximation Across Strong Humidity Gradients:** B-03's `solve_if_narrowlane_with_zwd()` modeled tropospheric wet delay using a single baseline parameter $\Delta\text{ZWD}$ (`(m_w^B - m_w^A)\Delta\text{ZWD}`), which is invalid when two stations have large independent wet-delay deviations from UNB3m (Nigeria's coastal humid south vs dry inland Harmattan differs by `12.6 cm` ZWD). Replacing 1-ZWD with 2-ZWD (`-m_w^A \delta\text{ZWD}_A + m_w^B \delta\text{ZWD}_B`) raised `2011-12-05` `CGGT->UNEC` (`445.9 km`) narrow-lane fixing from **`0/12` to `11/12`** windows.
6. **Missing Multi-GNSS Separation & GLONASS FDMA Guards:** Treating non-GPS constellations under GPS wavelengths or applying CDMA double-differencing to FDMA GLONASS without per-slot FCN $k \in [-7, +6]$ and calibrated receiver inter-frequency phase biases (IFPB) destroys integer phase structure.

---

## 4. Mathematical Formulation of the Selected Method

We select **Network-IAR-Derived Integer-Preserving Fixed-VRS Synthesis** (Wübbena et al. 1996; Vollath et al. 2000; Landau et al. 2002; Wanninger 2002; Odijk 2002), hardened with two-ZWD LAMBDA/PAR, cross-baseline triangle loop closures, continuous integer single-difference datum anchoring, uniform per-epoch auxiliary subset selection, and explicit multi-GNSS fail-closed gates.

### 4.1 Exact Clock-Consistent Geometry and Relativistic Satellite Clock

For any physical station $R$ with verified coordinate $\mathbf{x}_R$ and observed pseudorange $P_{1,R}^s$ at reception epoch $t_{\text{rx}}$, signal transmit time is iterated consistently with `RTKLIB satposs()` + `geodist()`:
$$t_{\text{tx},R}^s = t_{\text{rx}} - \frac{P_{1,R}^s}{c} - \delta t_{\text{sv}}^s(t_{\text{tx},R}^s), \qquad \delta t_{\text{sv}}^s(t) = a_{f0} + a_{f1}(t-t_{oc}) + a_{f2}(t-t_{oc})^2 + F e \sqrt{a}\sin E_k(t)$$
with $F = -4.442807633 \times 10^{-10}\,\text{s}\cdot\text{m}^{-1/2}$ and Sagnac Earth-rotation range $\rho_R^s = \|\mathbf{R}_z(\omega_E \rho_R^s/c)\mathbf{x}^s(t_{\text{tx},R}^s) - \mathbf{x}_R\|$. For VRS translation from anchor $A$ to virtual location $V$, the target transmit time $t_{\text{tx},V}^s$ is iterated at the identical reception epoch $t_{\text{rx}}$ using $P_{1,V}^s = P_{1,A}^s + (\rho_V^s - \rho_A^s) - c(\delta t_{\text{sv},V}^s - \delta t_{\text{sv},A}^s)$, guaranteeing $\Delta\rho_{A \to V}^s + \Delta(c\delta t_{\text{sv}})_{A \to V}^s$ matches RTKLIB to `< 1 µm`.

### 4.2 Reference-Only Two-ZWD Network Double-Difference IAR

Using strictly **reference stations only** (rover coordinates and observations are programmatically forbidden), for each CDMA constellation $C \in \{G, E\}$ with dual frequencies $(f_1, f_2)$ and anchor $A$ to auxiliary reference $B$:

1. **Slip-Free Pair-Arc Segmentation:** Common observations are segmented on gaps `> 1.5 \Delta t`, RINEX `LLI & 1` flags, half-cycle flags (`LLI & 2`, excluded), or geometry-free single-difference jumps `> 0.25 m`.
2. **Wide-Lane Resolution:** Elevation-weighted DD Melbourne-Wübbena (MW) resolves $\nabla\Delta N_{\text{WL},AB}^{ps} \in \mathbb{Z}$ with conservative gates (`min_epochs >= 12`, `frac <= 0.20 cyc`, `sigma <= 0.15 cyc`, bootstrapped probability `>= 0.999`).
3. **Two-ZWD Ionosphere-Free Narrow-Lane Estimation:** Defining $\alpha_1 = f_1^2/(f_1^2 - f_2^2)$, $\alpha_2 = f_2^2/(f_1^2 - f_2^2)$, $\lambda_{\text{NL}} = c/(f_1+f_2)$, and $y_{\text{IF},AB}^{ps} = \nabla\Delta\Phi_{\text{IF},AB}^{ps} - \nabla\Delta\rho_{AB}^{ps} - \nabla\Delta T_{\text{hydro},AB}^{ps} - \nabla\Delta T_{\text{wet,UNB3m},AB}^{ps}$:
   $$y_{\text{IF},AB}^{ps} - (\alpha_2 \lambda_2)\,\nabla\Delta N_{\text{WL},AB}^{ps} = -\nabla\Delta m_{w,A}^{ps}\,\delta\text{ZWD}_A + \nabla\Delta m_{w,B}^{ps}\,\delta\text{ZWD}_B + \lambda_{\text{NL}}\,\nabla\Delta N_{1,AB}^{ps} + \varepsilon_{\text{IF}}$$
   Solving jointly for $[\delta\text{ZWD}_A, \delta\text{ZWD}_B, \nabla\Delta\mathbf{N}_1]^T$ with a posteriori variance-factor scaling $s_0^2 = \max(1, \hat{\mathbf{v}}^T\mathbf{P}\hat{\mathbf{v}}/\text{dof})$, LAMBDA Z-decorrelation, Schnorr-Euchner ILS search, and Partial Ambiguity Resolution (PAR) enforces `ratio >= 3.0`, Teunissen bootstrapped success rate `P_B >= 0.995`, `post-fix IF RMS <= 0.025 m`, and `min_par_sats >= 4`.
4. **Triangle Loop-Closure Verification:** For every pair of auxiliary stations $(R_1, R_2)$ within `650 km`, the independent cross-baseline $R_1 \to R_2$ is solved identically and every shared satellite is verified against exact integer closure:
   $$\nabla\Delta N_{1,A \to R_1}^{ps} + \nabla\Delta N_{1,R_1 \to R_2}^{ps} - \nabla\Delta N_{1,A \to R_2}^{ps} \equiv 0$$
   Any non-zero closure rejects the offending satellite fail-closed.

### 4.3 Continuous Integer Single-Difference Datum & Code-Free Atmospheric Decomposition

Rather than re-referencing DD ambiguities at every 2-hour window (which would create pivot-switch phase steps), each baseline $A \to B$ maintains a continuous integer single-difference datum $(\tilde{N}_{1,AB}^s, \tilde{N}_{2,AB}^s) \in \mathbb{Z}^2$ indexed by `(sat, pair_arc)`:
- When a new datum group $g$ starts, an exact integer initialization $(N_{1,\text{init}}, N_{2,\text{init}}) \in \mathbb{Z}^2$ is chosen once from the rounded median of $(L_k - P_k/\lambda_k)$ on the reference satellite, and all satellites in the window receive $\tilde{N}_{1,AB}^s = \nabla\Delta N_{1,AB}^{ps} + N_{1,\text{init}} \in \mathbb{Z}$, $\tilde{N}_{2,AB}^s = \nabla\Delta N_{2,AB}^{ps} + N_{2,\text{init}} \in \mathbb{Z}$.
- Subsequent windows sharing any continuing slip-free satellite link onto the existing locked datum; any cross-window integer disagreement is rejected fail-closed (`cross_window_mismatches_rejected`).
- Because $(\tilde{N}_{1,AB}^s, \tilde{N}_{2,AB}^s)$ differs from true SD ambiguities only by a **satellite-independent, epoch-independent integer vector** $(K_{1,g}, K_{2,g}) \in \mathbb{Z}^2$, the ambiguity-reduced single-difference phases are:
  $$\tilde{\Phi}_{k,AB}^s(t) = \lambda_k\left(L_{k,B}^s(t) - L_{k,A}^s(t) - \tilde{N}_{k,AB}^s\right) - \Delta\rho_{AB}^s(t) - \Delta T_{\text{hydro},AB}^s(t)$$
- **Dispersive L1 Slant Ionosphere (Code-Free, DCB-Free, Median-Free):**
  $$\Delta I_{1,AB}^{\text{fixed},s}(t) = \frac{\tilde{\Phi}_{1,AB}^s(t) - \tilde{\Phi}_{2,AB}^s(t)}{\gamma - 1} - C_{I,AB,g}$$
  where $C_{I,AB,g}$ is a **single satellite-independent, epoch-independent constant** per `(baseline, datum_group)` that removes the arbitrary multi-metre initialization artifact $(K_{1,g}\lambda_1 - K_{2,g}\lambda_2)/(\gamma-1)$ while canceling identically to **exact zero** in every rover double difference and every epoch-to-epoch phase difference.
- **Non-Dispersive Wet Troposphere + Residual Orbit (Ionosphere-Free):**
  $$\Delta T_{AB}^{\text{fixed},s}(t) = \left(\alpha_1\tilde{\Phi}_{1,AB}^s(t) - \alpha_2\tilde{\Phi}_{2,AB}^s(t)\right) - \widehat{c\,\Delta dt}_{\text{rx},AB}(t)$$
  where $\widehat{c\,\Delta dt}_{\text{rx},AB}(t)$ is the elevation-weighted epoch-common receiver-clock estimate anchored to the fixed two-ZWD model; any common clock residual cancels identically in rover double differences.

### 4.4 Proof of Exact Double-Difference Integer Ambiguity Preservation Under Uniform Per-Epoch Auxiliary Weights

Let $\mathcal{S}(t) \subseteq \mathcal{R}_{\text{fixed}}(t)$ be a **single common fixed auxiliary subset** selected for all satellites at epoch $t$ (`uniform_aux_set_per_epoch=True`) with satellite-independent spatial weights $\{w_r\}_{r \in \mathcal{S}(t)}$ (e.g., constrained weighted planar Linear Combination Model `planar_lcm` solving $\sum_r w_r (\mathbf{x}_r - \mathbf{x}_A)_{\text{EN}} = (\mathbf{x}_V - \mathbf{x}_A)_{\text{EN}}$ subject to $\sum_r |w_r| \le 2.5$, or `idw2`). The synthesized Fixed-VRS observables are:
$$\begin{aligned}
P_{1,V}^s &= P_{1,A}^s + \Delta\rho_{A \to V}^s + \Delta(c\delta t_{\text{sv}})_{A \to V}^s + \Delta T_{\text{hydro},A \to V}^s + \Delta T_{A \to V}^{\text{fixed},s} + \Delta I_{1,A \to V}^{\text{fixed},s} \\
P_{2,V}^s &= P_{2,A}^s + \Delta\rho_{A \to V}^s + \Delta(c\delta t_{\text{sv}})_{A \to V}^s + \Delta T_{\text{hydro},A \to V}^s + \Delta T_{A \to V}^{\text{fixed},s} + \gamma\,\Delta I_{1,A \to V}^{\text{fixed},s} \\
L_{1,V}^s &= L_{1,A}^s + \frac{\Delta\rho_{A \to V}^s + \Delta(c\delta t_{\text{sv}})_{A \to V}^s + \Delta T_{\text{hydro},A \to V}^s + \Delta T_{A \to V}^{\text{fixed},s} - \Delta I_{1,A \to V}^{\text{fixed},s}}{\lambda_1} \\
L_{2,V}^s &= L_{2,A}^s + \frac{\Delta\rho_{A \to V}^s + \Delta(c\delta t_{\text{sv}})_{A \to V}^s + \Delta T_{\text{hydro},A \to V}^s + \Delta T_{A \to V}^{\text{fixed},s} - \gamma\,\Delta I_{1,A \to V}^{\text{fixed},s}}{\lambda_2}
\end{aligned}$$
where $\Delta I_{1,A \to V}^{\text{fixed},s} = \sum_{r \in \mathcal{S}(t)} w_r \Delta I_{1,Ar}^{\text{fixed},s}$ and $\Delta T_{A \to V}^{\text{fixed},s} = \sum_{r \in \mathcal{S}(t)} w_r \Delta T_{Ar}^{\text{fixed},s}$.

**Theorem (Exact DD Integer & Bias Cancellation):** When the true spatial atmospheric field is locally linear over the enclosing reference polygon, forming the rover-to-VRS double difference $\nabla\Delta L_{k,UV}^{ps}$ yields:
1. All **satellite phase/code biases** $(b_{k}^s, d_{k}^s)$ cancel identically in single differences $U - A$ and $r - A$.
2. Because $\mathcal{S}(t)$ and $\{w_r\}$ are identical for satellites $p$ and $s$ at epoch $t$, all **reference-receiver phase biases** $\sum_r w_r(b_{k,r} - b_{k,A})$, **integer datum group offsets** $\sum_r w_r K_{k,Ar,g}$, **group-centering constants** $\sum_r w_r C_{I,Ar,g}$, and **epoch receiver clocks** cancel identically to **exact zero** in the satellite difference $(\cdot)^s - (\cdot)^p$!
3. Consequently, the residual DD carrier phase satisfies:
   $$\nabla\Delta L_{k,UV}^{ps} - \frac{\nabla\Delta\rho_{UV}^{ps} + \nabla\Delta T_{\text{hydro},UV}^{ps}}{\lambda_k} = \underbrace{\nabla\Delta N_{k,UA}^{ps}}_{\in\,\mathbb{Z}} + \frac{\nabla\Delta\delta_{\text{nonlin},k}^{ps}}{\lambda_k} + \nabla\Delta\epsilon_{k}^{ps}$$
   preserving the **exact integer ambiguity $\nabla\Delta N_{k,UA}^{ps} \in \mathbb{Z}$** of the physical rover–anchor pair without introducing fractional-cycle offsets from receiver biases, code noise, DCBs, or median leveling. Only genuine **non-linear physical atmospheric curvature** $\nabla\Delta\delta_{\text{nonlin},k}^{ps}$ and phase multipath remain.
4. Furthermore, because code and phase apply the exact opposite-sign dispersive correction ($\pm\gamma_k \Delta I_1$) and identical non-dispersive shift, **Melbourne-Wübbena wide-lane invariance** ($\text{MW}_V^s \equiv \text{MW}_A^s$ to machine precision `< 10^{-6} cyc`) holds identically.

### 4.5 Multi-GNSS & Continuity Handling

- **GPS (`G`, L1/L2) and Galileo (`E`, E1/E5a or E1/E5b):** Strictly separate per-constellation DD pivots and exact physical wavelengths (`ConstellationSignalSpec`).
- **GLONASS (`R`, FDMA G1/G2):** Never treated as CDMA GPS. Every satellite requires explicit FCN $k \in [-7, +6]$ (`f_1(k) = 1602.0 + 0.5625 k` MHz, `f_2(k) = 1246.0 + 0.4375 k` MHz) **and** explicit calibrated receiver inter-frequency phase bias (`GlonassIfpbCalibration`). Missing either fails closed (`BLOCKED_MISSING_BIAS_OR_FCN`).
- **Continuity Hysteresis & Explicit Slip Signaling:** `uniform_aux_set_per_epoch` retains the previous epoch's auxiliary subset (`prev_epoch_aux_tuple`) on tie-breaks to suppress gratuitous topology flickering. Whenever a topology change, datum-group reset, or anchor outage handover (`fallback_anchor_station`) induces a dispersive GF step `> 0.035 m`, `LLI |= 1` is explicitly set and propagated to RTCM MSM4 `lock_time_s = 0.0`.

---

## 5. Alternative Methods Considered

All candidate integer-preserving VRS/NRTK methods were evaluated against the nine scientific and architectural criteria before selection:

| Method | Mathematical Basis | Required Observations | Required Network Conditions | Ambiguity Datum Assumptions | Bias Handling | Expected Limitations | Failure Modes | Complexity | NLGCP Compatibility | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| **1. Network-IAR Fixed-VRS (`planar_lcm` / `idw2`) — SELECTED** | Reference DD WL + 2-ZWD IF NL LAMBDA/PAR + triangle closure -> code-free $\Delta I_1, \Delta T$ -> uniform-subset VRS obs | Dual-freq `C1/P2/L1/L2` (or E1/E5a) at $\ge 3$ verified refs + BRDC nav | Enclosing convex hull; $\ge 2$ fixed aux baselines; verified cm-level ref coords | Continuous integer SD datum $(\tilde{N}_1, \tilde{N}_2) \in \mathbb{Z}^2$ anchored once per group; cancels in rover DD | Exact cancellation of sat biases, rx biases, DCBs under uniform per-epoch aux set; GLONASS needs FCN+IFPB | Spatial non-linearity across `>150–200 km` equatorial baselines; satellite loss during unfixed windows | Unfixed windows -> `FLOAT_ONLY`; `min_aux=1` -> 1D gradient leakage; high PDOP if `ns=4` | $O(N_{\text{ref}} N_{\text{ep}} N_{\text{sat}})$ (~15 s/day) | **Native:** reuses Phase 11/B-06 `1005/1006` + MSM4 `1074/1084/1094` & unmodified rovers | **SELECTED** |
| **2. Existing Anchor-Relative Float VRS (`experimental_vrs.py`)** | Arc-detrended GF or causal code-leveled $\widehat{\Delta I}_1$ + UNB3m/PRIDE ZTD | Dual-freq refs + CODE DCB/IONEX (causal) | Interior hull for gain; works on 3+ refs | `ANCHOR_RELATIVE_FLOAT`; arc mean removed | DCB-calibrated for causal; median-dependent for offline | Destroys integer phase preservation (`0` FIX even under `est-stec`) | Unmodeled arc-mean iono (`~1.15 m`); RTKLIB STEC clamp; unflagged subset steps | Low (~5 s/day) | Existing baseline | Preserved as FLOAT benchmark |
| **3. Geometry-Only VRS (`VRS_GEOMETRY_ONLY`)** | Pure light-time + Sagnac + relativistic geometric shift $\Delta\rho$ | Single anchor + BRDC nav | Nearest verified anchor | Exact integer (zero atmos shift), identical to anchor with wrong baseline length | Exact cancellation (single anchor) | Leaves `100%` of `200 km` atmosphere inside a `1 m` VRS baseline -> RTKLIB STEC clamp kills FIX | `large_res=1,086`, `Q1=0`, worse than physical anchor | Very low | Existing operational diagnostic mode | Preserved (`VRS_GEOMETRY_ONLY`) |
| **4. MAC (Master-Auxiliary Concept, RTCM 1014–1017)** | Network IAR reduces aux stations to master ambiguity level; broadcasts raw dispersive/non-dispersive diffs per aux | Same as Method 1 | Same as Method 1 | Master-referenced integer ambiguity level | Rover computes its own interpolation weights | Requires rover firmware supporting RTCM 1014–1017; `RTKLIB v2.4.2-p13` lacks full MAC positioning | Incompatible with standard VRS-only rovers and B-02/B-03 RTKLIB benchmark | Same as Method 1 | Requires new RTCM 1014–1017 encoder + non-RTKLIB rover | Deferred to future phase |
| **5. FKP (Flächenkorrekturparameter, RTCM 1034/1035)** | Fits 2D horizontal planar gradients of fixed dispersive & non-dispersive errors per satellite | Same as Method 1 | $\ge 3$ fixed refs spanning 2D plane | Same as Method 1 | Equivalent to `planar_lcm` when applied linearly | Equivalent physics to `planar_lcm` VRS, but requires FKP-capable rover decoder | Non-linear equatorial gradients; limited RTKLIB support | Same as Method 1 | Requires new RTCM 1034/1035 support | Mathematically subsumed by `planar_lcm` VRS |
| **6. Undifferenced SSR / Phase-Bias Synthesis (PPP-RTK)** | Estimates undifferenced sat clocks, orbits, OSB phase biases, and STEC grids (RTCM 1057–1068 / 1265+) | Regional/global network + real-time precise orbits & clocks | Dense CORS + continuous real-time orbit/clock estimation | Fractional cycle biases / observable-specific phase biases (OSB) | Explicit sat & rx OSB calibration | Requires real-time precise orbit/clock infrastructure unavailable in current NLGCP offline archives | Severe orbit/clock divergence without global/regional IGS RTS infrastructure | High (global/regional Kalman filter) | Major architectural shift outside Phase 7 scope | Future roadmap (Section 15) |

---

## 6. Implementation Architecture

The selected method was implemented cleanly without modifying existing operational or experimental VRS pathways ([pipeline.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/pipeline.py) and [experimental_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/experimental_vrs.py) are **zero-diff untouched**):

1. **Extended Network IAR & FalseFixGuard** ([research/vrs_generator/src/nlgcp_vrs/network_iar.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/network_iar.py)):
   - Added `solve_if_narrowlane_two_zwd()` (`L565–L779`): constellation-general CDMA two-station ZWD + DD N1 LAMBDA/PAR estimator.
   - Added `validate_wavelength_consistency()` (`L796–L820`): fail-closed physical wavelength verification.
   - Extended `FalseFixGuardConfig` & `audit_rover_fix_stream()` (`L823–L1050`) with Fixed-VRS gates: `require_network_iar_fixed`, `max_fractional_cycle_offset`, `max_vrs_weight_norm`, `continuity_break`, and `bias_valid`.
2. **Independently Selectable Integer-Preserving Fixed-VRS Engine** ([research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py), `FIXED_VRS_VERSION = "nlgcp-fixed-vrs-v1.0"`):
   - Constellation specs & GLONASS FDMA fail-closed gates: `ConstellationSignalSpec`, `get_constellation_signal_spec()`, `GlonassIfpbCalibration`, `synthesize_glonass_fdma_vrs_obs()`.
   - Clock-consistent relativistic geometry: `_station_range_clk_azel()`, `compute_exact_vrs_geometry()`.
   - Reference-only network IAR & fixed field: `resolve_reference_network_iar()` (2-ZWD LAMBDA/PAR, cross-baseline triangle loop closures, continuous integer datum, cross-window rejection, group-constant iono centering).
   - Fixed-VRS synthesizer: `synthesize_fixed_vrs_from_network_field()` (7 explicit `FixedVrsStatus` fail-closed states, `planar_lcm` / `idw2` / `ipp_idw2`, `uniform_aux_set_per_epoch` with continuity hysteresis, fallback anchor handover with `LLI |= 1`, strict `operational_approved = False`).
   - Observable-level independent verification: `verify_integer_preservation()`.
   - Multi-GNSS RTCM 3.x encoder bridge: `encode_fixed_vrs_to_rtcm()` reusing Phase 11 / B-06 `1005/1006`, `1020`, `1230`, `1074/1084/1094` + Phase 9 CRC-24Q framing with integer-cycle arc rebasing and `LLI & 1 -> lock_time_s = 0.0`.
3. **Unit & Synthetic End-to-End Integration Tests** ([research/vrs_generator/tests/test_fixed_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/tests/test_fixed_vrs.py)): `10` tests strictly labeled `SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`.
4. **Reproducible Authentic-Data Validation Suite** ([scripts/run_fixed_vrs_validation.py](file:///home/excellence/NLGCP/scripts/run_fixed_vrs_validation.py)): orchestrates Experiments A–E, autonomous epoch-0 SPP GGA placement (zero rover-truth leakage), pinned RTKLIB execution, `FalseFixGuard` auditing, paired 40-epoch block-bootstrap CIs, and 3-decoder RTCM cross-validation.

---

## 7. Dataset Provenance

All authentic experiments used **immutable archived Nigerian NIGNET observations** (zero raw files modified) and independently verified reference coordinates:

| Campaign / Experiment | Date (DOY) | Reference Frame & Epoch | Truth Verification Source | Withheld Rover | Reference Stations & Anchor Baseline | Raw / External Inputs (Immutable) |
|---|---|---|---|---|---|---|
| **Exp A** (Harmattan, quiet-to-moderate) | `2011-12-05` (`339`) | `IGS08`, `2011.93149` | B-04 PRIDE PPP-AR `3.2.8` (`4`-day 3D rep `1.35–2.98 mm`, IGS–CODE `4.04–4.51 mm`) | `OSGF` (`2.98 mm` rep) | 7-ref (`ABUZ, BKFP, CGGT, FUTY, MDGR, ULAG, UNEC`) & 4-ref enclosing quad (`ABUZ, BKFP, CGGT, UNEC`); anchor `CGGT` (`216.291 km`); `RUST` excluded (`L2/P2=0%`) | `NIGNET2011.zip` (`SHA-256: 8ccb0045…`), BKG `brdc3390.11n.Z`, CODE `P1P21112`/`P1C11112.DCB.Z`, `CODG3390.11I.Z` |
| **Exp B** (Second baseline) | `2011-12-05` (`339`) | `IGS08`, `2011.93149` | B-04 PRIDE PPP-AR `3.2.8` (`2.44 mm` rep) | `CGGT` (`2.44 mm` rep) | 7-ref (`ABUZ, BKFP, FUTY, MDGR, OSGF, ULAG, UNEC`); anchor `ABUZ` (`197.003 km`) | Same immutable `2011-12-05` archive |
| **Exp C** (Equinox + scintillation) | `2011-03-20` (`079`) | `IGS05`, `2011.21642` | B-04 PRIDE PPP-AR `3.2.8` (`2`-day 3D rep `2.64–13.08 mm`, `OSGF` `2.85 mm`) | `OSGF` (`2.85 mm` rep) | 8-ref (`ABUZ, BKFP, CGGT, FUTY, MDGR, RUST, ULAG, UNEC`); anchor `CGGT` (`216.291 km`) | `NIGNET2011.zip` (`8ccb0045…`), BKG `brdc0790.11n.Z`, preserved B-02 v2 & B-03 Float/Causal VRS RINEX |
| **Exp D** (Solar maximum, 3-ref extrap.) | `2024-01-26` (`026`) | `IGS20`, `2024-01-26` | Verified Phase 2/3 PRIDE PPP-AR `3.2.8` (`45` fixed amb) | `PHRI00NGA` | 3-ref (`ABFC00NGA, EKAK00NGA, MGBO00NGA`); anchor `EKAK00NGA` (`105.553 km`); outside convex hull | Preserved Phase 5 admitted 2024 RINEX + `BRDC00IGS_R_20240260000_01D_MN.rnx` |

**Pinned Processing & Decoder Software Provenance:**
- `RTKLIB v2.4.2-p13` (commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`): `rnx2rtkp` SHA-256 `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21`; `convbin` SHA-256 `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278`.
- `PRIDE PPP-AR 3.2.8` (commit `4907bfe5ba1e9d9faf90414fcf7a2bed5ad44695`, independent coordinate truth).
- `ESA/gAGE-UPC gLAB v6.0.0` (`/opt/gLAB`, independent C RTCM 1005/1006 + CRC-24Q decoder).

---

## 8. Experimental Configurations

- **Zero Truth-Coordinate Leakage:** Every VRS virtual ARP coordinate was computed strictly from the rover's autonomous epoch-0 SPP (`pos1-posmode=single`, `brdc+saas`):
  - `2011-12-05 OSGF`: VRS ARP offset from B-04 truth = **`10.6127 m`**.
  - `2011-12-05 CGGT`: VRS ARP offset from B-04 truth = **`14.0184 m`**.
  - `2011-03-20 OSGF`: VRS ARP offset from B-04 truth = **`0.7829 m`** (matching preserved B-02 v2).
  - `2024-01-26 PHRI00NGA`: VRS ARP offset from verified IGS20 truth = **`4.564 m`** (matching preserved B-02).
  - The held-out rover dataset was programmatically excluded from both `resolve_reference_network_iar()` and `synthesize_fixed_vrs_from_network_field()` (verified by `BLOCKED_TARGET_LEAKAGE` gate).
- **RTKLIB `rnx2rtkp` Settings (Full 24 h, `2,880` epochs at `30.0 s`, GPS `L1+L2`, `elmask=15°`, `arlockcnt=5`, `arelmask=20°`, `maxage=30 s`, `armode=continuous`, `soltype=forward`):**
  - Short-baseline Fixed-VRS default: `ionoopt=off`, `tropopt=saas`, `arthres=3.0` and `5.0` (both `kinematic` and `static`).
  - Long-baseline / iono-estimated comparison: `ionoopt=est-stec`, `tropopt=est-ztd`, `arthres=5.0`.
  - Baseline physical anchor & Float/Causal VRS controls: `ionoopt=brdc`, `tropopt=saas`, `arthres=3.0` plus `est-stec + est-ztd`, `arthres=5.0`.
- **`FalseFixGuard` Audit Settings:** `min_ratio=5.0`, `min_satellites=6`, `max_age_s=30.0`, `max_formal_sd_3d_m=0.15 m`, `max_jump_from_float_m=0.50 m`, `min_persistence_epochs=3`, `max_uncorrected_baseline_km=30.0`. Ground-truth false-fix criterion (evaluation only, never visible to the guard): `H_err > 0.25 m` or `3D_err > 0.40 m`.
- **Stress Protocols (`2011-12-05 OSGF`):**
  1. `outage_5min`: masked rover observations `12:00–12:05 UTC` (`10` epochs).
  2. `outage_15min`: masked rover observations `12:00–12:15 UTC` (`30` epochs).
  3. `cycle_slip`: injected `+17` L1 / `+11` L2 cycle slip burst + `LLI=1` across all visible satellites at `09:00 UTC`.
  4. `anchor_handover`: masked primary anchor `CGGT` for `1` full hour (`06:00–07:00 UTC`), triggering automatic Fixed-VRS handover to fallback anchor `ABUZ` and restoration to `CGGT` at `07:00 UTC` (with `min_fixed_aux_refs=1`, `idw2`).
  5. `sparse_1aux_idw2`: deliberately degraded fixed network to only `1` auxiliary fixed baseline (`CGGT->ABUZ`, `min_fixed_aux_refs=1`) plus `sparse2_blocked` (`2` stations total, `planar_lcm`) and `tri3_uncontained_blocked` (`ABUZ–CGGT–UNEC`, `OSGF` ~10 km outside west edge).

---

## 9. Results and Comparative Tables

> **STRICT SEPARATION NOTICE:** Sections 9.1–9.5 report **authentic Nigerian NIGNET data experiments only**. Synthetic unit and end-to-end tests (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`) are isolated strictly in Section 9.6.

### 9.1 Authentic Network-Level IAR & Triangle Loop-Closure Performance (Two-ZWD Upgrade)

| Campaign (Withheld Target) | Anchor & Aux Refs | Attempted Windows | Fixed Windows (%) | Fixed Samples | Cross-Window Rejects | Loop-Closure Rejects | Verified Triangles (`nl_windows_passed`) | Exact Zero N1 Closures |
|---|---|---:|---:|---:|---:|---:|---|---:|
| `2011-12-05` (`OSGF` withheld, `dense7`) | `CGGT` + `6` aux | 72 | **52** (`72.2%`) | 77,255 | 0 | 0 | `7` triangles (`42/42` windows) | **`207 / 207` (`100.0%`)** |
| `2011-12-05` (`OSGF` withheld, `quad4`) | `CGGT` + `ABUZ, BKFP, UNEC` | 36 | **27** (`75.0%`) | 40,426 | 0 | 0 | `2` triangles (`10/10` windows) | **`51 / 51` (`100.0%`)** |
| `2011-12-05` (`CGGT` withheld, `dense7`) | `ABUZ` + `6` aux | 72 | **46** (`63.9%`) | 68,463 | 0 | 0 | `7` triangles (`34/34` windows) | **`170 / 170` (`100.0%`)** |
| `2011-03-20` (`OSGF` withheld, `dense8`) | `CGGT` + `7` aux | 84 | **52** (`61.9%`) | 80,198 | 0 | 0 | `8` triangles (`39/39` windows) | **`206 / 206` (`100.0%`)** |
| `2024-01-26` (`PHRI00NGA` withheld, 3-ref) | `EKAK00NGA` + `ABFC, MGBO` | 24 | **10** (`41.7%`) | 7,613 | 0 | 0 | `0` (`ABFC–MGBO` `690 km > 650 km`) | — |

### 9.2 Independent Observable-Level Integer-Preservation Diagnostics (Withheld Rover Truth)

| Dataset / Fixed-VRS Variant | DD Samples | `dd_l1` Frac Med (cyc) | `dd_l2` Frac Med (cyc) | `dd_wl` Frac Med (cyc) | `dd_if_n1` Frac Med (cyc) | `dd_mw` Frac Med (cyc) | `dd_code_iono` RMS (m) | Explicit Flagged Slips | Unflagged GF Steps `>5 cm` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `2011-12-05 OSGF` `quad4_planar` | 12,032 | **0.2112** | **0.2156** | **0.0756** | 0.1672 | 0.2223 | **0.9638** | 13 | **92** |
| `2011-12-05 OSGF` `quad4_idw2` | 12,032 | 0.2530 | 0.2454 | 0.2130 | **0.0727** | 0.2223 | 1.0175 | 13 | 102 |
| `2011-12-05 OSGF` `dense7_planar` | 13,765 | 0.2449 | 0.2473 | 0.1351 | 0.1525 | 0.2242 | 1.0848 | 117 | 250 |
| `2011-12-05 OSGF` `dense7_ipp` | 14,421 | 0.2488 | 0.2502 | 0.2194 | 0.1026 | 0.2255 | 1.0494 | 101 | 109 |
| `2011-12-05 CGGT` `dense7_planar` | 13,515 | 0.2404 | 0.2524 | 0.1501 | **0.0701** | 0.2171 | 0.9932 | 44 | 191 |
| `2011-03-20 OSGF` `dense8_planar` | 15,444 | **0.1860** | **0.1936** | **0.0924** | 0.1719 | 0.2256 | 1.0589 | 112 | 308 |
| `2011-03-20 OSGF` `dense8_idw2` | 16,419 | 0.2510 | 0.2360 | 0.1610 | 0.2251 | 0.2271 | 0.9891 | 88 | 160 |

*Note: On uniform random fractional noise in `[0, 0.5]`, the expected median is `0.2500 cyc`. The strong concentration of `dd_wl` (`0.0756–0.0924 cyc`), `dd_if_n1` (`0.0701–0.0727 cyc`, equivalent to `7.5–7.8 mm` ionosphere-free), and `dd_l1/l2` (`0.1860–0.2112 cyc` on `planar_lcm`) proves physically real integer-phase preservation on withheld authentic rovers, while the residual `~0.18–0.25 cyc` L1 spread reflects genuine equatorial non-linear ionospheric curvature across `200–520 km` baselines.*

### 9.3 Experiment A — `2011-12-05 OSGF` (`IGS08`, Harmattan, Anchor `CGGT` `216.291 km`, `2,880` Epochs)

| Run ID | Mode / Iono / `th` | Ep | Raw `Q=1` (%) | Guard FIX (%) | FLOAT (%) | SGL (%) | Mean Sat | H RMSE (m) | V RMSE (m) | Med H (m) | P95 H (m) | Guard FIX H / V (m) | Esc | TTFF_g (s) | Quiet `06–12` H (m) | Dist `18–24` H (m) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| `anchor_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 7 (0.24) | 0 (0.00) | 99.8 | 0.0 | 7.12 | 1.4093 | 2.1242 | 0.8921 | 3.1462 | — | 0 | — | 0.7559 | 1.7705 |
| `anchor_sta_brdc_t3` | sta / `brdc` / 3 | 2880 | 6 (0.21) | 0 (0.00) | 99.8 | 0.0 | 7.12 | 1.1345 | 0.8501 | 0.3116 | 2.2878 | — | 0 | — | 0.3235 | 0.1057 |
| **`anchor_kin_est_stec_t5`** | kin / `est-stec` / 5 | 2880 | 729 (25.31) | **595 (20.66)** | 74.7 | 0.0 | 7.12 | **0.1443** | **0.3061** | **0.0300** | **0.3715** | **0.0210 / 0.0198** | **0** | 32340 | 0.0211 | 0.1360 |
| **`anchor_sta_est_stec_t5`** | sta / `est-stec` / 5 | 2880 | 689 (23.92) | **565 (19.62)** | 76.1 | 0.0 | 7.12 | **0.0387** | **0.1082** | **0.0086** | **0.0233** | **0.0107 / 0.0063** | **0** | 32340 | 0.0082 | 0.0105 |
| `float_vrs_off_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 10 (0.35) | 0 (0.00) | 99.7 | 0.0 | 6.50 | 1.7894 | 1.8855 | 0.5960 | 3.9568 | — | 0 | — | 0.5960 | 0.9745 |
| `float_vrs_off_sta_brdc_t3` | sta / `brdc` / 3 | 2880 | 25 (0.87) | 0 (0.00) | 99.1 | 0.0 | 6.50 | 0.7757 | 1.3312 | 0.1362 | 1.8456 | — | 0 | — | 0.1077 | 0.1126 |
| `float_vrs_off_kin_est_stec_t5` | kin / `est-stec` / 5 | 2880 | 6 (0.21) | 0 (0.00) | 99.8 | 0.0 | 6.50 | 1.5372 | 2.2123 | 0.7264 | 3.0806 | — | 0 | — | 0.7517 | 1.1991 |
| `causal_b05_vrs_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 7 (0.24) | 0 (0.00) | 99.7 | 0.0 | 6.47 | 2.1379 | 2.0961 | 0.7898 | 4.4717 | — | 0 | — | 0.7640 | 1.2681 |
| `causal_b05_vrs_sta_brdc_t3` | sta / `brdc` / 3 | 2880 | 27 (0.94) | 0 (0.00) | 99.0 | 0.0 | 6.47 | 0.8147 | 1.5399 | 0.1196 | 1.5313 | — | 0 | — | 0.1135 | 0.0691 |
| `causal_b05_vrs_kin_est_stec_t5` | kin / `est-stec` / 5 | 2880 | 7 (0.24) | 0 (0.00) | 99.7 | 0.0 | 6.47 | 1.7742 | 2.5935 | 0.7623 | 4.0890 | — | 0 | — | 0.8438 | 1.3787 |
| **`fixed_vrs_quad4_planar_sta_off_t5`** | sta / `off` / 5 | 2880 | **59 (2.05)** | **14 (0.49)** | 89.2 | 8.8 | 5.63 | **0.3194** | 1.2240 | **0.0759** | **0.8561** | **0.0468 / 0.0168** | **0** | 24240 | **0.0745** | **0.0642** |
| **`fixed_vrs_quad4_planar_kin_off_t5`** | kin / `off` / 5 | 2880 | **28 (0.97)** | **25 (0.87)** | 90.2 | 8.8 | 5.63 | **1.2943** | 2.4046 | **0.4336** | **1.7300** | **0.1477 / 0.1825** | **0** | 42090 | 0.7586 | 2.1931 |
| `fixed_vrs_quad4_planar_kin_off_t3` | kin / `off` / 3 | 2880 | 73 (2.53) | 25 (0.87) | 88.7 | 8.8 | 5.63 | 1.2942 | 2.4044 | 0.4331 | 1.7300 | 0.1477 / 0.1825 | 0 | 42090 | 0.7585 | 2.1931 |
| `fixed_vrs_quad4_planar_kin_est_stec_t5` | kin / `est-stec` / 5 | 2880 | 39 (1.35) | 37 (1.28) | 89.9 | 8.8 | 5.63 | 0.9458 | 2.3799 | 0.4426 | 1.4213 | 0.1774 / 0.3838 | **17\*** | 42090 | 0.6068 | 1.4459 |
| `fixed_vrs_quad4_idw2_sta_off_t5` | sta / `off` / 5 | 2880 | 2 (0.07) | 0 (0.00) | 91.2 | 8.8 | 5.63 | 0.5342 | 1.3916 | 0.2087 | 1.0193 | — | 0 | — | 0.2081 | 0.0849 |
| `fixed_vrs_quad4_idw2_kin_off_t5` | kin / `off` / 5 | 2880 | 3 (0.10) | 0 (0.00) | 91.1 | 8.8 | 5.63 | 8.6148† | 28.3198† | 0.8241 | 3.1903 | — | 0 | — | 0.8590 | 17.1106† |
| `fixed_vrs_dense7_planar_kin_off_t5` | kin / `off` / 5 | 2880 | 27 (0.94) | 0 (0.00) | 98.8 | 0.2 | 5.78 | 2.8200 | 5.2945 | 1.1854 | 6.2540 | — | 0 | — | 1.1377 | 4.0995 |
| `fixed_vrs_dense7_planar_sta_off_t5` | sta / `off` / 5 | 2880 | 16 (0.56) | 0 (0.00) | 99.2 | 0.2 | 5.78 | 1.1566 | 0.9829 | 0.2402 | 1.5903 | — | 0 | — | 0.2950 | 0.1440 |
| `fixed_vrs_dense7_idw2_kin_off_t5` | kin / `off` / 5 | 2880 | 29 (1.01) | 0 (0.00) | 98.8 | 0.2 | 5.89 | 2.0671 | 3.1226 | 1.2876 | 4.2506 | — | 0 | — | 2.0094 | 2.5574 |
| `fixed_vrs_dense7_ipp_kin_off_t5` | kin / `off` / 5 | 2880 | 6 (0.21) | 0 (0.00) | 99.5 | 0.2 | 6.01 | 1.7449 | 2.6552 | 1.1111 | 3.2657 | — | 0 | — | 1.2952 | 2.1895 |
| `fixed_vrs_outage_5min_kin_off_t5` | kin / `off` / 5 (5m) | 2870 | 27 (0.94) | 0 (0.00) | 98.8 | 0.2 | 5.77 | 2.8379 | 5.3208 | 1.1960 | 6.2638 | — | 0 | — (`sub50=0s`) | 1.1377 | 4.0995 |
| `fixed_vrs_outage_15min_kin_off_t5` | kin / `off` / 5 (15m) | 2850 | 27 (0.95) | 0 (0.00) | 98.8 | 0.2 | 5.75 | 2.8648 | 5.3781 | 1.1940 | 6.2923 | — | 0 | — (`sub50=0s`) | 1.1377 | 4.0995 |
| `fixed_vrs_cycle_slip_kin_off_t5` | kin / `off` / 5 (slip) | 2880 | 27 (0.94) | 0 (0.00) | 98.8 | 0.2 | 5.78 | 2.8313 | 5.2055 | 1.2030 | 6.2540 | — | 0 | — (`sub50=0s`) | 1.2456 | 4.0995 |
| `fixed_vrs_anchor_handover_kin_off_t5` | kin / `off` / 5 (`aux>=1`) | 2880 | 13 (0.45) | 5 (0.17) | 99.4 | 0.2 | 6.23 | 2.1870 | 2.5487 | 1.2934 | 4.3970 | 0.5904 / 0.1978 | **5\*** | 63060 (`sub50=30s`) | 1.5151 | 2.6282 |
| `fixed_vrs_sparse_1aux_idw2_kin_off_t5` | kin / `off` / 5 (`aux=1`) | 2880 | 4 (0.14) | 3 (0.10) | 99.4 | 0.5 | 6.14 | 1.5074 | 2.1308 | 1.0141 | 3.3821 | 0.5858 / 0.2034 | **3\*** | 63150 | 0.8869 | 1.8242 |

*\*See Section 10 for exact forensic analysis of escapes. †Driven by a `442.18 m` H / `1483.04 m` V `ns=4` high-PDOP kinematic FLOAT spike at `20:38:00 UTC` (median H remained `0.8241 m`; static `quad4_idw2` was `0.5342 m`).*

### 9.4 Experiments B, C, & D — Second Baseline (`CGGT`), Equinox Scintillation (`2011-03-20`), & Solar-Max Fail-Closed (`2024-01-26`)

| Exp / Run ID | Mode / Iono / `th` | Ep | Raw `Q=1` (%) | Guard FIX (%) | FLOAT (%) | SGL (%) | Mean Sat | H RMSE (m) | V RMSE (m) | Med H (m) | P95 H (m) | Guard FIX H / V (m) | Esc | TTFF_g (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| **Exp B (`2011-12-05 CGGT`, `197.0 km` `ABUZ`)** | | | | | | | | | | | | | | |
| `cggt_anchor_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 0 (0.00) | 0 (0.00) | 100.0 | 0.0 | 7.56 | 1.7270 | 2.5946 | 0.8506 | 3.9466 | — | 0 | — |
| **`cggt_anchor_kin_est_stec_t5`** | kin / `est-stec` / 5 | 2880 | 822 (28.54) | **787 (27.33)** | 71.5 | 0.0 | 7.56 | **0.1517** | **0.1820** | **0.0197** | **0.4122** | **0.0164 / 0.0300** | **0** | 32430 |
| `cggt_fixed_vrs_planar_kin_off_t3` | kin / `off` / 3 | 2880 | 31 (1.08) | 0 (0.00) | 90.6 | 8.3 | 6.22 | 1.9907 | 3.9875 | 1.0033 | 4.5098 | — | 0 | — |
| `cggt_fixed_vrs_planar_kin_off_t5` | kin / `off` / 5 | 2880 | 2 (0.07) | 0 (0.00) | 91.6 | 8.3 | 6.22 | 1.9905 | 3.9848 | 0.9912 | 4.5098 | — | 0 | — |
| `cggt_fixed_vrs_planar_sta_off_t5` | sta / `off` / 5 | 2880 | 1 (0.03) | 0 (0.00) | 91.7 | 8.3 | 6.22 | 2.0508 | 2.8882 | 0.4671 | 5.2919 | — | 0 | — |
| **Exp C (`2011-03-20 OSGF`, `IGS05`, `216.3 km`)** | | | | | | | | | | | | | | |
| `mar_anchor_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 0 (0.00) | 0 (0.00) | 100.0 | 0.0 | 8.02 | 1.4591 | 1.4500 | 0.4637 | 3.3573 | — | 0 | — |
| **`mar_anchor_kin_est_stec_t5`** | kin / `est-stec` / 5 | 2880 | 1048 (36.39) | **1041 (36.15)** | 63.6 | 0.0 | 8.02 | **0.0767** | **0.2295** | **0.0248** | **0.1472** | **0.0194 / 0.0342** | **0** | 6660 |
| `mar_float_vrs_off_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 1 (0.03) | 0 (0.00) | 100.0 | 0.0 | 8.01 | 0.6397 | 0.9619 | 0.2252 | 1.4789 | — | 0 | — |
| `mar_causal_b05_vrs_kin_brdc_t3` | kin / `brdc` / 3 | 2880 | 0 (0.00) | 0 (0.00) | 100.0 | 0.0 | 7.99 | 1.2667 | 1.2955 | 0.3197 | 2.6103 | — | 0 | — |
| **`mar_fixed_vrs_planar_kin_est_stec_t5`** | kin / `est-stec` / 5 | 2880 | 217 (7.53) | **189 (6.56)** | 92.5 | 0.0 | 6.36 | 1.9933 | 3.4229 | 0.7601 | 4.8800 | **0.0231 / 0.1174** | **0** | 14550 |
| **`mar_fixed_vrs_idw2_kin_off_t5`** | kin / `off` / 5 | 2880 | **99 (3.44)** | **99 (3.44)** | 96.6 | 0.0 | 6.70 | 1.5882 | 3.1699 | 0.6438 | 3.2932 | **0.0394 / 0.2211** | **0** | 15240 |
| `mar_fixed_vrs_planar_kin_off_t5` | kin / `off` / 5 | 2880 | 226 (7.85) | 213 (7.40) | 92.2 | 0.0 | 6.36 | 1.9813 | 3.2711 | 0.6906 | 4.5779 | 0.0415 / 0.1615 | **12\*** | 11940 |
| `mar_fixed_vrs_planar_kin_off_t3` | kin / `off` / 3 | 2880 | 348 (12.08) | 202 (7.01) | 87.9 | 0.0 | 6.36 | 1.9808 | 3.2722 | 0.6906 | 4.5779 | 0.0408 / 0.1660 | **12\*** | 11940 |
| `mar_fixed_vrs_planar_sta_off_t5` | sta / `off` / 5 | 2880 | 6 (0.21) | 0 (0.00) | 99.8 | 0.0 | 6.36 | 2.0316 | 0.7773 | 0.4237 | 3.1860 | — | 0 | — |

**Experiment D (`2024-01-26 PHRI00NGA`, `IGS20`, Solar Maximum, 3-Ref Extrapolation):**
- Strict convex-hull gate (`require_interior_hull=True`): **`BLOCKED_INVALID_GEOMETRY`** (`TARGET_OUTSIDE_REFERENCE_CONVEX_HULL_EXTRAPOLATION`, `0` observations emitted) — fail-closed as required.
- Relaxed-hull diagnostic (`require_interior_hull=False`, `idw2`): emitted **`EXPERIMENTAL_EXTRAPOLATION_WARNING`** and survived on only **`360` of `2,880` epochs (`12.5%`)** (`2,173` observations; `13,344` excluded by `insufficient_fixed_network_refs_fail_closed`, `0` triangle closures). By contrast, preserved B-03 physical-anchor `EKAK00NGA` (`105.553 km`) under `est-stec + est-ztd` achieved **`2.59 cm` static (`1,062` FIX) / `8.33 cm` kinematic (`891` FIX, `0` escapes)**.
- Geometry fail-closed proofs on `2011-12-05`: `tri3_uncontained_blocked` (`ABUZ–CGGT–UNEC`, `OSGF` ~10 km west of `ABUZ–UNEC`) cleanly returned **`BLOCKED_INVALID_GEOMETRY`** (`TARGET_OUTSIDE_REFERENCE_CONVEX_HULL_EXTRAPOLATION`), and `sparse2_blocked` (`ABUZ–CGGT`) cleanly returned **`BLOCKED_INVALID_GEOMETRY`** (`INSUFFICIENT_OR_MISMATCHED_REFERENCES_MIN_3_REQUIRED`).

### 9.5 Paired 40-Epoch Moving-Block Bootstrap 95% Confidence Intervals (`500` Iterations)

| Comparison (Candidate vs Baseline) | Baseline H (m) | Candidate H (m) | H Gain (m) | H Gain (%) | 95% Bootstrap CI (m) | Epoch Win Frac | Statistical Verdict |
|---|---:|---:|---:|---:|---|---:|---|
| `dec quad4_planar_sta` vs `anchor_sta_brdc` | 1.1345 | **0.3194** | **`+0.8151`** | **`+71.84%`** | **`[+0.3806, +1.2786]`** | `85.28%` | **Significant Gain** |
| `dec quad4_planar_sta` vs `float_vrs_off_sta` | 0.7757 | **0.3194** | **`+0.4563`** | **`+58.82%`** | **`[+0.0756, +0.7816]`** | `86.15%` | **Significant Gain** |
| `dec quad4_planar_sta` vs `causal_b05_sta` | 0.8147 | **0.3194** | **`+0.4952`** | **`+60.79%`** | **`[+0.0389, +0.9077]`** | `74.06%` | **Significant Gain** |
| `dec quad4_planar_kin` vs `causal_b05_kin` | 2.1379 | **1.2943** | **`+0.8436`** | **`+39.46%`** | **`[+0.0169, +1.6770]`** | `74.90%` | **Significant Gain** |
| `dec quad4_planar_kin` vs `float_vrs_off_kin` | 1.7894 | 1.2943 | `+0.4951` | `+27.67%` | `[-0.2952, +1.2640]` | `64.06%` | Positive (CI spans 0) |
| `dec quad4_planar_kin` vs `anchor_kin_brdc` | 1.4093 | 1.2943 | `+0.1150` | `+8.16%` | `[-0.5220, +0.7727]` | `78.06%` | Positive (CI spans 0) |
| `dec quad4_planar_sta` vs `anchor_sta_est_stec` | **0.0387** | 0.3194 | `-0.2807` | `-724.79%` | `[-0.3621, -0.2042]` | `0.24%` | **Anchor `est-stec` Wins** |
| `dec quad4_planar_kin` vs `anchor_kin_est_stec` | **0.1443** | 1.2943 | `-1.1500` | `-796.75%` | `[-1.7847, -0.5714]` | `3.82%` | **Anchor `est-stec` Wins** |
| `dec dense7_planar_kin` vs `anchor_kin_brdc` | 1.4093 | 2.8200 | `-1.4107` | `-100.10%` | `[-2.2011, -0.7308]` | `39.13%` | Degraded (distant refs) |
| `mar dense8_idw2_kin` vs `anchor_kin_brdc` | 1.4591 | 1.5882 | `-0.1291` | `-8.85%` | `[-0.5911, +0.3373]` | `54.79%` | Neutral full-day (`99` cm FIX) |
| `mar dense8_planar_kin` vs `float_vrs_off_kin` | **0.6397** | 1.9813 | `-1.3416` | `-209.74%` | `[-1.7564, -0.9114]` | `29.41%` | Float VRS better full-day |
| `mar dense8_planar_kin` vs `anchor_kin_est_stec` | **0.0767** | 1.9813 | `-1.9046` | `-2482.33%` | `[-2.3551, -1.4442]` | `2.67%` | **Anchor `est-stec` Wins** |

### 9.6 Synthetic Unit & End-to-End Integration Validation (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`)

All `10/10` synthetic tests in [test_fixed_vrs.py](file:///home/excellence/NLGCP/research/vrs_generator/tests/test_fixed_vrs.py) passed (`10 passed in 18.50 s` with `RTKLIB_SOURCE=/home/excellence/RTKLIB` and `/opt/gLAB`):
1. **Exact Integer Preservation & Code-Phase Consistency (GPS):** Under a linear 2D ionospheric gradient, asymmetric station ZWDs, non-zero receiver clocks, and satellite/receiver phase/code biases, Fixed-VRS recovered `dd_l1_frac_max_cyc < 1e-3`, `dd_l2_frac_max_cyc < 1e-3`, `dd_wl_frac_max_cyc < 1e-3`, `dd_if_n1_frac_max_cyc < 1e-3`, and exact Melbourne-Wübbena invariance (`|MW_VRS - MW_anchor| < 1e-6 cyc`).
2. **Fractional-Cycle Offset Detection:** Injecting a `+0.31 cyc` fractional offset was deterministically measured (`~0.31 cyc`) and rejected by `FalseFixGuard`.
3. **Multi-GNSS Galileo (`E1/E5a`, `E1/E5b`) & GLONASS FDMA Gates:** Galileo E1/E5a achieved exact integer preservation (`< 1e-3 cyc`); GLONASS FDMA rejected missing FCN (`None`, `k=8`) and missing IFPB fail-closed, and preserved per-FCN wavelengths (`k=-4, +3`) when calibrated.
4. **Two-ZWD Narrow-Lane Recovery:** Under a `+12 cm` vs `-8 cm` station ZWD contrast (`20 cm` gradient), `solve_if_narrowlane_two_zwd()` resolved `100%` exact integer `DD_N1` and recovered both station ZWDs to `< 1 cm`.
5. **Fail-Closed Gates:** Verified `BLOCKED_OPERATIONAL_FORBIDDEN`, `BLOCKED_TARGET_LEAKAGE`, `BLOCKED_INVALID_GEOMETRY` (extrapolation, `<3` refs, collinear/high weight norm), `BLOCKED_MISSING_BIAS_OR_FCN`, and `FLOAT_ONLY_NETWORK_UNFIXED`.
6. **Cycle Slip & Anchor Outage Handover:** Verified `LLI |= 1` propagation on mid-stream slip and anchor handover epochs, plus clean handover to fallback anchor.
7. **Extended `FalseFixGuard` Failure-Mode Matrix:** Verified rejection across all 8 failure modes (`upstream_network_iar_unfixed`, `fractional_cycle_offset`, `weak_vrs_geometry_weight_norm`, `invalid_or_missing_bias_model`, `vrs_continuity_or_anchor_handover_break`, `active_cycle_slip`, `reference_station_unhealthy`, `disturbed_iono_roti`).
8. **Uniform Epoch Auxiliary Subset Bias Cancellation:** Proved exact zero receiver-bias leakage under partial visibility when `uniform_aux_set_per_epoch=True`.
9. **Multi-GNSS RTCM 3-Decoder Cross-Validation:** Encoded `1006 + 1020 + 1230 + 1074 + 1084 + 1094` and verified cleanly across `spec_decoder.py`, `convbin`, native `input_rtcm3`, and `gLAB v6.0.0`.
10. **End-to-End `Fixed-VRS -> RTCM 1005/1074 -> convbin -> rnx2rtkp` Integration:** Achieved genuine `< 5 cm` `Q=1` RTK FIX passing `FalseFixGuard` with zero false fixes on a synthetic linear-atmosphere network.

---

## 10. Ambiguity Validation and False-Fix Analysis

A FIX percentage alone is never sufficient evidence of success. Every single `Q=1` epoch across all authentic validation runs was audited against independent B-04 `IGS05`/`IGS08` truth coordinates and passed through the blind `FalseFixGuard`.

### 10.1 Guard-Validated Genuine FIX vs. Raw `Q=1` Screening

- On **primary enclosing configurations** (`fixed_vrs_quad4_planar_sta_off_t5`, `fixed_vrs_quad4_planar_kin_off_t5`, `mar_fixed_vrs_planar_kin_est_stec_t5`, `mar_fixed_vrs_idw2_kin_off_t5`), `FalseFixGuard` achieved **`0` false-fix escapes** while validating **`14` (`4.68 cm` H / `1.68 cm` V)**, **`25` (`14.77 cm` H / `18.25 cm` V)**, **`189` (`2.31 cm` H / `11.74 cm` V)**, and **`99` (`3.94 cm` H / `22.11 cm` V)** genuine centimetre-to-decimetre FIX epochs.
- On `fixed_vrs_dense7_planar_kin_off_t5` (`21` raw good / `6` raw bad `Q=1`), `FalseFixGuard` conservatively rejected all `27` epochs (`pos_jump_from_float: 26`, `0` escapes) because topology-reset FLOAT drift reached `0.75–0.80 m` prior to fixing. On `cggt_fixed_vrs_planar_kin_off_t3`, `FalseFixGuard` rejected **`31/31` (`100%`)** wrong-integer raw `Q=1` epochs (`0` escapes).

### 10.2 Forensic Root-Cause Analysis of All Four Observed Escape Clusters

Four runs produced guard escapes (`H_err > 0.25 m` or `3D_err > 0.40 m`) — every single cluster was inspected epoch-by-epoch in the `.pos` output:

| Run ID | Escape Window (UTC) | Escapes / Guard FIX | H Err Range (m) | `|V|` Err Range (m) | 3D Err Range (m) | Ratio | Sats | Formal `sd_3d` (m) | Physical Root Cause |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `fixed_vrs_quad4_planar_kin_est_stec_t5` | `11:43:30–11:51:30` | `17 / 37` | `0.144–0.261` | **`0.373–0.471`** | `0.405–0.536` | `5.8–12.9` | `6` | `0.027` | **Height–ZTD coupling on `10.6 m` VRS:** Same integer fix span as `quad4_planar_kin_off_t5` (`0` escapes, `V=18 cm`), but enabling `est-ztd` on a `10.6 m` baseline created an unobservable height-vs-ZTD bias pulling `|V|` to `47 cm`. |
| `mar_fixed_vrs_planar_kin_off_t5` (& `t3`) | `03:19:00–03:24:30` | `12 / 213` | `0.137–0.144` | **`0.568–0.619`** | `0.585–0.635` | `5.0–6.3` | `7` | `0.014` | **Unmodeled vertical tropospheric/ionospheric residual:** Horizontal error stayed `<= 14.4 cm`, while `ionoopt=off + saas` left a `~60 cm` vertical bias (completely eliminated when `est-ztd` was enabled in `mar_planar_kin_est_stec_t5`: `0` escapes!). |
| `fixed_vrs_anchor_handover_kin_off_t5` | `17:31:00–17:33:00` | **`5 / 5`** | **`0.587–0.595`** | `0.189–0.207` | `0.620–0.625` | `5.0–6.4` | `7` | `0.017` | **Genuine wrong-integer fix (~3 L1 cycles) under `min_fixed_aux_refs=1`:** Stress config intentionally lowered minimum fixed aux to `1`; at sunset equatorial gradient onset, a 1D baseline cannot span 2D iono gradients, creating a coherent wrong-integer lock with optimistic `sd_3d=1.7 cm`. |
| `fixed_vrs_sparse_1aux_idw2_kin_off_t5` | `17:32:30–17:33:30` | **`3 / 3`** | **`0.584–0.587`** | `0.200–0.207` | `0.618–0.622` | `5.3–5.6` | `7` | `0.017` | **Identical 1-aux sunset wrong-integer mechanism:** Same `17:32 UTC` equatorial sunset gradient with only `CGGT->ABUZ` fixed. |

**Actionable Integrity Finding:** The `17:31–17:33 UTC` escapes prove that solver-side ratio (`5.0–6.4`) and formal `sd_3d` (`1.7 cm`) alone **cannot** catch coherent wrong-integer fixes caused by unmodeled 2D ionospheric gradients when reference geometry collapses to 1 auxiliary baseline. Server-side Fixed-VRS synthesis **must enforce `min_fixed_aux_refs >= 2` (2D spanning geometry) and `require_interior_hull = True`**, and short-baseline Fixed-VRS rovers should **not** pair `est-ztd` with an unconstrained `10 m` virtual baseline without vertical-ZTD prior tightening.

---

## 11. RTCM Compatibility Results

All authentic Fixed-VRS streams were encoded using existing Phase 11 / B-06 bit-level encoders (`1005`/`1006`, `1074`) and Phase 9 CRC-24Q framing and cross-decoded across **three independent decoder families** (Experiment E):

| Authentic Fixed-VRS Stream (SHA-256 Prefix) | Bytes | Clean-Room `spec_decoder.py` | Unmodified `RTKLIB convbin` | Unmodified `RTKLIB native input_rtcm3` | Unmodified `ESA gLAB v6.0.0` | Commercial Rover Hardware |
|---|---:|---|---|---|---|---|
| `dec2011_quad4_1005` (`4184a7f2…`) | 300,508 | **`2,641 / 2,641`** (`1×1005`, `2,640×1074`, `0` CRC fail, `0` stray) | `rc=0`, `2,640` ep (`C1C/L1C/S1C/C2P/L2P/S2P`) | **`2,641` events**, `0` CRC/decode err (`1×1005, 2,640×1074`) | **`2,641 / 2,641` CRC-24Q OK**; `1005` ECEF exact (`6246481.6814, 820848.9057, 994269.8784 m`, `ref_sta_ind=1`); MSM4 `CRC24Q_VERIFIED` (`NOT_SUPPORTED_BY_GLAB_V6`) | `BLOCKED_HARDWARE_ACCESS` |
| `dec2011_quad4_1006_hgt0171` (`a5b1a2d8…`) | 300,510 | **`2,641 / 2,641`** (`1×1006`, `2,640×1074`, `0` CRC fail) | `rc=0`, `2,640` ep (`C1C/L1C/S1C/C2P/L2P/S2P`) | **`2,641` events**, `0` CRC/decode err (`1×1006, 2,640×1074`) | **`2,641 / 2,641` CRC-24Q OK**; `1006` ECEF exact + **`antenna_height_m = 0.1710 m`** exact | `BLOCKED_HARDWARE_ACCESS` |
| `mar2011_dense8_1005` (`5e284a4b…`) | 345,734 | **`2,881 / 2,881`** (`1×1005`, `2,880×1074`, `0` CRC fail) | `rc=0`, `2,880` ep (`C1C/L1C/S1C/C2P/L2P/S2P`) | **`2,881` events**, `0` CRC/decode err (`1×1005, 2,880×1074`) | **`2,881 / 2,881` CRC-24Q OK**; `1005` ECEF exact (`6246471.8550, 820849.0422, 994268.3595 m`, `id=2090`) | `BLOCKED_HARDWARE_ACCESS` |

- **Multi-GNSS Synthetic RTCM Verification (`SYNTHETIC TEST DATA`):** `encode_fixed_vrs_to_rtcm()` was additionally verified on `1006 + 1020 + 1230 + 1074 + 1084 + 1094` (GPS + GLONASS + Galileo) across all three decoders (`test_fixed_vrs_multignss_rtcm_encoding_and_independent_decoders`).
- **Critical Distinction:** Clean RTCM decoding across three independent implementations proves **wire-protocol and framing correctness only**. It does **not** prove rover ambiguity resolution or positioning accuracy, which are governed independently by Sections 9–10. Commercial rover receiver compatibility remains **`BLOCKED_HARDWARE_ACCESS`** until physical hardware testing occurs in Phase 16.

---

## 12. Limitations

1. **Equatorial Ionospheric Non-Linearity at `200–520 km` Spacing:** Under Nigeria's low-latitude equatorial ionization anomaly (EIA), spatial ionospheric gradients become strongly non-linear across `200–520 km` reference baselines (especially `14:00–23:00 UTC` and during post-sunset plasma-bubble scintillation). No linear/planar or IDW VRS interpolator can reconstruct sub-decimetre non-linear curvature over `>200 km` inter-station gaps.
2. **Fail-Closed Satellite Drop Penalty in Kinematic FLOAT Mode:** Because Fixed-VRS never silently substitutes zero for unfixed satellites, epochs where a baseline window fails narrow-lane LAMBDA lose `1.5–1.7` satellites/epoch (`7.12 -> 5.63`) or drop entire 2-hour windows (`253` SINGLE epochs on `quad4`), causing high-PDOP `ns=4` kinematic FLOAT spikes (`442 m` on `quad4_idw2_kin`) and degrading full-day kinematic RMSE relative to continuous-availability physical-anchor `est-stec` or Float VRS.
3. **Batch 2-Hour Windowing vs. Continuous Kalman Network IAR:** `resolve_reference_network_iar()` currently processes 2-hour batch windows rather than a causal epoch-by-epoch Kalman filter, limiting real-time latency and causing window-boundary drop-outs when a single window fails LAMBDA.
4. **Broadcast Orbit Accuracy Bounds:** Authentic tests rely on broadcast ephemerides (`BRDC`, `~1–2 m` orbit error), which contribute `~1–2 cm` residual non-dispersive error over `200–500 km` baselines.
5. **Authentic Multi-GNSS Archive Constraints:** Preserved 2011 NIGNET archives contain GPS + GLONASS (no Galileo), and neither 2011 nor 2024 archives provide calibrated GLONASS receiver IFPB tables; consequently, Galileo and GLONASS FDMA pathways are `UNIT_TESTED` / `SYNTHETIC_VALIDATED` only, while authentic Fixed-VRS positioning validation is GPS `L1/L2`.
6. **Hardware & Live-CORS Blockers:** Commercial GNSS rover hardware (`BLOCKED_HARDWARE_ACCESS`) and live Nigerian CORS credentials (`BLOCKED_EXTERNAL_ACCESS`) remain unavailable; operational deployment remains strictly **`FORBIDDEN`**.

---

## 13. Reproducibility Instructions

All commands run from `/home/excellence/NLGCP` without modifying immutable raw data:

```bash
# 1. Sandboxed unit tests, linting, and strict type checking
.venv/bin/python -m ruff check research/vrs_generator scripts/run_fixed_vrs_validation.py
.venv/bin/python -m mypy
.venv/bin/python -m pytest research/vrs_generator/tests/test_fixed_vrs.py -v

# 2. Native RTKLIB + ESA gLAB 3-decoder & end-to-end RTKLIB synthetic integration tests
RTKLIB_SOURCE=/home/excellence/RTKLIB .venv/bin/python -m pytest \
  research/vrs_generator/tests/test_fixed_vrs.py -v

# 3. Full authentic Nigerian NIGNET validation suite (Experiments A-E)
NLGCP_DATA_ROOT=/home/excellence/nlgcp-data RTKLIB_SOURCE=/home/excellence/RTKLIB \
  .venv/bin/python scripts/run_fixed_vrs_validation.py

# 4. Repository-wide quality & archive verification gates
make check
git diff --check
.venv/bin/nlgcp archive verify --verify-nested
```

Primary generated machine-readable evidence: `/home/excellence/nlgcp-data/processed/rover-benchmark/fixed-vrs-validation/fixed_vrs_validation_summary.json` (deterministic `40`-epoch block-bootstrap seed fixed in `nlgcp_rover_benchmark.metrics.paired_comparison`).

---

## 14. Scientific Conclusions

| Capability / Component | Verification Status | Evidence Basis |
|---|---|---|
| Technical failure analysis of `ANCHOR_RELATIVE_FLOAT` VRS | `INDEPENDENTLY_VALIDATED` | Direct observable audit + RTKLIB `v2.4.2-p13` `src/rtkpos.c:507` + trace logs |
| Two-ZWD Network IAR + Triangle Loop Closure (`network_iar.py` + `fixed_vrs.py`) | `AUTHENTIC_DATA_VALIDATED` / `INDEPENDENTLY_VALIDATED` | `583/583` (`100.0%`) exact zero N1 closures across `22` Nigerian triangles (`2011-03-20` & `2011-12-05`); `10/24` fixed windows on `2024-01-26` |
| Integer-Preserving Fixed-VRS GPS L1/L2 Synthesis (`fixed_vrs.py`) | `AUTHENTIC_DATA_VALIDATED` (research-grade, low availability at `200+ km`) | First genuine cm-level guard-validated VRS FIX on authentic 2011 data (`4.68 cm` sta / `2.31–14.77 cm` kin, `0` escapes in primary configs); statistically significant static gains over anchor `brdc`, Float VRS, and Causal B-05 VRS; **outperformed full-day by physical-anchor `est-stec` at `200+ km` spacing** |
| Galileo (`E1/E5a`, `E1/E5b`) & GLONASS FDMA (FCN + IFPB) Fixed-VRS Handling | `IMPLEMENTED` / `UNIT_TESTED` / `SYNTHETIC_VALIDATED` | `test_fixed_vrs.py` (`SYNTHETIC TEST DATA`); authentic IFPB calibration absent |
| Extended `FalseFixGuard` Failure-Mode Screening | `UNIT_TESTED` & `AUTHENTIC_DATA_VALIDATED` (with documented escape limits) | `8/8` synthetic failure modes rejected; `0` escapes on primary runs; `17`/`12`/`5`/`3` escapes forensically diagnosed in Section 10 |
| RTCM `1005/1006 + 1074` (Authentic) & `1020/1230/1084/1094` (Synthetic) Protocol | `INDEPENDENTLY_VALIDATED` (3 decoders) | `100%` CRC-24Q & parse pass on `RTKLIB convbin` + native `input_rtcm3`, `ESA gLAB v6.0.0`, clean-room `spec_decoder.py` |
| Commercial Rover Hardware Interoperability | `BLOCKED_HARDWARE_ACCESS` | No hardware rover test conducted |
| Operational Correction Service / Operational VRS Promotion | **`FORBIDDEN` (`NOT_APPROVED`)** | Operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`, `OPERATIONAL_APPROVED = FORBIDDEN` strictly preserved |

**Bottom Line:** Replacing float-leveled `ANCHOR_RELATIVE_FLOAT` VRS with Network-IAR-derived Integer-Preserving Fixed-VRS **mathematically and empirically solves the carrier-phase integer-destruction bug**, unlocking the first genuine centimetre-level RTK FIX solutions from an NLGCP VRS on authentic Nigerian data (`0` escapes in primary enclosing configurations) and cutting static horizontal error by `59–72%` relative to `brdc` anchor and prior Float VRS methods. However, across Nigeria's sparse `200–520 km` archival CORS spacing under equatorial ionospheric conditions, Fixed-VRS achieves only `0.5%–7.4%` full-day FIX availability and remains strictly inferior in full-day availability and accuracy to verified physical-anchor `est-stec + est-ztd` single-base RTK (`19.6%–36.2%` FIX, `2.6–3.9 cm` static, `7.7–15.2 cm` kinematic, `0` escapes).

---

## 15. Recommended Next Research Steps

1. **Hybrid Fixed-VRS / Single-Base `est-stec` Policy Integration (Phase 8 Research):** Until Nigerian CORS spacing reaches `< 50–80 km`, retain physical-anchor `est-stec + est-ztd` as the highest-performing research baseline on `100–220 km` baselines and gate Fixed-VRS strictly to enclosing polygons with `min_fixed_aux_refs >= 2`, `weight_norm <= 2.5`, and active network-IAR lock.
2. **Continuous Causal Kalman Network IAR & Seamless FLOAT Fallback:** Replace 2-hour batch windows in `resolve_reference_network_iar()` with a continuous causal Kalman filter for real-time network DD IAR, and design a clean, non-corrupting fallback handoff to single-base / causal B-05 FLOAT during unfixed scintillation windows so kinematic rovers never suffer `ns=4` PDOP spikes (`442 m`) when Fixed-VRS drops unfixed satellites.
3. **Dense `<50–80 km` CORS Trial (Stage B Authorized Access):** Acquire authorized live/recorded multi-GNSS RTCM streams from a dense Nigerian CORS cluster (e.g., Lagos / Abuja / Rivers State `< 60 km` inter-station spacing) where planar equatorial ionospheric residuals stay `< 3 cm`, enabling high-availability (`>80%`) Fixed-VRS validation.
4. **Real-Time Precise Orbits/Clocks & SSR Coupling:** Incorporate IGS Real-Time Service (RTS) orbit/clock corrections and investigate regional SSR / undifferenced OSB phase-bias modeling to remove `200+ km` broadcast orbit error and enable multi-constellation GPS + Galileo + BeiDou PPP-RTK.
5. **GLONASS FDMA IFPB Calibration & Multi-GNSS Authentic Validation:** Calibrate receiver-pair GLONASS IFPBs on authorized multi-GNSS Nigerian CORS receivers and validate authentic GPS + Galileo (`E1/E5a`) Fixed-VRS on 2024+ multi-constellation networks.
6. **Hardened Vertical/Height-Coupled `FalseFixGuard` & Phase 16 Hardware Rover Trials:** Add vertical-ZTD consistency checks and mandatory `min_fixed_aux_refs >= 2` metadata enforcement into `FalseFixGuard`, then execute controlled field trials against commercial multi-constellation GNSS rovers (Phase 16) before any operational consideration.
