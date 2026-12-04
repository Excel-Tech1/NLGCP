# Phase 14E: Limitations, Technical Findings, and Remaining Work

**Document ID:** `NLGCP-P14E-LIM-005`  
**Audit Date:** 2026-12-04  
**Audited Commit:** `d1eef15c6ef72e53a0de532605abb1d30241434d`  

> **No-Unapproved-Edits Rule:** Per Section 11, none of the source-code fixes proposed below were applied during this audit. Each proposed modification is documented with exact file/line references and awaits explicit user approval before implementation.

---

## 1. Technical Findings Identified by Independent Audit (`F1` – `F4`)

| Finding ID | Severity | Location | Exact Defect / Behaviour Observed | Proposed Modification (Awaiting Approval) |
|---|---|---|---|---|
| **`F1`** | **Medium (Blocks accurate Phase 16.1 latency measurement)** | `services/correction-service/src/nlgcp_correction_service/realtime_streaming.py:233, 279–284` | `run_controlled_replay_streaming_session()` records `pub_timestamps` (`line 233`) but never pairs them with per-frame receive timestamps; instead `e2e_local_ms` adds `delivery_wall_ms / N_frames` (which includes artificial `pace_interval_s` / `yield_sleep_s` inter-frame pacing). E.g., `5 ms` pacing yields `e2e_local_ms ≈ 10.3 ms` even though actual loopback socket transit is `<1 ms`. | Record monotonic `recv_ts` per frame inside `LocalNtripClient` (or wrapper) and compute true per-frame transit latency `t_recv[i] - pub_timestamps[i]` separately from inter-frame pacing interval; add unit assertion that transit latency is invariant to `pace_interval_s`. |
| **`F2a`** | **Medium (Edge case in FIX denominator)** | `research/vrs_generator/src/nlgcp_vrs/network_iar.py:880–1048` | `audit_rover_fix_stream()` does not deduplicate duplicate timestamps or enforce `validated_fix_epochs <= expected_epochs`. Isolated test with `120` rows and `expected_epochs=100` returned **`validated_fix_pct = 120.0%`**. | Accept optional `epoch_key`/`timestamp` per record, deduplicate or fail closed on duplicate epochs, and assert `0.0 <= validated_fix_pct <= 100.0` (raising or flagging `duplicate_epoch_count` if `len(unique_epochs) > expected_epochs`). |
| **`F2b`** | **Medium (Edge case in partial/irregular sessions)** | `services/correction-service/src/nlgcp_correction_service/phase14e_validation.py:361–377` (and `rtcm_positioning_validation.py`) | Neither caller populates `gap_s` from consecutive solved epoch timestamps `(ep[i].epoch - ep[i-1].epoch).total_seconds()`. While `audit_rover_fix_stream()` properly resets persistence when `gap_s > max_age_s` (`gap_s=120 s` -> `0` FIX), omitting `gap_s` defaults to `0.0`, allowing `min_persistence_epochs` to bridge multi-minute missing-epoch gaps. | Compute `gap_s = max(0.0, (ep.epoch - prev_ep.epoch).total_seconds())` (exceeding nominal interval / `max_age_s`) when building `guard_records` and add a partial-session gap-reset regression test. |
| **`F3`** | **Low (Non-leap-year RTCM `1020` `DF110`)** | `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py:262–263` | `parse_glonass_ephemerides_from_rinex()` sets `DF110` (`nt`) to 1-year DOY (`1..366`) instead of the GLONASS 4-year leap-year cycle day (`1..1461`). Exact for leap-year `2024` (`26`), but writes `339` instead of `1435` for `2011-12-05`. Does not impact `DF104` FCN extraction or `convbin`, but violates RTCM 10403.3 `DF110` semantics if `1020` orbits are consumed standalone on non-leap years. | Compute `nt = (datetime(yr, mo, dy, tzinfo=UTC) - datetime(yr - (yr % 4), 1, 1, tzinfo=UTC)).days + 1` (clamped `1..1461`) and add unit tests covering both leap (`2024`) and non-leap (`2011`, `2025`) years. |
| **`F4`** | **Low (Tool discovery ergonomics)** | `services/correction-service/src/nlgcp_correction_service/realtime_streaming.py:91–95` | `locate_str2str()` checks only `$RTKLIB_SOURCE/app/str2str/gcc/str2str` and skips `shutil.which("str2str")` / `~/.local/bin/str2str`, causing `test_str2str_and_rtkrcv_loopback_when_binaries_available` to silently skip `str2str` when `RTKLIB_SOURCE` is unset even though pinned `/home/excellence/.local/bin/str2str` (`fe60cfee…`) is present. | Add `shutil.which("str2str")` and `~/.local/bin/str2str` fallback matching `independent_decoder.locate_convbin()`, verifying `PINNED_STR2STR_SHA256`. |
| **`F5`** | **Low (Minor code cleanliness)** | `services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py:524` | Arc continuity check uses `abs(phase_m - p1_m) <= MAX_FINE_PHASE_REBASE_M` (L1 pseudorange `p1_m`) for both band-1 and band-2 signals, while line `539` rebases against `pr_m`. | Compare `abs(phase_m - pr_m) <= MAX_FINE_PHASE_REBASE_M` for band-symmetric checking. |

---

## 2. Audit Environment Limitation (External Vault Unmounted in Sandbox)

- In this audit sandbox, `/home/excellence/nlgcp-data` and `/home/excellence/RTKLIB` source tree were unmounted (`nlgcp archive verify --verify-nested` exited `3` `EXTERNAL_STORAGE_INACCESSIBLE`; `19` of `945` Python tests skipped cleanly for those external paths).
- Consequently, while all code, `pyrtcm 1.2.1` independent decoding, pinned `/home/excellence/.local/bin/{rnx2rtkp,convbin,str2str}` hashes, `convbin -f 3`, `str2str` loopback, `LocalNtripClient` reconnect, FIX edge cases, and `926 + 66` regression tests were verified firsthand, **the `56` external `.pos` files and `phase14e_validation_summary.json` under `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/` must undergo a single host-mounted SHA-256 & independent `.pos` recalculation check before citing Phase 14E empirical numbers in Phase 16/18 publications.**

---

## 3. Unsupported Features & Upstream `RTKLIB v2.4.2-p13` Constraints

1. **BeiDou (`C`, RTCM `1124`) Unsupported:** Explicitly rejected in `multignss_rtcm.py`; `0` BeiDou observations exist in inspected 2011/2024 Nigerian archives.
2. **MSM5 / MSM7 (Doppler & Extended Resolution) Unsupported:** Phase 14E encodes MSM4 (`1074`/`1084`/`1094`) only; no carrier Doppler is transported.
3. **GLONASS Code-Phase Biases (`1230`) & GLONASS Ambiguity Resolution:** `1230` is unit- and `pyrtcm`-tested on synthetic fixtures only; omitted on authentic RINEX 2.11 archives (`pos2-gloarmode = off`).
4. **Unmodified `RTKLIB v2.4.2-p13` Upstream Multi-GNSS Limits:**
   - `MAXPRNGAL = 30` drops modern Galileo satellites `E31–E36` (`4/23` satellites in 2024; verified firsthand on `E31`).
   - `src/rinex.c:730` overflows `obs->L[3] -> obs->P[0]` on multi-band Galileo RINEX 2.11 files carrying `C6/L6/C7/L7/C8/L8`, requiring read-only band-1/2/5 derived staging (`_stage_rnx211_without_band678`).
   - Absence of Partial Ambiguity Resolution (PAR) lowers multi-GNSS `G+E`/`G+R+E` full-vector LAMBDA FIX availability (`4.06–6.46%` vs `14.51–22.19%` `G`) on ultra-long `487.6 km` baselines even while cutting kinematic H RMS by `77–83%`.
   - `rtkrcv` `adjweek()` wall-clock timestamping prevents synchronized historical replay positioning directly inside `rtkrcv`.
5. **Standalone GLONASS DOP Not Implemented:** `monitoring_metrics.py` computes exact `GDOP/PDOP/HDOP/VDOP/TDOP` for GPS (`G`) and GPS+Galileo (`G+E`) only; GLONASS RK4 orbit propagation for standalone DOP is deferred.
6. **No Deterministic WAN Impairment Proxy Yet:** Phase 14E validates clean `127.0.0.1` loopback and binary outage/reconnect only; Phase 16.1 (`EXP-16.1-06/07`) still requires a seeded bandwidth/latency/packet-loss loopback impairment proxy.

---

## 4. Preserved Operational & Security Limitations

- **Loopback-Only Boundary (`127.0.0.1`):** Zero WAN, cellular, or public-network NTRIP validation performed.
- **Physical Rover Hardware:** `NOT_PERFORMED` (`BLOCKED_HARDWARE_ACCESS`).
- **Live External Nigerian CORS:** `NOT_PERFORMED` (`BLOCKED_EXTERNAL_ACCESS`).
- **Open Security Register Items (`7` OPEN):** `SEC-01` (TLS), `SEC-02` (auth/RBAC), `SEC-06` (Compose/NATS/Redis auth), `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`.
- **Operational Approval:** Remains strictly **`FORBIDDEN`** (`OPERATIONAL_APPROVED = False`).
