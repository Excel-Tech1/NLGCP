# Appendix D: NLGCP Outstanding Limitations Register

**Parent Report:** [NLGCP Technical Development, System Architecture, Implementation and Validation Report](../NLGCP_Technical_Development_and_Implementation_Report_2026.md)  
**Reporting Date:** 7 December 2026  
**Baseline Sources:** `docs/research/LIMITATIONS_REGISTER.md` (`NLGCP-LIM-001`–`012`), `docs/research/phase14e-independent-closure-audit/`, `docs/research/phase14e-multignss-realtime-validation/phase14e_limitations_and_remaining_work.md`, `docs/research/phase14f-rover-integration-and-positioning-validation/`, and `research/archive/validation/security_findings_register.json`.

---

## 1. Status Update on Original B-00 Limitations (`NLGCP-LIM-001` – `NLGCP-LIM-012`)

Because `research/archive/validation/limitations_register.json` is preserved as a frozen `2026-11-26` B-00 baseline snapshot, the table below reconciles each original limitation against verified evidence obtained through Phase 14E (`2026-12-04`):

| ID | Severity | Original B-00 Limitation (`2026-11-26`) | Reconciled Status (7 December 2026) | Remaining Gap |
|---|---|---|---|---|
| `NLGCP-LIM-001` | `CRITICAL` | Zero genuine RTK FIX (`0.0%`) on Float VRS / `brdc+saas` | **PARTIALLY RESOLVED** (Anchor `est-stec` `19.6–63.0%` FIX; Fixed-VRS `2.31–4.68 cm` FIX, `0` escapes in primary configs) | Full-day Fixed-VRS FIX remains `0.5%–7.4%` at `200–520 km` spacing; operational VRS `BLOCKED`. |
| `NLGCP-LIM-002` | `CRITICAL` | Provisional 2011 OSGoF coordinates & zero local 2011 SP3/CLK | **SUBSTANTIALLY RESOLVED (B-04)** (`9/9` Mar `IGS05` & `8/9` Dec `IGS08` verified via `PRIDE PPP-AR 3.2.8`; `OSGF→ABFC00NGA` `6.44 mm`) | `2011` solutions are PPP-float (no 2011 OSB); `CLBR`/`GEMB` unverified; `RUST` Dec `L2=0` `UNVERIFIED`. |
| `NLGCP-LIM-003` | `CRITICAL` | Single-day verified 2024 scope (`DOY 026`) & 3-ref extrapolation | **STILL OPEN** | `219/220` 2024 nav-ready days remain `BLOCKED_COORDINATE_INTERVAL`; zero `< 50 km` Nigerian RINEX 3.04 datasets acquired. |
| `NLGCP-LIM-004` | `HIGH` | Offline non-causal look-ahead atmospheric arc leveling | **RESOLVED IN RESEARCH (B-05)** (`CausalIonoFilter` & `CausalTropoZwdFilter` bit-identical prefix-invariant) | Requires live real-time ZWD/DCB feeds for operational deployment. |
| `NLGCP-LIM-005` | `CRITICAL` | No authorized live or recorded Nigerian CORS/NTRIP stream | **STILL OPEN (`BLOCKED_EXTERNAL_ACCESS`)** | Zero live external Nigerian CORS streams ingested (`NIGNET`, `SOGPOS`, `Corslocate NG` require authorization). |
| `NLGCP-LIM-006` | `HIGH` | No independent non-RTKLIB MSM4 decoder or second positioning engine | **PARTIALLY RESOLVED (B-07 / 14E)** (4 decoder families audited incl. `spec_decoder`, `RTKLIB`, `gLAB v6`, `pyrtcm 1.2.1` on synthetic) | All positioning relies on `RTKLIB v2.4.2-p13`; parallel modern engine (`ADR-013`) & commercial receiver decode pending. |
| `NLGCP-LIM-007` | `HIGH` | GPS-only VRS & missing GLONASS FCN / antenna RTCM messages | **SUBSTANTIALLY RESOLVED (B-06 / 14E)** (`1006`, `1007`, `1008`, `1020`, `1033`, `1084`, `1094`, `1230` implemented; `1006+1020+1074+1084+1094` empirically validated) | `1230` omitted on RINEX 2.11 (`pos2-gloarmode=off`); BeiDou `1124` `DECLARED` only (`0%` archive obs). |
| `NLGCP-LIM-008` | `CRITICAL` | Day 7 security blockers (`SEC-01`–`SEC-10`, plus `SEC-11`–`SEC-13`) | **STILL OPEN (Gate 3 `BLOCKED`)** | All `13` entries formally `OPEN` in `security_findings_register.json` (B-08 code fixes on `SEC-04/05/07/09/11` & partial `SEC-03` await Phase 15 audit; `SEC-01/02/06/08/10/12/13` unaddressed). |
| `NLGCP-LIM-009` | `HIGH` | Zero hardware-in-loop (HIL) or field rover validation | **STILL OPEN (`BLOCKED_HARDWARE_ACCESS`)** | Phase 16 Not Started; zero commercial rover tests or ISO 17123-8 field campaigns. |
| `NLGCP-LIM-010` | `MEDIUM` | Missing external DCB/IONEX & incomplete raw WUM product retention | **PARTIALLY RESOLVED (B-04 / B-05)** (`44` IGS/CODE/CAS DCB & IONEX products acquired for 2011 & DOY `2024/026`) | Multi-day 2024 MGEX precise products still unavailable without authenticated server access. |
| `NLGCP-LIM-011` | `MEDIUM` | Equatorial post-sunset scintillation & limited seasonal coverage | **STILL OPEN** | Single-day 2024 + two 2011 windows; multi-season 2024 expansion (`EXP-16.2-01`) planned in Phase 15/16. |
| `NLGCP-LIM-012` | `LOW` | Provisional Phase 4 QC calibration & partial early CLI provenance (`15/17` B-00 runs) | **STILL OPEN** | Phase 4 thresholds remain `PROVISIONAL`; early feature-branch gaps preserved honestly without retroactive fabrication. |

---

## 2. Phase 14E Audited Scientific, Engineering & Operational Limitations (`LIM-14E-01` – `LIM-14E-17`)

| ID | Category | Severity | Description & Planned Remediation Track |
|---|---|---|---|
| `LIM-14E-01` | Transport | `CRITICAL` | **Loopback-only (`127.0.0.1`) streaming & unmeasured WAN latency (`NOT_MEASURED_LOOPBACK_ONLY`):** Requires Phase 15 Gate 3 security closure & Phase 14F Track B cellular testing. |
| `LIM-14E-02` | GNSS Core | `HIGH` | **`RTKLIB v2.4.2-p13` `MAXPRNGAL = 30` drops `E31, E33, E34, E36`:** Addressed via proposed `ADR-013` parallel modern RTKLIB (`demo5` / `v2.4.3-b34`) in Phase 14F Track A. |
| `LIM-14E-03` | GNSS Core | `HIGH` | **Upstream `RTKLIB v2.4.2-p13` `src/rinex.c:730` Galileo `L6` buffer overflow:** Mitigated non-destructively via derived band-6/7/8 staging; permanently resolved by native RINEX 3.04 + modern RTKLIB (`ADR-013`). |
| `LIM-14E-04` | GNSS Core | `HIGH` | **Absent Partial Ambiguity Resolution (PAR):** Enlarging full-vector multi-GNSS ambiguities at `487.6 km` lowered `G+E`/`G+R+E` FIX to `4.06%–6.46%` despite `-77.3%` to `-83.0%` kin H RMSE gain; queued for `ADR-013` evaluation. |
| `LIM-14E-05` | Integrity | `MEDIUM` | **Zero empirical ROTI/PDOP `FalseFixGuard` triggers across `56` runs:** Unit-tested (`6+6` synthetic) and wired empirically (`0` real triggers); controlled disturbed-night / elevation-mask trigger test planned in Phase 14F `RQ-A3`. |
| `LIM-14E-06` | Provenance | `LOW` | **`25/56` resumed runs record `wall_s = 0.0` (`--resume-run-dir`):** Positioning metrics 100% unaffected; Phase 14F Track A replaces with `reused_from_prior_run` + `source_wall_s`. |
| `LIM-14E-07` | Streaming | `MEDIUM` | **`rtkrcv` `adjweek()` wall-clock timestamping (`rtcm3.c:117`):** Stamps historical replay TOWs into current host week (`2026/12/04`); synchronized historical accuracy requires `convbin -tr <date> → rnx2rtkp` until live CORS is available. |
| `LIM-14E-08` | Observations | `MEDIUM` | **`2024 EKAK` L1-only GLONASS slots (`R06/R10/R23`, `10,902` obs skipped) & `0%` BeiDou:** Reduces RTCM sat count by `1.29–1.37` vs Direct; requires modern multi-constellation RINEX 3.04 datasets (Gate 2). |
| `LIM-14E-09` | Monitoring | `LOW` | **No standalone GLONASS RK4 DOP & Phase 14E UI panel not yet wired:** `GET /api/v1/validation/phase14e/status` exists on FastAPI; UI widget & GLONASS DOP queued for Phase 14F/Mission Control follow-up. |
| `LIM-14E-10` | Architecture | `MEDIUM` | **Runtime stubs & uncontainerized correction service:** `services/nrtk-engine` (C/C++) and `services/station-monitor` are Phase 1 stubs; `services/correction-service` lacks Dockerfile (`SEC-10`); Redis unmonitored; no Prometheus/Grafana or MapLibre GL; CP-01 Customer Portal has zero backend/auth/visual QA. |
| `LIM-14E-11` | Provenance | `LOW` | **External vault unmounted in current sandbox (`440c40afae9f…`):** Full 64-hex SHA-256 of `phase14e_validation_summary.json` is recorded as `440c40afae9f…` in signed `7345899` closure records and should be transcribed in full when `${NLGCP_DATA_ROOT}` is mounted. |
| `LIM-14E-12` (`F1`) | Code Audit | `MEDIUM` | `realtime_streaming.py:279-284` folds controlled pacing interval into `e2e_local_ms` instead of pure per-frame socket transit `t_recv[i] - t_pub[i]`. |
| `LIM-14E-13` (`F2a`) | Code Audit | `MEDIUM` | `network_iar.py:880-1048` lacks duplicate-epoch deduplication/cap in `audit_rover_fix_stream()`. |
| `LIM-14E-14` (`F2b`) | Code Audit | `MEDIUM` | `phase14e_validation.py:361-377` & `rtcm_positioning_validation.py` do not populate `gap_s` from consecutive `.pos` timestamps. |
| `LIM-14E-15` (`F3`) | Code Audit | `LOW` | `multignss_rtcm.py:262-263` writes 1-year DOY (`339`) instead of 4-year GLONASS leap-cycle day `nt` (`1435`) into RTCM `1020` `DF110`. |
| `LIM-14E-16` (`F4`) | Code Audit | `LOW` | `realtime_streaming.py:91-95` `locate_str2str()` omits `shutil.which("str2str")` / `~/.local/bin/str2str` fallback. |
| `LIM-14E-17` (`F5`) | Code Audit | `LOW` | `multignss_rtcm.py:524` checks `abs(phase_m - p1_m)` instead of `pr_m` for band-2 arc continuity. |
