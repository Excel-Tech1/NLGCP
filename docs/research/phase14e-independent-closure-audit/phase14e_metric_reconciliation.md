# NLGCP Phase 14E — Independent Metric Reconciliation

**Audit Date:** 2026-12-04  
**Source Artifacts:** `${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e-20261204T054439Z-ad9d64/` (all `56` `.pos`/`.conf` files, `.rtcm3` binaries, `.obs` reconstructions, `phase14e_validation_summary.json` SHA-256 `440c40afae9f…`) and `${NLGCP_DATA_ROOT}/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json`.  
**Reconciliation Rule:** Every metric below was independently recomputed or re-parsed from disk and compared against `docs/research/phase14e_multignss_realtime_ntrip_validation.md`. Zero values were invented.

---

## 1. RTCM Generation, Independent Decoding & Loopback Streaming Reconciliation

| Metric | Phase 14E Report | Independent Disk Audit | Delta | Status |
|---|---|---|---|---|
| `2011 ABUZ` RTCM frames / bytes / CRC fails | `5,784` / `958,450 B` / `0` | `5,784` / `958,450 B` / `0` (`f30cb4c7…`) | `0` | **EXACT MATCH** |
| `2011 ABUZ` `gen == rec` byte-exact NTRIP | `True` (`100.0%`) | `True` (`gen_sha == rec_sha`) | `0` | **EXACT MATCH** |
| `2011 ABUZ` message histogram (`1006/1020/1074/1084`) | `1 / 23 / 2880 / 2880` | `1 / 23 / 2880 / 2880` (`h=0.1710 m`) | `0` | **EXACT MATCH** |
| `2011 ABUZ` `convbin` RINEX 3.02 epochs / sats | `2,880` / `G:29, R:23` | `2,880` / `G:29, R:23, E:0` | `0` | **EXACT MATCH** |
| `2024 EKAK00NGA` RTCM frames / bytes / CRC fails | `8,662` / `1,214,247 B` / `0` | `8,662` / `1,214,247 B` / `0` (`174dd006…`) | `0` | **EXACT MATCH** |
| `2024 EKAK00NGA` `gen == rec` byte-exact NTRIP (ABFC & PHRI) | `True` (`100.0%`) | `True` (`gen_sha == rec_sha` on both) | `0` | **EXACT MATCH** |
| `2024 EKAK00NGA` histogram (`1006/1020/1074/1084/1094`) | `1 / 21 / 2880 / 2880 / 2880` | `1 / 21 / 2880 / 2880 / 2880` (`h=0.1710 m`) | `0` | **EXACT MATCH** |
| `2024 EKAK00NGA` `convbin` RINEX 3.02 epochs / sats | `2,880` / `G:30, R:21, E:19` | `2,880` / `G:30, R:21, E:19` (max Galileo `E30`) | `0` | **EXACT MATCH** |
| `str2str` pull capture (`str2str_ntrip_client_capture.rtcm3`) | `11,478 B` (`27 B` hdr + `11,451 B` RTCM), `95/95` fr, `0` CRC | `11,478 B` (`27 B` hdr + `11,451 B` RTCM), `95/95` fr, `0` CRC | `0` | **EXACT MATCH** |
| `str2str` outage reconnect (`str2str_reconnect_capture.rtcm3`) | `891 B` recovered | `891 B` (`27 B` hdr + `864 B` RTCM) | `0` | **EXACT MATCH** |
| `rtkrcv` output epochs / temp conf removed / trace secrets | `15` epochs / cleaned / `0` secrets | `15` rows (`2026/12/04`) / `conf_exists=False` / `has_secret=False` | `0` | **EXACT MATCH** |

---

## 2. Positioning RMS, Availability & Expected-Epoch FIX Reconciliation (All 56 Runs)

Independent from-scratch parsing of all `56` `.pos` and `.conf` files yielded **`0` discrepancies** vs `phase14e_validation_summary.json` and Tables 13A–13C / Section 14 of the Phase 14E report:

### Experiment A — `2011-12-05 IGS08`, `ABUZ -> OSGF` (`235.623 km`, `expected_epochs = 2,880`)

| Case (RTCM-Mediated) | Solved / Exp | Report H / V / 3D RMS (m) | Recalc H / V / 3D RMS (m) | Report FIX Avail (`/2880`) | Recalc FIX Avail (`/2880`) | Direct vs RTCM Diff H RMS (m) | Status |
|---|---|---|---:|---:|---:|---:|---|
| `G` `est-stec` Static | `2880 / 2880` | `0.0433 / 0.0729 / 0.0848` | `0.0433 / 0.0729 / 0.0848` | `58.056%` (`1,672`) | `58.056%` (`1,672`) | `0.00112` | **EXACT MATCH** |
| `G` `est-stec` Kinematic | `2880 / 2880` | `0.1036 / 0.2295 / 0.2518` | `0.1036 / 0.2295 / 0.2518` | `52.465%` (`1,511`) | `52.465%` (`1,511`) | `0.00195` | **EXACT MATCH** |
| `G+R` `est-stec` Static | `2864 / 2880` | `0.0490 / 0.0559 / 0.0744` | `0.0490 / 0.0559 / 0.0744` | `63.021%` (`1,815`) | `63.021%` (`1,815`) | `0.04787` | **EXACT MATCH** |
| `G+R` `est-stec` Kinematic | `2864 / 2880` | `0.0851 / 0.0691 / 0.1096` | `0.0851 / 0.0691 / 0.1096` | `61.944%` (`1,784`) | `61.944%` (`1,784`) | `0.08660` | **EXACT MATCH** |
| `G` `brdc_saas` Static / Kin | `2880 / 2880` | `0.9643 / 1.5357` (H) | `0.9643 / 1.5357` (H) | `0.000%` / `0.000%` | `0.000%` / `0.000%` | `0.00023` / `0.00792` | **EXACT MATCH** |
| `G+R` `brdc_saas` Static / Kin | `2864 / 2880` | `0.8612 / 1.0023` (H) | `0.8612 / 1.0023` (H) | `0.000%` / `0.000%` | `0.000%` / `0.000%` | `0.01115` / `0.02293` | **EXACT MATCH** |

### Experiment B — `2024-01-26 IGS20`, `EKAK00NGA -> ABFC00NGA` (`487.636 km`, `expected_epochs = 2,880`)

| Case (RTCM-Mediated) | Solved / Exp | Report H / V / 3D RMS (m) | Recalc H / V / 3D RMS (m) | Report FIX Avail (`/2880`) | Recalc FIX Avail (`/2880`) | Direct vs RTCM Diff H RMS (m) | Status |
|---|---|---|---:|---:|---:|---:|---|
| `G` `est-stec` Static | `2880 / 2880` | `0.0414 / 0.1049 / 0.1128` | `0.0414 / 0.1049 / 0.1128` | `14.514%` (`418`) | `14.514%` (`418`) | `0.00086` | **EXACT MATCH** |
| `G` `est-stec` Kinematic | `2880 / 2880` | `0.3939 / 0.3007 / 0.4956` | `0.3939 / 0.3007 / 0.4956` | `22.188%` (`639`) | `22.188%` (`639`) | `0.07038` | **EXACT MATCH** |
| `G+E` `est-stec` Static | `2880 / 2880` | `0.0505 / 0.0976 / 0.1099` | `0.0505 / 0.0976 / 0.1099` | `4.062%` (`117`) | `4.062%` (`117`) | `0.00898` | **EXACT MATCH** |
| `G+E` `est-stec` Kinematic | `2880 / 2880` | `0.0893 / 0.1781 / 0.1992` | `0.0893 / 0.1781 / 0.1992` | `6.458%` (`186`) | `6.458%` (`186`) | `0.10392` | **EXACT MATCH** |
| `G+R+E` `est-stec` Static | `2880 / 2880` | `0.0421 / 0.1132 / 0.1208` | `0.0421 / 0.1132 / 0.1208` | `4.931%` (`142`) | `4.931%` (`142`) | `0.00953` | **EXACT MATCH** |
| `G+R+E` `est-stec` Kinematic | `2880 / 2880` | `0.0671 / 0.1591 / 0.1727` | `0.0671 / 0.1591 / 0.1727` | `5.208%` (`150`) | `5.208%` (`150`) | `0.01701` | **EXACT MATCH** |
| `G` / `G+E` / `G+R+E` `brdc_saas` | `2880 / 2880` | All 12 Direct/RTCM values | Exact match (`0` deltas) | `0.000%` (all 12) | `0.000%` (all 12) | Exact match | **EXACT MATCH** |

### Experiment C — `2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA` (`105.553 km`) & Phase 14D Regression Parity

| Case | Phase 14D Combined JSON | Phase 14E Report | Independent Recalc (Phase 14E `.pos`) | Delta | Status |
|---|---|---|---|---|---|
| `G` `est-stec` Static Diff H / 3D RMS / Q Agree | `0.00252 m` / `0.00327 m` / `99.34%` | `0.00252 m` / `0.00327 m` / `99.34%` | `0.00252 m` / `0.00327 m` / `99.34%` | `0.00000` | **EXACT PARITY** |
| `G` `est-stec` Kinematic Diff H / 3D RMS / Q Agree | `0.00531 m` / `0.00930 m` / `99.24%` | `0.00531 m` / `0.00930 m` / `99.24%` | `0.00531 m` / `0.00930 m` / `99.24%` | `0.00000` | **EXACT PARITY** |
| `G` `brdc_saas` Static Diff H / 3D RMS / Q Agree | `0.32301 m` / `0.34392 m` / `99.90%` | `0.32301 m` / `0.34392 m` / `99.90%` | `0.32301 m` / `0.34392 m` / `99.90%` | `0.00000` | **EXACT PARITY** |
| `G` `brdc_saas` Kinematic Diff H / 3D RMS / Q Agree | `0.83017 m` / `1.16388 m` / `99.31%` | `0.83017 m` / `1.16388 m` / `99.31%` | `0.83017 m` / `1.16388 m` / `99.31%` | `0.00000` | **EXACT PARITY** |
| `G+R` `est-stec` Static RTCM H RMS / FIX Avail | N/A (new in 14E) | `0.0232 m` / `37.083%` (`1,068`) | `0.0232 m` / `37.083%` (`1,068`) | `0.0000` | **EXACT MATCH** |
| `G+R` `est-stec` Kin RTCM H RMS / FIX Avail | N/A (new in 14E) | `0.1005 m` / `30.243%` (`871`) | `0.1005 m` / `30.243%` (`871`) | `0.0000` | **EXACT MATCH** |

---

## 3. `FalseFixGuard`, ROTI & DOP Reconciliation (Including Discrepancy Caught)

| Metric | Phase 14E Report | Independent Audit Value | Delta | Classification |
|---|---|---|---|---|
| False-fix escapes across all `56` runs | `0` | `0` (out of `24,750` guard FIX epochs: `12,446` Direct + `12,304` RTCM) | `0` | **EXACT MATCH** |
| RTCM guard FIX horizontal RMS range | `0.96–3.58 cm` | `0.96–3.58 cm` (`0.0096–0.0358 m`; Direct `0.92–3.60 cm`) | `0` | **EXACT MATCH** |
| `standard_brdc_saas` raw `Q=1` false fixes rejected | `174 / 174` (`100%`) | **`184 / 184`** (`100%`: `141` in 2011 + `19` in 2024 `ABFC` + `24` in 2024 `PHRI`) | **`-10` (prose undercount)** | **MINOR PROSE DISCREPANCY** (all `184` rejected; `0` escapes; scientific conclusion unchanged) |
| Empirical ROTI/PDOP guard triggers across `56` runs | Not broken out as `0` | `0` `disturbed_iono_roti`, `0` `poor_geometry_dop` (wired & unit-tested; RTKLIB emitted no raw `Q=1` in disturbed windows) | Clarification | **SCOPE CLARIFICATION** |
| ROTI coverage & disturbed fraction (`>0.5 TECU/min`) | `99.83%` (`2,875/2,880`); `1.20%–3.30%`, max `2.6146` | `99.83%` (`2,875/2,880`); `OSGF 1.20%`, `ABUZ 1.26%`, `EKAK 2.53%`, `ABFC 3.18%`, `PHRI 3.30%`, max `2.6146` | `0` | **EXACT MATCH** |
| DOP `G -> G+E` mean PDOP reduction | `-32.2%` (`ABFC`), `-30.5%` (`EKAK`) | `ABFC`: `(2.325-1.576)/2.325 = -32.22%`; `EKAK`: `(2.137-1.486)/2.137 = -30.46%` | `0` | **EXACT MATCH** |
| `pos2-slipthres = 0.0500` & `pos2-gloarmode = off` | Preserved across all runs | `56 / 56` `.conf` files verified | `0` | **EXACT MATCH** |
| Resumed runs (`wall_s == 0.0`) | Not explicitly noted in report | `25 / 56` `.pos` runs reused from same run directory with identical `.conf` | Provenance note | **PROVENANCE CLARIFICATION** |
