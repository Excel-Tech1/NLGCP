# ADR-014-rtklib-container-provenance - RTKLIB-in-container provenance model

**Status:** Accepted (2026-12-23, owner-directed; see Acceptance record below)
**Date:** 2026-12-22
**Related:** ADR-002 (pinned RTKLIB core), ADR-009 (immutable raw archive),
ADR-011 (fail-closed integrity), ADR-013 (secondary engine, Proposed)

## Context
The API container deliberately ships no RTKLIB binary: the supervised runtime
reports processing `NOT_ATTACHED`/`DEGRADED` in-container and processing runs
host-side where the pinned binaries live (WS3, `PHASE_03_BACKEND_INTEGRATION.md` §7).
Sprint S5 assessed closing this gap. The blocker is provenance, not packaging:
`rtklib_tool_provenance()` (`research/rover_benchmark/src/nlgcp_rover_benchmark/rtklib_pipeline.py`)
**raises on any SHA-256 mismatch** against the host-recorded pins
(`rnx2rtkp b4a96cd0…`, `convbin b575f81e…`). A binary rebuilt inside a Debian
slim image (different gcc/libc) will not reproduce those hashes, so a naive
builder stage would make processing attach and then fail closed at run time —
worse than the current honest DEGRADED. Copying host binaries into the image
would couple the image to host arch/glibc and break source reproducibility.

## Decision (proposed)
Keep processing host-only until this ADR is Accepted. The proposed model, when
Accepted, replaces binary-hash equality for *container* runs with
source-pinned build provenance:

1. Builder stage clones `tomojitakasu/RTKLIB` at the ADR-002 commit
   (`71db0ffa0d9735697c6adfd06fdf766d0e5ce807`, tag v2.4.2-p13) — commit is the pin.
2. Build flags/compiler recorded; resulting binary SHA-256 recorded in the image
   (label + provenance endpoint), **not** required to equal the host pins.
3. Host runs keep the existing hash-equality check unchanged (archived evidence
   chain untouched); container runs are labelled `engine_id=rtklib_2.4.2_p13_container`
   with their own recorded hashes in every run manifest.
4. Acceptance requires a container-vs-host parity run on a Phase 14D dataset
   reproducing the recorded metrics at 5-decimal parity before the container
   path may be described as equivalent.

## Rationale
Binary-hash equality proves "same executable as the archived runs", which is the
right property on the host and an impossible property across build environments.
Source-commit pinning + recorded build provenance + an explicit parity run
preserves the reproducibility intent (ADR-002) without pretending bit-identical
binaries across toolchains.

## Consequences
- Until Accepted: no RTKLIB in the API image; in-container processing stays
  honestly DEGRADED (current behaviour, unchanged by sprint S5).
- If Accepted later: `rtklib_tool_provenance` gains a container mode; host pins
  and all archived summaries remain valid and unchanged.
- A reversal requires a superseding ADR with migration/validation impact.

## Addendum 2026-12-23 — CRX2RNX source pin (owner-directed todo)

CRX2RNX 4.2.0 is now built in the same builder stage from the upstream GSI
source tarball `RNXCMP_4.2.0_src.tar.gz` (SHA-256
`9a452d2908a27c5b3152cc424e048847221c065e97f6b1f1a585c7b0c34fbace`,
`https://terras.gsi.go.jp/ja/crx2rnx/RNXCMP_4.2.0_src.tar.gz`), pinned by
tarball hash in `apps/api/Dockerfile` (`RNXCMP_TARBALL_SHA256`); only
`source/crx2rnx.c` is compiled (`gcc -O2 … -lm`). Licence: GSI website terms
in the tarball's `LICENSE.txt` permit use/modification/redistribution with
citation (Hatanaka 2008). Host-built binary output was verified
byte-identical to the host-recorded CRX2RNX 4.2.0 (`450dc590…`) on a real
2024 Hatanaka file (2026-12-23). Resulting container binary SHA-256 is
recorded in `/app/rtklib-binaries.sha256` in the image. This addendum does
not change the ADR status at that time: the container-provenance model above
remained **Proposed** pending owner acceptance, even though the worktree
Dockerfile already implemented it (sprint S5) — flagged in `CURRENT_WORK.md`.

## Acceptance record 2026-12-23 — ACCEPTED (owner-directed)

The owner directed acceptance after a recommendation to accept the
provenance model while retaining the parity gate (Decision point 4). The
gate was then executed before the status was changed:

**Parity run (Phase 14D Evaluation B, Direct arm).** Dataset
2024-01-26 EKAK00NGA → PHRI00NGA (105.553 km, IGS20), strategy
`long_baseline_est_stec` (arthres 5.0, elevation mask 15°), static **and**
kinematic, full day (2,880 epochs each). Identical staged inputs for both
binaries (EKAK `.24O` SHA-256 `57e1917a…`, PHRI `.24O` `a2bae005…`, BRDC
nav `0adad245…`; host CRX2RNX staging) and byte-identical rendered config
(same config SHA-256 in both arms). Binaries: host pin `rnx2rtkp`
`b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` vs
in-container source-pinned rebuild `6609020b…` (image
`nlgcp-api:crx2rnx-check`, `/app/rtklib-binaries.sha256`, commit
`71db0ffa…`).

**Result — exceeds the 5-decimal parity criterion.** Container-vs-host
epoch differences: RMS 0.0 m and max 0.0 m in E/N/U/H/3D (2,880/2,880
matched epochs, both modes). Solution data lines are byte-identical; the
only file difference is the `% inp file` header path (`/work/…` in-container
vs host path). All metrics equal the archived Phase 14D summary at printed
precision: static horizontal RMS 0.02590 m, guard-validated FIX 1,062
(FIX horiz RMS 0.00923 m, 0 escapes); kinematic horizontal RMS 0.08327 m,
guard FIX 888 (0.0139 m, 0 escapes). Runtime scratch evidence:
`/tmp/opencode/parity/parity_summary.json` + run logs (2026-12-23); the
numbers above are the durable record.

**Labelling (Decision point 3) implemented with acceptance:**
`rtklib_engine_id()` (research/single_base_rtk `rtklib.py`) labels manifests
`rtklib_2.4.2_p13_pinned` (host pin), `rtklib_2.4.2_p13_container`
(source-pinned rebuild under `NLGCP_RTKLIB_CONTAINER_PROVENANCE=1`), or
`rtklib_2.4.2_p13_unverified`; recorded as `engine_id` in every
`rtklib_baseline` manifest block (gnss_processing), with unit tests.

**Scope and limits.** Equivalence is demonstrated for this source pin,
build flags (`gcc` stock makefiles in the pinned slim image) and dataset
arm. A toolchain/base-image change requires a parity re-run before
equivalence may be claimed for the new build. Host hash-equality and all
archived Phase 1–14 records are unchanged and remain valid. The
"keep processing host-only until Accepted" line in Decision is superseded
by this record; the container path is now the accepted model, with
in-container processing ATTACHED in the supervised runtime (verified
2026-12-23 container E2E, incl. 2024-dataset processing via in-image
CRX2RNX).
