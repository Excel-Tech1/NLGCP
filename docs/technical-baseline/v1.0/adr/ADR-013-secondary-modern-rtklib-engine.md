# ADR-013-secondary-modern-rtklib-engine - Secondary modern RTKLIB benchmark engine in parallel with pinned v2.4.2-p13

**Status:** Accepted (2026-12-23, owner-directed "go ahead" after recommendation;
owner approval to proceed recorded 2026-12-22 — see Approval record below. **R2 pin
recorded 2026-12-23** (demo5 b34k, see R2 pin amendment below). See Acceptance
record at end. Gate 1 satisfied 2026-12-23; Track A evaluation authorised under
protocol v1 + R5 blind guard. Gates 2/3/4/5 unchanged)
**Date:** 2026-12-22
**Supersedes:** nothing. **Amends execution of:** ADR-002 (pinned-engine baseline).
**Requirements source:** `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_architecture_decision_requirements.md` (R1–R8).

## Context
Pinned RTKLIB v2.4.2-p13 (`rnx2rtkp` SHA-256 `b4a96cd0…`, `convbin` `b575f81e…`,
`str2str` `fe60cfeed9c5…`, isolated `rtkrcv` `2b1f2e52a856…`) is the authoritative
reproducibility engine for Phases 3–14E. Phase 14E verified four limitations in it:
(1) `MAXPRNGAL=30` silently drops Galileo E31/E33/E34/E36 in 2024 archives;
(2) RINEX 2.11 Galileo band-6/7/8 writes corrupt `obs->P[0]` (`src/rinex.c:730`),
worked around by derived band-stripped staging; (3) no PAR, so full-vector LAMBDA
FIX availability fell to 4.06–6.46% at 487.6 km despite multi-GNSS RMS gains;
(4) no RTCM 1230 decoding and `rtkrcv` `adjweek()` wall-clock stamping.
Replacing the pinned engine silently would violate ADR-002 and AGENTS.md.

## Decision (proposed)
Authorise **one** secondary modern RTKLIB engine as a parallel benchmark only,
binding R1–R8:

- **R1 Parallel invariant.** `rtklib_2.4.2_p13` remains installed, untouched and
  authoritative. The secondary engine gets its own `engine_id`, isolated install
  directory (never shadowing PATH defaults), and is invoked only by explicit flag.
  Every Track A comparison runs both engines on identical inputs and reports deltas.
- **R2 Candidate selection.** Candidates are rtklibexplorer `demo5` and Takasu
  `v2.4.3-b34`, compared on MAXPRNGAL/PAR/RINEX support, solver-diff audit (Kalman
  tuning, ratio test, PAR subsetting), and BSD-2-Clause compliance. **Open item:**
  the selected pinned commit/tag must be recorded in an ADR-013 amendment after
  both candidates are build- and provenance-verified; no pin is selected in this
  draft, and no modern binary has been built under this ADR yet.
- **R3 `MAXPRNGAL>=36`.** Verified compile-time (`MAXPRNGAL/MAXPRNCMP/NFREQ/NEXOBS`)
  with a satellite-inventory audit RINEX → RTCM → convbin → solver proving
  E31/E33/E34/E36 (and BeiDou PRNs if present) survive end-to-end.
- **R4 RTCM 1230 fail-closed.** `1230` stays omitted unless authentic calibrated
  `GLONASS COD/PHS/BIS` exists (ADR-011). `pos2-gloarmode` levels are separate
  experimental factors, never silently enabled.
- **R5 PAR + guard coupling.** PAR parameters are frozen before evaluation runs
  (protocol v1 records the exact `.conf` hashes; engine defaults verbatim, no
  post-hoc tuning). Every PAR run passes the identical blind `FalseFixGuard`
  with the expected-epoch denominator; target 0 false-fix escapes.
- **R6 Format compatibility.** Regression-proven parsing of unmodified RINEX 2.11
  (incl. Galileo L6, no band-stripping workaround), native RINEX 3.04, and
  Phase 14E RTCM 3.2 (1006/1020/1074/1084/1094, +1124/1230 when authentic) via
  both `convbin`-equivalent conversion and `rtkrcv`-equivalent streaming.
- **R7 Pinning/provenance.** Source URL, commit SHA, tarball SHA-256, compiler +
  flags, and binary SHA-256s recorded here/in amendment and in every summary's
  `engine_provenance`; `engine_id`, `binary_sha256`, `reused_from_prior_run`,
  `source_wall_s` persisted per run. Raw archives stay read-only (ADR-009).
- **R8 Backward compatibility.** Phase 14D/14E v2.4.2-p13 regressions must keep
  5-decimal parity (2.52 mm static / 5.31 mm kinematic). Any future API exposure
  names `engine_id` and leaks no paths/credentials.

## Rationale
The four Phase 14E limitations are tooling artefacts, not Nigerian-data properties.
A parallel, provenance-pinned benchmark can quantify their impact (satellite
recovery, PAR availability at 487.6 km, native RINEX 2.11/3.04) without disturbing
the archived evidence chain that ADR-002/ADR-009 protect.

## Consequences
- Implementations and tests shall conform once Accepted; until then this ADR
  authorises nothing executable (Gate 1 sign-off + R2 pin amendment required).
- A future reversal/promotion of the secondary engine requires a superseding ADR
  with migration and validation impact.
- Scientific results produced under v2.4.2-p13 remain reproducible through the
  pinned versions/configuration (ADR-002 invariant preserved).
- Gate 2 remains unmet (no `<50 km` Nigerian RINEX 3.04 archive exists in the
  data root as of 2026-12-22; shortest verified baseline is 105.6 km), so RQ-A2
  stays blocked regardless of this ADR.

## Approval record (2026-12-22)

Project owner approval to proceed on both tracks proposed 2026-12-22
(ADR-013 drafting/benchmark preparation, and the multi-day evidence plan in
`phase14f_multiday_preregistration_v1.md`) was given in session on 2026-12-22.
Scope of this approval: Gate 1 prerequisite 4 (written authorisation to proceed
with Track A preparation). It does **not** waive the R2 pin amendment, R5
pre-registered PAR parameters, or Gate 2/3/4/5. `OPERATIONAL_APPROVED` remains
`FORBIDDEN`; all work remains loopback/archived-scope.

## R2 candidate verification note (2026-12-22, upstream sources checked)

- **Takasu `v2.4.3-b34`**: tag `v2.4.3-b34`, commit
  `180043ee24b6d2b168f98b64be15f69d50046b1a` (2020-12-29). RTKLIB support page
  confirms b34 supports Galileo E01–E36 (fixing the `MAXPRNGAL=30` limitation,
  known-problem No. 141) and BeiDou C01–C63 (No. 145).
- **rtklibexplorer `demo5`**: last synced to the b34 branch (2021-11-09) with
  additional ambiguity-resolution enhancements, including PAR retry/subset
  handling (`manage_amb_LAMBDA` partial-fix attempts) and extra AR options
  (`pos2-arfilter`, `pos2-arthres1` use, `pos2-minfixsat`, `pos2-minholdsats`
  per the demo5 manual). Exact PAR option names/values **must** be recorded
  verbatim from the selected candidate's source (`options.c`) at pin time —
  this note does not assert option names from secondary summaries.
- **Recommendation (for the R2 amendment):** build *both* candidates in
  isolation, complete the R3/R6/R7 provenance checks, then pin **one** as the
  Track A secondary engine (`engine_id` recorded) before any evaluation run.
  No modern binary has been installed or built under this ADR as of this note.

## R2 pin amendment (2026-12-23) — secondary engine pinned

Both candidates were built in isolated directories outside the repository
(`/home/excellence/rtklib-candidates/`; pinned `v2.4.2-p13` untouched):

- **Candidate A (Takasu b34):** Ubuntu noble source package
  `rtklib_2.4.3.b34+dfsg.orig.tar.xz` (31,659,136 B, SHA-256
  `81ad284e…1895a` — verified equal to the signed `.dsc`
  `rtklib_2.4.3.b34+dfsg-1build2.dsc` Checksums-Sha256). Source confirms
  `VER_RTKLIB "2.4.3"`, `PATCH_LEVEL "b34"`, `MAXPRNGAL 36`. Built with gcc
  13.3.0 via `app/consapp/*/gcc` makefiles (iers.a built first; rnx2rtkp
  additionally with `-fcommon`): `rnx2rtkp 59e66ad9…`, `convbin 246905da…`,
  `str2str 146b0eb7…`, `rtkrcv 6be51db6…` (SHA-256 prefixes).
- **Candidate B (demo5 b34k):** GitHub tarball/clone transfers stalled from
  this host; source files were fetched individually at pinned tag `b34k`
  (commit `55a0f2c742a605a3d27a90b17556b2cfdf98ad50`) via the jsDelivr CDN
  with complete-transfer verification (truncated first-pass downloads were
  discarded and refetched). Assembled subset (117 source files under
  `src/`, `lib/`, `app/consapp/`) manifest SHA-256
  `8f6ccb6e0c72c68783036815e71d666c23d9a0528c2d5809cb22a5de1ec850eb`
  (sorted `sha256  path` list). Source confirms `VER_RTKLIB "demo5"`,
  `MAXPRNGAL 36`. Built with gcc 13.3.0 via the demo5 `app/consapp/*/gcc`
  makefiles (defaults verbatim, incl. `NFREQ=3` for rnx2rtkp; iers.a first):
  `rnx2rtkp 30d03761…`, `convbin 61ed3046…`, `str2str 13a9f44a…`,
  `rtkrcv 7552a2c7…`. Note: demo5 `src/rcv/` contains no `ss2.c` (driver
  removed upstream; current demo5 makefiles do not reference it) and adds
  `src/trace.c` plus comnav/swiftnav/tersus/unicore drivers.

**Compatibility smoke (both, same inputs/config family):** 2024 EKAK→PHRI
static GPS-only Phase 3 run (2,880 matched epochs). b34 reproduces the
archived p13 solution to <0.1 mm max (config translation required:
`pos1-frequency=l1+l2` → `l1+2` per b34 FRQOPT). demo5 (original conf
values) runs clean but drifts RMS 0.200 m / max 1.117 m from p13 — its
ambiguity/filter tuning differs materially; this drift is precisely what
R1 dual-engine reporting and R5 blind-guard coupling must quantify.

**Decision:** pin **demo5 b34k** as the Track A secondary engine
(`engine_id = "rtklib_demo5_b34k"`), because the ADR's purpose is PAR
evaluation and demo5 carries the enhanced PAR subset/retry implementation;
b34 remains the documented fallback candidate (near-identical baseline,
MAXPRNGAL=36) if demo5 drift proves unacceptable under the guard. PAR
parameters remain frozen per protocol v1 (candidate defaults verbatim,
recorded in `.conf` before evaluation; option names per demo5 `options.c`,
e.g. its FRQOPT is `l1+l2` style). No evaluation run has been executed under
this pin yet; Gate 2/3/4/5 statuses unchanged.

## Acceptance record (2026-12-23) — ACCEPTED, Gate 1 satisfied

The owner directed acceptance ("go ahead") following the same-day ADR-014
pattern (accept + execute the gated evidence). Basis recorded at acceptance:

- **R2 pin:** demo5 b34k (`engine_id=rtklib_demo5_b34k`), commit
  `55a0f2c742a605a3d27a90b17556b2cfdf98ad50`, subset manifest SHA-256
  `8f6ccb6e…`; binaries `rnx2rtkp 30d03761…` (re-verified on disk at
  acceptance), `convbin 61ed3046…`, `str2str 13a9f44a…`, `rtkrcv
  7552a2c7…`; b34 documented fallback. Both candidates built isolated;
  pinned p13 untouched.
- **Smokes:** b34 reproduces archived p13 to <0.1 mm (GPS static);
  demo5 runs clean with RMS drift 0.200 m from p13 (tuning difference RQ-A1
  must quantify under the blind guard — drift is a finding to measure, not
  a disqualifier recorded here).
- **Truth gate (multiday preregistration §3) satisfied 2026-12-23:** WUM
  products 120/120 gzip-clean; PRIDE PPP-AR 3.2.8 batch accepted with
  106 usable station-days (6 stations; repeatability std 1.9–9.3 mm);
  BKFP (all days) and UNEC (all days) excluded fail-closed with reasons
  recorded in the preregistration acceptance record before any positioning
  run. ROTI pre-positioning prep computed for all 24 days (pooled disturbed
  share 0.14%–37.5% by day) with the existing Phase 14E machinery.
- **Authorisation:** owner "go ahead" 2026-12-23 accepts this ADR and
  authorises Track A execution under protocol v1 (locked configs, blind
  FalseFixGuard, stop rule on any escape). Execution is isolated to derived
  run directories under the data root; raw archives read-only;
  `OPERATIONAL_APPROVED = FORBIDDEN` unchanged. Gate 2 (`<50 km`) remains
  NOT MET (RQ-A2 blocked); Gates 3/4/5 unchanged.

Track A execution scope and any deviations are recorded in
`CURRENT_WORK.md` and the multiday preregistration deviation log.
