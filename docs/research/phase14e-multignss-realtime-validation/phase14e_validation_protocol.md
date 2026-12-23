# Phase 14E: Validation Protocol

**Document ID:** `NLGCP-P14E-VP-002`  
**Audit Date:** 2026-12-04  
**Audited Branch / HEAD:** `phase14/multignss-realtime-ntrip-validation` (`d1eef15`)  
**Scope:** Independent technical & scientific validation protocol executed for Phase 14E closure assessment (without modifying repository source code or starting Phase 16).

---

## 1. Validation Principles & Epistemic Separation

1. **Zero Source Modification Without Approval:** All independent verification probes execute from isolated scratch scripts outside tracked repository directories; no existing Phase 14D or Phase 14E source files, tests, or archived artifacts are modified.
2. **Strict Separation of Directly Observed vs. Previously Recorded External-Vault Results:**
   - **Directly Re-Executed & Observed in This Audit Session:** Full source audit, `21` Phase 14E + API tests, `926`-test Python regression suite, Ruff, strict `mypy` (`307` files), frontend ESLint (`0` warnings) & Vitest (`66/66`), independent non-RTKLIB **`pyrtcm 1.2.1`** RTCM 3.2 cross-decoding (`355` frames, `156` MSM4 cell-tuples), pinned `/home/excellence/.local/bin/{rnx2rtkp,convbin,str2str}` SHA-256 verification, firsthand `convbin -f 3` multi-GNSS decoding (`E31` drop confirmed), firsthand `str2str` loopback pull/push/reconnect, firsthand `LocalNtripClient` forced-outage reconnection, and FIX denominator edge-case tests.
   - **Recorded in Committed Phase 14E Report (`d1eef15`) — External Vault Unmounted in Sandbox:** The `56` full-24h authentic Nigerian `rnx2rtkp` runs (`phase14e_validation_summary.json` under `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/`), `rtkrcv` isolated build run, and `19` external-archive/native `RTKLIB_SOURCE` tests (which skipped cleanly in sandbox; `nlgcp archive verify` exited `3` `EXTERNAL_STORAGE_INACCESSIBLE`). These external results are audited for internal consistency and documented as requiring host-mounted SHA-256 verification prior to Phase 16.1.
3. **Synthetic Labelling Discipline:** All inline synthetic RINEX/RTCM fixtures used in unit and isolated `pyrtcm`/loopback tests carry the mandatory label `SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS` and are never mixed with authentic archived Nigerian results.

---

## 2. Five Validation Test Groups

### Test Group A — RTCM 3.2 Message Correctness & Independent Decoding
- **Objective:** Verify bit-level message generation, message IDs, CRC-24Q, satellite/signal IDs, epoch consistency, `multiple_message` flags, antenna height (`1006`), GLONASS FCN (`1020`), optional `1230`, and independent multi-decoder agreement.
- **Configurations Tested:** `G_1005`, `G_1006`, `G+R_1006_1020`, `G+R_1006_1020_1230`, `G+E_1006_E5a`, `G+E_1005_E5b`, `G+R+E_1006_1020`, plus explicit BeiDou `G+C` rejection and corrupted-CRC negative test.
- **Independent Verification Stack:**
  1. Phase 9 `parse_stream()` (CRC-24Q framing);
  2. NLGCP clean-room `spec_decoder.py`;
  3. **Independent third-party non-RTKLIB decoder `pyrtcm 1.2.1`** (BSD-3-Clause, `RTCMReader` decoding `1005/1006/1020/1074/1084/1094/1230` headers + `DF397/398/400/401/402/403` cell tuples);
  4. Pinned unmodified `RTKLIB v2.4.2-p13 convbin` (`/home/excellence/.local/bin/convbin`, SHA-256 `b575f81e…`, `-r rtcm3 -v 3.02 -f 3`).
- **Acceptance Criteria:** `0` CRC failures, `100%` message histogram agreement across all decoders, ARP error `≤0.1 mm`, `1006` height error `0.0 mm`, `100%` `1020` FCN match, `0` `multiple_message`/`NSat` mismatches, fail-closed rejection of `C` (`1124`) and corrupt CRC.

### Test Group B — Multi-GNSS Processing Combinations
- **Objective:** Evaluate each supported constellation independently and in combinations (`G`, `G+R`, `G+E`, `G+R+E`), while explicitly documenting unsupported constellations (`C` BeiDou) and dataset-level signal gaps.
- **Datasets:**
  - *Controlled synthetic (`30 ep`, `SYNTHETIC TEST DATA`):* `G` (`8` sats), `R` (`6` slots), `E` (`6` sats incl. `E31` to test `MAXPRNGAL=30`).
  - *Authentic Nigerian archives (committed Phase 14E report `d1eef15`, `56×24h` runs):*
    - Exp 1: `2011-12-05 IGS08` `ABUZ -> OSGF` (`235.623 km`, `G` vs `G+R`; no Galileo in 2011).
    - Exp 2: `2024-01-26 IGS20` `EKAK00NGA -> ABFC00NGA` (`487.636 km`, `G` vs `G+E` vs `G+R+E`; `R06/R10/R23` L1-only; `E31/E33/E34/E36` dropped by `RTKLIB v2.4.2-p13`; band-6/7/8 derived staging for Galileo).
    - Exp 3: `2024-01-26 IGS20` `EKAK00NGA -> PHRI00NGA` (`105.553 km`, `G` Phase 14D regression vs `G+R`; `0` Galileo on `PHRI00NGA`).
- **Acceptance Criteria:** Exact Phase 14D `G` regression match on `EKAK->PHRI`; `pos2-slipthres = 0.0500 m` preserved; zero fabricated signals or biases (`1230` omitted on RINEX 2.11).

### Test Group C — Real-Time Loopback Streaming & `str2str` / `rtkrcv`
- **Objective:** Validate stream startup, byte-exact delivery, monotonic latency, throughput, forced outage & reconnection recovery, credential redaction, and zero-orphan graceful shutdown on `127.0.0.1` loopback.
- **Tests Executed Firsthand:**
  1. `run_controlled_replay_streaming_session()` (`30 ep`, `97` frames `G+R+E`, `5 ms` paced);
  2. `LocalNtripClient(allow_reconnect=True)` forced `350 ms` caster outage recovery probe;
  3. Pinned `/home/excellence/.local/bin/str2str` (`fe60cfee…`) NTRIP client pull, NTRIP server push, forced caster outage reconnection (`-r 500`), redaction, and orphan check.
- **Labeling Rule:** Explicitly classified `CONTROLLED LOOPBACK SOFTWARE TEST (127.0.0.1) — NOT WAN OR FIELD NETWORK VALIDATION`.

### Test Group D — FIX Availability Denominator & Edge Cases
- **Objective:** Verify `expected_epochs` denominator accounting across complete sessions, partial sessions (`35/100`), FLOAT/FIX/guard-rejected mixes, duplicate epochs (`120/100`), high-ROTI/poor-DOP rejections, and irregular multi-minute gaps (`gap_s=120 s` explicit vs omitted).
- **Acceptance Criteria:** Exact expected-epoch percentage on partial sessions; explicit reporting of any unhandled edge case (duplicates or missing `gap_s` propagation).

### Test Group E — Project-Wide Regression Suite
- **Commands Executed:**
  1. `.venv/bin/python -m pytest -v -rs services/correction-service/tests/test_phase14e_multignss_realtime.py apps/api/tests/test_v1_api.py`
  2. `.venv/bin/python -m ruff check .`
  3. `.venv/bin/python -m mypy --config-file pyproject.toml`
  4. `.venv/bin/python -m pytest -q -rs` (full repository suite)
  5. `npm --prefix apps/web run lint && npm --prefix apps/web run test`
  6. `.venv/bin/nlgcp archive verify --verify-nested` (checking archive schema & mount status)
- **Acceptance Criteria:** Zero test failures, zero lint/type errors, every skipped test explicitly explained by absent external mounts.

---

## 3. Independent RTCM Decoder Feasibility Assessment Protocol

Evaluate candidate third-party RTCM 3.x MSM decoders (`pyrtcm`, BKG `BNC`, `rtcm3` / `GNSS-SDR`) on:
1. License compatibility;
2. Supported RTCM message types (`1005/1006`, `1020`, `1230`, `1074/1084/1094/1124`, MSM5/7);
3. Installation footprint & dependency impact (without mutating `pyproject.toml`);
4. Field-level parity against `spec_decoder.py` and `RTKLIB convbin`.
