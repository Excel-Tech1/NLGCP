# Phase 14E: Implementation Audit Report

**Document ID:** `NLGCP-P14E-IMP-001`  
**Audit Date:** 2026-12-04  
**Active Branch Audited:** `phase14/multignss-realtime-ntrip-validation`  
**Audited HEAD Commit:** `d1eef15c6ef72e53a0de532605abb1d30241434d` (above feature commit `ba2f3e8036be6c59ebc7fc8729753b4a81f439e0`)  
**Preserved Phase 14D Closure Origin:** `27fb3b787745efeec75c7d3140edf7da7f72be44` (`phase14d/scientific-closure-audit`)  
**Operational Approval State:** `FORBIDDEN` (`OPERATIONAL_APPROVED = False`, `127.0.0.1` loopback boundary)  

---

## 1. Initial Git & Repository State Record

At audit initiation (`2026-12-04T08:07:49+01:00`), direct Git inspection revealed that the Phase 14E draft files observed during the earlier Phase 15 audit had been committed in two clean commits directly atop Phase 14D Scientific Closure Audit `27fb3b7`:

- **Current Branch:** `phase14/multignss-realtime-ntrip-validation`
- **Current HEAD:** `d1eef15c6ef72e53a0de532605abb1d30241434d`
- **Phase 14D Baseline Preserved:** `phase14d/scientific-closure-audit` = `27fb3b787745efeec75c7d3140edf7da7f72be44` (exact match, untouched); `phase14/generated-rtcm-positioning-validation` = `9950878`, `phase14/gnss-processing-integration` = `5e2f5c4`, `phase14/historical-replay-runtime` = `21c1bc9`, `main` = `5b5217a`.
- **Staged Changes:** None (`0` files).
- **Unstaged Changes to Tracked Files:** None (`0` files).
- **Untracked Directories Preserved Untouched:** `docs/research/phase15-empirical-research-design/` (Phase 15 deliverables) and `docs/research/supervisor_meeting_2026/`.

---

## 2. Complete Phase 14E File Inventory

| File Path | Commit | State | Purpose | Key Dependencies | Relationship to Phase 14D / Impact |
|---|---|---|---|---|---|
| `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py` | `ba2f3e8` | New (`1,008` L) | Multi-GNSS RTCM 3.2 encoder (`1005/1006`, `1020`, `1074`, `1084`, `1094`, optional `1230`), RINEX 2/3 GLONASS nav parser, and 3-stage reconstruction auditor | Phase 11/B-06 `messages.py`, Phase 9 `framing.py`, `spec_decoder.py`, Phase 6 `observations`/`satellite_geometry`, Phase 14C `gnss_processing` helpers | Additive only; leaves Phase 14C `encode_single_base_rinex_to_rtcm()` untouched |
| `services/correction-service/src/nlgcp_correction_service/realtime_streaming.py` | `ba2f3e8` | New (`896` L) | Loopback controlled historical replay session runner, pinned `RTKLIB str2str` (pull/push/reconnect) runner, isolated `rtkrcv` lifecycle runner, secret redaction & subprocess cleanup | Phase 12 `LocalNtripCaster`/`LocalNtripClient`/`config`/`mountpoints`, Phase 9 `parse_stream`, `spec_decoder.py`, `str2str`/`rtkrcv` binaries | Additive only; strict `127.0.0.1` loopback |
| `services/correction-service/src/nlgcp_correction_service/monitoring_metrics.py` | `ba2f3e8` | New (`405` L) | Non-fabricated GPS ROTI (via Phase 6 `estimate_station_ionosphere`) and GPS / GPS+Galileo geometric DOP (`GDOP/PDOP/HDOP/VDOP/TDOP`) calculator | Phase 6 `ionosphere_estimation`, `satellite_geometry`, `observations` | Additive only; returns `UNAVAILABLE` when data absent |
| `services/correction-service/src/nlgcp_correction_service/phase14e_validation.py` | `ba2f3e8` | New (`962` L) | End-to-end Phase 14E validation orchestrator (`56` runs across 3 Nigerian pairs), derived RINEX 2.11 band-6/7/8 staging workaround, `FalseFixGuard` ROTI/DOP/expected-epoch wiring | `multignss_rtcm`, `realtime_streaming`, `monitoring_metrics`, `rtcm_positioning_validation`, `gnss_processing`, `network_iar`, `convbin`, `rnx2rtkp` | Additive; preserves `pos2-slipthres = 0.0500 m` and raw archives read-only |
| `scripts/run_phase14e_multignss_realtime_validation.py` | `ba2f3e8` | New (`81` L) | Reproducible CLI entry point (`--output-dir`, `--data-root`, `--max-epochs`, `--resume-run-dir`) | `phase14e_validation.run_phase14e_validation_suite` | Additive CLI |
| `services/correction-service/tests/test_phase14e_multignss_realtime.py` | `ba2f3e8` | New (`640` L) | `16` deterministic unit, negative, boundary, streaming, ROTI/DOP, security, and FIX denominator tests (`SYNTHETIC TEST DATA`) | All Phase 14E modules + `network_iar` | Additive test suite |
| `research/vrs_generator/src/nlgcp_vrs/network_iar.py` | `ba2f3e8` | Modified (`+6/-1` L) | Adds optional `expected_epochs: int \| None = None` to `audit_rover_fix_stream()`, switching `validated_fix_pct` denominator to `expected_epochs` while preserving `validated_fix_pct_of_observed` | None (stdlib only) | **Modifies shared Phase 14D/B-03 function**; backward-compatible when omitted and numerically identical on complete `2,880/2,880` Phase 14D runs |
| `services/correction-service/src/nlgcp_correction_service/rtcm_positioning_validation.py` | `ba2f3e8` | Modified (`+3` L) | Passes `expected_epochs=expected_epoch_count` into `audit_rover_fix_stream()` and adds `expected_epochs` & `fix_availability_pct` keys to `guard_validated_fix_metrics` | `network_iar.audit_rover_fix_stream` | **Modifies Phase 14D validator**; strictly additive keys + identical values on complete `2,880/2,880` Phase 14D runs |
| `apps/api/src/nlgcp_api/v1_router.py` | `ba2f3e8` | Modified (`+124` L) | Adds read-only `GET /api/v1/validation/phase14e/status` projecting path-free, credential-free sanitized Phase 14E status + explicit safety flags | `ControlPlaneState` | Additive read-only endpoint (`POST` -> `405`) |
| `apps/api/tests/test_v1_api.py` | `ba2f3e8` | Modified (`+74` L) | Adds `test_phase14e_validation_status_endpoint` (detached/attached, path-leak check, `POST 405`) | FastAPI `TestClient` | Additive API test |
| `pyproject.toml` | `ba2f3e8` | Modified (`+1` L) | Registers `scripts/run_phase14e_multignss_realtime_validation.py` in strict `mypy` file list | `mypy` | Additive typing check |
| `docs/research/phase14e_multignss_realtime_ntrip_validation.md` | `d1eef15` | New (`487` L) | 22-section Phase 14E implementation & empirical validation report | External summary JSON (`phase14e_validation_summary.json`) | New Phase 14E report |
| `CURRENT_WORK.md`, `EVIDENCE_INDEX.md`, `PROJECT_STATUS.md` | `d1eef15` | Modified (`+24/-1` L) | Records Phase 14E handoff, evidence rows, and status | — | Appends Phase 14E records; preserves Phase 14D records untouched |

---

## 3. Audit Area A — Multi-GNSS RTCM 3.2 Generation (`multignss_rtcm.py`)

### 3.1 Exact Supported vs. Unsupported Message Types and Constellations

Cross-checking `multignss_rtcm.py` line-by-line against `research/rtcm_generation/src/nlgcp_rtcm_generation/messages.py` establishes exact code support:

| Message Type | Constellation / Purpose | Code Support Status | Signals & Bit-Field Handling Verified | Missing / Unsupported Handling |
|---|---|---|---|---|
| **1005** | Reference Station ARP ECEF (no height) | **Implemented & Verified** | Automatic fallback when `use_1006=False`, `antenna_delta_h_m is None`, non-finite, or outside `[0.0, 6.5535] m`; sets `gps/glonass/galileo_indicator` strictly from encoded constellations (`reference_station_indicator=False`). | Never fabricates missing antenna height. |
| **1006** | Reference Station ARP ECEF + Antenna Height | **Implemented & Verified** | `0.0001 m` (`0.1 mm`) LSB on `DF025–DF027` and `DF028` (`0.1710 m` exact); emitted only with verified finite height. | Out-of-range height (`>6.5535 m`) safely falls back to `1005`. |
| **1074** | GPS MSM4 | **Implemented & Verified** | PRNs `1..32`; dual-freq `1C` (sig ID `2`) + `2P` (sig ID `9`, preferring `P2` else `C2`); GPST ms-of-week (`DF004`); integer-cycle arc alignment (`IntegerArcOffset`); `<=64` cells/epoch guard. | Skips incomplete dual-freq cells or `|P2 - C1| > MAX_P2_C1_SPREAD_M`; single-freq skipped explicitly. |
| **1084** | GLONASS MSM4 | **Implemented & Verified** | Slots `1..24`; exact FDMA wavelengths $c/(1602+0.5625k\text{ MHz})$ and $c/(1246+0.4375k\text{ MHz})$ for $k \in [-7,+6]$; date-accurate GPS-UTC leap seconds (`15 s` in 2011, `18 s` in 2024) for UTC+3 `DOW(3b)\|TOD_ms(27b)` (`DF034`); `1C` (`2`) + `2P` (`9`) or `2C` (`8`). | **Fail-closed:** skips any slot lacking authentic FCN; raises `MultiGnssRtcmError` if `1084` encoded without matching `1020` ephemerides. |
| **1020** | GLONASS Broadcast Ephemeris (FCN transport) | **Implemented & Verified (with Finding F3)** | Parsed read-only from RINEX 2 `.11g`/`.Z` or RINEX 3 `.rnx`/`.gz` (`parse_glonass_ephemerides_from_rinex`); transports authentic `DF104` FCN (`-7..+6`) and validates RTCM 1020 domains. | **Audit Finding F3 (`multignss_rtcm.py:262–263`):** Sets `DF110` (`nt`) to 1-year DOY (`1..366`) instead of 4-year leap-cycle day (`1..1461`); exact in leap-year `2024` (`26`), off by `1096` days in `2011` (`339` vs `1435`). Does not affect FCN extraction (`DF104`) or `convbin`, but should be fixed before using `1020` as standalone broadcast orbit source on non-leap years. |
| **1094** | Galileo MSM4 | **Implemented & Verified** | PRNs `1..36`; `1C` (E1, sig ID `2`) + `5Q` (E5a, sig ID `23`) or `7Q` (E5b, sig ID `15`); GST ms-of-week (`DF248`, aligned to GPST ms-of-week); exact E1/E5a/E5b wavelengths. | Rejects unsupported `galileo_band2` (`E6` etc.); note unmodified `RTKLIB v2.4.2-p13` `convbin`/`rnx2rtkp` drops `E31–E36` (`MAXPRNGAL=30`). |
| **1230** | GLONASS Code-Phase Biases | **Implemented (Optional / Synthetic-Tested Only)** | Emitted **strictly** when caller supplies an explicit validated `GlonassCodePhaseBias1230`; never fabricated from RINEX 2.11 archives. | Honestly omitted on all authentic 2011/2024 RINEX 2.11 streams (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`). |
| **1124** | BeiDou (`C`) MSM4 | **NOT IMPLEMENTED** | Explicitly rejected at `multignss_rtcm.py:374–376` (`MultiGnssRtcmError("unsupported constellation(s): ['C']")`); remains `DECLARED` only in registry. | Zero BeiDou observations exist in inspected 2011/2024 Nigerian archives. |
| **1075/1077, 1085/1087, 1095/1097** | MSM5 / MSM7 (Doppler + extended resolution) | **NOT IMPLEMENTED** | Phase 14E encodes MSM4 only (no Doppler). | Documented for future Phase 14F/16 evaluation. |

### 3.2 Multi-Message Sequencing, CRC-24Q & Minor Code Observations

- **Multi-message epoch sync (`DF393`):** Properly sets `multiple_message = True (1)` on preceding constellation frames (`1074`, `1084`) and `False (0)` on the final constellation frame of each epoch (`multignss_rtcm.py:710–723`).
- **CRC-24Q framing:** Delegates exclusively to Phase 9 `encode_payload_frame()` (`0xD3` preamble, 10-bit length, 24-bit Qualcomm CRC).
- **Minor Code Note (`multignss_rtcm.py:524`):** Arc continuity check compares `abs(phase_m - p1_m) <= MAX_FINE_PHASE_REBASE_M` (using L1 `p1_m` even for band-2 `L2`/`L5`), whereas line `539` rebases using `pr_m`. Because `|p2 - p1| <= MAX_P2_C1_SPREAD_M` and `MAX_FINE_PHASE_REBASE_M` is large, no corruption occurs, though comparing `phase_m` against `pr_m` is cleaner.

---

## 4. Audit Area B — Real-Time Streaming (`realtime_streaming.py`)

### 4.1 Capability Matrix

| Capability | Status in Code | Exact Implementation Reality |
|---|---|---|
| Real-time *live CORS* observation ingestion | **NOT IMPLEMENTED / BLOCKED** | Explicit classification `CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS`; `live_cors = False`; `BLOCKED_EXTERNAL_ACCESS`. |
| Observation buffering & stream framing | **Implemented (Loopback)** | Uses `LocalNtripCaster` bounded `4,096`-frame queue + Phase 9 CRC-24Q framing; controlled publisher yielding (`yield_every=16`, `18 ms`) prevents firehose overflow on `>3,500`-frame sessions. |
| RTCM generation -> NTRIP caster -> client | **Implemented (Loopback `127.0.0.1`)** | `run_controlled_replay_streaming_session()`, `run_str2str_loopback_validation()` (NTRIP client pull + NTRIP server push), `run_rtkrcv_loopback_validation()` (NTRIP base + TCP rover). |
| Authentication & secret handling | **Implemented (Lab Basic Auth)** | Ephemeral per-session `secrets.token_hex` passwords, constant-time compare, `redact_secrets()` scrubbing, `0600` ephemeral `rtkrcv` config deleted in `finally`. *(Open `SEC-01/02` TLS/IAM still block non-loopback use.)* |
| Reconnection & interrupted-stream recovery | **Implemented (`str2str` + `LocalNtripClient`)** | Verified in `str2str` Test 3 (`-r 500` outage recovery) and independently verified on `LocalNtripClient(allow_reconnect=True)`; note `run_controlled_replay_streaming_session()` itself passes `allow_reconnect=False`. |
| Message sequencing & continuity checks | **Implemented** | Checks `expected_epochs`, `missing_epochs`, `duplicate_epochs`, `out_of_order_epochs` (with half-day midnight/week-wrap guard), `incomplete_messages`, `crc_failures`, and `byte_exact_match`. |
| Latency measurement | **Implemented — WITH AUDIT FINDING F1** | **Finding F1 (`realtime_streaming.py:279–284`):** `pub_timestamps` is recorded (`line 233`) but unused; `e2e_local_ms` sums `pub_lat_ms + (delivery_wall_ms / N_frames) + per_frame_dec_ms`. Because `delivery_wall_ms / N_frames` is the *average inter-frame pacing interval* (including artificial `pace_interval_s` / `yield_sleep_s`), `e2e_local_ms` measures **inter-frame pacing + local processing**, NOT true per-frame `t_recv_i - t_pub_i` flight latency! |
| Graceful shutdown & orphan prevention | **Implemented** | `_terminate_process_cleanly()` (`SIGINT -> SIGTERM -> SIGKILL` with timeouts); explicit `cwd=str(work_dir)` prevents stray trace files. |
| Binary discovery (`str2str`) | **Implemented — WITH AUDIT FINDING F4** | **Finding F4 (`realtime_streaming.py:91–95`):** `locate_str2str()` only searches `$RTKLIB_SOURCE/app/str2str/gcc/str2str` and omits a `shutil.which("str2str")` / `~/.local/bin/str2str` fallback, causing `test_str2str_and_rtkrcv_loopback_when_binaries_available` to silently skip `str2str` when `RTKLIB_SOURCE` is unset even though the exact pinned binary exists at `/home/excellence/.local/bin/str2str`. |

### 4.2 Epistemic Tier Separation

1. **Real-time-capable software implementation:** Yes (bounded caster, authenticated NTRIP v2/v1, `str2str`, `rtkrcv`, process cleanup).
2. **Simulated / controlled streaming environment:** Yes — strictly `127.0.0.1` loopback replay of archived RTCM frames.
3. **Actual live GNSS observation streaming:** **NO** (`BLOCKED_EXTERNAL_ACCESS`).
4. **Public-network NTRIP operation:** **NO** (`127.0.0.1` enforced in code; `SEC-01..13` open; `OPERATIONAL_APPROVED = FORBIDDEN`).

---

## 5. Audit Area C — FIX Availability Denominator (`network_iar.py` & `rtcm_positioning_validation.py`)

### 5.1 Verification of the Core Phase 14D Fix

`audit_rover_fix_stream()` (`network_iar.py:855–1054`) now accepts `expected_epochs: int | None = None`:
- Computes `denom = expected_epochs if (expected_epochs is not None and expected_epochs > 0) else n_total`.
- Computes `validated_fix_pct = round(100.0 * n_val_fix / denom, 3)` (expected-epoch denominator) AND retains `validated_fix_pct_of_observed = round(100.0 * n_val_fix / n_total, 3)` as a separate diagnostic.
- `rtcm_positioning_validation.py:469–513` passes `expected_epochs=expected_epoch_count` without altering any previously validated Phase 14D result (since all 16 Phase 14D runs had `n_total == expected_epochs == 2,880`).

### 5.2 Nine-Case Edge-Case Audit Matrix

| Edge Case | Handled Correctly? | Observed Code & Test Evidence |
|---|---|---|
| Missing epochs | **Yes** | `2,864 / 2,880` (`2011 ABUZ->OSGF G+R`) divides by `2,880`, preventing `+0.35 pp` inflation. |
| Partial sessions | **Yes** | Verified: `20` FIX + `10` FLOAT + `5` rejected `Q=1` (`35` observed of `100` expected) -> `validated_fix_pct = 20.0%`, `validated_fix_pct_of_observed = 57.143%`. |
| Invalid observations / non-`Q=1` | **Yes** | Non-`Q=1` resets `consecutive_passing = 0` and clears tentative persistence buffer. |
| FLOAT (`Q=2`) solutions | **Yes** | Updates `last_float_pos` (when `ref_healthy=True`), resets FIX persistence, classified `FLOAT_ONLY`. |
| Valid FIX (`Q=1`) solutions | **Yes** | Promoted to `FIXED_VALIDATED` only after passing all blind gates + `min_persistence_epochs`. |
| Rejected FIX / Guard-rejected epochs | **Yes** | Counted in `rejected_q1_epochs` and `rejection_reasons_histogram`; excluded from `validated_fix_epochs`. |
| **Duplicate epochs** | **NO — AUDIT FINDING F2a** | `audit_rover_fix_stream()` does not inspect/deduplicate epoch timestamps or cap `validated_fix_epochs <= expected_epochs`. Empirically confirmed in isolated audit: `120` rows with `expected_epochs=100` returned **`validated_fix_pct = 120.0%`**. |
| **Irregular observation intervals / time gaps** | **PARTIAL — AUDIT FINDING F2b** | `audit_rover_fix_stream()` *does* reject and reset persistence when `gap_s > max_age_s` (`gap_s=120.0` yielded `0` validated FIX in audit). **However**, `phase14e_validation.py:362–377` and `rtcm_positioning_validation.py` **never populate `gap_s`** from consecutive `.pos` timestamps (`(ep[i].epoch - ep[i-1].epoch).total_seconds()`), leaving `gap_s = 0.0` so persistence erroneously bridges multi-minute gaps in partial `.pos` files. |
