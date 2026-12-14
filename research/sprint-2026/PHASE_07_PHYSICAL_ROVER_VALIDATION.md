# Phase 07 — Physical Rover Validation (Workstream 7)

**Date:** 2026-12-14 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed)
**Predecessor:** `PHASE_06_DISTRIBUTION_AND_SECURITY.md` · **Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`

**Exit verdict: WORKSTREAM 7 BLOCKED — readiness package complete, field validation NOT performed.** No physical receiver, surveyed control point, or field campaign was available to this programme. This report records the evidence of absence, the prepared hardware/control/experiment package (`runbooks/PHYSICAL_ROVER_VALIDATION.md`), and the precise unblock conditions. Criteria requiring field evidence are marked **NOT MET** — nothing here claims otherwise.

---

## 1. Sequence

Inspect (existing rover evidence, Phase 14F gates, catalogue station equipment, repository/data-root search for any receiver logs) → Prepare (runbook: inventory, control procedure, experiment matrix, evidence layout, pre-flight) → Verify absence (searches below) → Document (this report + runbook). No field activity was attempted; no hardware was simulated as field evidence.

## 2. Evidence that no physical validation exists today

| Check | Result |
|---|---|
| Repository search for rover/receiver logs | **None found.** All rover evidence is RTKLIB software-rover output (`.pos` from `rnx2rtkp`/`rtkrcv`) scored against PRIDE truth (Phase 14D/E, B-02/B-03, Fixed-VRS sprint). |
| Project status | Phase 16 — Field Validation: **Not Started** (`PROJECT_STATUS.md`). Phase 14F (Rover Integration & Positioning Validation): `PLANNED / NOT STARTED` with dual-track gates. |
| Runtime status payloads | `BLOCKED_HARDWARE_ACCESS` in API/rover endpoints (verified code paths, WS2–WS6). |
| Station equipment records | Catalogues list CORS *station* receivers/antennas (e.g. Septentrio PolarX5-class, TRM59800/SEPCHOKE antennas) — these document fixed station kit at third-party sites, not available rover hardware, and imply no access permission. |
| Surveyed control points for field occupations | None established for rover campaigns. Verified station coordinates exist (B-04/IGS20) and *can* serve as control sources under the runbook procedure — but no occupation has been performed. |
| Data root field-validation directory | Does not exist (no campaign artefacts). |

Software-rover results (Phase 14D: mm-level RTCM-vs-direct parity; Phase 14E: 56 runs, 0 false-fix escapes; Fixed-VRS genuine FIX windows) remain valid **at their archived-data scope** and are the reason a field campaign is worth doing — they are not field validation and WS7 does not present them as such (Master Prompt §10/§12 evidence classes: currently *Archived-data validated* + *Loopback validated*; *Field validated* remains unclaimed).

## 3. Readiness package (delivered)

`runbooks/PHYSICAL_ROVER_VALIDATION.md` specifies:

- **Hardware inventory** with functional requirements tied to the actual WS3–WS6 streams (multi-frequency, RTCM 3.2 MSM 1005/1006+1020+1074/1084/1094, NTRIP v2 client, raw logging, documented antenna/ARP) for rover, base/reference side, power/comms, and survey kit — including serial/firmware recording and the warning that catalogue station kit is not rover stock.
- **Independent control:** ≥2 surveyed points per area from verified catalogues (with ARP-transfer procedure) or new PRIDE PPP-AR static occupations; full provenance fields (frame, epoch, method, ARP, height procedure, uncertainty); prohibition on self-referential truth.
- **Experiment matrix:** short (1–5 km) / medium (10–50 km) / long (50–150 km+) baselines × static/kinematic × repeats incl. post-sunset window; metrics H/V error, FIX availability, TTFF, correction age, PDOP, continuity, reconnection, multipath notes — with the scorer to be written and dry-run on Phase 14D/E files *before* travelling.
- **Evidence layout** under `${NLGCP_DATA_ROOT}/processed/field-validation/<run-id>/` (control/rover/corrections/base/scoring/manifest, sha256-hashed, raw preserved, failures preserved).
- **Pre-flight checklist** incl. lab decode test against WS6 caster (which also closes the recorded WS6 Go-TLS interop gap if the procured receiver becomes the tester), credential issuance via hashed store, abort criteria.

## 4. Unblock conditions (all required to execute WS7 fieldwork)

1. Physical rover receiver + geodetic antenna + survey kit procured/borrowed with documented inventory (§3 runbook).
2. Surveyed control established or verified-station access permitted in writing, with occupation procedure.
3. Reference side decided: physical base at control **or** WS5 archived replay driven through the WS6 caster (labelled as such in results — replay-driven field occupations shows receiver interop + field multipath/environment effects, but not live-service performance).
4. Scorer implemented + dry-run verified on archived `.pos` evidence.
5. Field window scheduled with operators, power/comms, and abort criteria.

## 5. Exit-criteria evaluation

| Criterion (Master Prompt §10) | Met |
|---|---|
| Physical equipment connected | ❌ **NOT MET — no hardware available** |
| Corrections received/processed by rover | ❌ NOT MET (software rover only, prior phases) |
| Independent field control exists | ❌ NOT MET (procedure ready; no points occupied) |
| Positioning results reproducible | ❌ NOT MET for field (archived reproducibility stands from 14D/E) |
| Accuracy/reliability evaluated | ❌ NOT MET for field (archived scope only) |
| Remaining limitations documented | ✅ This report + runbook |

**Programme-level consequence (Master Prompt §16F):** Physical validation (F) is the one unmet success block. A–E/G are met at lab/archived scope per WS2–WS6 reports. NLGCP therefore remains, honestly, a research platform with an integrated offline/loopback prototype — now with a connected, supervised, secured-lab pipeline — and **not** an operational correction service. The next engineering action when hardware/control unblock is execution of the runbook §3 matrix, starting with the short-baseline control that the archive lacks.

---

*No raw data, historical results, or registers were modified for WS7. `git diff --check` clean at close (see handoffs).*
