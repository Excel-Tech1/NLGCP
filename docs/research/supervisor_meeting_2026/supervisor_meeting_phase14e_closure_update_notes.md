# Supervisor Presentation — Phase 14E Closure Update Notes

**Date:** 2026-12-04  
**Original Preserved Presentation:** `docs/research/supervisor_meeting_2026/NLGCP_Supervisor_Research_Progress_Meeting.pptx` (preserved completely unmodified)  
**New Updated Presentation:** `docs/research/supervisor_meeting_2026/NLGCP_Supervisor_Research_Progress_Meeting_Phase14E_Closure.pptx`  
**Authoritative Evidence Basis:** Phase 14E Independent Scientific Closure Audit (`docs/research/phase14e-independent-closure-audit/`), commit `d1eef15c6ef72e53a0de532605abb1d30241434d`, run `phase14e-20261204T054439Z-ad9d64`

---

## 1. Why an Update Was Required

Inspection of `docs/research/supervisor_meeting_2026/NLGCP_Supervisor_Research_Progress_Meeting.pptx` (and accompanying `nlgcp_project_status_for_supervisor.md`) showed that the original 12-slide presentation predated Phase 14E completion and independent closure audit. Specifically, the original deck described Phase 14E as:
- `PHASE 14E: IN PROGRESS (WIP)` with `11 uncommitted files` and no report or closure audit;
- Having an open `8,662`-frame loopback burst drop (`65.7%–78.7%`);
- Having an open `RTKLIB v2.4.2-p13` Galileo `G+E` / `G+R+E` solver divergence (`16–23/2,880` epochs solved);
- Listing `924/924` Phase 14D pytest count and an absolute local filesystem path on Slide 2.

All of those interim WIP states were superseded by Phase 14E completion (`ba2f3e8`, `d1eef15`) and formal independent scientific closure (**B. ACCEPTED WITH DOCUMENTED LIMITATIONS**).

---

## 2. Exact Slide-by-Slide Changes Applied

All edits were performed via lossless OOXML text updates on a new copy of the presentation, preserving 100% of existing slide layouts, dark theme styling, editable shapes/tables, and verified embedded graphics (`image1.png`–`image4.png`, including Slide 5's `image4.png` which already matched the exact audited `2011 ABUZ->OSGF` FIX gain `58.1%→63.0%` / `52.5%→61.9%` and `2024` PDOP reduction `2.33→1.58` / `2.14→1.49` to 2 decimal places).

| Slide | Section Updated | Superseded Text | Updated Independently Audited Text |
|---|---|---|---|
| **Slide 1** | Status badge & repository baseline | `PHASE 14D CLOSED · 14E WIP`; `924/924 full RTKLIB pytest` | `PHASE 14D & 14E CLOSED (w/ LIMITS)`; `945/945 full RTKLIB pytest + 66/66 UI tests (Phase 14E closed @ d1eef15)` |
| **Slide 2** | Subtitle, legend, API status, archive path | `Phase 14E WIP`; `/validation/phase14e/status (WIP)`; raw home path | `CLOSED w/ LIMITS (14E · d1eef15)`; `/validation/phase14e/status (14E)`; logical `${NLGCP_DATA_ROOT}` path |
| **Slide 5** | Full Phase 14E closure results & scientific trade-offs | `PHASE 14E: IN PROGRESS (WIP)`, open burst drop (`65.7%–78.7%`), open Galileo defect, uncommitted files | `PHASE 14E: CLOSED w/ LIMITS (d1eef15)`; `5,784` & `8,662` fr `0` CRC fails (`MAXPRNGAL=30` drops `E31/33/34/36`, `1230` omitted); `2011 G+R` kin 3D `-56.5%` & FIX `52.5%→61.9%` (`/2880`); `2024 PHRI` exact 14D parity (`2.52/5.31 mm`); **`2024 ABFC (487.6 km)` RMS-vs-FIX trade-off** (resolved `rinex.c:730` `L6→P0` overflow via derived band-1/2/5 staging: kin H `0.394→0.089→0.067 m` `-83%`, while FIX fell `14.5–22.2%→4.1–6.5%` due to absent PAR); `100.0%` byte-exact loopback NTRIP (`WAN NOT measured`); `str2str`/`rtkrcv` verified (`adjweek()` caveat); **`184/184` brdc false fixes blocked**, `0/24,750` escapes (`0.96–3.58 cm` RTCM FIX), **ROTI/DOP guard gates `0` empirical triggers (unit-tested only)**; `7` Phase 15 SEC items `OPEN`; `OPERATIONAL_APPROVED = FORBIDDEN`; Phase 14F Track A & Track B entry gates |
| **Slide 7** | Paper 2 readiness & guidance bullets | `14E WIP, 14F Pending`; `Close Phase 14E bugs` | `14D & 14E Closed; 14F Planned`; aligned to Phase 14F Track A (ADR + `<50 km` archive) & Track B (field) |
| **Slide 12** | Action Item 01 & Immediate Execution Sequence | `close Phase 14E bugs → commit/audit`; `Fix 8,662-frame burst...` | `Approve Phase 14E closure (d1eef15) & Phase 14F Track A prerequisites`; `Phase 14E CLOSED (ACCEPTED w/ LIMITATIONS, d1eef15): 56 runs audited, 184/184 brdc false fixes blocked, 0 escapes; 14F planned` |

---

## 3. Integrity & Non-Fabrication Verification

- **Original presentation untouched:** `NLGCP_Supervisor_Research_Progress_Meeting.pptx` was not modified or overwritten.
- **Reconciled audit figures enforced:** Uses **`184/184`** `standard_brdc_saas` false fixes rejected (not `174/174`), discloses the `25/56` resumed `wall_s=0.0` provenance note, explicitly states **`0` empirical trigger events** for ROTI/PDOP guard gates, preserves the `487.636 km` RMS-vs-FIX trade-off, separates localhost replay from live CORS / physical rovers, and retains `OPERATIONAL APPROVAL: FORBIDDEN` on every slide.
- **Zero fabricated media:** No synthetic charts, screenshots, or observations were created or inserted.
- **Note on legacy companion notes:** Pre-existing `docs/research/supervisor_meeting_2026/nlgcp_project_status_for_supervisor.md`, `supervisor_meeting_briefing_notes.md`, and `presentation_evidence_register.md` were preserved unmodified as historical pre-closure snapshots; use this update note together with `docs/research/phase14e-independent-closure-audit/phase14e_audit_summary.md` for the current closed state.
