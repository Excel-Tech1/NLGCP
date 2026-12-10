# Publication 2: Remaining Evidence Gaps Before Journal Submission

This register itemises every `[EVIDENCE REQUIRED]`, `[VALUE REQUIRED]`, and `NOT MEASURED` item remaining in [manuscript.md](manuscript.md), prioritized by peer-review impact.

## 1. Critical Empirical & Statistical Evidence Gaps (Recommended Before Flagship Submission)

| Gap ID | Priority | Manuscript Section | Missing Evidence / Measurement | Planned Resolution Path |
|---|---|---|---|---|
| `GAP-P2-01` | **CRITICAL** | Sections 5, 9.3, 11 | **Single-day macro sample (`n = 1` day/pair, `2` dates) and zero inferential statistics in Phase 14D/14E:** `219/220` nav-ready 2024 days lack `PRIDE PPP-AR` truth coordinates. | Execute `EXP-16.2-01` (derive `PRIDE PPP-AR` `IGS20` truth on `M >= 12–16` multi-season 2024 days) and apply Phase 15 SAP `STAT-01` to `STAT-08` (moving-block bootstrap, paired Wilcoxon + Holm-Bonferroni, FIX-arc Clopper-Pearson bounds). |
| `GAP-P2-02` | **CRITICAL** | Sections 3.2, 5, 11 | **Zero `<50 km` native RINEX 3.04 or `1 Hz` Nigerian datasets and `0%` BeiDou observations:** Shortest verified baseline is `105.553 km` at `30 s`; RTCM `1124` is `DECLARED` only; RTCM `1230` omitted on RINEX 2.11. | Satisfy Phase 14F Gate 2 (acquire `10–40 km` Nigerian native RINEX 3.04 multi-GNSS observations with `GLONASS COD/PHS/BIS` + public `1 Hz` low-latitude IGS control baseline). |
| `GAP-P2-03` | **HIGH** | Sections 5.2, 6, 8 | **Legacy `RTKLIB v2.4.2-p13` solver constraints:** `MAXPRNGAL = 30` drops `E31/E33/E34/E36`; absent PAR drives `487.6 km` multi-GNSS FIX drop (`22.2% -> 5.2%`); `rtkrcv` `adjweek()` prevents live historical truth evaluation. | Approve proposed `ADR-013` and execute Phase 14F Track A parallel modern RTKLIB (`demo5`/`v2.4.3-b34`) benchmark alongside untouched `v2.4.2-p13`. |
| `GAP-P2-04` | **HIGH** | Sections 7, 9.1 | **Loopback-only NTRIP (`WAN latency = NOT MEASURED`, `WAN packet loss = NOT MEASURED`) & Finding `F1`:** Composite `e2e_local_ms` folds replay pacing; zero real cellular/WAN impairment curves measured. | Fix Finding `F1` (pure `t_recv[i] - t_pub[i]`) and execute deterministic loopback WAN impairment proxy (`EXP-16.1-06/07`) or Phase 14F Track B live cellular test post-Phase 15 security closure. |
| `GAP-P2-05` | **HIGH** | Section 9.2 | **Zero empirical ROTI/PDOP `FalseFixGuard` trigger events (`0` across `56` runs):** Verified on synthetic unit fixtures (`6+6`) only. | Execute Phase 14F Track A `RQ-A3` disturbed-night & elevation-mask stress experiment. |
| `GAP-P2-06` | **MEDIUM** | Sections 3.1, 5.1, 9.1 | **Host JSON values & cold-start `wall_s`:** `${NLGCP_DATA_ROOT}` unmounted during audit (missing full 64-hex hash of `phase14e_validation_summary.json`, Direct `est-stec` FIX counts, fresh `wall_s` for `31` runs); `25/56` resumed runs logged `wall_s = 0.0`; `CEP`, `p99`, and Phase 14D/14E `TTFF` are `NOT MEASURED`. | Mount `${NLGCP_DATA_ROOT}` to extract existing JSON fields; run clean cold-start timing + compute `p99` & Phase 14D/14E `TTFF_g` in Phase 14F Track A. |
| `GAP-P2-07` | **MEDIUM (Prospective Tier)** | Sections 8, 11 | **Live Nigerian CORS (`BLOCKED_EXTERNAL_ACCESS`) & physical commercial rover validation (`BLOCKED_HARDWARE_ACCESS`):** Zero hardware-in-loop receivers or ISO 17123-8 surveyed monument tests. | Requires Phase 15 security remediation (`SEC-01`–`SEC-13`), written CORS authorisation, and physical rover hardware (Phase 14F Track B / Phase 16; may alternatively be published as a dedicated subsequent field paper). |

## 2. Literature & Bibliographic Gaps

| Gap ID | Manuscript Section | Missing Literature / Verification |
|---|---|---|
| `GAP-P2-08` | Section 2 | Add peer-reviewed literature on Partial Ambiguity Resolution (PAR), GLONASS FDMA IFB / RTCM `1230` calibration, and comparative benchmarks of `RTKLIB v2.4.2` vs. `v2.4.3` / `demo5`. |
| `GAP-P2-09` | Section 13 & `references.bib` | Verify `12` `[VERIFICATION REQUIRED]` entries (`ESA gLAB 6.0.0`, `Henning 2014`, `ISO 17123-8`, `Jatau et al. 2010`, `Landau et al. 2002` DOI, `Leandro et al. 2006`, `pyrtcm 1.2.1`, `RTCM 10403.3`, `RTCM 10410.1`, `Schaer et al. 1998`, `Takasu & Yasuda 2009`). |
