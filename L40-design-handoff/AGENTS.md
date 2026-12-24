# Instructions for the coding agent

You are applying an approved visual design to an existing app. You are not rebuilding the app.

**Owner:** Dr Y.D Opaluwa. His instructions beat this folder. If they conflict, say so and ask.

## What this is

NLGCP is a research platform for a future Nigerian GNSS correction service. It is **not** a live service. The design has two products that share one brand, **L40**:

| Product | Who uses it | Routes | Styles today |
|---|---|---|---|
| **GNSS Monitoring Console** (was "Mission Control") | One supervisor, researchers, reviewers | `/dashboard/*`, `/supervisor-login` | `apps/web/app/style.css`, `.mc-` classes |
| **Customer Portal** | Future customers | `/portal`, `/login`, `/register`, `/forgot-password` | `customer-portal.css`, `.cp-` classes |

Stack, from the owner's brief: Next.js 16, React 19, TypeScript, hand written CSS variables, Vitest. No Tailwind, no component library, no chart or map library. Paths and names in these docs come from that brief, dated 24 December 2026. **Check them against the real code before relying on them.**

## Read in this order

1. `docs/01-screens-and-routes.md`
2. `docs/02-colours-type-spacing.md`
3. `docs/03-parts-and-states.md`
4. `docs/04-wording.md`
5. `docs/05-accessibility-and-sizes.md`
6. `docs/06-build-plan.md`, your steps
7. `docs/07-open-questions.md`
8. `docs/08-customer-portal.md`, only when you reach the portal

Look at the `.png` for a screen first. Use the `.html` beside it to read exact sizes, spacing, wording and icon paths.

## Rules that never bend

1. **Never invent data.** No made up values, counts, charts, sparklines, coverage rings, map links or "last seen" times. If the API does not send it, show `N/A`, `UNKNOWN`, `UNAVAILABLE` or an empty state. **Every number, date, run, station check and finding in `screens/` is an example.** Do not hardcode any of them, not even as fallbacks.
2. **Never say everything is healthy.** The overall platform state can never be `HEALTHY`. An endpoint answering is neutral. It is not health.
3. **The safety strip is always visible, at every size, word for word:** `OPERATIONAL APPROVAL: FORBIDDEN — Observability & Research Control Plane Only`, `ATMOS BEST = ZERO`, `VRS VRS_GEOMETRY_ONLY`, `RTCM MAX SYNTHETICALLY_VALIDATED`, `VALIDITY NOT_ASSESSED`. Wrap it if space is tight. Never shorten it or use `display: none`. If the backend sends its own value for one of these, that value wins, as it does today.
4. **Not live labels stay visible** on replay, processing, saved runs and rover screens, including on each row of saved runs.
5. **Status is never colour alone.** Always shape, word and colour together.
6. **Every existing URL keeps working**, legacy ones included.
7. **The browser never holds a token.** Control buttons keep using the existing server proxy. A control changes state only after the next poll confirms it.
8. **No claims.** Never write centimetre accurate, nationwide coverage, real time corrections, operational service, all systems operational, uptime, customer counts or any accuracy figure.
9. **No payments.** Do not connect a payment provider or collect card details.

## How to work

- One step of `docs/06-build-plan.md` at a time. Stop after each and wait for the owner.
- Reuse the app's own components: `Panel`, `StatusBadge`, `StatusPill`, `ProvenanceBadge`, `AlertNotice`, `InfoCallout`, `KpiTile`, `KeyValueGrid`, `DataTable`. Restyle them. Do not build a second set.
- Keep the data hooks, polling, status classifiers (`apps/web/lib/api/status.ts`) and endpoint config as they are. If a layout needs data the API does not send, leave the field out or show `N/A`, and report it.
- The HTML in `screens/` is a **reference**. Its markup is flat and its styles are inline. Do not paste it into the app.
- Tests guard the token values, navigation and safety wording. When a deliberate design change breaks one, tell the owner which test, what it protects and the new value, then update it. Never delete or skip a test to get a pass.
- Do not rename `.mc-` classes, folders, routes or API names only because the visible name changed.

## Ask first

Before you: add a package, change a route, change safety or status wording, edit anything outside `apps/web`, commit, push or deploy.

Never open, print, copy or commit `.env` files, password hashes, tokens, NTRIP passwords, private keys or anything in `data/raw/`.

## When a step is done

- Tests, type check and build pass, or you have listed exactly what fails and why.
- You looked at the page at 1440, 1280, 1024 and 390 wide, with the API up, partly up and down.
- No sideways scrolling of the page. The safety strip is fully readable.
- You can do everything with the keyboard, and you can see where focus is.
- You told the owner what changed, what you left out, and what you need from him.
