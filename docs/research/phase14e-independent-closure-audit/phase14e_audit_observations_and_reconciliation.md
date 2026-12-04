# NLGCP Phase 14E — Audit Observations and Formal Reconciliation

**Record Type:** Scientific Erratum & Audit Observation Reconciliation  
**Authoritative Audit Reference:** `docs/research/phase14e-independent-closure-audit/phase14e_independent_closure_audit.md`  
**Preserved Original Phase 14E Report:** `docs/research/phase14e_multignss_realtime_ntrip_validation.md` (commit `d1eef15c6ef72e53a0de532605abb1d30241434d`, preserved unmodified)  
**Preserved Empirical Artifact:** `${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e_validation_summary.json` (run `phase14e-20261204T054439Z-ad9d64`, SHA-256 `440c40afae9f…`, preserved unmodified)  
**Date:** 2026-12-04

---

## Purpose and Historical Preservation Rule

In accordance with NLGCP scientific integrity and reproducibility standards, the committed Phase 14E report (`d1eef15`) and the persisted empirical summary JSON (`440c40afae9f…`) are **preserved completely unmodified**. Rather than silently rewriting historical commits or empirical artifacts, this document formally records, reconciles, and governs the three non-blocking observations identified during the independent Phase 14E scientific closure audit.

---

## Observation 1 — `FalseFixGuard` `standard_brdc_saas` False-Fix Rejection Arithmetic

### 1.1 Discrepancy Recorded
- **Original Statement Requiring Correction (`docs/research/phase14e_multignss_realtime_ntrip_validation.md`, Section 15, bullet 2):**
  > `False-Fix Rejection (standard_brdc_saas): Rejected 100% (174/174) of raw Q=1 false-fix candidates emitted by RTKLIB under uncorrected broadcast ionosphere across all 3 baselines (uncorrected_long_baseline, low_ratio, low_sats, pos_jump_from_float).`
- **Nature of Discrepancy:** A prose summation error of `-10` (`174` stated vs `184` actual). Both the underlying `phase14e_validation_summary.json` and all `28` `standard_brdc_saas` `.pos` files contain the exact count **`184`**.

### 1.2 Independent Recalculation Breakdown
Independent from-scratch parsing of all `28` `standard_brdc_saas` `.pos` files (and exact reconciliation against `phase14e_validation_summary.json`) established:

| Experiment | Cases Contributing Raw `Q=1` (`standard_brdc_saas`) | Raw `Q=1` Candidates | Guard Rejected | False-Fix Escapes |
|---|---|---:|---:|---:|
| **2011 `ABUZ -> OSGF`** (`235.623 km`) | `G` static Direct (`33`), RTCM (`33`); `G` kin Direct (`2`), RTCM (`2`); `G+R` static Direct (`18`), RTCM (`18`); `G+R` kin Direct (`18`), RTCM (`17`) | `141` | `141` | `0` |
| **2024 `EKAK -> ABFC`** (`487.636 km`) | `G` static Direct (`9`), RTCM (`9`); `G` kin Direct (`0`), RTCM (`1`); `G+E` all 4 (`0`); `G+R+E` all 4 (`0`) | `19` | `19` | `0` |
| **2024 `EKAK -> PHRI`** (`105.553 km`) | `G` static Direct (`0`), RTCM (`3`); `G` kin Direct (`20`), RTCM (`0`); `G+R` static Direct/RTCM (`0`/`0`); `G+R` kin Direct (`0`), RTCM (`1`) | `24` | `24` | `0` |
| **Total (`28` runs)** | All `standard_brdc_saas` Direct & RTCM runs (`uncorrected_long_baseline = 184`) | **`184`** | **`184`** | **`0`** |

### 1.3 Corrected Authoritative Statement for All Future Documents
> Across all `28` `standard_brdc_saas` full-24-hour runs spanning the three Nigerian baselines (`2011 ABUZ->OSGF`, `2024 EKAK->ABFC`, `2024 EKAK->PHRI`), `FalseFixGuard` rejected **`184/184` (`100%`)** of raw `Q=1` false-fix candidates emitted by RTKLIB under uncorrected broadcast ionosphere, with **`0` false-fix escapes**.

### 1.4 Cross-References
- `docs/research/phase14e-independent-closure-audit/phase14e_independent_closure_audit.md` (Sections 1 & 9)
- `docs/research/phase14e-independent-closure-audit/phase14e_evidence_register.md` (`EV-17`)
- `docs/research/phase14e-independent-closure-audit/phase14e_metric_reconciliation.md` (Section 3)

---

## Observation 2 — `wall_s = 0.0` Timing Provenance on Reused Positioning Runs

### 2.1 Audit Finding
- Independent inspection of `phase14e_validation_summary.json` (run `phase14e-20261204T054439Z-ad9d64`) showed that **`25` of the `56`** positioning entries record `"wall_s": 0.0` (the `16` runs of `2011_abuz_osgf_gr`, the `8` `G`-only runs of `2024_ekak_abfc_gre`, and `2024_ekak_abfc_gre_g_e_standard_brdc_saas_static_direct`).
- **Root Cause:** The initial cold-start invocation of `phase14e-20261204T054439Z-ad9d64` completed those `25` full-24h runs before the 3-frequency Galileo `l1+l2+l5` `est-stec` runs exceeded the original `600 s` subprocess timeout. After increasing the per-job timeout to `2,400 s`, the run was resumed inside the **same** run directory using `--resume-run-dir`, which verified byte-identical `.conf` files and final-epoch (`23:59:30`) `.pos` completeness before skipping re-execution and assigning `wall_s = 0.0`.

### 2.2 Mandatory Interpretive Constraints
1. `wall_s = 0.0` values **must NEVER be interpreted** as actual zero-duration `rnx2rtkp` execution.
2. `total_wall_s = 1,795.119 s` in `phase14e_validation_summary.json` represents only the resumed execution segment, not cold-start total runtime across all `56` runs.
3. All `25` reused `.pos` outputs remain preserved inside `phase14e-20261204T054439Z-ad9d64` with independently verified SHA-256 digests and exact `.conf` matches; therefore **positioning accuracy, epoch availability, FIX availability, and `FalseFixGuard` metrics are completely unaffected and valid**.
4. No computational performance or runtime-benchmarking claim in any manuscript or report may rely on `wall_s = 0.0` entries or `total_wall_s = 1,795.119 s` without an independent, unresumed timing run.

### 2.3 Recommended Provenance Fix for Future Phases (Not Implemented Now)
When resuming a validation run in Phase 14F or later:
- Record `"execution_origin": "RESUMED_REUSED_IDENTICAL_CONF"` alongside `"wall_s": null` (or load the original recorded `wall_s` from a per-case sidecar `.meta.json` written when the `.pos` was first produced), rather than emitting a numeric `0.0`.
- Record `"resumed_from_prior_invocation": true` and separate `cold_start_wall_s` from `resumed_segment_wall_s` in the top-level run summary.

---

## Observation 3 — `FalseFixGuard` ROTI and PDOP Gate Empirical Trigger Scope

### 3.1 Audit Finding
Independent audit of `monitoring_metrics.py`, `network_iar.py`, `test_phase14e_multignss_realtime.py`, and the aggregate rejection-reason histogram across all `56` empirical positioning runs (`low_sats: 716`, `insufficient_persistence: 273`, `uncorrected_long_baseline: 184`, `low_ratio: 136`, `large_formal_sd: 118`, `pos_jump_from_float: 8`) confirmed four distinct maturity tiers:

| Aspect | Status in Phase 14E | Evidence |
|---|---|---|
| **1. Metric calculation & observation (ROTI & DOP)** | **Independently verified on archived Nigerian data** | Genuine GPS phase ROTI (`99.83%` coverage, `1.20%–3.30%` disturbed `>0.5 TECU/min`, peak `2.6146 TECU/min`) and GPS / GPS+Galileo DOP (`-30.5%` to `-32.2%` mean PDOP reduction) |
| **2. Guard gate implementation** | **Implemented & wired into empirical runner** | `roti_monitoring_attached = True` and `pdop_monitoring_attached = True` on all `56` runs (`network_iar.py`, `phase14e_validation.py`) |
| **3. Synthetic unit-test verification** | **Unit-tested on labelled synthetic fixtures** | `test_false_fix_guard_rejects_high_roti_and_poor_dop` (`6` `disturbed_iono_roti` + `6` `poor_geometry_dop` rejections) |
| **4. Empirical guard trigger events** | **`0` empirical trigger events across all `56` runs** | RTKLIB emitted zero raw `Q=1` solutions during epochs with `ROTI > 0.5 TECU/min` or `PDOP > 4.0`; neither gate fired on archived data |

### 3.2 Mandatory Scientific Disclosure Rule
Future manuscripts, presentations, and Phase 14F reports **must NOT** describe the ROTI or PDOP `FalseFixGuard` rejection gates as empirically validated or field-validated false-fix rejection mechanisms. They must be described strictly as:
> *Implemented and synthetically unit-tested guard gates wired to genuinely observed archived ROTI and PDOP series, with zero empirical trigger events observed across the 56 archived Phase 14E runs.*

### 3.3 Recommended Controlled Future Experiment (Planned Only — Not Executed Now)
In Phase 14F (Track A archived data), evaluate shorter Nigerian baselines (`< 50 km`, where RTKLIB attempts integer ambiguity resolution even during post-sunset equatorial scintillation `19:00–23:00 UTC` or high-elevation-mask geometry stress) across quiet vs disturbed ROTI strata (`ROTI <= 0.5` vs `> 0.5 TECU/min`) and controlled satellite-masking PDOP stress (`PDOP > 4.0`) to measure genuine empirical true-positive vs false-positive ROTI/PDOP guard trigger rates.
