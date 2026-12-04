# NLGCP Phase 14E — Formal Scientific & Technical Closure Record

**Record Type:** Authoritative Phase Closure Record  
**Phase:** Phase 14E — Multi-GNSS Integration and Real-Time NTRIP Streaming Validation  
**Closure Status:** **CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Closure Date:** 2026-12-04  
**Phase 14E Branch:** `phase14/multignss-realtime-ntrip-validation`  
**Phase 14E Implementation Commit:** `ba2f3e8`  
**Phase 14E Documentation / Final Commit:** `d1eef15c6ef72e53a0de532605abb1d30241434d` (`d1eef15`)  
**Phase 14D Audit Baseline Origin:** `27fb3b787745efeec75c7d3140edf7da7f72be44` (`phase14d/scientific-closure-audit` HEAD)  
**Primary Empirical Run Identifier:** `phase14e-20261204T054439Z-ad9d64`  
**Primary Empirical Artifact:** `${NLGCP_DATA_ROOT}/processed/phase14e-multignss-realtime/phase14e_validation_summary.json` (SHA-256 `440c40afae9f…`)  
**Authoritative Independent Audit:** `docs/research/phase14e-independent-closure-audit/phase14e_independent_closure_audit.md`  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**

---

## A. Formal Closure Decision

**Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**

The independent scientific closure audit confirmed that Phase 14E satisfied its software engineering, multi-GNSS RTCM 3.2 generation, independent decoding, controlled loopback NTRIP streaming (`LocalNtripCaster`, `LocalNtripClient`, `str2str`, `rtkrcv`), historical archived-data positioning, `FalseFixGuard` expected-epoch accounting, and ROTI/DOP monitoring objectives within its authorised software and archived-data scope.

Option **B** (`ACCEPTED WITH DOCUMENTED LIMITATIONS`) is formally adopted because:
1. All core technical, protocol, positioning, reproducibility, and Git preservation claims are independently verified with zero numerical positioning discrepancies against persisted `.pos` files.
2. Material experimental, tooling, dataset, and security boundaries remain explicitly open (localhost-only replay, pinned `RTKLIB v2.4.2-p13` multi-GNSS constraints, missing `<50 km` RINEX 3.04 baseline, `BLOCKED_EXTERNAL_ACCESS`, `BLOCKED_HARDWARE_ACCESS`, and seven open Phase 15 security findings).
3. Three minor non-blocking audit observations (documented and reconciled in `phase14e_audit_observations_and_reconciliation.md`) require explicit record preservation for future research documents without invalidating Phase 14E closure.

---

## B. Independently Verified Achievements

The following Phase 14E achievements are established by independent read-only audit (`phase14e_independent_closure_audit.md`, `phase14e_evidence_register.md`, `phase14e_metric_reconciliation.md`):

1. **Multi-GNSS RTCM 3.2 Generation & Zero-CRC Independent Decoding:**
   - Persisted `.rtcm3` streams independently re-parsed with Phase 9 CRC-24Q framing, B-07 clean-room `spec_decoder.py`, and unmodified `RTKLIB v2.4.2-p13 convbin`:
     - `2011-12-05 IGS08` (`ABUZ`): `5,784/5,784` frames (`958,450 B`, `0` CRC failures, `1×1006` at exact `0.1710 m`, `23×1020` authentic GLONASS FCNs, `2,880×1074`, `2,880×1084`; `2,880` RINEX 3.02 epochs, `G:29, R:23`).
     - `2024-01-26 IGS20` (`EKAK00NGA`): `8,662/8,662` frames (`1,214,247 B`, `0` CRC failures, `1×1006` at exact `0.1710 m`, `21×1020`, `2,880×1074`, `2,880×1084`, `2,880×1094`; `2,880` RINEX 3.02 epochs, `G:30, R:21, E:19` with `MAXPRNGAL=30`).
   - RTCM `1230` (GLONASS code-phase biases) verified as fail-closed optional and honestly omitted (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`) from authentic RINEX 2.11 streams.
2. **100% Byte-Exact Loopback NTRIP Delivery & Streaming Tool Lifecycle (`127.0.0.1`):**
   - Full-session `*_generated.rtcm3` and `*_received.rtcm3` files verified bit-for-bit identical across all three baselines (`5,784/5,784` and `8,662/8,662` frames, `0` drops/CRC/duplicate/out-of-order frames, `p95 E2E 3.723–4.519 ms`).
   - Persisted `str2str` (`fe60cfeed9c5…`) client-pull capture (`11,478 B` = `27 B` NTRIP v1 prefix + `11,451 B` exact RTCM, `95/95` frames, `0` CRC fails) and outage-reconnection capture (`891 B`) verified on disk; `rtkrcv` (`2b1f2e52a856…`) live loopback NTRIP+TCP ingestion (`15` rows in `rtkrcv_live.pos`, `rspntrip_c: response ok` in trace, `0` leaked credentials, ephemeral `0600` config deleted) verified on disk.
3. **56 Full-24-Hour Positioning Runs Reconciled with Zero Discrepancies:**
   - Independent from-scratch parsing of all `56` persisted `.pos` and `.conf` files confirmed **`0` numerical discrepancies** against `phase14e_validation_summary.json` and `56/56` verified `pos2-slipthres=0.0500` + `pos2-gloarmode=off` configs.
   - `2011 ABUZ -> OSGF` (`235.623 km`): `G+R` `est-stec` improved kinematic RTCM 3D RMS by `-56.5%` (`0.2518 m → 0.1096 m`) and lifted FIX availability `52.465% → 61.944%` (static `58.056% → 63.021%`).
   - `2024 EKAK00NGA -> ABFC00NGA` (`487.636 km`): After isolating upstream `RTKLIB v2.4.2-p13` `src/rinex.c:730` RINEX 2.11 band-6/7/8 overflow (`obs->L[3] → obs->P[0]`) and applying non-destructive derived band-1/2/5 staging + `l1+l2+l5`, `est-stec` kinematic RTCM horizontal RMS improved `0.3939 m (G) → 0.0893 m (G+E, -77.3%) → 0.0671 m (G+R+E, -83.0%)`, accompanied by a documented FIX-availability drop (`14.51%–22.19% → 4.06%–6.46%`) due to absent Partial Ambiguity Resolution (PAR).
4. **FalseFixGuard Integrity & Expected-Epoch Denominator:**
   - **`24,750` guard-accepted FIX epochs** (`12,446` Direct + `12,304` RTCM) across all `56` runs with **`0` false-fix escapes** (RTCM guard FIX horizontal RMS `0.96–3.58 cm`).
   - **`184/184` (`100%`)** `standard_brdc_saas` raw `Q=1` false fixes rejected (reconciled from the original report's Section 15 prose count of `174/174`).
   - Expected-epoch denominator (`guard_accepted_FIX_epochs / expected_epochs × 100`, with `expected_epochs = 2,880`) verified consistently across code, unit tests, and all `56` runs (including partial `2011 G+R` with `2,864/2,880` solved epochs).
5. **Exact Phase 14D Regression Parity:**
   - `2024 EKAK00NGA -> PHRI00NGA` (`105.553 km`, `G`) matched Phase 14D's `phase14d_combined_validation_summary.json` to 5 decimal places (`2.52 mm` static / `5.31 mm` kinematic `est-stec` H diff RMS; `0.32301 m` / `0.83017 m` `standard_brdc_saas` diff RMS).
6. **ROTI & DOP Monitoring & Read-Only Control-Plane API:**
   - Genuine GPS phase ROTI (`99.83%` epoch coverage, `1.20%–3.30%` disturbed `>0.5 TECU/min`) and GPS / GPS+Galileo DOP (`-30.5%` to `-32.2%` mean PDOP reduction where Galileo is observed; explicit `UNAVAILABLE` where absent) verified.
   - Read-only, path-free, credential-free `GET /api/v1/validation/phase14e/status` verified in code and API tests.
7. **Git Lineage & Immutable Raw Archive Preservation:**
   - All six protected historical Git references (`27fb3b78…`, `99508785…`, `5e2f5c45…`, `21c1bc9f…`, `51ef8e1c…`, `5b5217a0…`) remain bit-for-bit untouched; all `15/15` raw archive inputs match recorded SHA-256 digests verbatim.

---

## C. Experimental Scope Boundary

Phase 14E is strictly a **software, protocol, controlled historical-data replay, and localhost (`127.0.0.1`) NTRIP streaming validation phase**.

Phase 14E **did NOT establish** and **does NOT claim**:
- Live Nigerian CORS operation (`BLOCKED_EXTERNAL_ACCESS`).
- WAN/internet or cellular NTRIP latency, jitter, or availability (`wan_latency_ms = "NOT_MEASURED_LOOPBACK_ONLY"`).
- Physical multi-GNSS rover hardware compatibility or antenna PCV interoperability (`BLOCKED_HARDWARE_ACCESS`).
- Real-world field positioning accuracy or operational RTK SLA.
- Production security or deployment readiness (`OPERATIONAL_APPROVED = FORBIDDEN`).

---

## D. Formal Closure Conditions & Mandatory Controls

Phase 14E closure is subject to the following binding conditions:

1. **Operational Gate Preserved:** **`OPERATIONAL_APPROVED = FORBIDDEN`**. Phase 14E closure does **not** authorise production deployment, commercial correction services, or any non-loopback NTRIP exposure.
2. **Security Findings Remain Open:** All seven pre-existing Phase 15 security findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain formally **`OPEN`** in `research/archive/validation/security_findings_register.json`.
3. **Documented Scientific & Tooling Limitations Carried Forward:**
   - Pinned `RTKLIB v2.4.2-p13` constraints: `MAXPRNGAL=30` (drops `E31, E33, E34, E36`), `src/rinex.c:730` RINEX 2.11 band-6/7/8 overflow, no Partial Ambiguity Resolution (PAR), no RTCM `1230` decoding, and `rtkrcv` CPU wall-clock `adjweek()` stamping.
   - Archive constraints: ultra-long `105–488 km` verified baselines, L1-only GLONASS slots (`R06/R10/R23`) on 2024 `EKAK00NGA`, zero BeiDou (`1124` declared only), no calibrated `1230` biases in RINEX 2.11, and absent standalone GLONASS RK4 DOP.
4. **Reconciled Audit Records Mandatory in Downstream Work:** Future papers, presentations, and Phase 14F documents must cite the reconciled count (`184/184` `standard_brdc_saas` false fixes rejected), must not treat `wall_s=0.0` reused runs as zero-duration computation, and must classify ROTI/PDOP guard rejection gates as synthetically unit-tested with zero empirical trigger events to date.
5. **Phase 14F Entry Gated:** Phase 14F implementation remains **NOT STARTED** and requires explicit review and gate authorisation per `docs/research/phase14f-rover-integration-and-positioning-validation/`.
