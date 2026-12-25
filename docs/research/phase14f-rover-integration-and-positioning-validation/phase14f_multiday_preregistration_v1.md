# NLGCP Phase 14F — Multi-Day Evidence Plan v1 (pre-registered)

**Document Status:** `PRE-REGISTERED v1 (2026-12-22)` — owner-approved to proceed
2026-12-22 (session approval recorded in ADR-013). This is the *data* half of the
two-track fix decided 2026-12-22; the *engine* half is ADR-013 (secondary modern
RTKLIB benchmark). **No positioning run under this plan may start until** the
PRIDE truth batch (§3) passes its acceptance check. **Operational Approval:**
`OPERATIONAL_APPROVED = FORBIDDEN` throughout; archived/loopback scope only.

## 1. Problem this fixes

All inferential positioning evidence to date rests on two session days
(2011-12-05 and 2024-01-26, DOY 2024/026). Verified truth coordinates exist only
for DOY 026 (4 stations, IGS20) in 2024, although the data root already holds
2024 observations for 294 days (266 with ≥2 stations, 198 with ≥4) and validated
BRDC navigation for 220 days (DOY 001–223). The blocker is truth coordinates,
not observations: 293 days are `BLOCKED_COORDINATE_INTERVAL`. This plan removes
that blocker for a pre-registered stratified sample, so multi-day statistics
(day as the sampling unit) and empirical ROTI/PDOP guard triggering become
testable. Execution of positioning arms remains governed by
`phase14f_experimental_protocol_v1.md` (locked guards, metrics, stop rule);
this document adds the day sample, truth batch, and day-level statistics.

## 2. Pre-registered day sample (selection rule frozen at registration)

Eligibility (computed from the on-disk inventory on 2026-12-22, before any
positioning outcome exists for these days): 2024 RINEX present in
`${NLGCP_DATA_ROOT}/raw/nignet/2024/<station>/<DOY>/` **and** a validated BRDC
product for the DOY in `external-products/brdc/2024/` **and** ≥4 stations with
data that day (August exception below). Rule per month (Jan–Aug): take the
eligible DOYs in calendar order; select the first eligible DOY in each tercile
of that month's eligible list. Tercile-2 picks are designated **HOLDOUT**;
tercile-1/3 picks are **DEV**. DOY 026 is retained separately as the
already-analysed calibration/regression day (not part of new-sample statistics).

August exception (documented at registration, availability-only): no August day
has ≥4 stations; the best available is 3 stations (ABFC00NGA, EKAK00NGA,
PHRI00NGA). The ≥4 rule is relaxed to ≥3 for August only, giving the same
3-pick tercile structure. September–October observations exist on disk but have
no BRDC product in the data root as of registration; they are **excluded** from
v1 (admitting them requires a BRDC download amendment, recorded as a deviation,
never a silent substitution).

| # | DOY | Date (UTC) | Tier | Stations with data that day (n) |
|---|---|---|---|---|
| 1 | 001 | 2024-01-01 | DEV-early | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, ULAG, UNEC (8) |
| 2 | 011 | 2024-01-11 | HOLDOUT-mid | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, ULAG, UNEC (8) |
| 3 | 021 | 2024-01-21 | DEV-late | ABFC, BKFP, EKAK, MGBO, PHRI, UNEC (6) |
| 4 | 032 | 2024-02-01 | DEV-early | ABFC, BKFP, EKAK, MGBO, PHRI, UNEC (6) |
| 5 | 041 | 2024-02-10 | HOLDOUT-mid | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, ULAG, UNEC (8) |
| 6 | 051 | 2024-02-20 | DEV-late | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, UNEC (7) |
| 7 | 061 | 2024-03-01 | DEV-early | ABFC, EKAK, FUTY, MGBO, PHRI, UNEC (6) |
| 8 | 070 | 2024-03-10 | HOLDOUT-mid | ABFC, BKFP, EKAK, FUTY, MGBO, UNEC (6) |
| 9 | 082 | 2024-03-22 | DEV-late | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, UNEC (7) |
| 10 | 092 | 2024-04-01 | DEV-early | ABFC, BKFP, EKAK, FUTY, MGBO, PHRI, UNEC (7) |
| 11 | 102 |2024-04-11 | DEV-early | ABFC, EKAK, FUTY, MGBO, PHRI, UNEC (6) |
| 12 | 112 |2024-04-21 | DEV-late | ABFC, EKAK, FUTY, MGBO, PHRI (5) |
| 13 | 122 |2024-05-01 | DEV-early | ABFC, EKAK, FUTY, MGBO, PHRI (5) |
| 14 | 132 |2024-05-11 | HOLDOUT-mid | ABFC, EKAK, MGBO, PHRI (4) |
| 15 | 142 |2024-05-21 | DEV-late | ABFC, EKAK, MGBO, PHRI (4) |
| 16 | 153 |2024-06-01 | DEV-early | ABFC, EKAK, MGBO, PHRI (4) |
| 17 | 162 |2024-06-10 | HOLDOUT-mid | ABFC, EKAK, MGBO, PHRI (4) |
| 18 | 171 |2024-06-19 | DEV-late | ABFC, EKAK, MGBO, PHRI (4) |
| 19 | 183 |2024-07-01 | DEV-early | ABFC, EKAK, MGBO, PHRI (4) |
| 20 | 191 |2024-07-09 | HOLDOUT-mid | ABFC, EKAK, MGBO, PHRI (4) |
| 21 | 199 |2024-07-17 | DEV-late | ABFC, EKAK, MGBO, PHRI (4) |
| 22 | 214 | 2024-08-01 | DEV-early | ABFC, EKAK, PHRI (3) — August exception |
| 23 | 218 | 2024-08-05 | HOLDOUT-mid | ABFC, EKAK, PHRI (3) — August exception |
| 24 | 221 | 2024-08-08 | DEV-late | ABFC, EKAK, PHRI (3) — August exception |

Totals: **24 days = 16 DEV + 8 HOLDOUT**, Jan–Aug 2024. Station suffix `00NGA`
omitted for brevity. HOLDOUT days are reserved for the atmosphere-promotion
decision (§5) and must not be used for any tuning, threshold, or parameter choice.
Selected-DOY list (`001,011,021,032,041,051,061,070,082,092,102,112,122,132,142,153,162,171,183,191,199,214,218,221`)
SHA-256 `5f8e5bde9c3e5eaf753088d39e75ff457679c4b7217f3eb0f2798b78e5e36a49` — any
future amendment must change this hash and record the deviation in §6.

## 3. Truth batch (PRIDE PPP-AR) — acceptance before any positioning run

1. Download precise products (WUM-class SP3/CLK/ERP/OSB + antenna/ERP tables as
   required by the pinned PRIDE 3.2.8 configuration) for the 24 DOYs only, from
   the same MGEX/BKG source family used for DOY 026; record source URI + SHA-256
   per file into the archive manifest (ADR-009). BRDC and RINEX are already on
   disk; raw files stay read-only.
2. Run pinned PRIDE PPP-AR 3.2.8 per station-day for every station present on
   each selected day (126 station-days total per §2: 83 DEV + 43 HOLDOUT).
   Use the **daily solution as that day's truth** — no transfer of DOY-026
   coordinates across epochs (plate motion / frame epoch handled explicitly,
   never silently; AGENTS.md).
3. Acceptance: per-station multi-day repeatability of the daily solutions across
   the 24 days reported (std/max deviation); antenna metadata taken from RINEX
   headers cross-checked against `igs20.atx`; any station-day failing QC is
   recorded as excluded with reason *before* positioning runs (fail-closed,
   ADR-011). Thresholds for exclusion are the existing Phase 4 QC gates, not new
   invented thresholds.

## 4. Statistics (day-level, pre-registered)

- Sampling unit for inferential claims is the **day** (n=16 DEV, n=8 HOLDOUT),
  never the epoch: within-day metrics use protocol-v1 block bootstrap
  (15–30 min blocks, fixed seed); across-day comparisons are paired by day
  (same day, same baseline, engine/mode A vs B) with day-level bootstrap CIs.
- Stratification (protocol v1 §4 + this plan): local time (day vs 19:00–02:00 LT
  plasma-bubble window), ROTI regime, PDOP quartile. ROTI per selected day is
  computed with the existing `monitoring_metrics` machinery *before* positioning
  runs; the existing disturbed definition (`ROTI > 0.5 TECU/min` share, as in
  Phase 14E reporting) is reused — no new threshold is introduced. Guard
  parameters stay exactly as locked in protocol v1; **0 empirical triggers**, if
  that is the result on disturbed days too, is reported as a finding, not tuned away.
- Baselines per day: all pairs among that day's verified stations, reported by
  length band (100–250 km / 250–500 km / >500 km). The `<50 km` band remains
  empty (Gate 2 unmet; shortest verified pair ever is 105.6 km) and is reported
  as a gap, never filled synthetically.
- Any guard escape in any arm halts that arm (protocol v1 stop rule); escapes
  are preserved in reporting.

## 5. What this plan can and cannot conclude

- **Can:** whether Phase 14D/E results (single-base est-stec parity, multi-GNSS
  RMS gains, FIX availability, PAR effect under ADR-013) generalise across
  Jan–Aug 2024 conditions; empirical ROTI/PDOP guard trigger rates; and — on
  HOLDOUT days only — whether a non-zero atmosphere interpolator beats ZERO
  inside the hull, as the evidence input to a future versioned Phase 8 policy
  decision. Promotion itself is **not** decided by this plan.
- **Cannot:** anything about `<50 km` service (Gate 2), Sep–Dec seasonality
  (no BRDC in root for Sep–Oct; no Nov–Dec 2024 observations at all), physical
  rovers (Track B, Gates 3+4), or operational approval (Gate 5).

## 6. Deviations

Any change to the day list, eligibility rule, truth-batch acceptance, or
statistics after registration is a recorded protocol deviation/amendment with
date and reason, appended here — the original §2 table stays intact.

**Deviation record (2026-12-23, pre-execution):** the §2 station lists were
corrected against a fresh filesystem inventory before any positioning/truth
run used them (initial transcription contained phantom BKFP entries and
omitted FUTY on DOY 070/102/112/122; counts 4–8 per day were wrong on rows
11–21 although the name lists were partially right). **DOY selection is
unchanged** — recomputing the §2 tercile rule from the corrected inventory
reproduces the identical 24-DOY list (hash above stands), and the corrected
station-day total remains 126. No run had consumed the erroneous lists.

**Truth-batch acceptance record (2026-12-23, pre-positioning):** WUM precise
products verified complete and gzip-clean (120/120 files, 24 DOYs ×
SP3/ATT/ERP/CLK/OSB). PRIDE PPP-AR 3.2.8 batch completed and accepted with
**106 usable station-days** (ABFC 24, EKAK 24, PHRI 23, MGBO 21, FUTY 11,
ULAG 3); per-station multi-day repeatability std 1.9–9.3 mm per ENU component
(max 3D deviation ≤29.3 mm), antenna ΔH = 0.1710 m consistent PRIDE-vs-RINEX
on every accepted day. **Exclusions recorded before any positioning run
(§3.3, fail-closed):** BKFP00NGA all 9 table days — archive RINEX sparse/
gappy (e.g. median 7 sats/epoch, 245 gaps; staging verified byte-identical
to fresh conversion), PRIDE fixes ~0 ambiguities (Sig0 9.9–532 vs 1.9–3.7
accepted), daily coordinates jump up to ~1.2 km, DOY092 file is Galileo-only
partial-day (762 epochs to 08:41 UTC); UNEC00NGA all 11 table days — pinned
PRIDE reports "no resolvable ambiguities" and writes no solution on every
day despite 100% epoch availability. No new exclusion thresholds were
invented; reasons are pinned-processor outputs and archive-file facts.
ROTI pre-positioning prep (existing Phase 14E machinery, pooled per-epoch
max across truth-usable stations): disturbed share (>0.5 TECU/min) by day
ranges 0.14% (DOY021) to 37.5% (DOY051). Acceptance catalogue:
`${NLGCP_DATA_ROOT}/working/pride-multiday/acceptance_catalogue.json`.
Track A positioning arms remain gated by protocol v1 Gate 1 (ADR-013
Accepted 2026-12-23 — see ADR-013 acceptance record).
