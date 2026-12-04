# NLGCP Phase 14E — Independent Scientific Closure Audit Report

**Audit Type:** Non-Destructive, Read-Only Independent Scientific & Technical Closure Audit  
**Audited Phase:** Phase 14E — Multi-GNSS Integration and Real-Time NTRIP Streaming Validation  
**Audited Branch:** `phase14/multignss-realtime-ntrip-validation`  
**Audited HEAD Commit:** `d1eef15c6ef72e53a0de532605abb1d30241434d` (`ba2f3e8` implementation + `d1eef15` documentation)  
**Verified Baseline Origin:** `27fb3b787745efeec75c7d3140edf7da7f72be44` (`phase14d/scientific-closure-audit` HEAD)  
**Audited Run ID:** `phase14e-20261204T054439Z-ad9d64`  
**Audit Date:** 2026-12-04  
**Final Closure Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Operational Approval:** `FORBIDDEN` (`OPERATIONAL_APPROVED = FORBIDDEN`)

---

## 1. Executive Summary

An independent, strictly read-only scientific and technical closure audit was conducted on NLGCP Phase 14E by directly inspecting Git references and commit diffs, verifying raw archive SHA-256 immutability, re-parsing all generated and NTRIP-received `.rtcm3` binary streams from disk, checking `str2str` and `rtkrcv` artifacts, recalculating all `56` full-24-hour (`2,880`-epoch) `rnx2rtkp` `.pos` positioning solutions from scratch against independent station catalogue truth, cross-checking Phase 14D regression artifacts, and auditing security controls and open Phase 15 register findings.

**Headline Audit Findings:**

1. **Git, Baseline, Tool & Archive Integrity (`VERIFIED`):** Branch `phase14/multignss-realtime-ntrip-validation` descends cleanly from `27fb3b787745efeec75c7d3140edf7da7f72be44` with exact commits `ba2f3e8` and `d1eef15c6ef72e53a0de532605abb1d30241434d`. All six protected historical references (`phase14d/scientific-closure-audit`, `phase14/generated-rtcm-positioning-validation`, `phase14/gnss-processing-integration`, `phase14/historical-replay-runtime`, `integration/main-consolidation-pre-phase14`, `main`) are bit-for-bit untouched. All raw GNSS archives (`5/5` files per experiment) match recorded SHA-256 checksums verbatim, and all four RTKLIB tool binaries (`rnx2rtkp`, `convbin`, `str2str`, `rtkrcv`) match reported SHA-256 digests. Two unrelated pre-existing untracked directories exist under `docs/research/` (`phase15-empirical-research-design/`, `supervisor_meeting_2026/`) and were left untouched.
2. **Multi-GNSS RTCM & Independent Decoding (`VERIFIED`):** Re-parsing the persisted `*_generated.rtcm3` and `*_received.rtcm3` binaries on disk confirmed byte-exact NTRIP equality, `0` CRC-24Q failures, exact `1006` height (`0.1710 m`), exact `1020` FCN counts (`23` in 2011 `ABUZ`; `21` in 2024 `EKAK00NGA`), `5,784/5,784` (2011) and `8,662/8,662` (2024) spec-decoded frames, and `2,880/2,880` `convbin` RINEX 3.02 epochs (`G:29, R:23` in 2011; `G:30, R:21, E:19` in 2024 with max Galileo PRN `E30` confirming `RTKLIB v2.4.2-p13` `MAXPRNGAL=30`).
3. **56 Full-24h Positioning Runs & Phase 14D Regression Parity (`VERIFIED`, `0` JSON/`.pos` Discrepancies):** Independent from-scratch parsing of all `56` `.pos` and `.conf` files confirmed **`0` discrepancies** across all `.pos` SHA-256 hashes, solved epoch counts, raw `Q=1/Q=2/Q=5` counts, E/N/U/H/V/3D RMS, p95, max 3D, expected-epoch (`2,880`) FIX availability denominators, and matched-epoch Direct-vs-RTCM comparisons, plus `56/56` verified `pos2-slipthres=0.0500` and `pos2-gloarmode=off` configs. Exact 5-decimal Phase 14D regression parity (`2.52 mm` static / `5.31 mm` kinematic H diff RMS) was independently confirmed against `${NLGCP_DATA_ROOT}/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json`.
4. **Minor Discrepancies & Audit Observations Identified (Non-Blocking):**
   - **Prose arithmetic discrepancy (Section 15 of Phase 14E report):** The Phase 14E report stated `174/174` (`100%`) raw `Q=1` `standard_brdc_saas` false fixes were rejected; independent summation across all `28` `standard_brdc_saas` runs yields **`184/184`** (`141` in 2011 + `19` in 2024 ABFC + `24` in 2024 PHRI). All `184/184` were rejected (`0` escapes); the scientific conclusion is unchanged.
   - **Resumed run timing provenance:** `25/56` positioning runs in `phase14e-20261204T054439Z-ad9d64` record `wall_s = 0.0` because the run resumed after an initial `600 s` timeout on 3-frequency Galileo `est-stec` cases. All `25` `.pos` files reside in the same run directory with identical verified `.conf` files and exact SHA-256 digests, so accuracy metrics are valid; `total_wall_s = 1,795.119 s` reflects only the resumed portion.
   - **ROTI/PDOP `FalseFixGuard` empirical trigger scope:** ROTI (`99.83%` coverage) and DOP (`-30.5%` to `-32.2%` PDOP with Galileo) are verified on archived data and wired into `FalseFixGuard`, and both guard gates are unit-tested on synthetic fixtures; however, **`0` empirical `disturbed_iono_roti` or `poor_geometry_dop` rejections** occurred across the `56` archived runs because RTKLIB emitted no raw `Q=1` during those windows.
   - **Ephemeral vs persisted streaming artifacts:** Full-session `*_received.rtcm3` streams, `str2str` client-pull (`11,478 B`) and reconnect (`891 B`) captures, and `rtkrcv` trace/solution files (`40,715 B` trace, `15`-row `.pos` showing wall-clock date `2026/12/04`) were independently verified on disk. Short/medium replay metrics and `str2str` server push (`95/95` frames) are supported by `phase14e_validation_summary.json` and unit tests rather than separate raw capture files on disk.
5. **Security & Operational Gate (`VERIFIED`):** All `7` pre-existing Phase 15 security findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain explicitly `OPEN`. `OPERATIONAL_APPROVED = FORBIDDEN` remains strictly enforced. Phase 14E does **not** authorize production deployment, live CORS operation, or field rover claims.

**Closure Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS.**

---

## 2. Audit Scope and Methodology

This audit adhered strictly to non-destructive, read-only rules:
- Zero source, test, dataset, empirical artifact, or Git reference modifications were made.
- Five independent verification passes were executed strictly in memory:
  1. **Git & Provenance Audit:** Read-only `git status`, `git rev-parse`, `git log`, `git show --stat`, and `git merge-base --is-ancestor`, plus SHA-256 verification of tool binaries and summary JSON copies.
  2. **Implementation & Security Code Audit:** Inspection of all `11` implementation/test files in `ba2f3e8` and `4` documentation files in `d1eef15`, verifying loopback enforcement, credential redaction, `0600` temp config deletion, read-only API sanitization, and preservation of Phase 14C/14D code paths.
  3. **RTCM & Streaming Disk Audit:** Re-parsing persisted `*_generated.rtcm3`, `*_received.rtcm3`, `*_reconstructed_base.obs`, `str2str_*.rtcm3`, `rtkrcv_live.pos`, and `rtkrcv_202612040640.trace` files using independent Phase 9 framing and B-07 clean-room `spec_decoder.py`.
  4. **From-Scratch Positioning & Guard Reconciliation:** Re-parsing all `56` `.pos` and `.conf` files from disk, recomputing ENU errors against catalogue ECEF truth, verifying expected-epoch (`2,880`) FIX denominators, summing all `FalseFixGuard` rejections/escapes, and cross-checking Phase 14D summary JSON.
  5. **Evidence-Tier Classification:** Every claim was graded as *Independently reproduced*, *Independently inspected (artifact/code verified)*, *Partially verified*, or *Not independently verifiable*, without rerunning destructive workflows.

---

## 3. Git and Baseline Integrity

| Reference / Check | Expected | Independently Observed | Status |
|---|---|---|---|
| Active branch | `phase14/multignss-realtime-ntrip-validation` | `phase14/multignss-realtime-ntrip-validation` | `PASS` |
| Active `HEAD` | `d1eef15c6ef72e53a0de532605abb1d30241434d` | `d1eef15c6ef72e53a0de532605abb1d30241434d` | `PASS` |
| Implementation commit | `ba2f3e8` (`11` files, `+4199/-1`) | `ba2f3e8` (`11` files, `+4199/-1`) | `PASS` |
| Documentation commit | `d1eef15` (`4` files, `+511/-1`) | `d1eef15` (`4` files, `+511/-1`) | `PASS` |
| Descends from Phase 14D audit HEAD | `27fb3b787745efeec75c7d3140edf7da7f72be44` | `git merge-base --is-ancestor` exit `0` (`ANCESTOR_OK`) | `PASS` |
| `phase14d/scientific-closure-audit` | `27fb3b787745efeec75c7d3140edf7da7f72be44` | `27fb3b787745efeec75c7d3140edf7da7f72be44` | `PASS` |
| `phase14/generated-rtcm-positioning-validation` | `995087858ef3adec4892e28607987ff10ece8529` | `995087858ef3adec4892e28607987ff10ece8529` | `PASS` |
| `phase14/gnss-processing-integration` | `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` | `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` | `PASS` |
| `phase14/historical-replay-runtime` | `21c1bc9f411eebb020b6cff23967e41e3ca334b5` | `21c1bc9f411eebb020b6cff23967e41e3ca334b5` | `PASS` |
| `integration/main-consolidation-pre-phase14` | `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f` | `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f` | `PASS` |
| `main` | `5b5217a0033191134effebe0027d4ee16f70de5f` | `5b5217a0033191134effebe0027d4ee16f70de5f` | `PASS` |
| Tracked working tree | Clean | `0` modified/staged tracked files | `PASS` |
| Untracked workspace items | Clean | Two unrelated pre-existing untracked dirs: `docs/research/phase15-empirical-research-design/`, `docs/research/supervisor_meeting_2026/` | `OBSERVED_NOTE` |

**Raw Archive & Tool Provenance:** All `15` raw input checksums (`5` per experiment: catalogue CSV, GPS/mixed nav, GLONASS nav, base raw obs, rover raw obs) match current on-disk raw files verbatim. All four tool binaries match reported SHA-256 digests (`rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`, `str2str` `fe60cfee…`, `rtkrcv` `2b1f2e52…`).

---

## 4. Implementation Inspection

Direct line-by-line review of commit `ba2f3e8` confirmed:

1. **Architecture Alignment & Non-Duplication:** `multignss_rtcm.py` directly imports and reuses Phase 11 / B-06 `ReferenceStation1005`, `ReferenceStation1006`, `GlonassEphemeris1020`, `GlonassCodePhaseBias1230`, `Msm4Message`, `MsmSystem`, Phase 9 `encode_payload_frame`/`parse_stream`, and B-07 `decode_rtcm_stream_independent_spec`. Phase 14C `encode_single_base_rinex_to_rtcm()` was not modified.
2. **Loopback Enforcement:** `realtime_streaming.py` binds all `CasterConfig`, `ClientConfig`, TCP rover servers, `str2str` URLs, and `rtkrcv` `inpstr1/inpstr2` paths strictly to `LOOPBACK_HOST` (`127.0.0.1`).
3. **Credential Redaction & Temp Cleanup:** `redact_secrets()` scrubs passwords from captured `str2str`/`rtkrcv` logs; `rtkrcv_loopback.conf` is written `0o600` and unlinked in `finally` (confirmed absent on disk); all `str2str` subprocesses run with `cwd=str(work_dir)`.
4. **API Isolation (`apps/api/src/nlgcp_api/v1_router.py`):** `GET /api/v1/validation/phase14e/status` is strictly read-only (`POST` returns `405` via FastAPI router registration, verified in `test_v1_api.py`), projects only sanitized metric dicts via `_sanitize_phase14e_experiment()`, strips filesystem paths and secrets, and hardcodes `live_cors = False`, `operational_approved = False`, `operational_classification = "FORBIDDEN"`, `network_boundary = "127.0.0.1_LOOPBACK_ONLY"`, and `physical_receiver_validation = "BLOCKED_HARDWARE_ACCESS"`.
5. **Phase 14D Preservation:** `network_iar.py` (`+6/-1`) adds an optional `expected_epochs: int | None = None` parameter backward-compatibly; `rtcm_positioning_validation.py` (`+3/-0`) forwards `expected_epoch_count` to `audit_rover_fix_stream` without altering Phase 14D solver or comparison logic.
6. **Derived Staging Isolation (`_stage_rnx211_without_band678`):** Writes only derived `*_noband678.24O` files inside the run's isolated `staged/rinex/` folder, leaving raw archives untouched, and activates strictly on Galileo-enabled cases (`navsys & 8`).

---

## 5. RTCM and Multi-GNSS Assessment

Independent disk re-parsing of `*_generated.rtcm3`, `*_received.rtcm3`, and `*_reconstructed_base.obs` verified:

- **`1005` / `1006` Handling:** `1006` emitted on both authentic archives with exact verified `0.1710 m` height (`0.0000 m` height error; `0.047 mm` ARP error on `ABUZ`, `0.062 mm` on `EKAK00NGA`). Unit tests confirm automatic fallback to `1005` when height is `None` or out of `[0.0, 6.5535] m` without fabricating height.
- **`1020` + `1084` (GLONASS):** Authentic FCNs parsed from `brdc3390.11g.Z` (`23` slots in 2011) and `BRDC00IGS_R_20240260000_01D_MN.rnx.gz` (`21` dual-freq slots in 2024) enabled unmodified `convbin` to reconstruct `2,880/2,880` GLONASS carrier-phase epochs at `0.168 mm` RMS (`max 0.2412 mm`). On 2024 `EKAK00NGA`, `R06/R10/R23` and `10,902` L1-only observations were honestly excluded rather than fabricated.
- **`1094` (Galileo):** `23/23` Galileo PRNs encoded and spec-decoded on 2024 `EKAK00NGA` (`1C`/`5Q`, `22,471` obs, `2,880` epochs). Independent inspection of `*_reconstructed_base.obs` confirmed `convbin` reconstructed exactly **`19` Galileo PRNs with maximum PRN `E30`** (`E31, E33, E34, E36` dropped by `RTKLIB v2.4.2-p13` `MAXPRNGAL=30`, accurately documented and not misreported as decoded by `convbin`).
- **`1230` (GLONASS Code-Phase Biases):** Absent from all authentic RINEX 2.11 streams (`glonass_1230_emitted = False`, `OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`); unit-tested and spec-decoded only on explicitly labelled synthetic fixtures (`test_glonass_1230_emitted_only_when_explicitly_supplied_synthetic`).

---

## 6. NTRIP Streaming Assessment

| Streaming Artifact / Claim | Verification Basis | Outcome |
|---|---|---|
| Strict `127.0.0.1` loopback binding & non-live-CORS labelling | Code inspection + JSON metadata across all 5 sessions | `VERIFIED` |
| Full-session byte-exact NTRIP delivery (`2011`: `5,784/5,784` fr `958,450 B`; `2024 ABFC` & `PHRI`: `8,662/8,662` fr `1,214,247 B`) | Independent SHA-256 & byte-for-byte comparison of persisted `*_generated.rtcm3` vs `*_received.rtcm3` + Phase 9 / spec_decoder (`0` CRC fails) | `VERIFIED_ON_DISK` |
| Controlled backpressure handling (`4,096`-frame bounded queue, `yield_every=16`, `18 ms`) | Code inspection + `0` dropped/missing/duplicate/OOO frames in JSON and persisted full-session streams | `VERIFIED` |
| Short (`30 ep`, `95/95` fr, `p95=13.101 ms`) & Medium (`120 ep`, `366/366` fr, `p95=8.063 ms`) paced sessions | Persisted in `phase14e_validation_summary.json` (`acceptance_passed=True`); no separate raw `.rtcm3` captures persisted for short/medium runs | `INSPECTED_IN_JSON` |
| `str2str` client pull (`11,478 B` = `27 B` NTRIP v1 header + `11,451 B` exact RTCM, `95/95` fr, `0` CRC fails) | Independently re-decoded persisted `str2str_ntrip_client_capture.rtcm3` on disk | `VERIFIED_ON_DISK` |
| `str2str` outage reconnection (`891 B` recovered) | Independently verified persisted `str2str_reconnect_capture.rtcm3` (`891 B`, `27 B` header + RTCM) on disk | `VERIFIED_ON_DISK` |
| `str2str` server push (`95/95` fr, `11,451 B` byte-exact) | Recorded in `phase14e_validation_summary.json` and exercised by unit test (ephemeral in memory; no capture file persisted on disk) | `INSPECTED_IN_JSON_AND_TEST` |
| `rtkrcv` live loopback NTRIP + TCP lifecycle (`15` epochs, `0` secrets, temp conf deleted, `adjweek()` wall-clock finding) | Independently verified persisted `rtkrcv_live.pos` (`15` rows stamped `2026/12/04 00:00:00–00:07:00`), `rtkrcv_202612040640.trace` (`40,715 B`, `rspntrip_c: response ok`, `0` secrets, `1094 prn=31/33` warnings), `rtkrcv.nav` (`260 B`), and absence of `rtkrcv_loopback.conf` | `VERIFIED_ON_DISK` |
| WAN / Live CORS / Physical Rover Performance | Report explicitly marks WAN `NOT_MEASURED_LOOPBACK_ONLY`, `live_cors=False`, hardware `BLOCKED_HARDWARE_ACCESS` | `HONESTLY_SCOPED` |

*Audit Observation on `rtkrcv` Trace:* The JSON field `rtcm_types_observed_in_trace = ["1094"]` occurred because trace level `-t 2` logs `rtcm3 1094 satellite error: prn=31/33` warnings (from `MAXPRNGAL=30`) without logging nominal `1006/1020/1074/1084` frames; ingestion of `1020/1074/1084` is independently evidenced by `rtkrcv.nav` (`260 B`) and the `15` solution epochs at `ABFC00NGA` coordinates (`9.02765°N, 7.48633°E`) in `rtkrcv_live.pos`.

---

## 7. Positioning Performance Assessment

Independent recalculation of all `56` `.pos` files confirmed **`0` numerical discrepancies** against `phase14e_validation_summary.json` and Tables 13A–13C of the Phase 14E report:

- **Experiment A (`2011 ABUZ -> OSGF`, `235.623 km`, `IGS08`):** `G+R` `est-stec` kinematic RTCM 3D RMS improved from `0.2518 m` (`G`) to **`0.1096 m`** (`-56.5%`, H `0.1036 -> 0.0851 m`), while static 3D RMS improved `0.0848 -> 0.0744 m`. Both Direct and RTCM `G+R` solved `2,864/2,880` (`99.44%`) epochs identically (first `16` epochs absent due to `brdc3390.11g.Z` window).
- **Experiment B (`2024 EKAK00NGA -> ABFC00NGA`, `487.636 km`, `IGS20`):** Upstream `RTKLIB v2.4.2-p13` `src/rinex.c:730` + `rtklib.h:486-487` band-6/7/8 buffer-overflow diagnosis is verified directly in source code. Using derived staged band-1/2/5 RINEX 2.11 copies + `l1+l2+l5` (leaving raw archives and pinned `rnx2rtkp` unmodified), `est-stec` kinematic RTCM H RMS improved from `0.3939 m` (`G`) → `0.0893 m` (`G+E`, `-77.3%`) → **`0.0671 m`** (`G+R+E`, `-83.0%`). **Critical trade-off verified:** despite the large RMS reduction, guard-validated FIX availability on this `487.6 km` baseline **dropped substantially** from `14.514%` static / `22.188%` kinematic (`G`) to `4.062%` / `6.458%` (`G+E`) and `4.931%` / `5.208%` (`G+R+E`) due to full-vector LAMBDA lacking Partial Ambiguity Resolution (PAR) in `RTKLIB v2.4.2-p13`. The Phase 14E report accurately discloses this trade-off and does not present RMS gains as unqualified improvement.
- **Experiment C (`2024 EKAK00NGA -> PHRI00NGA`, `105.553 km`, `IGS20`):** Independently cross-checked against Phase 14D's `phase14d_combined_validation_summary.json`: exact 5-decimal match on all 4 GPS comparisons (`2.52 mm` static / `5.31 mm` kinematic H diff RMS under `est-stec`; `0.32301 m` / `0.83017 m` under `standard_brdc_saas` with `pos2-slipthres = 0.0500 m` preserved). `G+R` improved static `est-stec` RTCM H RMS from `0.0265 m` to `0.0232 m` and `brdc_saas` kinematic H RMS from `1.5295 m` to `1.1142 m`.
- **Resumed-Run Provenance Note:** `25/56` positioning entries in `phase14e_validation_summary.json` show `wall_s = 0.0` from `--resume-run-dir` reuse of completed `.pos` files inside the same run directory (`phase14e-20261204T054439Z-ad9d64`); all `56` `.conf` and `.pos` files were verified present, matching, and complete.

---

## 8. FIX Availability Analysis

Verified in both code (`network_iar.py:1038-1048`, `phase14e_validation.py:267-316`, `rtcm_positioning_validation.py:472-513`) and across all `56` empirical outputs:
- Every run uses `expected_epochs = 2,880` as the FIX availability denominator: `guard_accepted_FIX_epochs / 2880 × 100`.
- On `2011 ABUZ -> OSGF` `G+R` (`2,864` solved of `2,880` expected epochs), static RTCM FIX availability is accurately computed as `1815 / 2880 × 100 = 63.021%` (NOT `1815 / 2864 = 63.373%`), and kinematic RTCM as `1784 / 2880 × 100 = 61.944%` (NOT `62.290%`).
- Incomplete-session denominator behavior is explicitly unit-tested (`test_false_fix_guard_incomplete_session_expected_epochs_denominator`: `40/100 = 40.0%`).

---

## 9. `FalseFixGuard`, ROTI, and DOP Assessment

- **Zero False-Fix Escapes (`VERIFIED`):** Across all `56` runs (`24,750` total guard-accepted FIX epochs: `12,446` Direct + `12,304` RTCM), **`0` false-fix escapes** occurred. RTCM guard FIX horizontal RMS spans **`0.96–3.58 cm`** (`0.0096 m` on 2011 `G` static RTCM to `0.0358 m` on 2024 `ABFC` `G` kinematic RTCM; Direct spans `0.92–3.60 cm`).
- **Discrepancy Caught (`standard_brdc_saas` Rejected False Fixes):** Section 15 of the Phase 14E report reported `174/174` (`100%`) raw `Q=1` false fixes rejected under `standard_brdc_saas`. Independent summation of all `28` `standard_brdc_saas` runs confirms **`184/184`** (`141` in 2011 + `19` in 2024 `ABFC` + `24` in 2024 `PHRI`; `uncorrected_long_baseline = 184`). All `184` were rejected (`0` escapes); the discrepancy is a minor prose arithmetic error (`-10`).
- **ROTI & DOP Monitoring (`VERIFIED` on Archived Data) vs Guard Gate Triggers (`UNIT-TESTED ONLY`):**
  - Genuine GPS phase ROTI achieved `99.83%` (`2,875/2,880`) epoch coverage across all stations (`1.20%–1.26%` disturbed `>0.5 TECU/min` in Dec 2011; `2.53%–3.30%` in Jan 2024, peak `2.6146 TECU/min` at `OSGF`).
  - Genuine DOP achieved `100.0%` geometric availability; adding Galileo cut mean PDOP by `-32.2%` at `ABFC00NGA` (`2.325 -> 1.576`) and `-30.5%` at `EKAK00NGA` (`2.137 -> 1.486`), while returning explicit `UNAVAILABLE` where Galileo is absent (`2011`, `PHRI00NGA`).
  - **Empirical Gate Distinction:** Although `roti_monitoring_attached=True` and `pdop_monitoring_attached=True` on all `56` runs and unit tests verify both gates synthetically, across all `56` empirical runs the guard rejection histogram contained `low_sats: 716`, `insufficient_persistence: 273`, `uncorrected_long_baseline: 184`, `low_ratio: 136`, `large_formal_sd: 118`, `pos_jump_from_float: 8`, and **`0` `disturbed_iono_roti` / `0` `poor_geometry_dop`** triggers (RTKLIB did not emit raw `Q=1` during disturbed ROTI / high PDOP epochs). Thus, ROTI/DOP guard rejection behavior is **unit-tested, wired empirically, but not empirically triggered or field-validated**.

---

## 10. Test and Reproducibility Assessment

Per non-destructive audit constraints, existing test/archive verification logs from commit `ba2f3e8`/`d1eef15` were inspected without rerunning mutating workflows:

| Check | Reported Outcome | Audit Classification | Notes |
|---|---|---|---|
| Ruff (`ruff check .`) | `All checks passed!` | `INDEPENDENTLY_INSPECTED_LOG` | Verified in pre-commit run log for final code state (`ba2f3e8`) |
| Strict `mypy` (`307` files) | `Success: no issues found in 307 source files` | `INDEPENDENTLY_INSPECTED_LOG` | Verified in pre-commit run log for `ba2f3e8` |
| Full `RTKLIB_SOURCE` `pytest` | `945 passed, 0 failed, 0 skipped` (`284.88 s`) | `INDEPENDENTLY_INSPECTED_LOG` | Verified in run log (`+21` tests vs Phase 14D's `924`, confirming new Phase 14E tests ran on `ba2f3e8`, not copied from Phase 14D) |
| Frontend ESLint & Vitest | `0` warnings; `12` files / `66/66` passed | `INDEPENDENTLY_INSPECTED_LOG` | Verified in run log; no frontend files were modified in Phase 14E |
| Archive verification (`--verify-nested`) | Exit `0` (`18/18` datasets, `24/24` artifacts, `0` mismatches) | `INDEPENDENTLY_REPRODUCED_RAW_SHA` + `INSPECTED_LOG` | Raw SHA-256 immutability of all `15` Phase 14E input files independently reproduced in this audit; full archive CLI log verified |
| Re-execution of 24h empirical validation | `phase14e-20261204T054439Z-ad9d64` | `NOT_RERUN_PROHIBITED_BY_AUDIT_RULES` | Correctly not rerun to avoid overwriting evidence; all `56` `.pos` and `.rtcm3` outputs independently re-parsed from disk |

---

## 11. Security Assessment

Direct inspection of `research/archive/validation/security_findings_register.json` confirmed all seven outstanding Phase 15 findings remain explicitly **`OPEN`**:
- **CRITICAL (`blocks_non_loopback = True`):** `SEC-01` (plaintext Basic Auth / NTRIP v1 SOURCE without TLS), `SEC-02` (static plaintext credentials; unauthenticated `/api/v1`).
- **HIGH (`blocks_non_loopback = True`):** `SEC-06` (Compose default `POSTGRES_PASSWORD=CHANGE_ME`; unauthenticated NATS/Redis).
- **MEDIUM:** `SEC-08` (unauthenticated sourcetable disclosure), `SEC-10` (`correction-service` Dockerfile/CI scanning, `blocks_non_loopback = True`).
- **LOW:** `SEC-12` (`fetch_sourcetable()` error accounting), `SEC-13` (stalled subscriber drop vs eviction).

Phase 14E security controls independently verified in code and artifacts:
- Strict `127.0.0.1` loopback binding across caster, client, `str2str`, and `rtkrcv`.
- `redact_secrets()` applied to subprocess logs; zero credentials found in `rtkrcv_202612040640.trace` or `phase14e_validation_summary.json`.
- Ephemeral `rtkrcv_loopback.conf` created `0600` and confirmed deleted on disk.
- Explicit subprocess timeouts (`2400 s` `rnx2rtkp`, `6 s` `str2str`, `3 s` `rtkrcv`) and clean `SIGINT/SIGTERM/SIGKILL` termination (`zero_orphan_processes = True`).
- Read-only, path-free, credential-free `GET /api/v1/validation/phase14e/status`.
- `OPERATIONAL_APPROVED = FORBIDDEN` preserved everywhere.

**Explicit Statement:** Phase 14E completion does **NOT** authorize production deployment, public NTRIP service exposure, or operational correction use.

---

## 12. Known Limitations Assessment

All `12` limitations audited under Section 12 of the audit mandate are accurately represented in the Phase 14E report:

| # | Limitation | Accurately Disclosed? | Primary Impact Areas |
|---|---|---|---|
| 1 | Historical replay limited to controlled localhost (`127.0.0.1`) | Yes | Generalisability, Operational readiness |
| 2 | No WAN latency validation (`NOT_MEASURED_LOOPBACK_ONLY`) | Yes | Generalisability, Operational readiness |
| 3 | No live Nigerian CORS credentials or network access (`BLOCKED_EXTERNAL_ACCESS`) | Yes | Operational readiness, Phase 14F planning |
| 4 | No physical multi-GNSS rover validation (`BLOCKED_HARDWARE_ACCESS`) | Yes | Scientific validity (hardware interop), Operational readiness, Phase 14F |
| 5 | `RTKLIB v2.4.2-p13` `MAXPRNGAL=30` drops `E31, E33, E34, E36` | Yes (independently confirmed: max PRN `E30`) | Positioning performance, Phase 14F planning |
| 6 | Upstream `RTKLIB v2.4.2-p13` `src/rinex.c:730` RINEX 2.11 band-6/7/8 overflow | Yes (independently confirmed in C source) | Scientific validity (requires derived staging), Phase 14F planning |
| 7 | No Partial Ambiguity Resolution (PAR) in pinned `v2.4.2-p13` | Yes | Positioning performance (lower `G+E`/`G+R+E` FIX availability at `487.6 km`), Phase 14F |
| 8 | RTCM `1230` unvalidated in RINEX 2.11 archives (`OMITTED`) | Yes | Positioning performance (`gloarmode=off`), Phase 14F |
| 9 | `rtkrcv` `adjweek()` CPU wall-clock stamping on live streams | Yes (independently confirmed: `2026/12/04` in `rtkrcv_live.pos`) | Reproducibility of live `rtkrcv` historical positioning, Phase 14F |
| 10 | Partial L1-only GLONASS on 2024 `EKAK00NGA` (`R06/R10/R23`, `10,902` obs) | Yes | Positioning performance (`1.29–1.37` fewer RTCM sats vs Direct) |
| 11 | Zero BeiDou in inspected archives (`1124` declared only) | Yes | Generalisability, Phase 14F dataset acquisition |
| 12 | Standalone GLONASS RK4 DOP not implemented | Yes | Monitoring completeness (GLONASS geometry assessed in `rnx2rtkp` only) |

---

## 13. Phase 14F Readiness Summary

Phase 14E provides a verified software, RTCM multi-GNSS, and loopback streaming foundation for **software-only archived rover evaluation**, while **physical rover validation, live Nigerian CORS integration, non-loopback streaming, and operational deployment remain strictly `BLOCKED` / `FORBIDDEN`**. See companion document `phase14e_phase14f_readiness.md` for the full readiness matrix, prerequisites, and recommended sequencing.

---

## 14. Final Closure Decision

**Selected Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**

**Evidence-Based Justification:**
- Every core Phase 14E deliverable — Git lineage and protected-branch isolation, raw archive immutability, multi-GNSS RTCM `1005/1006/1020/1074/1084/1094` (+ fail-closed optional `1230`), independent Phase 9 / B-07 `spec_decoder` / `convbin` validation, `100.0%` byte-exact loopback NTRIP across all full-24h streams, `str2str` and `rtkrcv` loopback lifecycle, all `56` full-24h `rnx2rtkp` positioning metrics (`0` discrepancies vs `.pos` files), exact Phase 14D regression parity (`2.52 mm` static / `5.31 mm` kinematic), corrected expected-epoch (`2,880`) FIX availability denominator, `0` false-fix escapes, genuine ROTI & DOP monitoring, read-only path-free API projection, and preservation of all `7` open Phase 15 security findings with `OPERATIONAL_APPROVED = FORBIDDEN` — is independently verified.
- Option **A (`ACCEPTED`)** is not selected because material real-world limitations remain (localhost-only replay, `BLOCKED_EXTERNAL_ACCESS`, `BLOCKED_HARDWARE_ACCESS`, `7` open Phase 15 security items, `RTKLIB v2.4.2-p13` multi-GNSS constraints `MAXPRNGAL=30` / `rinex.c:730` / no PAR / `adjweek()`, zero empirical ROTI/DOP guard triggers), alongside minor audit observations (`174/174` vs `184/184` prose count in Section 15, `25/56` resumed `wall_s=0.0` runs, and two unrelated untracked directories in the workspace).
- Options **C (`NOT ACCEPTED`)** and **D (`INCOMPLETE`)** are rejected because none of the audit observations invalidate any demonstrated scientific or software claim within Phase 14E's documented archived-data, loopback-only scope.
