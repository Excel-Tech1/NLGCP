# NLGCP Phase 14F — Architecture Decision Requirements (Secondary Modern RTKLIB Benchmark Engine)

**Document Status:** `PLANNED / NOT STARTED` *(ADR Requirements Specification Only — NO ADR Approved or Implemented)*  
**Relevant Baseline ADRs:** `ADR-002` (`rtklib-primary-realtime-core`), `ADR-003` (`pride-pppar-validation`), `ADR-009` (`immutable-raw-archive`), `ADR-011` (`fail-closed-integrity`)  
**Proposed Future ADR Slot:** `ADR-013` *(tentative next number after `ADR-012-hybrid-vrs-single-base.md`; requires formal drafting and approval before any Track A modern RTKLIB implementation)*  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Why a Formal ADR Is Mandatory

Per repository governance (`AGENTS.md`) and `docs/technical-baseline/v1.0/adr/ADR-002-rtklib-primary-realtime-core.md`, pinned **`RTKLIB v2.4.2-p13`** (`rnx2rtkp` SHA-256 `b4a96cd0…`, `convbin` SHA-256 `b575f81e…`, `str2str` SHA-256 `fe60cfeed9c5…`, and isolated Phase 14E `rtkrcv` SHA-256 `2b1f2e52a856…`) is the authoritative reproducibility engine across Phases 3–14E.

Phase 14E independently verified **four concrete scientific/tooling limitations** in unmodified `RTKLIB v2.4.2-p13`:
1. **`MAXPRNGAL = 30`:** Silently discards `4/23` active Galileo satellites (`E31, E33, E34, E36`) observed in the 2024 Nigerian archive (~`17–21%` Galileo satellite loss).
2. **RINEX 2.11 Band-6/7/8 Overflow (`src/rinex.c:730` + `src/rtklib.h:486-487`):** Writes Galileo `L6` into `obs->L[3]`, overflowing into `obs->P[0]` and corrupting GPS/Galileo `L1` pseudoranges unless worked around via derived band-1/2/5 staging (`*_noband678.24O`) and `l1+l2+l5`.
3. **Absence of Partial Ambiguity Resolution (PAR):** Full-vector LAMBDA on the `487.636 km` `2024 EKAK -> ABFC` baseline caused `G+E` and `G+R+E` FIX availability to drop (`4.06%–6.46%`) compared with `G`-only (`14.51%–22.19%`), even though multi-GNSS cut kinematic horizontal RMS by `77.3%–83.0%` (`0.3939 m -> 0.0893 m / 0.0671 m`).
4. **No RTCM `1230` Decoding & Historical `rtkrcv` `adjweek()` Constraint:** `v2.4.2-p13` cannot empirically decode RTCM `1230` (GLONASS code-phase biases), and `rtkrcv` stamps live incoming RTCM epochs relative to the host CPU wall clock via `adjweek()`.

Introducing a newer RTKLIB branch (e.g., `RTKLIB demo5` or `RTKLIB v2.4.3-b34`) directly in place of `v2.4.2-p13` would **silently change the geodetic solver baseline** in violation of `AGENTS.md`. Therefore, a formal **Architecture Decision Record** must be authored, peer/supervisor-reviewed, and approved **before** installing, building, or running any modern RTKLIB binary for Phase 14F.

> **Explicit Governance Statement:** This document specifies the **requirements** for that future ADR. **No ADR has been approved, no modern RTKLIB binary has been installed or built, and no modern RTKLIB benchmarking has been executed.**

---

## 2. Mandatory Technical Requirements for the Proposed ADR

The future ADR (proposed `ADR-013`) must explicitly address and bind all eight requirements below:

### R1. Parallel Dual-Engine Architecture (Non-Replacement Invariant)
- Pinned **`RTKLIB v2.4.2-p13`** MUST remain installed, untouched, and executable as the **Authoritative Historical Baseline Engine** (`engine_id = "rtklib_2.4.2_p13"`).
- Any modern RTKLIB branch MUST be registered strictly as a **Secondary Parallel Benchmark Engine** (e.g., `engine_id = "rtklib_demo5_<tag>"` or `"rtklib_2.4.3_b34"`), installed in an isolated directory outside system default `PATH` overrides, and invoked only via explicit configuration flag.
- Every Phase 14F Track A comparison study MUST run **both** engines on identical raw inputs (except where `v2.4.2-p13` requires documented band-6/7/8 staging) and report side-by-side deltas.

### R2. Candidate Engine Selection & Justification
- The ADR must compare candidate upstream branches on objective engineering and scientific criteria:
  - **Candidate A (`rtklibexplorer / RTKLIB demo5`):** Widely used in low-cost and research multi-GNSS RTK, supports `MAXPRNGAL=36`, PAR (`pos2-arminamb`, `pos2-armaxiter`, `pos2-aroutcnt`, elevation-mask subsetting), RTCM `1230`, native RINEX 3.04, and improved cycle-slip/GLONASS AR handling.
  - **Candidate B (`tomojitakasu / RTKLIB v2.4.3-b34`):** Official Takasu upstream lineage with `MAXPRNGAL=36`, RTCM `1230`, and RINEX 3.04 support, with fewer heuristic divergences from `v2.4.2-p13`.
- The ADR must select **one** pinned commit SHA / release tag (or explicitly authorise a three-way benchmark), document known solver algorithm differences (e.g., Kalman filter tuning, ratio test, PAR subsetting), and record license compliance (BSD-2-Clause).

### R3. `MAXPRNGAL = 36` & Multi-GNSS Constellation Support
- Verify compile-time constants (`MAXPRNGAL >= 36`, `MAXPRNCMP` / BeiDou PRN bounds, `NFREQ`, `NEXOBS`) and verify that `convbin` and `rnx2rtkp` preserve `E31, E33, E34, E36` (and BeiDou `C01–C62` if present in RINEX 3.04 archives) without silent PRN truncation.
- Require explicit satellite-inventory audit logs comparing input RINEX PRNs, encoded RTCM MSM PRNs, decoded `convbin` PRNs, and solver-used PRNs.

### R4. RTCM `1230` (GLONASS Code-Phase Biases) & GLONASS Ambiguity Resolution
- Preserve the Phase 14E fail-closed rule (`ADR-011`): RTCM `1230` MUST remain **omitted** unless authentic receiver-calibrated bias values (e.g., RINEX 3.04 `GLONASS COD/PHS/BIS` header records or calibrated receiver streams) are present.
- Require explicit separation of GLONASS AR modes (`pos2-gloarmode = off`, `autocal`, `fix-and-hold` if supported) as distinct experimental factors — never silently enabling GLONASS AR on uncalibrated heterogeneous receiver pairs.

### R5. Partial Ambiguity Resolution (PAR) & Blind `FalseFixGuard` Safety Coupling
- Specify exact PAR configuration parameters (`pos2-arminamb`, minimum satellite count, elevation mask, ratio threshold, hold/continuous/fix-and-hold policy) before any experiment runs.
- Mandate that **every** PAR-enabled run passes through the identical blind **`FalseFixGuard`** (`max_ratio`, continuity/consistency checks, and expected-epoch denominator `guard_accepted_FIX_epochs / expected_epochs × 100`) so that any gain in FIX availability is audited against false-fix escape rate (`target = 0 escapes`).
- Prohibit tuning PAR or `FalseFixGuard` thresholds using ground-truth coordinate residuals (strictly blind guard rule preserved from Phase 14D/14E).

### R6. RINEX 2.11 (`rinex.c:730`) & RINEX 3.04 Compatibility
- Verify via automated regression tests that the selected modern engine parses:
  1. Unmodified `2024 EKAK00NGA` / `ABFC00NGA` RINEX 2.11 files (including Galileo `L6`) **without** `obs->L[3] -> obs->P[0]` corruption and without requiring derived `*_noband678` stripping.
  2. Native **RINEX 3.04** multi-GNSS observation and navigation files (including `GLONASS SLOT / FRQ #`, `GLONASS COD/PHS/BIS`, and `SYS / # / OBS TYPES`).
  3. Phase 14E-generated RTCM 3.2 streams (`1006`, `1020`, `1074`, `1084`, `1094`, plus `1124`/`1230` when applicable) via both `convbin` and `rtkrcv`.

### R7. Version Pinning, Build Provenance & Reproducibility
- Source repository URL, exact Git commit SHA / release tarball SHA-256, compiler version, compile flags (`-DNEXOBS=...`, `-DENAQZS`, etc.), and resulting binary SHA-256 hashes (`rnx2rtkp`, `convbin`, `str2str`, `rtkrcv`) MUST be recorded in the ADR and persisted inside every validation summary JSON under an explicit `engine_provenance` block.
- Every `.pos` and `.conf` output MUST record `engine_id`, `binary_sha256`, and `reused_from_prior_run` (`bool`) alongside true execution duration (`source_wall_s`), preventing the Phase 14E `--resume-run-dir` `wall_s=0.0` reporting ambiguity.
- Raw archive files under `${NLGCP_DATA_ROOT}` MUST remain read-only and SHA-256 verified (`ADR-009`).

### R8. Backward Compatibility & Regression Protection
- Existing Phase 14D (`2024 EKAK -> PHRI`) and Phase 14E (`56` runs) regression tests against pinned `RTKLIB v2.4.2-p13` MUST continue to pass with bit-exact / 5-decimal parity (`2.52 mm` static / `5.31 mm` kinematic `est-stec` H diff RMS).
- The `apps/api` control-plane schema (`GET /api/v1/validation/...`) must never expose host filesystem paths or credentials and must identify `engine_id` explicitly if future Phase 14F endpoints are added.

---

## 3. Decision Acceptance Criteria (Gate 1 Checklist)

The future ADR is eligible for approval only when:
1. All eight requirements (`R1`–`R8`) are specified without conflict with `ADR-001` through `ADR-012`.
2. Parallel execution against pinned `v2.4.2-p13` is guaranteed (no silent baseline replacement).
3. Compiler/build reproducibility and SHA-256 provenance schema are defined.
4. Explicit written sign-off is granted by the research lead / supervisor prior to implementation.
