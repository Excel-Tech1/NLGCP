# MC-02 — Mission Control 2.0 Redevelopment Report (2026-12-12)

Companion to `MC_01_MISSION_CONTROL_AUDIT.md` and to the same-session
`NLGCP_MASTER_ENGINEERING_EXECUTION_REPORT.md`. `OPERATIONAL_APPROVED =
FORBIDDEN` unchanged; no routes, API contracts, or research interfaces were
removed; no dependency was added.

## 1. Design system (MC-02)

`apps/web/app/style.css` `:root` remapped to the monochrome light system:
`--mc-background #F7F7F5`, surfaces `#FFFFFF/#F1F1EF`, text
`#171717/#626262/#929292`, borders `#E5E5E3/#D4D4D1`, dark `#171717/#222222`,
and sparingly-used status colours (success `#387B59`, warning `#A87927`,
danger `#B74C4C`, info `#587A9B`). All component rules consume the tokens, so
the retheme is centralised. Typography: `--font-head` = Source Sans 3 →
IBM Plex Sans → system; `--font-ui` = IBM Plex Sans → Source Sans 3 → system;
`--font-mono` = IBM Plex Mono → ui-monospace. **No font files exist in the
repository** (`fc-list` shows none), so these stacks fall back gracefully;
headings (page title, panel titles) use the head stack, technical values
continue to use mono. Reduced-motion media query retained. Sidebar widened
to 196px; brand renamed “NLGCP / Mission Control”.

## 2. Navigation (7 workspaces, legacy routes preserved)

`nav-config.ts` rewritten: Overview `/dashboard`, GNSS Infrastructure
`/dashboard/infrastructure` (new), Correction Services `/dashboard/corrections`,
Historical Replay `/dashboard/replay`, Experiments & Research
`/dashboard/experiments`, Architecture `/dashboard/architecture`,
Security & Governance `/dashboard/security` (new). Legacy detail routes
(`stations`, `network`, `rtcm`, `ntrip`, `rover`, `diagnostics`,
`administration`) remain functional and highlight their parent workspace.
The one navigation test asserting the old flat RTCM link was updated to the
parent-workspace behaviour (documented redesign change).

## 3. Workspace changes

- **Overview (MC-03):** new `PlatformStatusPanel` (each row from a real
  snapshot field) and `CapabilityOverviewPanel` (statuses from the readiness
  gate ledger; FKP/MAC = Coming Soon, public service = Restricted), inserted
  above the existing health matrix. Recent activity remains the existing
  `RecentEventsPanel` (real fault events; clean empty state otherwise).
- **GNSS Infrastructure (new):** ingestion monitoring (honest
  “Live ingestion not yet connected”), station-health table
  (`GET /api/v1/stations/health`), archive catalogue (`GET /api/v1/datasets`),
  links to the preserved Stations/Network views with the verified-coordinate SVG map.
- **Correction Services (MC-04):** existing Correction Engine view retained;
  added FKP/MAC “Coming Soon — Not Implemented” panel with links to the
  RTCM Monitor and NTRIP Management detail views. Single-base/network/VRS
  classifications unchanged (`BEST = ZERO`, `VRS_GEOMETRY_ONLY`).
- **Historical Replay (MC-05):** dataset explorer (replay + raw processing
  datasets with SHA-256 fingerprints), orchestrator status, configuration
  panel explicitly marked *PENDING BACKEND INTEGRATION* with the execute
  button disabled (read-only API exposes no POST — no fake jobs), latest
  processing result panel (real fields or clean UNAVAILABLE state), and a
  logs panel from the diagnostics fault ring buffer.
- **Experiments & Research (MC-06):** catalogue from `GET /api/v1/experiments`
  (17 B-00 records) plus a Phase 14E panel (`GET /api/v1/validation/phase14e/status`,
  wired into the UI for the first time) retaining all closure limitations
  verbatim in substance. Software Rover view retained under Research
  (`/dashboard/rover`): 56 runs, 24,750 guard-accepted FIX epochs, 0 escapes,
  physical rover `BLOCKED_HARDWARE_ACCESS`.
- **Architecture (MC-06):** flow chain (satellites → stations → QC →
  processing → atmosphere → network/VRS research → decision → RTCM → replay
  → NTRIP loopback → software rover), live infrastructure probes
  (`GET /api/v1/infrastructure/status`), and the 20-component maturity table
  (`GET /api/v1/architecture`). Arrows imply connections only where the
  audited implementation connects them; the Go ingestor and Python Stage-A
  ingestion are labelled partial/loopback respectively.
- **Security & Governance (MC-07):** `SecurityView` at `/dashboard/security`
  renders the register via `GET /api/v1/security/findings` **as recorded**
  (14 findings, 13 OPEN, SEC-14 `VERIFIED_LAB_CONTROL`) with a view-only
  severity filter; the register file itself was not modified by MC work.
  Governance panel shows FORBIDDEN approval, loopback boundary, and counts.

## 4. API integrations completed

New read-only consumer hook `lib/api/useEndpoint.ts` (abort-safe, GET-only,
explicit error states) used by the new views so the 13-endpoint telemetry
snapshot contract is unchanged. Backend additions this session (all GET,
`operational_approved=false`): `/stations/health`, `/infrastructure/status`,
`/architecture`, `/experiments`, `/datasets`, `/replay/datasets`,
`/processing/datasets`, `/validation/rover/status`, `/security/findings`.
Live probe evidence: PostgreSQL/NATS/Redis probes returned `CONNECTED`
against the real Compose services during verification.

## 5. Verification (MC-08, actually executed)

- Vitest: **13 files / 68 tests PASS** (66 pre-existing + 2 new programme-view tests).
- ESLint `--max-warnings=0` PASS; `tsc --noEmit` PASS.
- Next.js production build PASS (25 routes incl. 6 new workspace routes).
- Standalone server smoke: `/dashboard`, `/dashboard/infrastructure`,
  `/dashboard/security`, `/dashboard/replay`, `/dashboard/experiments`,
  `/dashboard/architecture`, `/dashboard/corrections` all HTTP 200 with
  expected SSR markers. Live API smoke: `/health`, `/api/v1/security/findings`
  (14/13), `/api/v1/architecture` responded correctly on 127.0.0.1.
- Full Python suite: 958 passed / 1 skipped / 1 failed, the sole failure
  being the intentional OpenAPI path-count contract (15 → 24), updated and
  passing. Ruff clean; strict mypy clean (313 files).
- Responsive: existing breakpoint/collapse behaviour retained; no browser
  screenshot QA was performed in this session (not claimed). The
  `tsconfig.tsbuildinfo` churn from typecheck was restored each run.

## 6. Awaiting backend integration (not faked)

Replay/processing job execution (no POST in read-only API); live station
feeds and freshness; Customer Portal backend/auth; production NRTK engine;
operational VRS/FKP/MAC; physical rover validation; public deployment.
