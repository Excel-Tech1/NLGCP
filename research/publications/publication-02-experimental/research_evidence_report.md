# Publication 2: Experimental Evaluation — Research Evidence Report

**Working Title:** *"Experimental Evaluation of Multi-GNSS Correction Processing and RTCM-Based Positioning Workflows for a Nigerian GNSS Correction Platform."*  
**Audit Date:** 2026-12-08  
**Repository Baseline:** `phase14/multignss-realtime-ntrip-validation` @ `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`  
**Phase 14E Formal Closure Decision:** **`CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`** (`d1eef15c6ef72e53a0de532605abb1d30241434d`, `734589959e499201d4aa8b99362cee536bd66908`)  
**Phase 14F Status:** **`PLANNED / NOT STARTED`**  
**Operational Approval State:** `OPERATIONAL_APPROVED = FORBIDDEN`

---

## 1. Executive Synthesis of Experimental Evidence

Across Phases 3–14E and research sprints B-00 through Fixed-VRS and `NLGCP-E2E-01`, the NLGCP programme has accumulated a deeply audited corpus of **offline archived Nigerian NIGNET experiments (`2011` and `2024`)**, **loopback (`127.0.0.1`) RTCM/NTRIP streaming evaluations**, and **independent multi-decoder & truth-referenced audits** — while maintaining strict scientific transparency regarding negative findings, single-day sample limits, and unexecuted field/WAN tiers.

### Key Verified Empirical Achievements
1. **Independent Geodetic Reference Truth (`PRIDE PPP-AR 3.2.8`):** Verified `13` Nigerian stations (`9/9` Mar 2011 `IGS05` PPP-FLOAT `2.64–13.08 mm` 3D rep; `8/9` Dec 2011 `IGS08` PPP-FLOAT `1.35–2.98 mm` 3D rep; `4/4` 2024 DOY 026 `IGS20` PPP-AR `<0.6 mm` formal 1σ) and proved `6.44 mm` horizontal monument continuity over `12.14` years (`2011 OSGF -> 2024 ABFC00NGA`).
2. **Millimetre RTCM-to-Direct Positioning Fidelity (Phase 14D + Audit):** Freshly generated RTCM `1005+1074` delivered byte-exact over loopback NTRIP (`2,881/2,881` frames, `0` CRC fails) reproduced direct raw RINEX `est-stec` positioning within **`0.57–2.52 mm` static H** and **`1.52–5.31 mm` kinematic H** across `2,880` matched epochs (`216.3 km` 2011 & `105.6 km` 2024), with `4/4` bit-exact `.pos` SHA-256 reproduction and a forensic proof that the 2024 `brdc_saas` divergence (`0.323 m` sta / `0.830 m` kin) stemmed from `6` knife-edge `|ΔGF| ≈ 0.050 m` crossings caused by MSM4 `DF401` `0.5584 mm` phase quantization.
3. **Multi-GNSS Trade-Offs on Long Equatorial Baselines (Phase 14E, `56` Full-24h Runs):**
   - `2011 ABUZ->OSGF` (`235.6 km`): Adding GLONASS (`G+R`) raised `est-stec` guard FIX availability (`58.056% -> 63.021%` static, `52.465% -> 61.944%` kinematic over `/2,880` expected epochs), cut kinematic 3D RMS by **`-56.5%`** (`0.2518 -> 0.1096 m`), and eliminated `low_sats` guard rejections (`175/168 -> 0`).
   - `2024 EKAK->ABFC` (`487.6 km`): Adding Galileo and GLONASS slashed kinematic RTCM H RMS by **`-77.3%`** (`G+E`: `0.3939 -> 0.0893 m`) and **`-83.0%`** (`G+R+E`: `-> 0.0671 m`) and reduced mean PDOP by **`-30.5%` to `-32.2%`**, but **reduced full-vector LAMBDA guard FIX availability** (`14.51%–22.19%` `G` → `4.06%–6.46%` `G+E`/`G+R+E`) due to absent Partial Ambiguity Resolution (PAR) in `RTKLIB v2.4.2-p13`.
   - `2024 EKAK->PHRI` (`105.6 km`): Exact 5-decimal Phase 14D GPS parity (`2.52 mm` sta / `5.31 mm` kin diff RMS); `G+R` static RTCM achieved `0.0232 m` H RMS (`37.083%` FIX).
   - **BeiDou (`C`):** `0%` observations across all inspected 2011/2024 archives; RTCM `1124` strictly `DECLARED` only.
4. **Zero-Escape Blind `FalseFixGuard` Performance:** Achieved **`0` false-fix escapes across `24,750` guard-accepted FIX epochs** in Phase 14E (`12,446` Direct + `12,304` RTCM) and rejected **`184/184` (`100%`)** uncorrected `standard_brdc_saas` raw `Q=1` false fixes (reconciled from original prose `174/174`), plus `49/49` in Phase 14D and `7/7` in B-02 v2.
5. **Atmospheric, Network IAR & Integer-Preserving Fixed-VRS Benchmarks:** Proved interior-hull atmospheric gains (`+26.1%–30.4%` LOOCV; `+56.16%` kin / `+57.76%` sta FLOAT VRS in B-02 v2; `583/583 = 100%` zero N1 triangle closures across `22` triangles; first authentic cm VRS FIX `2.31–4.68 cm` H with `0` escapes in primary configs) alongside honest operational limits (`0.5%–7.4%` full-day VRS FIX at `200–520 km`, 4 dissected escape clusters, physical-anchor `est-stec` superiority at `200+ km`).
6. **Multi-Decoder RTCM & Loopback Software-Rover Verification:** Validated authentic `1005/1006/1020/1074/1084/1094` streams (`5,784` & `8,662` frames, `0` CRC fails, `5.16–5.18 mm` PR RMS, `0.17 mm` phase RMS) across 3–4 independent decoder families (`spec_decoder.py`, `RTKLIB convbin` + native `input_rtcm3`, `ESA gLAB v6.0.0` for `1005/1006/1008`/CRC-24Q, and `pyrtcm 1.2.1` on synthetic); verified `100.0%` byte-exact loopback NTRIP (`LocalNtripCaster`/`LocalNtripClient`, `str2str` pull/push/reconnect, and isolated `rtkrcv` NTRIP+TCP ingestion).

---

## 2. Phase 14E Scientific Audit — Mandatory Preserved Findings

All 9 audit dimensions of Phase 14E (`phase14e-20261204T054439Z-ad9d64`) have been independently reconciled in `docs/research/phase14e-independent-closure-audit/` and must be reported transparently in Publication 2:

1. **56-Run Matrix Integrity:** `0` positioning discrepancies across all `56` persisted `.pos` files upon independent from-scratch recalculation (`phase14e_metric_reconciliation.md`).
2. **Multi-GNSS Accuracy vs. FIX Trade-Off:** Clearly documented (`G+R` improved both accuracy & FIX at `235.6 km`; `G+E`/`G+R+E` slashed kinematic error `-77.3%` to `-83.0%` at `487.6 km` while lowering full-vector FIX due to absent PAR and `MAXPRNGAL=30`).
3. **`184/184` vs. `174/174` Reconciliation:** Original `d1eef15` prose stated `174/174` `standard_brdc_saas` raw `Q=1` rejections; independent sum across all `28` `brdc_saas` runs is **`184/184` (`100%`)** (`141` in 2011 + `19` in 2024 `ABFC` + `24` in 2024 `PHRI`, `0` escapes).
4. **`25/56` `wall_s = 0.0` Resume-Run Timing Provenance:** `25/56` runs (`16` 2011 + `8` 2024 `ABFC G` + `1` `ABFC G+E brdc sta dir`) were reused via `--resume-run-dir` after timeout expansion (`600 s -> 2,400 s`), so `total_wall_s = 1,795.119 s` covers only the `31` freshly executed runs plus RTCM/streaming/monitoring. Positioning accuracy is 100% unaffected.
5. **ROTI & PDOP Guard Status (Synthetic vs. Empirical):** ROTI (`99.83%` coverage) and `G+E` PDOP (`-30.5%` to `-32.2%`) were empirically computed and wired into all `56` runs, and the guard gates passed synthetic unit tests (`6+6` rejections), **but `0` empirical trigger events** occurred across the `56` runs. Must NOT be claimed as empirically validated active rejection filters.
6. **Upstream `RTKLIB v2.4.2-p13` Findings:** Discovered and non-destructively mitigated `src/rinex.c:730` Galileo `L6` struct buffer overflow (`10,595 km` divergence); documented `MAXPRNGAL=30` (`E31/33/34/36` dropped), `1230` omission on RINEX 2.11, and `rtkrcv` `adjweek()` host wall-clock stamping (`rtcm3.c:117`).
7. **Companion Code Audit Items (`F1`–`F5`):** Disclosed transparently (`F1` pacing folded into `e2e_local_ms`; `F2a` missing duplicate-epoch cap; `F2b` unpopulated `gap_s`; `F3` `DF110` 1-yr DOY on 2011 `1020`; `F4` `locate_str2str` fallback; `F5` band-2 continuity check).
8. **Original Artifact Preservation:** Original `d1eef15` report and empirical JSON (`phase14e_validation_summary.json`, SHA-256 prefix `440c40afae9f…`, currently unmounted in sandbox) remain completely unmodified.
9. **Formal Closure & Next Phase:** Phase 14E = **`ACCEPTED WITH DOCUMENTED LIMITATIONS`**; Phase 14F = **`PLANNED / NOT STARTED`**.

---

## 3. Critical Experimental Gaps Blocking Immediate High-Impact Journal Submission

Publication 2 has rich authentic evidence, but **five concrete experimental gaps** currently constrain its statistical generalizability and scope (detailed across [statistical_assessment.md](statistical_assessment.md) and [accuracy_and_latency_assessment.md](accuracy_and_latency_assessment.md)):
1. **Single-Day Macro Sample Size in Phase 14E (`n = 1` day per pair, `2` dates total):** Phase 14E multi-GNSS comparisons are strictly descriptive with zero hypothesis tests or confidence intervals (`219/220` 2024 nav-ready days still lack `PRIDE PPP-AR` coordinates).
2. **Zero `<50 km` Verified Multi-GNSS Nigerian Baselines:** Shortest verified baseline is `105.553 km` (`EKAK->PHRI`); zero native RINEX 3.04 or `1 Hz` Nigerian datasets exist yet (Phase 14F Gate 2).
3. **Zero BeiDou Observations & Unvalidated Authentic RTCM `1230`:** BeiDou is `0%`; `pos2-gloarmode=off`.
4. **Loopback-Only NTRIP (`WAN = NOT MEASURED`) & Offline Software Rover Only:** Zero real WAN/cellular latency or packet-loss measurements, zero live Nigerian CORS (`BLOCKED_EXTERNAL_ACCESS`), zero physical commercial rover or ISO 17123-8 field campaigns (`BLOCKED_HARDWARE_ACCESS`), and `rtkrcv` live accuracy against truth is `NOT MEASURED`.
5. **Unmeasured Standard Metrics:** `CEP50`/`CEP95`, Phase 14D/14E `TTFF`, cold-start `wall_s` for `25/56` Phase 14E runs, and empirical ROTI/PDOP guard trigger rates (`0` triggers) are explicitly `NOT MEASURED` or incomplete.
