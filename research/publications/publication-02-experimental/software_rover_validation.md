# Publication 2: Software-Rover Evaluation Audit

**Sources:** `services/correction-service/src/nlgcp_correction_service/{rtcm_positioning_validation,realtime_streaming,phase14e_validation}.py`, `research/vrs_generator/src/nlgcp_vrs/network_iar.py`, `docs/research/{phase14d_generated_rtcm_positioning_validation,phase14d_scientific_closure_audit,phase14e_multignss_realtime_ntrip_validation}.md`, and `docs/research/phase14e-independent-closure-audit/`.  
**Critical Boundary:** The repository contains **verified software-level rover workflows** on archived Nigerian observations over `127.0.0.1` loopback, **NOT physical GNSS receiver validation** (`BLOCKED_HARDWARE_ACCESS`).

---

## 1. Three Software-Rover Workflows Present in the Repository

NLGCP does **not** have a single monolithic real-time rover accuracy pipeline yet; instead, it has **three distinct, audited software-rover pathways**, each with clearly bounded capabilities:

| Workflow Path | Rover Software & Pinned SHA-256 | Input Observations & Correction Source | RTCM Reception & Processing Config | Outputs, Truth Evaluation & Status |
|---|---|---|---|---|
| **Path A: Synchronized Offline NTRIP-to-Positioning Pipeline** *(Phases 14D & 14E — Primary Accuracy Workflow)* | `LocalNtripClient` → unmodified `RTKLIB v2.4.2-p13 convbin` (`b575f81e…`) → unmodified `rnx2rtkp` (`b4a96cd0…`) + blind `FalseFixGuard` | **Rover:** Staged authentic archived RINEX 2.11 (`OSGF`, `PHRI00NGA`, `ABFC00NGA`, `2,880` ep, `30 s`; derived band-6/7/8 stripped for Galileo). **Base Corrections:** Freshly generated RTCM 3.2 (`1005/1006`, `1020`, `1074`, `1084`, `1094`) streamed over `127.0.0.1` `LocalNtripCaster` (`/NLGCP_VRS_EXP`). | Byte-exact capture (`100%`, `0` CRC fails) → Phase 9 + `spec_decoder` + `convbin -r rtcm3 -v 3.02 -tr <date>` → reconstructed RINEX 3.02 + RTCM-decoded ARP ECEF → `rnx2rtkp` (`est-stec` & `brdc_saas`, static & kinematic, `G`/`G+R`/`G+E`/`G+R+E`, `pos2-slipthres=0.050 m`). | **COMPLETE & TRUTH-EVALUATED:** `16` full-24h runs (Phase 14D) + `56` full-24h runs (Phase 14E) evaluated in WGS84 ENU against independent `PRIDE PPP-AR 3.2.8` coordinates (`IGS08` 2011; `IGS20` 2024). **`0` positioning discrepancies** upon independent audit; **`0` false-fix escapes** across `24,750` guard-accepted FIX epochs (`0.96–3.58 cm` RTCM guard FIX H RMS). |
| **Path B: External Standard NTRIP Client/Relay (`str2str`)** *(Phase 14E — Transport & Resilience)* | Unmodified pinned `RTKLIB v2.4.2-p13 str2str` (`fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8`) | `2024 EKAK00NGA` `30`-epoch multi-GNSS RTCM bundle (`95` frames = `1×1006 + 4×1020 + 30×1074 + 30×1084 + 30×1094`, `11,451 B`) over `127.0.0.1` `LocalNtripCaster`. | Tested 3 modes: (1) NTRIP client pull (`ntrip://` → `file://`); (2) NTRIP server push (`tcpcli://` → `ntrips://` → `LocalNtripClient`); (3) forced caster outage reconnect (`-r 500`, started `0.4 s` pre-caster). | **VERIFIED (TRANSPORT ONLY):** Pull `11,451/11,451 B` exact (`95/95` spec-decoded, `0` CRC, `282.3 ms`); Push `95/95` fr exact (`1,163.0 ms`); Outage reconnect `891 B` recovered (`27 B` hdr + `864 B` RTCM); `0` orphans; credentials redacted. Positioning accuracy not run on `str2str` output directly (tested via Path A). |
| **Path C: Live Loopback Real-Time Rover (`rtkrcv`)** *(Phase 14E — Live Streaming Integration Smoke Test)* | Isolated unmodified `RTKLIB v2.4.2-p13 rtkrcv` (`2b1f2e52a856538dfbc8b869a23e83808e345fb5e9d12332256e6968f97fe8d0`) | **Rover stream (`inpstr1`):** `tcpcli://127.0.0.1:<port>` (`rtcm3`, `6,978 B`, `15` ep of `ABFC00NGA`). **Base stream (`inpstr2`):** `ntripcli://127.0.0.1:<port>/NLGCP_VRS_EXP` (`rtcm3`, `95` fr / `11,451 B`, `30` ep of `EKAK00NGA`). | `posmode=kinematic`, `frequency=l1+l2`, `elmask=15°`, `ionoopt=brdc`, `tropopt=saas`, `navsys=13` (`G+R+E`), `slipthres=0.05`, `ant2-postype=xyz` (`EKAK` IGS20 ARP). Ephemeral `0600` config deleted in `finally`. | **STREAMING/LIFECYCLE ONLY — ACCURACY `NOT MEASURED`:** Connected cleanly (`rspntrip_c: response ok`, `95` base fr, `6,978 B` rover TCP, `rtkrcv_live.pos` = `15` epochs: `0` FIX, `2` FLOAT, `13` SINGLE; `0` secrets/orphans; `3,036.2 ms`). **Zero ENU accuracy calculated** because `RTKLIB v2.4.2-p13` `adjweek()` (`rtcm3.c:117`) stamped 2024 historical TOWs into host CPU date `2026/12/04`, breaking historical ephemeris week alignment. |

---

## 2. Software-Level Integration vs. Physical Rover Validation

| Capability Dimension | Software-Rover Status (Demonstrated) | Physical Commercial Rover Status (`BLOCKED_HARDWARE_ACCESS`) |
|---|---|---|
| RTCM 3.2 binary decoding & observation reconstruction | Verified across `spec_decoder`, `RTKLIB`, `gLAB` (`1005/06/08`), `pyrtcm` (synth) | **NOT TESTED** (zero u-blox ZED-F9P, Septentrio mosaic-X5, Trimble, or Leica receivers tested) |
| NTRIP v2/v1 authentication, streaming & reconnection | Verified on `127.0.0.1` loopback (`LocalNtripClient`, `str2str`, `rtkrcv`) | **NOT TESTED** (no real cellular modem, NAT traversal, TLS/NTRIPS, or field dropouts) |
| Independent truth-referenced positioning accuracy | Verified offline via Path A (`16` Ph14D + `56` Ph14E + `52` B-02 + `20` B-03 + Fixed-VRS + `8` E2E-01 runs against `PRIDE PPP-AR`) | **NOT TESTED** (zero ISO 17123-8 surveyed Nigerian monument campaigns; Phase 16 Not Started) |
| Real-time wall-clock `1 Hz` positioning & TTFF | **NOT MEASURED** (Path A is `30 s` offline batch; Path C `rtkrcv` hit `adjweek()` on historical replay) | **NOT TESTED** |
| Dynamic NMEA GGA VRS re-centering | **NOT IMPLEMENTED** (B-02/Fixed-VRS used autonomous epoch-0 SPP GGA offline only) | **NOT TESTED** |

---

## 3. Planned Phase 14F Software-Rover Enhancements (`PLANNED / NOT STARTED`)

Per `docs/research/phase14f-rover-integration-and-positioning-validation/`:
- **Track A (`READY WITH CONDITIONS`, offline/loopback):** Close companion audit findings `F1`–`F5`, sign proposed **`ADR-013`** to evaluate a modern RTKLIB engine (`demo5` / `v2.4.3-b34`) in parallel with `v2.4.2-p13` (recovering `E31–E36`, native RINEX 3.04, PAR + blind `FalseFixGuard`, and authentic `1230`), and run empirical ROTI/PDOP guard trigger experiments (`RQ-A3`).
- **Track B (`BLOCKED`):** Live wall-clock `rtkrcv` against authorized Nigerian CORS + commercial physical rover HIL/ISO 17123-8 field validation (gated by Gate 3 security closure & Gate 4 hardware/CORS access).
