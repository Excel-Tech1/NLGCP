# NLGCP CP-01 — Customer Portal Frontend Foundation Handover

**Checkpoint:** CP-01 frontend foundation complete for review

**Branch:** `phase13/customer-portal` (pre-existing branch at `2706354`; changes committed locally for review)

**Baseline:** `2706354 Complete NLGCP-E2E-01 integrated end-to-end system validation`

**Operations branch:** `phase13/operations-centre-dashboard` (ref remains at baseline; Mission Control 2.0 work is included in this branch's local commit)

**Frozen research branch:** `research/nlgcp-14-day-beta-sprint` @ `2706354` (untouched)

**Git operations:** local commits for review; zero pushes, merges, rebases, or amends performed

---

## 1. Delivered Scope

CP-01 adds a separate customer-facing portal to the existing Next.js application while preserving the Operations Centre. It is a frontend prototype with typed demonstration data and local interactions only.

### Customer portal routes

| Route | Page | State represented |
|---|---|---|
| `/portal` | Overview | Account, subscription, services, devices, recent activity |
| `/portal/corrections` | Correction services | Single-Base RTK, Network RTK, VRS with conservative availability |
| `/portal/ntrip` | NTRIP connection | Placeholder credentials, receiver setup, technical limits, connection states |
| `/portal/devices` | My Devices | Device register, search, status filter, local add/edit/remove |
| `/portal/usage` | Usage & Activity | Session history, filters, usage summary, error history |
| `/portal/subscriptions` | Subscriptions | Placeholder plan, validity dates, plan comparison, payment boundary |
| `/portal/support` | Support Centre | Local request form, local ticket list, knowledge-base filters |
| `/portal/settings` | Account Settings | Profile/organisation validation, password rules, local preferences, session boundary |

### Authentication prototype routes

| Route | Page | State represented |
|---|---|---|
| `/login` | Sign in | Validation only; explicit “authentication is not implemented” result |
| `/register` | Request customer access | Validation only; explicit “no account was created” result |
| `/forgot-password` | Reset access | Validation only; explicit “no reset email was sent” result |

No route claims a real customer session, entitlement, provisioned mountpoint, live NTRIP session, live correction service, or payment capability.

---

## 2. Architecture and Separation from Operations Centre

- Customer routes live under `apps/web/app/(customer)/`, a Next.js route group with its own metadata, layout, and CSS import.
- `apps/web/components/shell/AppChrome.tsx` is path-aware:
  - `/portal`, `/portal/*`, `/login`, `/register`, and `/forgot-password` render standalone customer children.
  - All other routes retain `TelemetryProvider` and `MissionControlShell`.
- This avoids multiple root layouts while keeping the customer portal visually and structurally separate from the Operations Centre.
- Only shared change to the existing shell path is the root layout now rendering `AppChrome`; Operations pages, views, shell components, API client, tests, and `app/style.css` were not refactored for CP-01.
- Customer CSS is scoped under `.cp-root` so portal tokens cannot override Operations Centre root tokens, including `--accent`.
- No new dependencies, external fonts, chart libraries, icon packages, or assets were added.
- Customer route metadata is `noindex, nofollow` and uses the `NLGCP Customer Portal` title template.

---

## 3. Design System

Defined in `apps/web/app/(customer)/customer-portal.css` under `.cp-root`:

```css
--background: #ffffff;
--surface: #ffffff;
--surface-secondary: #f7f7f7;
--surface-hover: #ededed;

--text-primary: #111111;
--text-secondary: #737373;
--text-muted: #999999;

--border: #e5e5e5;
--border-strong: #d4d4d4;

--button-primary: #111111;
--button-primary-text: #ffffff;

--accent: #111111;
--accent-hover: #333333;

--vanilla-orange: #e8a13b;
--vanilla-orange-strong: #c67f1e;
--vanilla-orange-ink: #111111;

--status-success: #238636;
--status-warning: #c77818;
--status-error: #cf3030;
--status-info: #2563eb;

--radius-sm: 4px;
--radius-md: 8px;
```

- Light monochrome content surface with a fixed dark navigation sidebar and functional status colours used sparingly.
- Vanilla orange (`#e8a13b`) is the brand accent: sidebar logo and active navigation marker/icon, avatar and notification badges, primary actions, selected services/plans, active tab underlines, unread indicators, and authentication-brand accents. Orange fills use dark ink, while borders and underlines on white use the darker `#c67f1e` for contrast. Functional success/warning/error/info colours remain distinct and semantically reserved.
- Compact panels, hairline borders, restrained radii, no gradients, no glows, no glass effects, and no oversized marketing cards.
- Responsive breakpoints at `1280px`, `1100px`, `1024px`, `760px`, and `480px`; reduced-motion support included.
- Mobile sidebar drawer with backdrop, Escape dismissal, and accessible expanded state.
- Visible keyboard focus, skip link, semantic tables, labelled forms, and status text that does not rely on colour alone.

---

## 4. Data and Local Interaction Model

Shared typed data is under `apps/web/lib/portal/`:

- `types.ts`: customer, organisation, subscription, correction service, NTRIP, device, session, usage, support ticket, notification, preferences, knowledge article, and activity types.
- `demo-data.ts`: `DEMO_REFERENCE_DATE = "2026-11-30"` and all demonstration records.
- `format.ts`: date, time, duration, account type, session result, category, and priority formatting.

`PortalDemoProvider` supplies in-memory state and actions for:

- add, edit, and remove device;
- submit local support ticket;
- mark one or all notifications read;
- select a correction service for comparison;
- update notification preferences.

Local interactions explicitly state that records reset on reload and are not sent to a backend. The provider is scoped to `app/(customer)/portal/layout.tsx`; authentication pages do not require it.

---

## 5. Scientific, Security, and Commercial Boundaries

- No backend, API route, database, authentication, session, payment, provisioning, or NTRIP service was added or changed.
- NTRIP credentials are fabricated placeholders (`DEMO-NOT-A-SECRET`); the UI warns users never to enter real credentials.
- Passwords are never stored, hashed, transmitted, or accepted as real authentication.
- Service availability is deliberately conservative: no service is shown as commercially operational or provisioned.
- VRS remains experimental; no operational approval or RTK accuracy is claimed.
- The Operations Centre scientific and operational gates are unchanged, including `OPERATIONAL APPROVAL: FORBIDDEN`, `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, and `SYNTHETICALLY_VALIDATED`.
- No raw GNSS data, reference frame, scientific threshold, or derived scientific evidence was touched.

---

## 6. Verification Evidence

| Check | Command | Observed result |
|---|---|---|
| TypeScript | `npm run typecheck` | PASS — exit `0` |
| ESLint | `npm run lint` | PASS — exit `0`, `--max-warnings=0` |
| Full web tests | `npm run test` | PASS — `10` files, `60/60` tests |
| CP-01 tests | `npx vitest run tests/customer-portal-{shell,pages,auth}.test.tsx` | PASS — `22/22` new tests |
| Production build | `npm run build` | PASS — compiled, typechecked, and statically generated all customer/auth routes plus existing Operations routes |
| Route smoke QA | Production server on `127.0.0.1:3199`, fetch all 11 customer/auth routes plus `/dashboard` | PASS — all 11 customer/auth routes HTTP `200`; customer HTML contains route content and `noindex`, no `OPERATIONAL APPROVAL: FORBIDDEN`, no `Mission Control Sections`; `/dashboard` still contains Ops safety bar, Mission Control navigation, and `Reference Stations` |
| Diff hygiene | `git diff --check` | PASS |

The test suite covers shell navigation and active routes, notifications, profile menu, mobile drawer, all eight pages, correction selection, NTRIP copy/password/tabs, device validation and local add, usage filtering and empty state, support validation and local ticket, knowledge filters, plan comparison, settings validation, all three auth prototypes, and path-aware `AppChrome`.

### Visual QA limitation

No local Chromium, Playwright, or Puppeteer installation is available in this environment. Screenshot-based desktop/mobile visual QA and scroll-overflow inspection were therefore not performed and are not claimed. The responsive CSS is implemented, typechecked, built, and route-smoke-tested, but must be reviewed in a browser before CP-01 visual acceptance.

---

## 7. Files

### Added

- `apps/web/app/(customer)/customer-portal.css`
- `apps/web/app/(customer)/layout.tsx`
- `apps/web/app/(customer)/portal/layout.tsx`
- `apps/web/app/(customer)/portal/loading.tsx`
- `apps/web/app/(customer)/portal/{page.tsx,corrections,ntrip,devices,usage,subscriptions,support,settings}/page.tsx`
- `apps/web/app/(customer)/{login,register,forgot-password}/page.tsx`
- `apps/web/components/portal/PortalDemoProvider.tsx`
- `apps/web/components/portal/PortalIcon.tsx`
- `apps/web/components/portal/PortalPrimitives.tsx`
- `apps/web/components/portal/PortalShell.tsx`
- `apps/web/components/portal/nav-config.ts`
- `apps/web/components/portal/pages/*.tsx` (8 page components)
- `apps/web/components/portal/auth/*.tsx` (`AuthShell`, login, registration, forgot password)
- `apps/web/lib/portal/format.ts`
- `apps/web/tests/customer-portal-shell.test.tsx`
- `apps/web/tests/customer-portal-pages.test.tsx`
- `apps/web/tests/customer-portal-auth.test.tsx`
- `docs/customer-portal/cp01_customer_portal_handover.md`

### Modified

- `apps/web/app/layout.tsx` — renders `AppChrome`.
- `apps/web/components/shell/AppChrome.tsx` — new shared path-aware chrome.
- `apps/web/lib/portal/types.ts` — existing untracked portal types reused and extended with `DemoPortalState`.
- `apps/web/lib/portal/demo-data.ts` — existing untracked demo records reused.
- `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md` — CP-01 status and evidence.

### Preserved without CP-01 refactoring

- `apps/web/app/style.css`
- `apps/web/app/ops-dashboard.tsx`
- `apps/web/app/dashboard/**`
- `apps/web/components/shell|views|overview|map|ui/**`
- Existing Operations tests and Phase 13 documentation.

---

## 8. Reproduction

```bash
cd apps/web
npm run typecheck
npm run lint
npm run test
npm run build
npm run start -- -p 3199
```

Inspect:

- `http://127.0.0.1:3199/portal`
- `http://127.0.0.1:3199/portal/corrections`
- `http://127.0.0.1:3199/portal/ntrip`
- `http://127.0.0.1:3199/portal/devices`
- `http://127.0.0.1:3199/portal/usage`
- `http://127.0.0.1:3199/portal/subscriptions`
- `http://127.0.0.1:3199/portal/support`
- `http://127.0.0.1:3199/portal/settings`
- `http://127.0.0.1:3199/login`
- `http://127.0.0.1:3199/register`
- `http://127.0.0.1:3199/forgot-password`
- `http://127.0.0.1:3199/dashboard` for Operations regression

---

## 9. Known Limitations and Follow-ups

1. CP-01 is a frontend prototype. Authentication, registration, password reset, sessions, billing, entitlements, device APIs, support delivery, and NTRIP provisioning are not implemented.
2. Local device, ticket, notification, preference, and service selections reset on reload.
3. No screenshot-based visual QA was possible without a local browser; perform desktop/mobile review at `1440`, `1280`, `1024`, `768`, `390`, and `360` widths before acceptance.
4. Customer metadata is correctly noindex, but the root document metadata remains Operations-specific until nested metadata resolves; verify page titles in a browser.
5. The portal content has no dark mode; the design is a light monochrome content surface with a fixed dark navigation sidebar.
6. No charts or live usage series are shown; demonstration records are static fixtures.
7. CP-01 and Operations frontend changes are committed locally for review; no merge or deployment is authorised.

---

## 10. Recommended Review Order

1. Run the reproduction commands and confirm the full `60/60` suite.
2. Review `/portal`, `/portal/ntrip`, `/portal/devices`, and `/portal/support` for the most interactive states.
3. Review all auth pages for explicit prototype-only messaging.
4. Confirm `/dashboard` retains Operations Mission Control and safety gates.
5. Perform browser-based responsive and visual QA, then record evidence.
6. Approve or reject CP-01 before any commit, merge, backend integration, or production authentication work.
