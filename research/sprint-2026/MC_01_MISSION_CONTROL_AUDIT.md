# MC-01 — Mission Control Interface Audit (2026-12-12)

**Baseline:** branch `phase14/multignss-realtime-ntrip-validation`, HEAD
`8669f2268bf0567f00115d82ffaade1ef0ba3267`, plus the uncommitted Phase 02A/02B
work present at audit start (API container stabilisation) and the same-session
2026 Master Engineering additions. No files were deleted; untracked lock
files (`*.~lock.*#`), `rtkrcv.nav`, and prior sprint reports were preserved.
**Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## 1. Framework and dependencies (verified in `apps/web/package.json`)

- Next.js 16.3.2 (standalone output), React 19.2.8, TypeScript strict.
- No charting library, no mapping library beyond a hand-built SVG Nigeria
  renderer, no icon library (inline SVG line icons), no font files bundled.
- Tests: Vitest + Testing Library (12 files / 66 tests at audit).
- Lint: ESLint 9 (`--max-warnings=0`); typecheck: `tsc --noEmit`.

## 2. Routes at audit (20 pages)

Operations (9): `/`, `/dashboard`, `/dashboard/{stations,network,corrections,
rtcm,ntrip,diagnostics,administration}`.
Customer prototype (11): `/login`, `/register`, `/forgot-password`, `/portal`
+ 7 sub-routes — local demo state only, no backend (preserved untouched).

## 3. API surface consumed

Read-only FastAPI: 15 OpenAPI paths at audit (`/health` + 14 `/api/v1` GETs).
Frontend telemetry snapshot polled 13 endpoints every 15 s through
`lib/api/client.ts` with per-endpoint error classification; no fabricated
fallback data. `/api/v1/validation/phase14e/status` existed but was **not**
consumed by the frontend. No authentication exists on the API
(`READ-ONLY · NO AUTH (LAB)`); CORS is loopback-only.

## 4. Functionality inventory (classification)

| Feature | Classification | Evidence / note |
|---|---|---|
| Telemetry snapshot polling (13 endpoints) | Working and verified | Vitest + Phase 02B browser CDP (`13/13`) |
| Overview map + station inspector (verified coords only) | Working and verified | Omits unverified stations explicitly |
| Stations / Network / Corrections / RTCM / NTRIP / Diagnostics / Administration views | Working and verified (read-only) | Stage 13D tests; real API data, fail-closed labels |
| Historical Replay + GNSS Processing panels | Working and verified | Phase 14B/14C tests; loopback status only |
| Customer Portal | Static demonstration | Local typed fixtures; no auth/backend/payment (labelled prototype) |
| Phase 14E validation status | Implemented but not integrated in UI | API endpoint existed; no frontend consumer |
| Architecture visualisation | Partially implemented | Text tables only; no flow diagram, no live infra probes |
| Experiment catalogue UI | Not implemented | B-00 archive JSONs existed with no API/UI |
| Software Rover UI | Not implemented | Phase 14D/E evidence existed as reports only |
| Security findings UI | Partially implemented | Counts only (diagnostics); no per-finding register view |
| Replay execution from UI | Blocked by design | Read-only API has no POST; execution must not be faked |
| Live CORS / operational VRS / FKP / MAC | Blocked / not implemented | `BLOCKED_EXTERNAL_ACCESS`, `VRS_GEOMETRY_ONLY`, FKP/MAC absent |

## 5. Design problems found

- Dark blue-accent theme (`#16171b`/`#2f9bff`) read as a generic SOC/SaaS
  dashboard, conflicting with the monochrome engineering direction.
- Font stacks named Inter/JetBrains Mono with no bundled files (silent
  fallbacks); no Source Sans 3 / IBM Plex hierarchy.
- Navigation was a flat 12-item list mixing workspaces and detail views;
  no Architecture, Security, Infrastructure, or Research workspace.
- No charts library — correctly, none was added (visualisations must use
  real data; the SVG map and tables already serve this).

## 6. Reuse decision

Reuse: shell/telemetry/client/status classifiers, all views, SVG map,
safety bar, Vitest suite. Change: design tokens + typography, navigation
restructure to 7 workspaces (legacy routes preserved), add Infrastructure /
Security workspaces, wire Phase 14E + register + catalogue endpoints,
add Overview platform-status/capability panels. No new dependencies.
