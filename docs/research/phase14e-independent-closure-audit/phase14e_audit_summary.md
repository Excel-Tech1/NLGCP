# NLGCP Phase 14E — Executive Audit Summary (Supervisor Brief)

**Date:** 2026-12-04  
**Phase Audited:** Phase 14E — Multi-GNSS Integration and Real-Time NTRIP Streaming Validation  
**Branch / Commit:** `phase14/multignss-realtime-ntrip-validation` @ `d1eef15c6ef72e53a0de532605abb1d30241434d`  
**Empirical Run ID:** `phase14e-20261204T054439Z-ad9d64`  
**Closure Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Operational Status:** `OPERATIONAL_APPROVED = FORBIDDEN` (archived-data & localhost validation only)

---

## 1. Closure Decision & Verification Outcome

Phase 14E is **ACCEPTED WITH DOCUMENTED LIMITATIONS**. An independent, strictly read-only audit verified Git lineage and all six protected historical baselines, raw archive SHA-256 immutability (`15/15` raw inputs), RTKLIB tool binary digests (`4/4`), persisted `.rtcm3` binary streams (`5,784` 2011 frames and `8,662` 2024 frames, `0` CRC failures, `100%` byte-exact loopback NTRIP), `str2str` and `rtkrcv` artifacts, and **all `56` full-24-hour (`2,880`-epoch) `rnx2rtkp` `.pos` positioning solutions recalculated from scratch with `0` numerical discrepancies** against `phase14e_validation_summary.json` and exact 5-decimal Phase 14D regression parity (`2.52 mm` static / `5.31 mm` kinematic).

One minor non-blocking prose arithmetic discrepancy was caught: Section 15 of the Phase 14E report stated `174/174` (`100%`) `standard_brdc_saas` raw `Q=1` false fixes were rejected, whereas independent summation of all `28` `standard_brdc_saas` runs gives **`184/184`** (`100%` rejected, `0` escapes). Additionally, `25/56` positioning runs show `wall_s = 0.0` from `--resume-run-dir` reuse of completed identical-config `.pos` files within the same run directory, and the unit-tested ROTI/PDOP `FalseFixGuard` gates had `0` empirical trigger events across the `56` runs because RTKLIB did not emit raw `Q=1` during disturbed windows.

---

## 2. Most Important Scientific Findings

1. **Multi-GNSS RTCM 3.2 Generation & Reconstruction Validated on Authentic Nigerian Data:** Reusing Phase 11 / B-06 encoders (`1005/1006`, `1020`, `1074`, `1084`, `1094`, fail-closed optional `1230`), NLGCP generated authentic GPS+GLONASS (`2011 ABUZ`) and GPS+GLONASS+Galileo (`2024 EKAK00NGA`) RTCM streams with `0` CRC failures, exact `0.1710 m` `1006` antenna height, `5.16–5.18 mm` pseudorange RMS, and `0.168–0.173 mm` carrier-phase fractional RMS across `2,880/2,880` epochs.
2. **GLONASS Integration Improved Both Accuracy and FIX Availability (`2011 ABUZ -> OSGF`, `235.6 km`):** Streaming `1020 + 1084` lifted `est-stec` guard-validated FIX availability (on the corrected `/2,880` expected-epoch denominator) from `58.056% → 63.021%` (static) and `52.465% → 61.944%` (kinematic), cutting kinematic 3D RMS by **`-56.5%`** (`0.2518 m → 0.1096 m`) with `0` false-fix escapes.
3. **Galileo + GLONASS Cut Kinematic Error by `-83%` on `487.6 km` Baseline — With a Verified FIX-Availability Trade-Off (`2024 EKAK -> ABFC`):** After forensically isolating an upstream C buffer overflow in unmodified `RTKLIB v2.4.2-p13` (`src/rinex.c:730`, where RINEX 2.11 Galileo `L6` overwrote `obs->P[0]`) and applying non-destructive derived band-1/2/5 staging + `l1+l2+l5`, `est-stec` kinematic RTCM horizontal RMS improved from `0.3939 m` (`G`) → `0.0893 m` (`G+E`, `-77.3%`) → **`0.0671 m`** (`G+R+E`, `-83.0%`), and mean PDOP fell by `30.5%–32.2%`. However, full-vector LAMBDA without Partial Ambiguity Resolution (PAR) lowered `G+E`/`G+R+E` FIX availability (`4.06%–6.46%` vs `14.51%–22.19%` for `G`), demonstrating why modern PAR is needed in Phase 14F.
4. **Zero False-Fix Escapes & Corrected Expected-Epoch Denominator:** Across `24,750` guard-accepted FIX epochs over `56` full-day runs, `FalseFixGuard` recorded **`0` escapes** (RTCM guard FIX horizontal RMS `0.96–3.58 cm`) and consistently computed FIX availability against `expected_epochs = 2,880`.
5. **Loopback Real-Time Transport & `str2str` / `rtkrcv` Lifecycle Proven:** All full-24h loopback NTRIP streams delivered `100.0%` byte-exact (`p95 E2E 3.72–4.52 ms`), pinned `str2str` passed pull/push/outage-reconnect with zero orphans, and isolated `rtkrcv` verified live NTRIP+TCP ingestion while exposing `RTKLIB v2.4.2-p13`'s wall-clock `adjweek()` constraint on historical replay.

---

## 3. Key Limitations & Outstanding Blockers

- **Experimental Boundaries:** Controlled `127.0.0.1` loopback replay only (`WAN = NOT_MEASURED_LOOPBACK_ONLY`); no live Nigerian CORS access (`BLOCKED_EXTERNAL_ACCESS`); no physical commercial rover hardware (`BLOCKED_HARDWARE_ACCESS`).
- **Pinned `RTKLIB v2.4.2-p13` Constraints:** `MAXPRNGAL=30` (drops Galileo `E31, E33, E34, E36`), `src/rinex.c:730` RINEX 2.11 band-6/7/8 overflow, no PAR, no RTCM `1230` decoding, and `rtkrcv` CPU wall-clock `adjweek()`.
- **Archive Gaps:** `R06/R10/R23` are L1-only on 2024 `EKAK00NGA`; BeiDou is absent (`1124` declared only); `1230` biases are absent in RINEX 2.11; no verified `<50 km` RINEX 3.04 Nigerian multi-GNSS baseline is yet in the archive; standalone GLONASS RK4 DOP is unimplemented.
- **Security & Operational Blockers:** All `7` Phase 15 security findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain `OPEN`, blocking any non-loopback NTRIP deployment. `OPERATIONAL_APPROVED = FORBIDDEN`.

---

## 4. Next Steps (Awaiting Explicit Approval)

Phase 14F is **ready for software/archived-data scoping** (starting with an ADR to benchmark a modern RTKLIB branch with `MAXPRNGAL=36`, RTCM `1230`, and PAR alongside pinned `v2.4.2-p13`, plus acquiring a `<50 km` verified RINEX 3.04 Nigerian multi-GNSS archive), while **physical rover, live CORS, and non-loopback streaming remain blocked** pending hardware, external credentials, and Phase 15 security closure.
