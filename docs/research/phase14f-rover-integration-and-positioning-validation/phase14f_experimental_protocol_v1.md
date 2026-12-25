# NLGCP Phase 14F — Experimental Protocol v1 (pre-registered)

**Document Status:** `PRE-REGISTERED DRAFT v1 (2026-12-22)` — finalises
`phase14f_experimental_protocol_draft.md` for Gate 1 review. **No experiment may
run until Gate 1 sign-off** (ADR-013 Accepted + recorded R2 pin + written
authorisation for an isolated Phase 14F branch). Track B remains BLOCKED
(Gates 3+4); RQ-A2 remains blocked by Gate 2 (no `<50 km` Nigerian RINEX 3.04
archive in the data root as of 2026-12-22 — shortest verified baseline 105.6 km).
**Operational Approval:** `OPERATIONAL_APPROVED = FORBIDDEN`

## 1. Locked configuration (pre-registration)

These values are frozen before any evaluation run. Changing any of them after
seeing evaluation results invalidates the pre-registration and must be reported
as a protocol deviation.

| Item | Locked value |
|---|---|
| Baseline engine | RTKLIB v2.4.2-p13, pinned hashes per ADR-013 (`engine_id=rtklib_2.4.2_p13`) |
| Secondary engine | Per ADR-013 R2 amendment (pin recorded before first run; engine defaults verbatim, `.conf` SHA-256 recorded in run manifest) |
| FalseFixGuard | `FalseFixGuardConfig(min_ratio=5.0, min_persistence_epochs=5)`, all other fields at Phase 14D/E defaults; injected ROTI/PDOP as in Phase 14E — **strictly blind, no truth-tuned thresholds** |
| Strategies | `standard_brdc_saas` and `long_baseline_est_stec` (`pos2-slipthres=0.0500 m` retained per Phase 14D audit), both engines |
| PAR arm | Modern engine only; PAR parameters = candidate engine defaults recorded verbatim in `.conf` **before** evaluation; no parameter sweeps against truth |
| GLONASS AR | `gloarmode=off` default arm; `autocal` only as a separate labelled factor when authentic 1230 biases exist (Gate 2) — otherwise omitted fail-closed |
| Epoch grid | Full 24 h sessions, 2,880 expected epochs at 30 s; FIX availability denominator = expected epochs, always |

## 2. Research questions (unchanged from draft)

- **RQ-A1:** modern engine (MAXPRNGAL=36 + PAR) vs v2.4.2-p13 on the verified
  105.6 / 235.6 / 487.6 km baselines — H/V/3D RMS, expected-epoch FIX %, escapes.
  Hypotheses H-A1a/H-A1b as in the draft protocol §2.
- **RQ-A2:** short-baseline `<50 km` + authentic 1230/1124 — **blocked by Gate 2**.
- **RQ-A3:** empirical ROTI/PDOP guard triggering on disturbed archived epochs
  (Phase 14E observed 0 empirical triggers in 56 runs) — controlled epoch
  selection by ROTI/PDOP regime only, guard still blind.
- **RQ-B1/B2 (Track B):** BLOCKED (Gates 3+4) — unchanged, not executed.

## 3. Mandatory metrics and provenance

Per run: H/V/3D RMS + p95 + max (all-epoch, raw-Q1, guard-accepted strata);
Direct-vs-RTCM and p13-vs-modern matched-epoch delta RMS; raw/guard-accepted/
guard-rejected FIX counts summed programmatically; false-fix escapes
(post-hoc truth audit only, `H>0.25 m` or `3D>0.40 m`); per-gate rejection
histogram incl. `roti_gate`/`pdop_gate`; TTFF (raw Q1 and guard-validated
first-fix epoch reported separately); satellite PRN survival table
(RINEX → RTCM → convbin → solver, explicitly E31/E33/E34/E36); CRC pass rate.

Provenance per run (immutable run directory): input SHA-256 manifest,
`engine_provenance` block, exact `.conf` files + hashes, raw `.rtcm3` captures
(short/medium/str2str sessions persisted), `.pos` outputs, JSON summary with
`reused_from_prior_run`, `source_wall_s`, `fresh_run_wall_s`, Git commit SHA.
Timing benchmarks require fresh uncached runs.

Scoring uses the WS7 field scorer (`nlgcp_correction_service.field_scoring`,
dry-run-verified against Phase 14D on 2026-12-22: exact reproduction of
recorded H RMS / guard counts) or the Phase 14D evaluator it wraps — identical
code path for archived and field data.

## 4. Statistics and validity controls

Block bootstrap (15–30 min blocks, fixed seed recorded in run manifest) for
RMS/FIX-% intervals — no i.i.d. standard errors on autocorrelated epochs.
Paired matched-epoch deltas only. Stratify by local time (day vs
19:00–02:00 LT plasma-bubble window), ROTI regime, PDOP quartile.
Stop rule: any guard escape in any arm halts that arm; results reported with
the escape preserved, never filtered.

## 5. Gate status at registration

| Gate | Status |
|---|---|
| Gate 1 (ADR-013 + protocol + authorisation) | **SATISFIED 2026-12-23** (amendment note): ADR-013 Accepted (owner-directed), R2 pin recorded (demo5 b34k), Track A execution authorised ("go ahead" 2026-12-23) under this protocol's guards; execution isolated to derived data-root run directories. Original row at registration read Proposed/pending. |
| Gate 2 (`<50 km` RINEX 3.04 dataset) | **NOT MET** (re-verified 2026-12-22: only 2011/2024 RINEX 2.11 archives; min baseline 105.6 km) |
| Gate 3 (security) | Still blocked for non-loopback (SEC-01/02/06/10 OPEN; 9/14 RESOLVED_VERIFIED after sprint S2); Track A loopback unaffected |
| Gate 4 (hardware/external) | BLOCKED — Track B only |
| Gate 5 (operational) | FORBIDDEN |
