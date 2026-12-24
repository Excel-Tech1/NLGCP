# NLGCP Mission Control — UI/UX Designer Brief

**Purpose:** Everything an external UI/UX designer needs to design (or redesign)
the NLGCP dashboard with confidence — what the product is, who uses it, what
already exists, what the screens must show, and the rules that must never be
broken. Please read §1–§3 and §7 before opening Figma.

**Status of this brief:** snapshot of the working codebase on 2026-12-24
(branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994b`, plus
uncommitted work). Routes, labels and endpoint names below are taken from the
running code, not aspirational copy. If anything here conflicts with a later
instruction from the project owner, the owner instruction wins — flag the
conflict rather than silently resolving it.

**Accompanying documents (for the designer, in order):**

1. This brief.
2. Screenshots captured by the owner (§16 lists exactly which ones to ask for).
3. `research/sprint-2026/MC_03_OVERVIEW_PANEL_AUDIT.md` — why the Overview
   panels are arranged as they are, and the fail-closed doctrine in §7.
4. `docs/phase13/phase13_dashboard_handover.md` — earlier dashboard handover
   (some design values there are superseded by the Fluent 2 layer in §9;
   routes/component inventory still apply).

---

## 1. The ask, in one page

NLGCP (Nigeria Localised GNSS Correction Platform) is a research platform for
building and validating a Nigerian GNSS reference-station correction service.
Its web UI, **Mission Control**, is an operator/supervisor console for
observing the state of that research system: reference stations, processing
runs, recorded-data replay, RTCM/NTRIP lab streams, infrastructure, security
findings, and experiments.

Mission Control already exists and works. It was restyled onto Microsoft's
Azure/Fluent 2 token system on 2026-12-23. We are engaging a designer because
"works" is not the same as "clear": the Overview stacks 13+ panels, four of
which recompute overlapping status truths, and a dense telemetry console needs
better hierarchy, grouping, and scannability — **without ever inventing data
or implying the system is operational when it is not.**

Your job, in phases:

| Phase | Deliverable |
|---|---|
| A — Audit & concept | Review of the current screens against §5–§7; a concept direction for the shell + Overview hierarchy (how the operator gets their "10-second answer"), with open questions answered or escalated (§14). |
| B — Overview redesign | Hi-fi, annotated design for `/dashboard` (Overview) including *every* state in §8, responsive behaviour, and a merged platform-status presentation (see §5.2). This is the priority screen. |
| C — Systematise | The remaining six workspaces (§5.1) brought into the same system; supervisor sign-in (§5.3); a component-and-state matrix mapped to the existing UI primitives (§11); design tokens as named variables we can implement as CSS custom properties (§9). |
| D — Handoff | Figma (or equivalent) files with tokens/variables, component states, breakpoints, accessibility annotations, and a redline/implementation note per screen. Interactive prototype for the 3–4 key flows in §15 is a plus. |

**Out of scope for this engagement:** backend or API changes, GNSS/scientific
algorithms, live public deployment, customer billing/accounts, and any claim
that the platform is operational (§2, §13). If a design idea needs new data,
prototype the *presentation* and label the data requirement explicitly —
never fake the data to make a mockup look finished (§8.3).

**Assumption to confirm with the owner at kickoff:** the primary surface is
Mission Control (`/dashboard`). The Customer Portal (`/portal`, §4.2) is a
separate prototype with its own visual identity; it is documented here only
so the two are not conflated. Confirm whether it is in your scope before
designing for it.

---

## 2. What NLGCP is — and is not

This section is the most important in the brief. Designs for this product
fail in a predictable way: they make a research platform look like a finished
commercial service. Please internalise the right-hand column.

| NLGCP **is** | NLGCP **is not** (today) |
|---|---|
| A research & validation platform for a future Nigerian GNSS correction service (NIGNET-anchored reference stations → network processing → RTCM corrections → NTRIP → rover). | A live, operational correction service. There is **no live CORS feed**, no public NTRIP caster, and no field-validated rover. |
| Running locally / in a lab ("loopback" `127.0.0.1` topology), with recorded historical datasets replayed through the pipeline. | Serving real-time corrections to customers. "Real-time" in the codebase means loopback lab streams and recorded replay, labelled as such. |
| Honest about evidence: every panel distinguishes verified archive data, recorded replay, synthetic test data, and unavailable data. | Able to claim centimetre accuracy, nationwide coverage, or any accuracy/coverage figure in its UI copy. Archived experiment results exist in reports, not as live promises. |

**The product invariant, rendered on every Mission Control page in a
persistent safety bar:**

> `OPERATIONAL APPROVAL: FORBIDDEN` — Observability & Research Control Plane Only
> · ATMOS `BEST = ZERO` · VRS `VRS_GEOMETRY_ONLY`
> · RTCM MAX `SYNTHETICALLY_VALIDATED` · VALIDITY `NOT_ASSESSED`

This is not decoration and it is not a disclaimer to be minimised. It is the
product's core truth, it must remain **always visible at every viewport**
(currently never hidden or abbreviated at any breakpoint), and any redesign
must give it at least its current prominence. Equivalent always-visible
NOT-LIVE / ARCHIVED labelling exists on the replay, processing, and
software-rover surfaces (§7.4).

---

## 3. Who uses Mission Control

Derived from the existing screens and workflows — please validate or
challenge these with the owner rather than treating them as researched
personas:

| User | Their job on Mission Control | What "good" looks like for them |
|---|---|---|
| **Supervisor / operator** (signs in at `/supervisor-login`; the only authenticated role today) | Answer, within seconds: *is the control plane up, what is degraded/blocked, which stations are usable, is anything running?* Then drill into a workspace. Occasionally triggers gated replay/processing controls (§12). | Platform truth first, one authoritative status story, no contradictory panels, obvious retry/refresh, nothing requires reading a paragraph to find a fault. |
| **Researcher / engineer** | Inspect archived experiment runs, datasets, replay and processing results, RTCM message families, security findings; verify provenance before citing a result. | Provenance and evidence quality are unmissable; "archived" never looks "live"; downloads and run manifests are findable; exact values (hashes, timestamps, counts) are copyable and tabular. |
| **Reviewer / auditor** (occasional) | Check that the platform is not overstating itself: safety bar, security register, architecture inventory, capability gates. | Forbidden/blocked states are presented as first-class information, not errors to hide; capability claims and their evidence source are traceable. |

Explicitly **not** the audience: paying customers, the general public, or
rover end-users. Those would use a future Customer Portal (§4.2) and any
public-facing design must be commissioned separately, with claims reviewed.

Usage context to design for: a desktop-first, dense telemetry console (the
Azure-portal point of reference), used for long sessions, often with the API
*down* or *partially* responding during development — the "everything is
unavailable" state is a normal, designed state of this product, not an edge
case (§8).

---

## 4. The two web surfaces (do not conflate them)

### 4.1 Mission Control — `/dashboard` (primary, this brief)

- Supervisor/operator console. Gated by a supervisor sign-in in deployed
  builds (§5.3); in lab builds it may run without a password.
- Light theme, Azure/Fluent 2 tokens (§9). Dense, compact, tabular.
- Mostly **read-only**: it displays control-plane API state. A small set of
  control actions (replay lifecycle, processing runs) exist behind a
  server-side gated proxy (§12) — the browser never holds a token.
- Routes and panels: §5.

### 4.2 Customer Portal — `/portal` (separate prototype, context only)

A customer-facing prototype (`/portal`, `/login`, `/register`,
`/forgot-password`) with its own scoped design: monochrome + vanilla-orange
accent, black sidebar, Inter/JetBrains Mono stacks (system fallbacks), local
demo state only — **no backend, no real auth, no payments, no NTRIP
provisioning**. Its tokens live in `customer-portal.css` under a `.cp-root`
scope and are deliberately independent of Mission Control tokens. If the
owner puts the Portal in scope, treat it as a second design system sharing
a brand, not as "more pages of the dashboard." Handover:
`docs/customer-portal/cp01_customer_portal_handover.md`.

---

## 5. Current Mission Control inventory

### 5.1 Workspaces and routes

Mission Control has **seven primary workspaces** in the left navigation.
Legacy detailed routes are preserved and highlight their parent workspace —
any redesign must keep every legacy URL working (bookmarks, tests, and
runbooks depend on them). If you propose new URLs, include a complete
old → new route map.

| # | Workspace (nav label) | Route | Legacy routes under it | What it shows |
|---|---|---|---|---|
| 1 | Overview | `/dashboard` | `/` (returns to Overview) | The 10-second answer: telemetry strip, Nigeria station map + inspector, platform status, capabilities, subsystem health, runtime/network, replay/processing summaries, correction/RTCM/NTRIP detail, recent events. §5.2. |
| 2 | GNSS Infrastructure | `/dashboard/infrastructure` | `/dashboard/stations`, `/dashboard/network` | Infrastructure probes (PostgreSQL/NATS/Redis/ingestor), station catalogue & detail, full network map. |
| 3 | Correction Services | `/dashboard/corrections` | `/dashboard/rtcm`, `/dashboard/ntrip` | Correction engine status & scientific-readiness gates; RTCM message-family lifecycle; NTRIP caster, mountpoints, clients. |
| 4 | Historical Replay | `/dashboard/replay` | — | Recorded-dataset replay: dataset explorer, replay status/lifecycle, logs, results. Explicitly NOT LIVE CORS. |
| 5 | Experiments & Research | `/dashboard/experiments` | `/dashboard/rover` | Experiment catalogue (research archive, read-only); software-rover archived results. Both explicitly archive-only. |
| 6 | Architecture | `/dashboard/architecture` | — | Audited component inventory of the actual system (what is implemented vs stub/planned). |
| 7 | Security & Governance | `/dashboard/security` | `/dashboard/diagnostics`, `/dashboard/administration` | Security findings register (open/resolved counts), engineering diagnostics & error log, read-only administration/configuration view. |

Shell elements present on every page (redesign must account for all):

- **Left sidebar** (196px; collapses to 52px icon rail): brand mark "NLGCP /
  Mission Control", the 7 nav items, footer meta (boundary `127.0.0.1`, API
  target, "Control Plane: READ-ONLY"), collapse control. On small screens it
  becomes a slide-over drawer with backdrop and Escape-to-close.
- **Top bar** (46px): org + page title; overall platform assessment badge
  (never HEALTHY — §7.2); API connectivity badge (`API n/17 · latency`);
  STALE badge when data ages out; fault-count badge; three timestamps
  (System Time UTC, Last API Update, Last Data Received); auth-mode pill;
  Auto-refresh (15s) toggle and Refresh button.
- **Safety bar** (32px, directly under the top bar): §2 invariant.
- **Skip link** ("Skip to main content") and full keyboard focus (§10).

### 5.2 Overview (`/dashboard`) — current zones and panels

Current order (platform truth first, per the MC-03 fix pass) — a redesign
may reorder, but must keep platform truth above lab/research detail:

1. **API alert banner** (only when unreachable/partial): e.g. "Control-plane
   API unreachable at … Displaying explicit NOT AVAILABLE / UNKNOWN states…
   Zero fabricated telemetry…" with Retry.
2. **Telemetry strip** — 8 compact cells: Stations (Cat) · Live Streams ·
   Observing · Disconnected · Mountpoints · NTRIP Clients · RTCM Streamed ·
   Sec Gate (P15). Each has label, mono value (or `N/A`), meta line, and a
   status LED. Attached-but-idle subsystems are DEGRADED, never HEALTHY on
   attachment alone.
3. **Primary workspace** — Nigeria map (verified coordinates only, custom
   SVG renderer, selectable station markers) + docked right rail:
   Station Inspector (selected station telemetry; prompts for selection —
   no silent default station) and Station Summary/roster.
4. **PlatformStatusPanel** and **CapabilityOverviewPanel** — endpoint/
   subsystem status and readiness-gated capabilities (historical archives,
   loopback NTRIP, live CORS = BLOCKED, production NRTK absent, etc.).
5. **SubsystemHealthMatrix** — PostgreSQL/NATS/Redis/ingestor live probes +
   station monitoring from `/stations/health`.
6. **RuntimeNetworkPanel** — supervisor attachments (caster, replay,
   processing), control-gate state, network-engine mode (geometry-only;
   attached = DEGRADED research/lab), connected-vs-usable station counts.
7. **HistoricalReplayPanel** + **GnssProcessingPanel** — compact lab-function
   summaries with NOT-LIVE banners (full surfaces in Replay workspace).
8. **CorrectionSummaryPanel** + **RtcmTelemetryPanel** — correction-mode
   gates (`BEST = ZERO`, `VRS_GEOMETRY_ONLY`), RTCM family maturity,
   encoded/streamed counters, CRC failures. Values are UNAVAILABLE when the
   backend is silent (except the safety-bar policy constants, §7.3).
9. **NtripActivityPanel** + **RecentEventsPanel** — caster/mountpoint/client
   state with provenance badges; bounded caster fault-event ring buffer
   (labelled by its actual scope).

Panels 4–8 above contain four overlapping status presentations
(PlatformStatus, Capability, Health Matrix, Correction Summary) that
recompute similar truths with different logic. **Merging these into one
ledger with clearly separated "health" (live-probed) and "capability"
(readiness-gated) sections is the single most valuable redesign move** —
it was designed in MC-03 and deferred only because the fix pass prioritised
correctness (§7). Your Overview concept should address this directly.

### 5.3 Supervisor sign-in (`/supervisor-login`)

A standalone, currently *unstyled-by-the-design-system* page (inline styles):
single password field, server-side verified, generic error on failure
("Sign-in failed. Check the password and try again."), 8-hour httpOnly
session, note that customer-portal accounts are separate. It needs a proper
design in Phase C, including: wrong-password state, throttled/locked-out
state (progressive delay then HTTP 429 after repeated failures — the UI
must explain waiting without leaking whether an account exists; there is a
single supervisor identity), session-expired return, and the post-login
destination. No registration, no password reset, no "sign in with…" — do
not design flows the system does not have.

---

## 6. The questions each screen must answer

Design hierarchy should follow these questions, in this order:

- **Overview:** Is the control plane up? What is blocked/degraded right now?
  Which stations exist, which are usable, which are unverified? Is anything
  running (replay/processing/caster), and is it lab-only?
- **GNSS Infrastructure:** What is connected (probes), what is the station
  catalogue truth (verified vs unverified coordinates, reference frame/epoch
  per station), and where are stations?
- **Correction Services:** Which correction/RTCM capabilities are actually
  validated, which are synthetic-only or declared-only, and what is the
  loopback caster doing (mountpoints, clients, frames, CRC)?
- **Historical Replay:** Which recorded datasets can be replayed, what is
  replaying now, and what did it produce? (Never presented as live.)
- **Experiments & Research:** What archived evidence exists (catalogues,
  rover runs) and what are its stated limitations? (Never presented as live.)
- **Architecture:** What components actually exist vs stub/planned?
- **Security & Governance:** How many findings are open, what are they,
  what is failing in diagnostics, and what is the read-only configuration?

---

## 7. Non-negotiable design doctrine (fail-closed)

These rules come from the MC-03 audit and are enforced by automated tests.
A design that violates them will be rejected regardless of aesthetics.
When in doubt, ask the owner — do not improvise.

### 7.1 Never fabricate

- No invented values, counts, charts, sparklines, coverage circles, map
  edges, "last seen" times, or placeholder telemetry. If the backend does
  not provide it, the UI shows `N/A`, `NOT AVAILABLE`, `UNKNOWN`, or an
  explicit empty state — by design, in every component.
- Mockups may use illustrative numbers **only** if visibly labelled as
  illustrative in the design file presentation; production copy must never
  ship placeholder metrics. Synthetic *test* data, where it appears in the
  product itself, is labelled "SYNTHETIC — NOT VALID FOR SCIENTIFIC
  RESULTS" or via provenance badges (§7.5).
- The Nigeria map plots **verified coordinates only**. No coverage-radius
  rings, no topology edges, no implied service coverage. Unverified stations
  must never be plotted as if verified.

### 7.2 Status is never "all healthy" by accident

- The overall platform assessment **can never render HEALTHY**. Its states
  are: `AWAITING TELEMETRY`, `CONTROL PLANE OFFLINE`, `PARTIAL TELEMETRY`,
  `SUBSYSTEMS DEGRADED OR UNMONITORED`, `LAB CONTROL PLANE ·
  NON-OPERATIONAL` (BLOCKED), `RESEARCH / LAB ONLY` (DEGRADED). Design these
  labels as first-class badges; do not add a green "All systems operational".
- Canonical subsystem states are exactly five: **HEALTHY · DEGRADED ·
  UNAVAILABLE · BLOCKED · UNKNOWN**. Unknown/unrecognised backend tokens
  default to UNKNOWN, never HEALTHY. Do not invent additional states
  without mapping them into these five.
- **Endpoint liveness ≠ subsystem health.** "The HTTP request succeeded"
  may be shown as "responding" (neutral), never as HEALTHY. A row is
  HEALTHY only from that subsystem's own status field. Attached ≠
  streaming ≠ serving: a caster attached with zero frames/clients is
  DEGRADED.
- `COMPLETED` (a finished replay/processing run) is a terminal historical
  state — present it neutrally, not with current-health colour.
- Status must never be conveyed by colour alone: always pair colour with a
  text label (and, where the pattern allows, an icon/LED + `title` text).

### 7.3 Sourced values vs policy constants

Most values on screen are live-sourced and must show UNAVAILABLE when the
backend is silent. The one deliberate exception is the safety bar (§2):
`BEST = ZERO`, `VRS_GEOMETRY_ONLY`, etc. are governance constants displayed
there and overridden by backend-asserted values when present. Your designs
must keep this distinction visually legible — e.g. sourced panels go
explicitly "not available", safety-bar constants do not silently pretend to
be measurements.

### 7.4 Provenance and archive labelling are UI features

- Every data surface carries (or must carry) its provenance class:
  `VERIFIED_ARCHIVE` · `SYNTHETIC` · `RECORDED_REPLAY` · `LOCAL_LOOPBACK` ·
  `RESEARCH_ONLY` · `UNVERIFIED` · `UNKNOWN` (+ `LIVE_EXTERNAL`, defined but
  currently unreachable — there is no live feed; do not design as if there
  were one).
- Replay, processing-result, persisted-run, and software-rover surfaces
  carry persistent **NOT LIVE** / **ARCHIVED DATA — NOT LIVE** labelling,
  including per-row labelling in persisted-run tables. Archived data must
  never be visually interchangeable with live data.
- RTCM message families distinguish: `SYNTHETICALLY_VALIDATED` (DEGRADED
  tone, synthetic provenance), `REAL_INPUT_VALIDATED`, `DECLARED ONLY`
  (unavailable), `SCAFFOLDED` (unknown), `BLOCKED`. The lifecycle matrix
  (Declared · Implemented · Validated · Generated · Recorded/Decoded ·
  Actively Streamed) must not collapse these into one "supported" claim.

### 7.5 Safety and honesty labels are never hidden

- The safety bar (§2), NOT-LIVE banners, API-offline/partial banners, and
  per-panel unavailable states must remain visible at **every** breakpoint,
  including 390px. Previous responsive bugs hid these; tests now guard
  against it. If space is tight, wrap/stack — never `display: none`, never
  abbreviate the `OPERATIONAL APPROVAL: FORBIDDEN` flag.
- Timestamps are UTC and labelled as such; stale data gets a STALE badge
  (threshold in §8.1) rather than quietly ageing.

---

## 8. Data reality: what the screens actually receive

### 8.1 Plumbing facts that shape the design

| Fact | Design consequence |
|---|---|
| The browser polls a read-only HTTP control-plane API every **15s** (visibility-aware; pausable), 5s request timeout, stale badge after **35s** without a successful sync. | Every panel needs loading, live, stale, and paused-polling presentations. "Last updated … ago" is a pattern, not an afterthought. |
| The Overview snapshot polls **17 endpoints**; other workspaces poll their own sets (§17). Any subset can fail independently. | **Partial failure is the normal case**: design per-panel failure that leaves other panels intact, plus the `n/17` summary. |
| The API may be completely down (dev machine off, lab stack stopped). | The all-unavailable screen is a designed state: explicit NOT AVAILABLE/UNKNOWN everywhere, zero fabricated fallback content, Retry affordance. It currently looks coherent — keep it that way. |
| Station catalogue: **13 registered stations** (archive catalogue). Live streams: none (live CORS blocked). Loopback caster may attach with 0 clients/frames. | Counts of 0 are meaningful states ("attached, idle" = DEGRADED), distinct from unavailable and from healthy. |
| No time-series/history endpoint feeds the dashboard today. | **No line/area charts** unless you also specify the backend data requirement. Do not design chart-shaped hole-fillers. If you propose charts, deliver them as a labelled future-data concept (§14). |
| Times: UTC clock, last-API-update (with relative age), last-data-received (often "NO STREAM DATA"). | Keep the three-timestamp pattern or replace it with something at least as explicit about *which* clock is which. |

### 8.2 Required states for every component/panel

Design and annotate all of these; "happy path only" mockups will be sent back:

1. Initial loading / syncing (before first poll completes).
2. Success with data.
3. Success but empty (0 stations, 0 frames, 0 clients, no events) — with
   the correct DEGRADED/UNAVAILABLE semantics per §7.2.
4. Endpoint failure → UNAVAILABLE with the underlying reason where safe to
   show (endpoint path is shown in-product today; credentials never are).
5. Partial snapshot (some endpoints up) — top-level banner + per-panel.
6. Stale (>35s) and polling-paused presentations.
7. Archived / not-live variant where applicable (§7.4).
8. Error with retry (where the surface owns a fetch).

### 8.3 Mockup data rules

- Use real labels, real route names, the real safety-bar strings (§2), and
  the real 13-station catalogue framing. Station IDs in-product include
  e.g. `OSGF`, `EKAK00NGA`, `PHRI00NGA` — ask the owner for the current
  catalogue screenshot rather than inventing station names or coordinates.
- Any invented number in a mockup must be replaced by the honest state
  (`N/A`, `0`, `NO STREAM DATA`) where the real product would have no data —
  or the mockup must carry an explicit "illustrative" note reviewed by the
  owner. Prefer honest emptiness: it is this product's signature strength.

---

## 9. Current visual baseline (keep, refine, or replace — with reasons)

Mission Control was tokenised to the **Microsoft Azure portal / Fluent 2**
system on 2026-12-23 (token layer + type ramp; component structure and
behaviour unchanged). You are not obliged to keep Fluent 2, but you are
redesigning *from* it: either evolve it deliberately or propose a replacement
with the same completeness (every token below has a named replacement).

### 9.1 Colour (Fluent 2 web light, as implemented)

| Token role | Value | Notes |
|---|---|---|
| Brand (accent) | `#0f6cbd` (hover `#115ea3`, pressed `#0f548c`) | Links, active nav, focus ring, primary buttons, map selection. One brand colour — do not proliferate accents. |
| Backgrounds | `#ffffff` / `#fafafa` / `#f5f5f5` | Panels are white, flat, 1px stroke; page is `#f5f5f5`. No gradients/shadows on panels. |
| Text | `#242424` / `#424242` / `#616161` | Primary/secondary/muted. |
| Stroke | `#d1d1d1` (strong `#b3b3b3`) | Hairlines everywhere; separation by stroke, not shadow. |
| Status | success `#107c10` · warning `#9d5d00` · danger `#c50f1f` · info = brand | Status colours are semantics, not decoration (§7.2 pairing rule). |

`color-scheme: light` only today. There is **no dark mode**. If you propose
one, it is a new token set + a decision for the owner (§14), not a toggle
sketch.

### 9.2 Typography, spacing, shape

- Font stacks (never bundled — system/proprietary fallbacks are intentional):
  UI: `"Segoe UI Variable Text", "Segoe UI", system-ui, …`; headings: Segoe
  UI Variable Display stack; mono: `"Cascadia Code", Consolas,
  "IBM Plex Mono", ui-monospace, …`. Mono/tabular numerals for IDs,
  coordinates, timestamps, counts. If you specify a webfont, address
  licensing and self-hosting; nothing may be fetched from a third-party CDN
  at runtime without owner approval.
- Fluent type ramp, compact end only: Caption 2 10/14 · Caption 1 12/16 ·
  **Body 1 14/20 (base)** · Subtitle 2 16/22 · Subtitle 1 20/28 · Title 3
  24/32. Weights 400/500/600/700; panel titles and labels semibold. One
  documented exception: page title 13px semibold (14px truncates in the
  crowded top bar) — the top bar is a known pressure point (§14).
- Spacing: 4px grid (2/4/8/12/16/20/24/32). Radius: 2/4/6/8 (panels 4px).
  Elevation tokens exist but panels stay flat + 1px stroke, portal-style.
- Density: buttons/inputs/selects 32px high; table rows ~24–28px with
  sticky headers. This is a deliberate dense-console choice — if you argue
  for larger targets, argue it against the 13-panel Overview on a 1280px
  laptop, and show the motor/accessibility case (§10).

### 9.3 Layout metrics today

Sidebar 196px (52px collapsed) · top bar 46px · safety bar 32px · page
gutter 12px · panel gap 8px. Breakpoints in use: 1440 / 1360 / 1240 / 1080 /
960 (sidebar→drawer) / 760 (stacking) / 520 (single column). Between
1440–1360px the top bar wraps to two rows; safety bar stays visible.

---

## 10. Accessibility and responsive requirements

Existing baseline to preserve or improve (all verified in tests):

- Skip-to-content link; semantic landmarks (`nav`, `main`, `header`,
  per-panel `section` with `aria-labelledby`); `aria-current="page"` on
  active nav; drawer Escape-to-close with backdrop; `aria-pressed` on the
  auto-refresh toggle; status always with text (§7.2).
- `:focus-visible` = 2px brand outline, 1px offset, everywhere.
- `prefers-reduced-motion` respected (transitions/animations minimal today).
- No horizontal overflow, no truncated nav labels or page titles, safety
  labels never hidden — checked at 1440×900, 1280×800, 1024×768, 390×844.

Requirements for new designs:

- Target **WCAG 2.2 AA**: text contrast ≥ 4.5:1 (large text ≥ 3:1), focus
  visible and never removed, keyboard order = visual order, all interactive
  elements reachable/operable by keyboard, status never by colour alone.
- Annotate focus order and keyboard interactions for anything novel
  (map marker selection, sidebar collapse, drawer, tables with sticky
  headers, tabs/filters if proposed).
- Design at minimum: **1440×900 desktop** (primary), **1280×800 laptop**
  (the crowded case), **834×1112 / 1024×768 tablet**, **390×844 phone**
  (drawer nav, stacked panels, safety bar wrapped but fully visible).
- Map + inspector interaction must have a non-pointer equivalent (the
  roster list already provides selection; keep a list-based path).
- Dense tables: horizontal containment within the panel, sticky headers,
  mono numerals; never let a wide table push the safety bar off-screen.

---

## 11. Implementation reality (design within these lines)

So the design survives contact with the codebase:

- **Stack:** Next.js 16 / React 19 / TypeScript. Styling is hand-written
  CSS custom properties — Mission Control: `apps/web/app/style.css`
  (~2,800 lines, `.mc-` classes); Customer Portal: separate
  `customer-portal.css` (`.cp-` classes). **No Tailwind, no CSS framework,
  no component library, no chart library, no map library** (the Nigeria map
  is a custom SVG renderer over verified coordinates). Proposing a library
  is allowed as a recommendation with cost/benefit; assuming one is not.
- **Existing UI primitives** (design *in this vocabulary* first):
  `Panel` (title/subtitle/index tag/actions/footer/tone), `StatusBadge`,
  `StatusPill` (ok/warn/err/info/neutral + dot), `ProvenanceBadge`,
  `AlertNotice` (info/warning/critical), `InfoCallout`, `KpiTile`,
  `KeyValueGrid`, `DataTable`, plus shell pieces (sidebar, top bar, safety
  bar, telemetry strip cells, map/inspector/roster). Full component/state
  matrix is a Phase C deliverable (§1).
- **Token contract:** CSS variable names today include
  `--color-brand-background*`, `--color-neutral-*`, `--color-status-*`,
  `--mc-*` aliases, `--bg/--panel/--border/--text/--accent/--ok/--warn/
  --err`, chart tokens (`--chart-1..4`, grid/axis/tooltip), spacing/radius/
  shadow/type-ramp tokens. A test guards the Fluent token values; token
  changes must be deliberate and test-updating. Deliver tokens as a named
  table (name → value → role) we can paste into CSS variables.
- **Icons:** small inline SVGs (nav icons, brand orbit mark, status LEDs).
  No icon font. If you propose an icon set, specify SVG, stroke style, and
  sizes, and keep status meaning out of icon-only communication.
- **Tests guard behaviour, not taste:** token presence, status/provenance
  classifiers, Overview panel rules, navigation/shell invariants, and
  safety-string presence are unit-tested (Vitest). Designs that change
  *copy* for safety/status strings must coordinate with the owner — several
  strings are asserted verbatim.
- **Key source files** (ask the owner for a repo excerpt or navigate with
  them): `apps/web/app/ops-dashboard.tsx` (Overview composition),
  `apps/web/app/style.css` (all tokens + components),
  `apps/web/components/shell/*` (nav/shell/topbar/safety bar),
  `apps/web/components/overview/*` (13 Overview panels),
  `apps/web/components/views/*` (workspace views),
  `apps/web/components/ui/*` (primitives),
  `apps/web/lib/api/status.ts` (status/provenance classifiers — the overlay
  of §7's rules in code), `apps/web/lib/api/config.ts` (endpoints, polling).

---

## 12. Actions and control boundary (design the disabled states)

Mission Control is a **read-only control plane with a narrow, gated control
exception**:

- Everyday interactions: Refresh, pause/resume auto-refresh, select a
  station (map/roster/inspector), collapse sidebar, open drawer, filter/
  search where views have them, download run files (persisted run artifacts
  via authenticated proxy), retry a failed fetch.
- Gated control POSTs exist server-side for replay start/pause/resume/stop
  and processing/rover runs. The browser never holds a token; requests pass
  a server proxy after supervisor sign-in. In the UI, control affordances
  must therefore design for: gate disabled (with reason), unauthenticated
  (401 → sign-in), forbidden (403), conflict/wrong-state (409 — e.g.
  "pause" when nothing is running), management disabled (503), and success
  reflected by *polled state change*, not by a toast pretending certainty.
  Never design a button that implies direct browser-to-backend control.
- Copy debt to resolve with the owner (do not silently "fix" in mockups
  without flagging): the top bar pill still reads `READ-ONLY · NO AUTH
  (LAB)` from the lab configuration, while deployed builds require
  supervisor sign-in. Recommend honest replacement copy for both modes.
- Sign-in throttling (§5.3) is part of the sign-in design.

---

## 13. Language: glossary and approved honesty

Copy in this product is regulated by evidence. Use terms precisely:

| Term | Meaning for design/copy purposes |
|---|---|
| CORS | Continuously Operating Reference Stations network (the future live input; today **blocked** — no authorised live feed). |
| Reference station | A catalogue station with archived data; coordinates may be verified or unverified per epoch — the UI distinguishes them. |
| RTCM | Correction message standard (3.x). Message families have maturity levels (§7.4) — never "supported RTCM" without the level. |
| NTRIP | Networked Transport of RTCM via Internet Protocol — the delivery protocol; today loopback lab only. |
| VRS / Network RTK | Virtual reference station / network processing modes. Operational mode today: `VRS_GEOMETRY_ONLY`; FKP/MAC are **unimplemented** (shown as coming-soon/absent, never as features). |
| Replay | Re-running recorded historical data through the pipeline. Always labelled NOT LIVE. |
| Software rover | Archived RTKLIB simulation runs vs PRIDE PPP-AR truth. Always labelled ARCHIVED. |
| Control plane | This web UI + read-only API. It is *not* the correction transport; the correction stream never passes through the browser. |
| Loopback | `127.0.0.1` local-only topology. The deploy posture is tunnel/loopback-only (§17). |

**Never write** (in mockups presented as product copy): "live nationwide
coverage", "real-time corrections" (present tense/unqualified),
"centimetre-accurate", "operational service", "all systems operational",
coverage maps/rings, uptime/SLA figures, customer counts, or any accuracy
statistic. If a concept needs such language, present it as a clearly
marked *future-concept* panel for owner review — with the evidence gap
named — not as designed product UI.

Preferred honest framings already in-product: "LAB CONTROL PLANE ·
NON-OPERATIONAL", "RESEARCH / LAB ONLY", "HISTORICAL ARCHIVE — NOT LIVE
INGESTION", "SOFTWARE ROVER — ARCHIVED DATA ONLY", "READ-ONLY CATALOGUE".

---

## 14. Open questions — decisions we need from you (with the owner)

Please address these explicitly in Phase A; each has a codebase-deferred
decision behind it:

1. **Status ledger merge:** combine the four overlapping status panels into
   one ledger (health vs capability sections)? Proposed structure §5.2.
2. **Overview hierarchy:** is the current zone order right? Where do the
   map/inspector sit relative to platform truth on a 1280px laptop?
3. **Visual direction:** evolve the Fluent 2/Azure token baseline (§9) or
   replace it? If replace: full token table + rationale + dark-mode stance.
4. **Density:** keep 32px controls/compact tables, or move up in size?
   Show the cost in panels-per-screen.
5. **Top-bar pressure:** overall badge + API badge + STALE + faults +
   3 clocks + auth pill + 2 buttons truncates/wraps today. Redesign the
   top bar's information priority.
6. **Map prominence:** full-width hero vs docked rail; selection model;
   what (if anything) beyond verified points is ever legitimate to draw?
7. **Charts:** any chart needs a data source that does not exist yet (§8.1).
   Propose only with a named backend requirement, or explicitly defer.
8. **Customer Portal:** in scope or not (§4.1 assumption)? If yes, shared
   brand vs separate systems decision needed.
9. **Brand mark & voice:** current mark is a minimal inline-SVG orbit
   glyph; wordmark "NLGCP / Mission Control". Propose evolution or confirm
   retention. Tone: precise, evidence-led, unembellished (§13).
10. **Supervisor sign-in & auth-mode copy:** design the throttled/expired
    states (§5.3) and fix the §12 pill-copy conflict.
11. **Typography:** keep system stacks (deployment-friendly, zero licensing)
    or specify a licenced/self-hosted font with packaging implications?
12. **Mobile role:** is phone use supervisor-on-call glanceability, or
    full parity? (Current design targets full parity, stacked.)

---

## 15. Key flows to prototype (Phase B/C)

1. **10-second check:** land on Overview → read platform assessment →
   spot the one DEGRADED/BLOCKED thing → drill to its workspace.
2. **API down at login:** sign-in succeeds, API unreachable → coherent
   all-unavailable Overview with retry (and recovery when the API returns).
3. **Partial telemetry:** 14/17 endpoints up → banner + per-panel states +
   stale badge behaviour over time.
4. **Station investigation:** select a station (map or roster) → inspector
   shows verified/unverified epoch truth without implying liveness.
5. **Archived evidence:** open a persisted run / rover result → archived
   labelling survives every scroll position and table view.
6. **Supervisor return:** session expired mid-task → sign-in with throttle
   states → return to intended page safely.

---

## 16. Screenshots & assets to request from the owner

Ask for these captures (owner to supply; do not scrape or reuse any not
provided). Every capture at 1440×900 and 390×844 where feasible:

- Overview: API-live; API-down (all-unavailable); partial (banner + mixed
  panels); STALE state.
- Each workspace: infrastructure, stations (detail), network (full map),
  corrections, rtcm (lifecycle matrix), ntrip, replay (with NOT LIVE
  banner), experiments, rover (archived labelling), architecture,
  security (findings register), diagnostics, administration.
- Supervisor sign-in: default and error states.
- Sidebar collapsed; mobile drawer open.
- Customer Portal (only if in scope): overview, sign-in, one data page.

Also request: current logo/brand assets if any exist beyond the inline SVG,
and the station catalogue screenshot (§8.3). **Do not request** credentials,
tokens, `.env` files, NTRIP passwords, or raw GNSS data — none are needed
for design, and they must never be shared (§18).

---

## 17. Appendix A — API/data surface (design to these endpoints)

Read-only browser polling (GET) unless marked control. Overview polls the
17 marked ●; workspaces use the rest. Full definitions:
`apps/web/lib/api/config.ts`, types in `apps/web/lib/api/types.ts`.

| Endpoint | Used by |
|---|---|
| ● `/health` · `/api/v1/health/summary` | Liveness, top-bar/safety data |
| ● `/api/v1/stations` · `/api/v1/stations/{id}` | Map, roster, inspector, Stations |
| ● `/api/v1/stations/health` | Connected-vs-usable, freshness |
| ● `/api/v1/infrastructure/status` | Live DB/NATS/Redis/ingestor probes |
| ● `/api/v1/correction/engine/status` · `/api/v1/readiness/scientific` | Correction gates, capabilities |
| ● `/api/v1/correction/rtcm/stats` | RTCM counters/families |
| ● `/api/v1/caster/status` · `/mountpoints` · `/clients` | Loopback NTRIP state |
| ● `/api/v1/replay/status` · `/api/v1/replay/datasets` | Replay panel/workspace |
| ● `/api/v1/processing/status` · `/runs` · `/runs/{id}/files/{name}` | Processing panel/workspace, downloads |
| ● `/api/v1/diagnostics` · `/diagnostics/errors` | Diagnostics, fault badge, events |
| ● `/api/v1/runtime/status` | Supervisor attachments, control-gate state |
| ● `/api/v1/network/status` | Network-engine mode/decisions |
| `/api/v1/architecture` | Architecture workspace |
| `/api/v1/experiments` · `/api/v1/datasets` · `/processing/datasets` | Research catalogues |
| `/api/v1/validation/rover/status` · `/validation/phase14e/status` | Software-rover evidence |
| `/api/v1/security/findings` | Security register (counts + findings) |
| POST `/api/v1/replay/{start,pause,resume,stop}` · `/processing/run` · `/rover/run` | Gated controls only (§12), via server proxy |

Deployment posture relevant to design: same-origin proxied builds
(and loopback/tunnel-only access) vs lab loopback builds — the UI must not
assume a public origin, and must never surface internal hostnames,
credentials, or tokens. Error states may show the API base URL/endpoint
path (as today) but never secrets.

---

## 18. Appendix B — Confidentiality, scope guardrails, and handoff checklist

**Never share with / request from anyone (including in design files):**
`.env` files, supervisor password hashes, API/caster/NTRIP credentials or
tokens, private keys, real subscriber/customer data, or raw GNSS datasets
(`data/raw/` is immutable research data and is not design material). Use
only owner-provided screenshots and the honest placeholder states in §8.3.
Mark any synthetic mockup data as illustrative in file names/annotations.

**Guardrails:** no backend/GNSS-algorithm changes in this engagement; no
new operational claims (§13); no route removals without a mapping (§5.1);
no library/font/CDN additions without owner approval (§11); safety/status
strings change only by owner decision (§11).

**Definition of done for your handoff:**

- [ ] Phase A audit + answers/escalations for §14 questions 1–12.
- [ ] Overview hi-fi with **all §8.2 states**, responsive annotations, and
      focus-order notes; merged status-ledger proposal (§5.2).
- [ ] Remaining workspaces + sign-in designed in the same system.
- [ ] Component-and-state matrix mapped to §11 primitives (incl. empty/
      unavailable/stale/archived variants per component).
- [ ] Token table (name → value → role) ready to implement as CSS variables;
      any Fluent 2 departures justified (§9).
- [ ] Accessibility notes per screen (§10) and breakpoint behaviour
      (1440 / 1280 / 1024 / 390) with safety-bar visibility proven.
- [ ] Copy deck using §13 language only; every illustrative number flagged.
- [ ] Interactive prototype for §15 flows (if agreed) and a short
      implementation risks note (what needs backend data we don't have).

Welcome aboard — the bar is simple to state and hard to meet: *make a
research control plane instantly legible without ever letting it look like
more than it is.*
