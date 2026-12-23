# MC-03 — Mission Control Overview Panel Audit (2026-12-23)

**Scope:** `/dashboard` Overview only (`apps/web/app/ops-dashboard.tsx` and its
13 panels, the telemetry/classifier layer beneath them), audited against the
fail-closed test agreed in session: *if a subsystem died, would the panel go
red/UNAVAILABLE, or keep smiling?* Also checked against the pipeline stages
the panel claims to represent (ingestion → QC → processing → RTCM → NTRIP →
rover) and cross-checked against the other workspaces for contradictory
truths. Read-only audit; no code changed. Companion context:
`MC_01_MISSION_CONTROL_AUDIT.md`, `MC_02_MISSION_CONTROL_REDEVELOPMENT_REPORT.md`.
`OPERATIONAL_APPROVED = FORBIDDEN` throughout.

**Verification:** `npx vitest run tests/overview-dashboard.test.tsx
tests/status-and-provenance.test.ts` — 10/10 pass (existing suite; it asserts
the restrictions that are present, not the defects below).

## Verdict summary

The fail-closed core is genuinely good — the overall assessment can **never**
render HEALTHY (`lib/api/status.ts:179-183` caps at DEGRADED "RESEARCH / LAB
ONLY" / BLOCKED), unknown status tokens default to UNKNOWN never HEALTHY
(`status.ts:70-91`), the map plots verified coordinates only, and replay/
processing panels carry explicit NOT‑LIVE banners. The defects are of three
classes: **(A) endpoint‑liveness dressed as subsystem health**, **(B) stale
rows that contradict newer endpoints/other workspaces**, **(C) dormant
smiling bugs masked today only because live streaming is always off.**

| Panel / element | Verdict | Headline issue |
|---|---|---|
| TopBar + overall assessment | PASS | Never HEALTHY; STALE badge works. API 13/13 green is scoped to API only |
| Telemetry strip (`ops-dashboard.tsx:57-134`) | PASS‑WITH‑DEFECT | RTCM/Mountpoints HEALTHY on "attached" even with 0 frames |
| GNSS map + renderer | PASS‑WITH‑DEFECT | Verified‑only ✓; but live class outranks partial‑unverified |
| StationInspector | PASS‑WITH‑DEFECT | Dormant contradiction: LIVE ON = HEALTHY vs LAST OBS hardcoded NOT AVAILABLE |
| StationSummary/roster | PASS‑WITH‑DEFECT | Footer label "BLOCKED" hardcoded when data present |
| HistoricalReplayPanel | PASS | Exemplary NOT‑LIVE banner, SHA, errors; COMPLETED=HEALTHY colour is a minor smell |
| GnssProcessingPanel | PASS | Exemplary distinct classification; same COMPLETED colour note |
| PlatformStatusPanel | **FAIL (A)** | HTTP 200 ⇒ HEALTHY for replay/processing/RTCM‑registry rows |
| CapabilityOverviewPanel | **FAIL (A/B)** | Historical archives HEALTHY unconditionally; several rows hardcoded/static |
| SubsystemHealthMatrix | **FAIL (B)** | Postgres/NATS/Redis rows stale vs live `/infrastructure/status` probes |
| CorrectionSummaryPanel | PASS‑WITH‑DEFECT | Logic sound; policy values defaulted (invented) when engine null |
| RtcmTelemetryPanel | PASS‑WITH‑DEFECT | Streamed/DETACHED separation exemplary; "MAX" header hardcoded |
| NtripActivityPanel | PASS | Provenance badges + loopback footer correct |
| RecentEventsPanel | PASS‑WITH‑DEFECT | Empty caster ring buffer ⇒ HEALTHY (scope creep); substring severity invented |
| Safety bar | PASS‑WITH‑DEFECT | FORBIDDEN invariant correct; sourced values defaulted when backend dead |

## Class A — endpoint liveness ≠ subsystem health (P1)

- `PlatformStatusPanel.tsx:22-40` — `fromEndpoint` marks HEALTHY whenever the
  HTTP request succeeds. A replay orchestrator in ERROR, a processing manager
  FAILED, or an RTCM registry of only DECLARED families all render HEALTHY
  here while their own detail panels (correctly) show otherwise. Same for the
  RTCM‑registry row (`:39`, HEALTHY if `rtcm.data` merely present).
- `CapabilityOverviewPanel.tsx:29-34` — "Historical GNSS archives: AVAILABLE /
  HEALTHY" is **unconditional**, rendered even with `readiness = null` (API
  dead). `:48-52` marks NTRIP loopback HEALTHY from the presence of a static
  gate value, not from caster attachment. `:54-84` hardcodes Live‑CORS‑BLOCKED,
  FKP/MAC, Production‑NRTK and Public‑service rows — true today, but they
  cannot track the backend ledger they claim to be sourced from (`:3-8`).
- `ops-dashboard.tsx:91-118` — Mountpoints HEALTHY if caster attached;
  RTCM‑Streamed HEALTHY if attached and CRC=0, **even with zero frames
  transmitted**. Attached ≠ streaming ≠ serving a rover.
- `classifyApiConnectivity` HEALTHY at 13/13 (`status.ts:104-105`) surfaces as
  a green API badge in TopBar. Mitigated by labelling ("API n/13") and by the
  overall assessment cap — acceptable, but it is the same conceptual error in
  miniature and should stay visibly scoped to the API only.

**Fix pattern:** a row may be HEALTHY only from the subsystem's own status
field (as Matrix/CorrectionSummary already do), never from transport success.
Transport success ⇒ "responding", displayed neutrally.

## Class B — stale Overview vs newer backend/other workspaces (P1)

- `SubsystemHealthMatrix.tsx:79-107` — Postgres/NATS read
  `healthSummary.database_status/nats_status`, which the health endpoint never
  probes (fields default UNKNOWN, `v1_router.py:146-148`), and Redis is
  hardcoded "NOT MONITORED / No API endpoint". Meanwhile
  `/api/v1/infrastructure/status` probes all four live
  (`apps/api/src/nlgcp_api/infrastructure.py`) and the Architecture workspace
  consumes it (`ArchitectureView.tsx:31`). **Overview and Architecture
  currently contradict each other.**
- The 13‑endpoint snapshot (`lib/api/client.ts:335-431`, config `:25-53`)
  excludes `/runtime/status`, `/network/status`, `/stations/health` — the WS3
  supervised runtime, WS5 network‑engine decisions and WS4 station‑health
  semantics. The most "live processing" state that exists is therefore
  invisible on Overview (runtime appears only in the Replay workspace view).
- `OperationalSafetyBar.tsx:12-17` and `CorrectionSummaryPanel.tsx:39-40,72,91,114`
  — `formatValue(engine?.…, "ZERO" / "VRS_GEOMETRY_ONLY" / "v1.0")` silently
  substitutes policy values when the backend is dead, presenting them as
  live‑sourced. The FORBIDDEN flag itself is a correct hard invariant; sourced
  values should read UNAVAILABLE‑SOURCE when null so "backend asserts X" is
  never confused with "frontend assumes X".
- `RtcmTelemetryPanel.tsx:115` — "MAX: SYNTHETICALLY VALIDATED" hardcoded
  instead of derived from `readiness.gates.phase11_rtcm_registry_max_status`
  (as the safety bar does).
- `StationSummaryPanel.tsx:54` — footer label "BLOCKED" whenever stations
  data exists, regardless of the classified state beside it.

## Class C — dormant smiling bugs (masked while Stage B is off) (P2)

- `StationInspectorPanel.tsx:45-48` vs `:92-96` — LIVE ON renders HEALTHY
  while LAST LIVE OBS is hardcoded "NOT AVAILABLE (Stage B blocked)". The
  moment a stream connects, both will show simultaneously. Live‑connected
  must be ANDed with epoch freshness/verification before HEALTHY.
- `SvgNigeriaMapRenderer.tsx:198-202` — marker class priority is
  live > partial‑unverified > archive: a live station with unverified epochs
  renders purely "live". `GnssNetworkMap.tsx:63` similarly badges HEALTHY if
  any station is live‑connected.
- Default selection: Inspector falls back to OSGF/`stations[0]`
  (`StationInspectorPanel.tsx:28`), map likewise (`GnssNetworkMap.tsx:42-48`) —
  an unselected station is presented as "Selected Station Telemetry".
- `RecentEventsPanel.tsx:25-38,102-105` — severity invented by substring
  matching on event text; empty caster ring buffer renders HEALTHY although
  the buffer covers only caster faults (processing/replay errors live
  elsewhere). Scope the label to the buffer.
- Replay/Processing COMPLETED ⇒ HEALTHY colour (`HistoricalReplayPanel.tsx:17-19`,
  `GnssProcessingPanel.tsx:28-30`): a historical terminal state borrows
  current‑health colour. Label text mitigates; a neutral "completed" tone
  would be cleaner.

## Hierarchy and duplication (P2)

Overview stacks 13 blocks, and four of them (PlatformStatus, Capability,
Matrix, CorrectionSummary) recompute overlapping gate truths with different
logic and defaults — the divergence in Class B is the predictable result.
Replay + Processing (lab research functions) render **above** platform status
(`ops-dashboard.tsx:219-233`), burying the operator's 10‑second answer.

Recommended single‑source restructure (no new data, existing endpoints):

1. Safety strip + merged **Platform & Capability ledger** (readiness gates for
   capabilities; live fields for health — one panel, two clearly separated
   sections).
2. Map + inspector + roster (station truth).
3. Health matrix fed by `/infrastructure/status` + `/runtime/status` +
   `/network/status` + `/stations/health` (scientific health: freshness,
   usable‑vs‑connected, hull/geometry‑only lock — currently absent from
   Overview entirely).
4. Replay + Processing compact summary cards (link to workspaces).
5. RTCM / NTRIP / Events detail.

## Minor (P3)

- `client.ts:108` initial snapshot `endpointTotalCount: 12` vs 13 fetched.
- `status.ts:270-276` staleness is false when timestamp null/invalid (mitigated
  by AWAITING/SYNCING badges).
- `client.ts:402-403` "last successful update" advances if *any* endpoint
  succeeds; TopBar "Last Data Received" (`TopBar.tsx:51-53`) shows a bare time
  with no age/source, and can be an old fault/run timestamp.
- Doc‑comment counts ("14 endpoints", "11 endpoints") lag the 13‑endpoint
  reality (cosmetic).

## What is missing (not defects — gaps vs pipeline, doc 20)

Per‑station epoch age/freshness, connected‑vs‑usable station state
(`/stations/health`), network‑engine decision state/hull mode
(`/network/status`), supervisor attach/degraded reason (`/runtime/status`),
correction age at publish (honestly "NOT AVAILABLE" in RTCM footer today).
These exist backend‑side since WS3–WS5; Overview simply doesn't consume them.

## Bottom line

Mission Control Overview already embodies the right doctrine (never‑HEALTHY
overall, verified‑only map, NOT‑LIVE banners, no fabricated fallbacks) and
needs **correction, not redesign**: retire transport‑success‑as‑health,
re‑source the matrix/safety values from the live probe/runtime/network
endpoints, merge the four overlapping status panels into one ledger, fix the
three dormant live‑state bugs before Stage B can ever be switched on, and
reorder so platform truth precedes lab‑research detail. No backend change is
required for any of this.

## Resolution addendum — fix pass applied 2026-12-23 (frontend only)

Owner approved proceeding. Implemented in `apps/web` (no backend change):

- **Class A fixed:** `PlatformStatusPanel` rows now derive state from each
  subsystem's own field (replay/processing classifiers exported and reused;
  RTCM registry from readiness gate/family maturity). `CapabilityOverviewPanel`
  archives row requires the replay dataset count; NTRIP row requires live
  caster attachment; Live‑CORS/physical‑rover rows classify their gates.
  Telemetry strip: mountpoints/RTCM/clients tiles are DEGRADED when attached
  with zero mountpoints/frames/clients.
- **Class B fixed:** snapshot extended 13 → 17 endpoints
  (`/infrastructure/status`, `/runtime/status`, `/network/status`,
  `/stations/health`). Health matrix Postgres/NATS/Redis/Ingestor rows come
  from live probes (`CONNECTED` ⇒ HEALTHY, `NOT_CONFIGURED` ⇒ UNKNOWN, absent
  ⇒ NOT PROBED/UNKNOWN); Station Monitoring from `/stations/health`;
  overall assessment uses probes with health‑field fallback. New
  `RuntimeNetworkPanel` shows supervisor attachments, control‑gate state
  (token never in browser), WS5 network mode (attached ⇒ DEGRADED
  research/lab, never operational HEALTHY) and connected‑vs‑usable station
  counts. CorrectionSummary sourced values show UNAVAILABLE when the backend
  is silent; RTCM MAX header derived from gate/families. *Deliberate
  exception:* the safety bar is a policy annunciator — `BEST = ZERO` /
  `VRS_GEOMETRY_ONLY` remain constants there (overridden by backend values
  when present), preserving the E2E‑14 SSR invariants.
- **Class C fixed:** inspector LIVE ON is DEGRADED "AGE UNVERIFIED" (never
  HEALTHY without freshness evidence) and LAST LIVE OBS text matches the
  connection state; map marker priority partial > live and the map badge is
  DEGRADED when live stations carry unverified epochs; implicit OSGF default
  selection removed (inspector prompts for selection); roster footer label
  tracks the classified state; RecentEvents drops invented substring
  severity (uniform FAULT) and scopes the empty‑buffer badge to the buffer;
  replay/processing COMPLETED no longer renders HEALTHY colour.
- **Hierarchy fixed:** PlatformStatus + Capability now precede
  Replay/Processing; RuntimeNetwork panel sits after the health matrix.
  (Full 4‑panel merge deferred — panels now agree because each is correctly
  sourced; merging remains optional simplification, not a correctness fix.)
- **Verification (executed):** `tsc --noEmit` clean; ESLint
  `--max-warnings=0` exit 0; Vitest **13 files / 72 tests PASS** (68 prior +
  4 MC‑03 regressions: probe‑absent matrix UNKNOWN, replay‑ERROR platform
  row, capability‑without‑evidence UNKNOWN, runtime/network panel);
  Next.js production build PASS; standalone SSR smoke `/dashboard` HTTP 200
  with Supervised Runtime panel + FORBIDDEN markers present. Existing tests
  updated where they encoded the old defective behaviour (probe fixtures,
  17‑endpoint count, no‑default‑selection, Redis CONNECTED).
