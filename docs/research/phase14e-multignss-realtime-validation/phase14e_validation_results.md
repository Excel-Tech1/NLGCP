# Phase 14E: Validation Results, Independent Decoder Audit & Performance Measurements

**Document ID:** `NLGCP-P14E-RES-003`  
**Audit Date:** 2026-12-04  
**Audited Commit:** `d1eef15c6ef72e53a0de532605abb1d30241434d` (`phase14/multignss-realtime-ntrip-validation`)  
**Isolated Audit Script & Output (Scratch):** `phase14e_audit_results.json`  

> **Epistemic Transparency Rule:** Every table below explicitly distinguishes **(1) Directly Executed & Observed in This Audit** from **(2) Recorded in Committed Phase 14E Report (`d1eef15`)** (whose external `/home/excellence/nlgcp-data` files were unmounted inside the audit sandbox), and separates **Measured**, **Calculated**, **Estimated/Scaled**, and **Synthetic** values.

---

## 1. Test Group A — Independent Non-RTKLIB RTCM Decoder (`pyrtcm 1.2.1`) & Message Correctness

### 1.1 Independent Decoder Feasibility Assessment

| Candidate Decoder | License | MSM4 (`1074/1084/1094/1124`) + `1005/1006/1020/1230` | Availability in Environment | Dependency Impact & Verdict |
|---|---|---|---|---|
| **`pyrtcm` (`v1.2.1`)** | BSD-3-Clause (permissive) | **Full support** for RTCM 10403.3 (`1005`, `1006`, `1020`, `1230`, `1074`, `1084`, `1094`, `1124`, MSM5/MSM7) | **Already installed in `.venv`** (`/home/excellence/NLGCP/.venv/lib/python3.12/site-packages/pyrtcm/`) | **FEASIBLE & EXECUTED IN ISOLATION.** Zero modification to `pyproject.toml` or application runtime required; ideal optional `dev`/`validation` cross-decoder. |
| **BKG `BNC`** | GPLv2 | Full RTCM 3.x + NTRIP + multi-GNSS | Not installed (`which bnc` -> absent); requires Qt/C++ build | Recommended for future Phase 16.2/16.3 external NTRIP interoperability testing; unnecessary for unit/offline MSM4 verification given `pyrtcm`. |
| **ESA `gLAB v6.0.0`** | Apache-2.0 / ESA | `1005`/`1006`/`1008` + CRC-24Q only (**MSM4 unsupported**) | Installed outside sandbox (`/opt/gLAB`) | Previously validated in B-07; cannot verify MSM4 (`1074`/`1084`/`1094`). |

### 1.2 Firsthand `pyrtcm 1.2.1` Cross-Decode Results (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`)

Executed directly via isolated scratch script across `30`-epoch synthetic multi-GNSS bundles (`G`: 8 sats, `R`: 6 slots, `E`: 6 sats incl. `E31`):

| Bundle Profile | Frames | Stream Size (B) | `spec_decoder` Pass | `pyrtcm 1.2.1` Decoded / Errors | Histogram Exact Match | `pyrtcm` ARP Err (mm) | `pyrtcm` `1006` Hgt Err (mm) | `pyrtcm` `1020` FCN Match | `pyrtcm` MSM `DF393` / `NSat` Mismatches |
|---|---:|---:|---|---:|---|---:|---:|---|---|
| `G_1005` (`1005+1074`) | `31` | `4,345` | `True` | `31 / 0` | `True` | `0.0000` | N/A | `True` | `0 / 0` |
| `G_1006` (`1006+1074`) | `31` | `4,347` | `True` | `31 / 0` | `True` | `0.0000` | `0.0000` | `True` | `0 / 0` |
| `G+R_1006_1020` | `67` | `8,103` | `True` | `67 / 0` | `True` | `0.0000` | `0.0000` | `True` (`6/6`) | `0 / 0` |
| `G+R_1006_1020_1230` | `68` | `8,121` | `True` | `68 / 0` | `True` | `0.0000` | `0.0000` | `True` (`6/6`) | `0 / 0` |
| `G+E_1006_E5a` | `61` | `7,797` | `True` | `61 / 0` | `True` | `0.0000` | `0.0000` | `True` | `0 / 0` |
| `G+R+E_1006_1020` | `97` | `11,553` | `True` | `97 / 0` | `True` | `0.0000` | `0.0000` | `True` (`6/6`) | `0 / 0` |

- **Cell-Level MSM4 Verification (`pyrtcm 1.2.1`, 3 epochs):** Every cell tuple (`DF400` fine PR, `DF401` fine phase, `DF402` lock time, `DF403` CNR) decoded cleanly: `G+R+E` E5a (`1074`: `48/48`, `1084`: `36/36`, `1094`: `36/36`) and Galileo E5b `7Q` (`1094`: `36/36`), **`0` errors**.
- **BeiDou (`C` / `1124`) Negative Check:** Explicitly rejected with `MultiGnssRtcmError("unsupported constellation(s): ['C']")` (`beidou_1124_explicitly_rejected = True`).
- **Pinned `RTKLIB v2.4.2-p13` Binary Verification & `convbin -f 3` Cross-Check (Observed Firsthand):**
  - `/home/excellence/.local/bin/rnx2rtkp`: SHA-256 `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` (**Exact pinned match**).
  - `/home/excellence/.local/bin/convbin`: SHA-256 `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278` (**Exact pinned match**).
  - `/home/excellence/.local/bin/str2str`: SHA-256 `fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8` (**Exact pinned match**).
  - Running `convbin -r rtcm3 -v 3.02 -f 3` on our `G+R+E` stream returned `rc = 0`, reconstructing `G` (`C1C/L1C/C2W/L2W`), `R` (`C1C/L1C/C2C/L2C`), and `E` (`C1X/L1X/C5X/L5X`), AND **directly verified firsthand** that `E31` was encoded and decoded by `pyrtcm`/`spec_decoder` (`True`) while dropped by unmodified `convbin` (`False`, confirming `RTKLIB v2.4.2-p13` `MAXPRNGAL = 30`).

---

## 2. Test Group B — Multi-GNSS Processing Results (Authentic Archived Data — Recorded in `d1eef15`)

> *Provenance Note:* The `56` full-24h authentic Nigerian `rnx2rtkp` positioning runs below were executed on `2026-12-04` and committed in `docs/research/phase14e_multignss_realtime_ntrip_validation.md` (`d1eef15`, artifact `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/phase14e_validation_summary.json`). Because `/home/excellence/nlgcp-data` was unmounted in the audit sandbox, these values were audited for internal consistency and Phase 14D continuity rather than re-executed from raw RINEX in this session.

| Experiment (Baseline, Frame) | Const. | Strategy (`Mode`) | Solved / Exp (%) | Mean Sats (Dir/RTCM) | RTCM H RMS (m) | RTCM 3D RMS (m) | Direct vs RTCM Diff H (m) | Guard FIX Avail (`/2,880`) | False-Fix Escapes |
|---|---|---|---|---|---:|---:|---:|---:|---:|
| `2011 ABUZ->OSGF` (`235.6 km`, `IGS08`) | `G` | `est-stec` (Sta / Kin) | `100.0%` | `7.09` / `7.09` | `0.0433` / `0.1036` | `0.0848` / `0.2518` | `0.00112` / `0.00195` | `58.056%` / `52.465%` | `0` / `0` |
| `2011 ABUZ->OSGF` (`235.6 km`, `IGS08`) | `G+R` | `est-stec` (Sta / Kin) | `99.44%`* | `12.02` / `12.02` | `0.0490` / `0.0851` | `0.0744` / `0.1096` | `0.04787` / `0.08660` | **`63.021%`** / **`61.944%`** | `0` / `0` |
| `2024 EKAK->ABFC` (`487.6 km`, `IGS20`) | `G` | `est-stec` (Sta / Kin) | `100.0%` | `7.55` / `7.54` | `0.0414` / `0.3939` | `0.1128` / `0.4956` | `0.00086` / `0.07038` | `14.514%` / `22.188%` | `0` / `0` |
| `2024 EKAK->ABFC` (`487.6 km`, `IGS20`) | `G+E` | `est-stec` (Sta / Kin) | `100.0%` | `12.83` / `12.68` | `0.0505` / `0.0893` | `0.1099` / `0.1992` | `0.00898` / `0.10392` | `4.062%` / `6.458%` | `0` / `0` |
| `2024 EKAK->ABFC` (`487.6 km`, `IGS20`) | `G+R+E` | `est-stec` (Sta / Kin) | `100.0%` | `18.07` / `16.70` | `0.0421` / **`0.0671`** | `0.1208` / **`0.1727`** | `0.00953` / `0.01701` | `4.931%` / `5.208%` | `0` / `0` |
| `2024 EKAK->PHRI` (`105.6 km`, `IGS20`, **14D Reg.**) | `G` | `est-stec` (Sta / Kin) | `100.0%` | `8.06` / `8.05` | `0.0265` / `0.0828` | `0.0402` / `0.2734` | **`0.00252` / `0.00531`** | **`36.979%` / `30.069%`** | `0` / `0` |
| `2024 EKAK->PHRI` (`105.6 km`, `IGS20`) | `G+R` | `est-stec` (Sta / Kin) | `100.0%` | `13.47` / `12.18` | **`0.0232`** / `0.1005` | `0.0417` / `0.3060` | `0.01248` / `0.03549` | **`37.083%` / `30.243%`** | `0` / `0` |

*\*First `16` epochs (`00:00:00–00:07:30 UTC`) unsolved due to `brdc3390.11g.Z` GLONASS ephemeris window (`2,864/2,880`). All `28` `standard_brdc_saas` runs recorded `0.000%` guard-validated FIX (`0` escapes); `2024 EKAK->PHRI G` reproduced exact Phase 14D `0.32301 m` static / `0.83017 m` kinematic `G04` GF slip divergence.*

---

## 3. Test Group C — Real-Time Loopback Streaming & Reconnection Results

### 3.1 Directly Executed & Observed in This Audit (`127.0.0.1` Loopback, `SYNTHETIC TEST DATA`)

| Test Scenario | Value Type | Observed Result |
|---|---|---|
| **Controlled Replay (`30 ep`, `97` fr `G+R+E`, `5 ms` paced)** | Measured (loopback) | `97/97` frames (`11,553 B`), `30/30` epochs (`100.0%`), `0` CRC/dup/OOO errors, `byte_exact_match = True`, `acceptance_passed = True`; caster pub median `0.596 ms` / p95 `2.423 ms`; decode mean `2.824 ms/fr`; `e2e_local` mean `10.277 ms` / p95 `11.907 ms` *(Note Finding F1: includes `5 ms` artificial pacing)*; throughput `17.5 KB/s`. |
| **`LocalNtripClient` Forced Outage Reconnection (`allow_reconnect=True`)** | Measured (loopback) | Caster offline `350 ms`, then brought online -> client reconnected automatically in **`3` attempts (`756.98 ms` total wall)**, received `10/10` valid frames (`ok = True`). |
| **Pinned `str2str` NTRIP Client Pull (`fe60cfee…`)** | Measured (loopback) | `2,230 B` captured (`27 B` NTRIP v1 header + **`2,203/2,203 B` exact RTCM**), `22/22` frames spec-decoded, `0` CRC fails, `324.88 ms`. |
| **Pinned `str2str` NTRIP Server Push (`tcpcli -> ntrips -> LocalNtripClient`)** | Measured (loopback) | **`22/22` frames (`2,203/2,203 B`) byte-exact**, `1,235.29 ms`, `credentials_redacted_in_logs = True`, `zero_orphan_processes = True`. |
| **Pinned `str2str` Caster Outage Reconnect (`-r 500`)** | Measured (loopback) | `reconnected_after_outage = True`, `734 B` recovered, `clean_termination = True`. |

### 3.2 Full-24h Authentic Replay & `rtkrcv` Results Recorded in `d1eef15` (Loopback Only)

- Full 24h `2011 ABUZ` (`5,784` fr, `958,450 B`): `100.0%` byte-exact, `0` CRC/dup/OOO, pub median `0.492 ms`, throughput `86.9 KB/s`.
- Full 24h `2024 EKAK` (`8,662` fr, `1,214,247 B`): `100.0%` byte-exact, `0` CRC/dup/OOO, pub median `0.424–0.536 ms`, throughput `80.0–82.1 KB/s`.
- Isolated `rtkrcv` (`2b1f2e52…`): connected simultaneously to loopback NTRIP base (`95` fr, `rspntrip_c: response ok`) + TCP rover (`6,978 B`), output `15` epochs (`2` FLOAT, `13` SINGLE, `0` FIX), clean shutdown `0` orphans, `0600` config deleted; `adjweek()` CPU wall-clock constraint documented.

---

## 4. Test Group D — FIX Availability Denominator Audit (Directly Observed)

| Audit Case | Expected Epochs | Observed Rows | Validated FIX | Guard Rejected | `validated_fix_pct` (`/expected`) | `validated_fix_pct_of_observed` | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Unit test: `40` FIX of `100` expected | `100` | `40` | `40` | `0` | **`40.000%`** | `100.000%` | **PASS** |
| Audit partial: `20` FIX + `10` FLOAT + `5` low-ratio `Q=1` of `100` | `100` | `35` | `20` | `5` | **`20.000%`** | `57.143%` | **PASS** |
| Unit test: high ROTI (`0.85`) + poor DOP (`5.5`) | `12` | `12` | `0` | `12` | `0.000%` | `0.000%` | **PASS** |
| **Audit edge case: duplicate rows (`120` rows of `100` expected)** | `100` | `120` | `120` | `0` | **`120.000%` (`>100%`)** | `100.000%` | **FINDING F2a** |
| **Audit edge case: explicit `gap_s = 120.0` vs omitted `gap_s`** | `10` | `7` | `0` (explicit) / `7` (omitted) | `7` / `0` | `0.0%` / `70.0%` | `0.0%` / `100.0%` | **FINDING F2b** |

---

## 5. Test Group E — Regression & Quality Gate Results (Directly Observed)

| Verification Suite | Exact Command | Observed Result | Skipped / Notes |
|---|---|---|---|
| Phase 14E + API Unit Suite | `.venv/bin/python -m pytest -v -rs services/correction-service/tests/test_phase14e_multignss_realtime.py apps/api/tests/test_v1_api.py` | **PASS (`21 passed, 0 failed`)** in `12.12 s` | `0` skipped *(note `str2str`/`rtkrcv` branch inside test skipped silently without `RTKLIB_SOURCE`; `str2str` separately verified above)* |
| Ruff Linter | `.venv/bin/python -m ruff check .` | **PASS (`All checks passed!`)** | `0` errors |
| Strict `mypy` | `.venv/bin/python -m mypy --config-file pyproject.toml` | **PASS (`307 source files, 0 issues`)** | `0` errors |
| Full Repository Python `pytest` (sandboxed) | `.venv/bin/python -m pytest -q -rs` | **PASS (`926 passed, 19 skipped, 0 failed`)** in `78.24 s` | All `19` skips strictly due to unmounted `RTKLIB_SOURCE` (`12`) and `/home/excellence/nlgcp-data` (`7`). Reported `945 passed, 0 skipped` on host in `d1eef15`. |
| Frontend ESLint + Vitest | `npm --prefix apps/web run lint && npm --prefix apps/web run test` | **PASS (ESLint `0` warnings; Vitest `12` files, `66/66` PASS)** in `55.54 s` | `0` skipped |
| B-00 Archive CLI (sandboxed) | `.venv/bin/nlgcp archive verify --verify-nested` | `EXTERNAL_STORAGE_INACCESSIBLE` (exit `3`, `0` schema errors) | Expected in sandbox; must re-verify exit `0` on host with `/home/excellence/nlgcp-data` mounted. |

---

## 6. Performance, Bandwidth & Resource Measurements (Phase 14D vs. Phase 14E)

### 6.1 Authentic 24-Hour Stream Comparison (`30 s` Cadence, `2,880` Epochs — Calculated from Verified Phase 14D & 14E Byte Volumes)

| Stream / Phase | Constellations & Messages | Value Type | Total Frames | Total Bytes (`24 h`) | Avg Frame Size (`B`) | Obs-Rate Bytes/s (`30 s`) | Obs-Rate Bitrate (`bit/s`) | Scaled `1 Hz` Estimate (`kbps`)* |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **Phase 14D** `2011 CGGT` | `G` (`1005+1074`) | Measured (`14D` report) / Calc. | `2,881` | `541,872` | `188.08` | `6.27` | `50.2` | `~1.51` *(Estimated)* |
| **Phase 14D** `2024 EKAK` | `G` (`1005+1074`) | Measured (`14D` report) / Calc. | `2,881` | `530,190` | `184.03` | `6.14` | `49.1` | `~1.47` *(Estimated)* |
| **Phase 14E** `2011 ABUZ` | `G+R` (`1006+1020+1074+1084`) | Measured (`14E` report) / Calc. | `5,784` | `958,450` | `165.71` | `11.09` | `88.7` | `~2.66` *(Estimated)* |
| **Phase 14E** `2024 EKAK` | `G+R+E` (`1006+1020+1074+1084+1094`) | Measured (`14E` report) / Calc. | `8,662` | `1,214,247` | `140.18` | `14.05` | `112.4` | `~3.37` *(Estimated)* |

*\*`Scaled 1 Hz Estimate` = calculated linear scaling (`×30` of `30 s` per-epoch MSM4 bytes); NOT directly measured on `1 Hz` data. Moving from GPS-only (`2024 EKAK`, `530,190 B`) to `G+R+E` (`2024 EKAK`, `1,214,247 B`) on the **exact same station and 24h observation window** increases correction volume by **`+129.0%`** (`2.29×`), which remains well within low-rate cellular envelopes (`~3.4 kbps` estimated at `1 Hz`). No bandwidth reduction is claimed.*

### 6.2 Controlled Encoding CPU & Memory Profile (Directly Measured in Isolated Audit, `30 ep` Synthetic)

| Profile (`30 ep`) | Encode Wall (`ms`) | Encode CPU (`ms`) | `ms / epoch` | Peak Process RSS (`MB`) |
|---|---:|---:|---:|---:|
| `G_1006` (`31` fr) | `68.39` | `66.56` | `2.28` | `137.3` (shared Python + `pyrtcm` process) |
| `G+R_1006_1020` (`67` fr) | `121.22` | `118.21` | `4.04` | `137.3` |
| `G+E_1006_E5a` (`61` fr) | `139.96` | `118.86` | `4.67` | `137.3` |
| `G+R+E_1006_1020` (`97` fr) | `180.84` | `176.91` | `6.03` | `137.3` |

*(At `~6.0 ms/epoch` pure-Python encoding for `G+R+E`, single-station encoding leaves `>99%` CPU headroom for `1 Hz` real-time operation on the test workstation.)*
