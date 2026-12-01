# NLGCP Phase 13 — Operations Centre Dashboard Implementation Log

**Branch:** `phase13/operations-centre-dashboard` (isolated from `research/nlgcp-14-day-beta-sprint` @ `2706354`)

**Design Identity:** **NLGCP Operations Centre — Mission Control Interface**

**Scope Boundary:** Strictly frontend (`apps/web/`) and Phase 13 documentation (`docs/phase13/`). Zero backend API, scientific algorithm, or raw archive modifications.
**Operational Safety Controls (Preserved):** `OPERATIONAL_APPROVED = FORBIDDEN` · Phase 6 `BEST = ZERO` · Phase 7 `VRS_GEOMETRY_ONLY` · Phase 11 max `SYNTHETICALLY_VALIDATED` · Stage B `BLOCKED_EXTERNAL_ACCESS` · Hardware `BLOCKED_HARDWARE_ACCESS` · `127.0.0.1` loopback boundary.

---

## 1. Stage 13A — Existing Implementation Audit Summary

Audited the `NLGCP-E2E-01` baseline (`2706354`):

- **Existing Frontend (`apps/web/`):** Single monolithic client component (`app/ops-dashboard.tsx`, 498 lines), forest-green CSS (`app/style.css`, 164 lines), single route `/`, Next.js `16.3.2`, React `19.2.8`, TypeScript `6.0.3`, ESLint `9.39.5` (`--max-warnings=0`), Node `20.20.2`. Build requires `NEXT_TEST_WASM=1 next build --webpack`.
- **Verified FastAPI Endpoint Count:** **12** read-only `GET` application endpoints (`GET /health` + 11 `GET /api/v1/*` routes; write methods return `405`).
- **Critical E2E-14 Regression Contract (`scripts/run_e2e_system_validation.py:1044-1055`):**
  - `GET /` must return HTTP `200` SSR HTML containing `"OPERATIONAL APPROVAL: FORBIDDEN"`, `"Reference Stations"`, and `"RTCM & NTRIP"` (or `"RTCM &amp; NTRIP"`).
  - Initial SSR HTML of `/` must not contain `"99%"` or the literal substring `"OPERATIONAL_APPROVED"`.
- **Approved Architecture Decisions:**
  1. **Git Isolation:** Dedicated branch `phase13/operations-centre-dashboard` directly from `2706354` (`research/nlgcp-14-day-beta-sprint` frozen at `2706354`).
  2. **GNSS Map (Stage 13C/13D):** Zero-dependency offline-safe SVG geographic map of Nigeria using verified API ECEF coordinates only, behind a renderer-independent component boundary ready for future MapLibre GL adoption.
  3. **Strict Frontend Scope:** Only `apps/web/` and `docs/phase13/` modified.
  4. **Frontend Testing:** Vitest (`^3.2.7`), React Testing Library (`^16.3.3`), `@testing-library/user-event`, `@testing-library/jest-dom`, and `jsdom` (`^26.1.0`) as `devDependencies`.

---

## 2. Verified API Endpoint-to-Dashboard Mapping (12 Routes)

| # | Method | Route | Freshness | Read-Only | Target Dashboard Consumers | Key Known Limitations |
|---:|---|---|---|---|---|---|
| 1 | `GET` | `/health` | Live per request | Yes | TopBar liveness check, Diagnostics | Process liveness only; does not verify dependencies or scientific validity. |
| 2 | `GET` | `/api/v1/health/summary` | Live in-process state | Yes | TopBar, Overview System Health, Diagnostics, Administration | No `redis_status`; DB/NATS/Ingestor default to `UNKNOWN` unless attached; `event_bus_stats` null when detached. |
| 3 | `GET` | `/api/v1/stations` | Static B-04 CSV per request | Yes | Overview KPIs & Map, Reference Stations, GNSS Network | 9 B-04 2011 NIGNET stations (`RUST` `2011_DEC` `UNVERIFIED`); ECEF strings only (no lat/lon); no 2024 IGS20 stations; no live obs/QC/satellite counts. |
| 4 | `GET` | `/api/v1/stations/{station_id}` | Static B-04 CSV per request | Yes | Reference Stations detail view, GNSS Network inspector | Same historical provenance scope; HTTP `404` on unknown station. |
| 5 | `GET` | `/api/v1/correction/engine/status` | Static policy + UTC timestamp | Yes | Safety Bar, Overview Correction Summary, Correction Engine, Administration | Policy gate constants only; no active real-time job queue or latency telemetry. |
| 6 | `GET` | `/api/v1/correction/rtcm/stats` | Static 12-family registry + in-process counters | Yes | Overview RTCM Telemetry, RTCM Monitor | Max status `SYNTHETICALLY_VALIDATED` (`1124` `DECLARED`); no raw frames or Hz rate. |
| 7 | `GET` | `/api/v1/caster/status` | Live in-process `CasterDiagnostics` | Yes | Overview Health/RTCM/NTRIP, RTCM Monitor, NTRIP Management, Diagnostics | Detached (`attached: false`) when no `LocalNtripCaster` is mounted; cumulative counters only. |
| 8 | `GET` | `/api/v1/caster/clients` | Live in-process `CasterDiagnostics` | Yes | Overview NTRIP KPI/panel, NTRIP Management | Secret-free active sessions only; empty when detached/idle. |
| 9 | `GET` | `/api/v1/caster/mountpoints` | Live registry when attached | Yes | Overview NTRIP KPI/panel, NTRIP Management | Empty when detached; no per-mountpoint subscriber count. |
| 10 | `GET` | `/api/v1/diagnostics` | Live caster health + security JSON | Yes | Overview Health/Security, Diagnostics, Administration | Security register returns aggregate `{open, total}` counts only. |
| 11 | `GET` | `/api/v1/diagnostics/errors` | Bounded 200-item caster ring buffer | Yes | Overview Recent Events, Diagnostics fault log | Caster faults only; no EventBus history or PostgreSQL audit query. |
| 12 | `GET` | `/api/v1/readiness/scientific` | Authoritative gate ledger + security JSON | Yes | Safety Bar, Overview, Correction Engine, NTRIP, Diagnostics, Administration | Authoritative read-only scientific/operational gate ledger. |

---

## 3. Stage 13B — Design System, Application Shell & API Client (Completed)

### 3.1 Mission Control Design System (`apps/web/app/style.css`)
- Implemented the Mission Control 2.0 token set: `--bg #16171b`, `--panel #1f2127`, `--border #2c2f36`, `--text #e6e8ec`, `--text-dim #8b909a`, `--accent #2f9bff`, `--info #4c8dff`, `--ok #3fb950`, `--warn #e8833a`, `--err #e5484d`, and `--radius 6px`.
- Typography uses `Inter`/system-UI and `JetBrains Mono`/system-monospace stacks with tabular numerals. No external font dependency is loaded; system fallbacks are the documented limitation.
- Added derived chart theme tokens (`--chart-grid`, `--chart-axis`, `--chart-tooltip-*`, `--chart-line-width`, `--chart-1..4`) without rendering fabricated series.
- Tabular monospace alignment (`font-variant-numeric: tabular-nums`) for timestamps, station codes, ECEF values, RTCM IDs, and counters.
- Zero purple styling, zero decorative glows, zero glassmorphism, zero idle animations; respects `prefers-reduced-motion`.
- Responsive desktop-first grid collapsing cleanly to an accessible mobile drawer (`<= 960px`) and stacked telemetry panels (`<= 640px`).

### 3.2 Centralised Typed API Client (`apps/web/lib/`)
- `lib/api/config.ts`: Centralised `NEXT_PUBLIC_NLGCP_API_URL` resolution (`http://127.0.0.1:8000` fallback), 5s timeout, 15s safe visibility-aware polling, 35s stale threshold, single bounded transient-network retry, and 12-route manifest.
- `lib/api/types.ts`: Strict TypeScript interfaces covering all 12 endpoints and per-endpoint `EndpointResult<T>` error/latency envelopes.
- `lib/api/client.ts`: Abortable `GET`-only (`Accept: application/json`, CORS-safe) fetcher with per-request timeout, explicit error kinds (`http_error`, `timeout`, `network_error`, `parse_error`, `aborted`), RTT measurement, and independent tracking of `lastSuccessfulApiUpdateUtc` vs. `lastDataReceivedUtc`.
- `lib/api/status.ts`: Pure fail-closed classifiers (`classifySubsystemStatus`, `classifyApiConnectivity`, `classifyOverallPlatformStatus`, `classifyMountpointProvenance`, `classifyStationEpochProvenance`, `classifyRtcmFamilyState`, `getStalenessInfo`) ensuring API reachability is never misrepresented as full GNSS operational health.
- `lib/format.ts`: Deterministic UTC clock, relative age, count, byte, and latency formatters defaulting honestly to `NOT AVAILABLE` / `UNAVAILABLE`.

### 3.3 Application Shell & Reusable Primitives (`apps/web/components/`)
- **Shell (`components/shell/`):**
  - `TelemetryProvider.tsx`: Shared React context with unmount/supersede `AbortController` cleanup, 1s client-only UTC clock (SSR hydration-safe), visibility-aware 15s polling, pause/resume toggle, manual sync, and stale-data detection.
  - `MissionControlShell.tsx` & `nav-config.ts` & `NavIcon.tsx`: Fixed/collapsible left sidebar with all 8 navigation sections, active-route highlight, inline geometric SVG icons, Escape/backdrop-dismissible mobile drawer, and skip-to-content accessibility link.
  - `TopBar.tsx`: NLGCP Operations Centre identity, active breadcrumb & page heading, separated Platform Status vs. API Connectivity badges, `STALE DATA` and fault indicators, distinct `System Time` / `Last API Update` / `Last Data Received` UTC strip, explicit `READ-ONLY · NO AUTH (LAB)` notice, and Auto/Refresh controls.
  - `OperationalSafetyBar.tsx`: Persistent restriction banner preserving `OPERATIONAL APPROVAL: FORBIDDEN`, `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, `SYNTHETICALLY_VALIDATED`, and `NOT_ASSESSED` (and maintaining all `E2E-14` SSR HTML invariants).
- **Reusable UI (`components/ui/`):** `StatusBadge`, `ProvenanceBadge`, `Panel`, `KpiTile`, `DataTable` (sortable, accessible, loading/error/empty states), `KeyValueGrid`, `AlertNotice`, and `SectionPlaceholder`.
- **Routes Wired:** `/` and `/dashboard` render the Overview telemetry inside the Mission Control shell. All 7 sub-routes (`/dashboard/{stations,network,corrections,rtcm,ntrip,diagnostics,administration}`) now render dedicated read-only monitoring views; no placeholder route remains.

---

## 4. Stage 13C — Full Mission Control Overview Dashboard (Completed)

Built directly on the Stage 13B shell, design tokens, and centralised API client without duplicating components or modifying backend APIs:

### 4.1 Geodetic Coordinate Transformation (`apps/web/lib/geodesy.ts`)
- Implemented Bowring iterative **GRS80** (`a = 6378137.0 m`, `1/f = 298.257222101`) ECEF-to-geodetic conversion matching published `docs/research/b04_station_coordinate_catalogue.csv` coordinates to `< 1e-7 deg` and `< 2 mm` across Nigerian stations (`OSGF`, `ABUZ`, `BKFP`, `MDGR`, `ULAG`, `RUST`).
- Fail-closed parser (`parseEcefStrings`, `extractVerifiedStationCoordinate`) rejects blank, non-finite, or implausible coordinates; prefers the latest `truth_ready = true` verified epoch (`2011_DEC IGS08` over `2011_MAR IGS05`), flags stations with partial unverified epochs (e.g., `RUST` `2011_DEC: UNVERIFIED`), and omits stations with zero verified epochs rather than placing them arbitrarily.

### 4.2 Renderer-Independent Offline SVG Nigeria GNSS Map (`apps/web/components/map/`)
- `types.ts`: Renderer-independent contract (`MapStationFeature`, `GnssMapRendererProps`, `GnssNetworkMapProps`) enabling future MapLibre GL substitution without redesigning parent views or state.
- `nigeria-boundary.ts`: Offline simplified Nigeria international boundary polygon, `2°` graticule, cosine-latitude-corrected equirectangular projection (referenced at `9.0°N`), and calibrated `200 km` scale bar with zero external tile or network dependencies.
- `SvgNigeriaMapRenderer.tsx` & `GnssNetworkMap.tsx`: Prominent geographic viewport plotting verified API stations only, visually distinguishing archive-verified (live disconnected), partial-unverified-epoch, live-connected, and selected markers (zero fabricated coverage rings). Includes keyboard-accessible selection (`Enter`/`Space`) synced bidirectionally with the Reference Stations roster and an inline Selected Station Inspector displaying GRS80 geodetic coordinates, raw ECEF `(X, Y, Z)`, receiver/antenna metadata, and multi-epoch provenance badges.

### 4.3 Mission Control Overview Modules (`apps/web/components/overview/` & `apps/web/app/ops-dashboard.tsx`)
1. **Network Statistics Strip:** 8 KPI tiles backed strictly by verified API counts (`Registered Stations`, `Connected Live Streams`, `Receiving Observations [UNAVAILABLE]`, `Offline / Disconnected`, `Available Mountpoints`, `Active NTRIP Clients`, `RTCM Frames Streamed`, `Open Security Findings`).
2. **GNSS Network Map + Reference Stations Roster (`StationSummaryPanel.tsx`):** Prominent focal hero row separating catalogue registration, Stage B live CORS authorization (`BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS`), live stream connection (`0`), and observation reception (`NOT AVAILABLE`).
3. **Nine-Subsystem Health Matrix (`SubsystemHealthMatrix.tsx`):** Explicit monitoring cards for API Control Plane, PostgreSQL/PostGIS, NATS JetStream, Redis Cache (`UNKNOWN · NOT MONITORED`), GNSS Ingestion (`BLOCKED`), Station Monitoring (`UNAVAILABLE · NO LIVE DAEMON`), Correction Processing (`BLOCKED`), RTCM Services, and NTRIP Caster — keeping API connectivity strictly separated from GNSS/infrastructure health.
4. **Correction Service Summary (`CorrectionSummaryPanel.tsx`):** Dedicated cards for Single-Base RTK, Network RTK, and VRS preserving `OPERATIONAL APPROVAL: FORBIDDEN`, `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, active blockers, and research-only classification for Experimental Fixed-VRS & Causal B-05.
5. **RTCM Telemetry (`RtcmTelemetryPanel.tsx`):** Full message-family maturity table distinguishing `SYNTHETICALLY VALIDATED` vs. `DECLARED ONLY` vs. observed caster counts, encoder counters, CRC-24Q failures, and transport frame health.
6. **NTRIP Activity (`NtripActivityPanel.tsx`):** Loopback caster bind/boundary (`127.0.0.1`), mountpoint catalogue (`SYNTHETIC_ONLY` / `EXPERIMENTAL_VRS_ONLY`), client counters, cumulative bytes/frames, auth/connection errors, and explicit `LOCAL_LOOPBACK` vs. Stage B `BLOCKED_EXTERNAL_ACCESS` separation.
7. **Recent System Events (`RecentEventsPanel.tsx`):** Redacted caster fault ring buffer (`/api/v1/diagnostics/errors`), EventBus counters, Phase 15 security gate summary, and five-dimension caster health — zero fabricated historical events.

---

## 5. Stage 13C Visual Redesign — SCADA / Mission Control Refinement (Completed)

Visual review of the initial Stage 13C render exposed both a real browser runtime defect and several SaaS-like layout problems:
- **Browser Runtime Bug Fixed (`apps/web/lib/api/client.ts`):** Detached `options.fetchImpl ?? globalThis.fetch` threw `TypeError: Failed to execute 'fetch' on 'Window': Illegal invocation` in real Chromium/Firefox browsers (masked by mocked `fetchImpl` in Vitest). Wrapped default `globalThis.fetch` safely and added a strict `this === globalThis` regression test in `apps/web/tests/api-client.test.ts`.
- **Host Startup Bug Fixed (`apps/web/package.json`):** Added `NEXT_TEST_WASM=1` to both `dev` and `start` scripts to prevent `@next/swc` `SIGBUS` crashes on the first incoming HTTP request.
- **Visual System & Density Overhaul (`apps/web/app/style.css`, `TopBar.tsx`, `OperationalSafetyBar.tsx`, `ops-dashboard.tsx`, `components/overview/*`):**
  - Replaced the 8-card KPI grid (which wrapped 6+2 with overflowing pills) with a single unified hairline-divided **8-cell Network Telemetry Instrument Bar** (`8×1` desktop / `4×2` tablet / `2×4` mobile, zero orphan rows, zero badge overflow).
  - Compacted the Global Control Header and Operational Safety Annunciator Strip (`2px` corners, crisp hairline borders, inline monochrome indicators) so the **Primary Monitoring Workspace** appears immediately above the fold.
  - Promoted the **Offline SVG Nigeria GNSS Map** (`780×540`, 4-edge degree bezel, `1°` minor + `2°` major graticule, Nigeria border halo, subtle Niger/Benue river hydrography, corner HUD overlays, alternating survey scale bar, geodetic monument crosshairs & selected ID plaque) alongside a **Docked Right Telemetry Rail** pairing `StationInspectorPanel` + dense `StationSummaryPanel`.
  - Converted the **Nine-Subsystem Health Matrix** into a unified `1px`-ruled `3×3` SCADA annunciator grid with left status bars.
  - Replaced the cramped overflowing 3-card Correction Service grid with a dense, aligned **SCADA Service Matrix Table** (`Single-Base RTK`, `Network RTK`, `VRS`), and compacted `RtcmTelemetryPanel`, `NtripActivityPanel`, and `RecentEventsPanel` with inline counter strips and sticky-header scrollable tables.

---

## 6. Stage 13D — Dedicated Monitoring Routes (Completed)

- **Reference Stations:** provenance catalogue, lifecycle-state separation (registered / verified / authorized / connected / receiving observations), search and filters, on-demand station detail fetch, explicit unavailable states.
- **GNSS Network:** offline GRS80 SVG map with verified stations only, keyboard selection, epoch filter, roster/map synchronisation, exact ECEF chord distance, zero fabricated coverage geometry.
- **Correction Engine:** five correction pathways, fail-closed policy/blocker display, operational/research separation, preserved `OPERATIONAL APPROVAL: FORBIDDEN`.
- **RTCM Monitor:** 12-family lifecycle matrix (`Declared`, `Implemented`, `Validated`, `Generated`, `Recorded/Decoded`, `Actively Streamed`), category filters, provenance inspector, CRC/frame health.
- **NTRIP Management:** loopback boundary, mountpoint provenance, client sessions, auth/connection counters, zero credential exposure.
- **Diagnostics:** nine-subsystem matrix (Redis `UNKNOWN`, Station Monitoring `UNAVAILABLE`), eleven probes, filterable redacted fault log.
- **Administration:** strictly read-only configuration/route manifest with zero mutation inputs and `READ-ONLY NO AUTH (LAB)` status.

## 7. Stage 13E — Mission Control 2.0 Visual Refactor & QA (Completed)

- Tightened design tokens (`--text-dim #8b909a`, sidebar `168px`, panel titles `13px/500`, status pills `10px/600/3px`).
- Fixed solid status-table cells to use white text on contrast-safe darkened fills (`--on-solid` plus `--ok/warn/err/info/neutral-solid`).
- Removed responsive rules that hid the clock strip, `Last Data Received`, safety gates, and the auth pill. The top bar now wraps at `1360px`; the safety bar wraps and never abbreviates labels.
- Mapped `HEALTHY` status badges to the green `ok` variant.
- Reduced the nine-subsystem matrix to five columns on desktop, two at `760px`, one at `520px`.
- Centralised chart theme tokens; no charts fabricated.
- Browser QA (headless Chromium at `1440×900`, `1280×800`, `1024×768`, `390×844`) reported zero page errors, zero horizontal overflow, no truncated nav labels or page titles, and all clock/auth/safety fields visible.
- Verification: Vitest `38/38`, ESLint clean, `tsc --noEmit` clean, Next.js production build `11/11` static pages, `git diff --check` clean.

## 8. Roadmap (Remaining)

- Phase 13 review/approval, then merge decision by the project owner.
- Bundle licensed Inter/JetBrains Mono assets if approved.
- Add charts only when the read-only API exposes real time-series history.
- Live CORS, operational VRS/RTCM/NTRIP, and field validation remain blocked.
