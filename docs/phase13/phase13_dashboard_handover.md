# NLGCP Phase 13 — Operations Centre Dashboard Handover (Mission Control 2.0)

**Checkpoint:** Stage 13A (audit) + Stage 13B (design system/shell) + Stage 13C (Overview) + Stage 13D (seven dedicated monitoring routes) + Stage 13E (visual/responsive QA)

**Branch:** `phase13/operations-centre-dashboard` (ref remains at `2706354`; Mission Control 2.0 work is committed locally on `phase13/customer-portal` for review)

**Frozen Research Branch:** `research/nlgcp-14-day-beta-sprint` @ `2706354` (untouched; zero pushes, merges, rebases, or amends)
**Implementation Log:** `docs/phase13/phase13_dashboard_implementation.md`

---

## 1. Delivered Scope

The read-only Operations Centre now has a complete Mission Control 2.0 shell and eight navigable dashboard routes:

| Route | View | Primary data source |
|---|---|---|
| `/` and `/dashboard` | Mission Control Overview | All 12 read-only endpoints |
| `/dashboard/stations` | Reference Stations | `/api/v1/stations`, `/api/v1/stations/{id}` |
| `/dashboard/network` | GNSS Network Map | `/api/v1/stations` |
| `/dashboard/corrections` | Correction Engine | `/api/v1/correction/engine/status`, `/api/v1/readiness/scientific` |
| `/dashboard/rtcm` | RTCM Monitor | `/api/v1/correction/rtcm/stats`, `/api/v1/caster/status` |
| `/dashboard/ntrip` | NTRIP Management | `/api/v1/caster/status`, `/mountpoints`, `/clients` |
| `/dashboard/diagnostics` | Engineering Diagnostics | `/api/v1/health/summary`, `/api/v1/diagnostics`, `/errors` |
| `/dashboard/administration` | Administration (Read-Only) | `/api/v1/health/summary`, `/api/v1/readiness/scientific` |

No placeholder routes remain. `SectionPlaceholder` is retained as unused legacy code only; no route imports it.

---

## 2. Design System

Centralised in `apps/web/app/style.css`:

```css
--bg: #16171b;          --panel: #1f2127;       --border: #2c2f36;
--text: #e6e8ec;        --text-dim: #8b909a;    --accent: #2f9bff;
--info: #4c8dff;        --ok: #3fb950;          --warn: #e8833a;
--err: #e5484d;         --radius: 6px;
--font-ui: "Inter", system-ui, ...;
--font-mono: "JetBrains Mono", ui-monospace, ...;
```

- Compact sidebar `168px` (approximately `160px`; widened only enough to prevent truncation of `Reference Stations`, `Correction Engine`, and `NTRIP Management`).
- Top bar `46px`; safety annunciator `32px` desktop.
- Panel titles `13px / 500`; body text `12px`; tables `11px`; status pills `10px / 600 / 3px`.
- Table rows are `24–28px` with sticky headers, hairline separators, compact padding, horizontal overflow containment, and white-on-solid status cells. Solid fills are darkened with `color-mix(..., var(--bg))` so white text remains above 4.5:1 contrast.
- Mono/tabular numerals for IDs, coordinates, timestamps, RTCM IDs, endpoints, and status codes.
- Chart theme tokens are defined centrally (`--chart-grid`, `--chart-axis`, `--chart-tooltip-*`, `--chart-line-width`, `--chart-1..4`) for future charts. No chart is rendered because no time-series data exists in the read-only API; none was fabricated.

---

## 3. Responsive Behaviour and Visibility Rules

- `1440px+`: single-row top bar; page title, platform/API state, all three timestamps, auth mode, and controls visible.
- `1360px` and below: top bar wraps to a second row; the full clock strip moves to its own row; the safety bar becomes non-sticky so it cannot overlap the taller header.
- `1024px`/`960px`: sidebar becomes a mobile drawer; main grids collapse.
- `760px`: panels and telemetry strips stack; safety gates wrap and remain fully visible; `READ-ONLY · NO AUTH (LAB)` remains visible.
- `520px`: single-column telemetry and SCADA cells; clock items wrap.
- No safety label is hidden or abbreviated at any breakpoint. The previous `display:none` rules for the clock strip, `Last Data Received`, safety gates, and the auth pill were removed.

---

## 4. Preserved Operational Safety & Scientific Honesty

- `OPERATIONAL APPROVAL: FORBIDDEN`; `BEST = ZERO`; `VRS_GEOMETRY_ONLY`; `SYNTHETICALLY_VALIDATED`; `NOT_ASSESSED`; `Observability & Research Control Plane Only`.
- `READ-ONLY · NO AUTH (LAB)`, `LOCAL_LOOPBACK`, `API UNAVAILABLE`, `CONTROL PLANE OFFLINE`.
- Redis Cache remains `UNKNOWN / NOT MONITORED`; Station Monitoring remains `UNAVAILABLE / NO LIVE DAEMON`; no health is inferred from API reachability.
- Empty/error states explicitly state that telemetry is unavailable. Zero fabricated coordinates, coverage rings, observations, counts, events, charts, or operational approvals.
- No backend, API, scientific algorithm, raw archive, reference frame, or threshold was modified.

---

## 5. Verification Evidence

| Check | Command | Observed result |
|---|---|---|
| Unit/component tests | `npm --prefix apps/web test` | PASS — 7 files, 38 tests |
| ESLint | `npm --prefix apps/web run lint` | PASS — exit 0, `--max-warnings=0` |
| TypeScript | `npm --prefix apps/web run typecheck` | PASS — exit 0 |
| Production build | `npm --prefix apps/web run build` | PASS — 11/11 static pages, all 8 dashboard routes |
| Browser QA | Headless Chromium via Playwright, `1440×900`, `1280×800`, `1024×768`, `390×844` | PASS — no page errors, no horizontal overflow, no truncated nav labels/page titles, all clock/auth/safety fields visible on every route |
| E2E-14 SSR contract | Rendered `/` HTML inspected | PASS — `OPERATIONAL APPROVAL: FORBIDDEN`, `Reference Stations`, `RTCM &amp; NTRIP` present; `99%` and literal `OPERATIONAL_APPROVED` absent |
| Diff hygiene | `git diff --check` | PASS — no whitespace errors |

The API was not running during visual QA, so the browser check also exercised the honest `API UNAVAILABLE` / `Failed to fetch` / `Loading telemetry` paths without fabricated fallbacks.

---

## 6. Files

**Modified:** `apps/web/app/style.css`, `apps/web/app/layout.tsx`, `apps/web/app/ops-dashboard.tsx`, `apps/web/components/ui/StatusBadge.tsx`, `apps/web/package.json`, `apps/web/package-lock.json`, `apps/web/tsconfig.tsbuildinfo` (generated).

**Added (untracked):** `apps/web/app/dashboard/**`, `apps/web/components/**`, `apps/web/lib/**`, `apps/web/tests/**`, `apps/web/vitest.config.ts`, `docs/phase13/**`.

**Pre-existing unrelated working-tree note:** `apps/web/lib/portal/{types,demo-data}.ts` are unused customer-portal artefacts carried in the working tree. A missing `SERVICE` member was added to the `ActivityEvent.kind` union so the shared TypeScript/build gate can pass; no Operations Centre behaviour depends on those files.

---

## 7. Known Limitations / Follow-ups

1. **Fonts:** the design specifies Inter and JetBrains Mono. No font files are bundled and no build-time/external font dependency was added. The stacks fall back to system UI/monospace fonts; visual QA confirms the fallback remains legible and compact. Bundling licensed font files is a future asset task.
2. **Charts:** no charts are rendered because the API exposes no time-series history. Tokens are ready; fabricating series is prohibited.
3. **Real-time data:** all views require the loopback FastAPI control plane at `http://127.0.0.1:8000`. Without it, every panel shows explicit unavailable/empty states.
4. **Live CORS, operational VRS/RTCM/NTRIP, and field accuracy remain blocked** exactly as before.
5. **No push** was performed; changes are committed locally for review on `phase13/customer-portal`, while the `phase13/operations-centre-dashboard` ref remains at baseline.

---

## 8. Reproduction

```bash
cd apps/web
npm run test
npm run lint
npm run typecheck
npm run build
npm run start -- -p 13000
# inspect http://127.0.0.1:13000/dashboard and all seven sub-routes
```
