# Colours, type and spacing

The values live in `styles/tokens.css`. This page says what each is for.

This replaces the Fluent 2 look from 23 December 2026. There is one theme, light. Do not add dark mode.

## How to bring them in

The app already has variables such as `--color-brand-background*`, `--color-neutral-*`, `--color-status-*`, the `--mc-*` aliases, and `--bg`, `--panel`, `--border`, `--text`, `--accent`, `--ok`, `--warn`, `--err`. **Keep those names and change their values.** Add new variables only for things that have no home yet. A test guards the old Fluent values, so update it on purpose and tell the owner.

| Role | Old value | New value |
|---|---|---|
| Brand, primary button, active nav, focus ring | `#0f6cbd` | `#121212` |
| Page | `#f5f5f5` | `#FAFAFA` |
| Panel | `#ffffff` | `#FFFFFF` |
| Main text | `#242424` | `#121212` |
| Secondary text | `#424242` | `#555555` |
| Muted text | `#616161` | `#6B6B6B` |
| Hairline | `#d1d1d1` | `#ECECEC` |
| Stronger line | `#b3b3b3` | `#DEDEDE`, or `#8A8A8A` on inputs |
| Success | `#107c10` | text `#0B5A0B`, mark `#107C10`, fill `#EAF5EA` |
| Warning | `#9d5d00` | text `#7A4800`, mark `#B56A00`, fill `#FFF3DD` |
| Danger | `#c50f1f` | text `#A80D1A`, mark `#C50F1F`, fill `#FDECEE` |
| Info | brand blue | none. Use neutral grey |

There is no accent colour. Black is the brand. Links are black and underlined, or semibold with an arrow.

Chart variables (`--chart-1..4`) are not used by this design. Leave them alone and do not add charts.

## Contrast, measured

| Text | On | Ratio |
|---|---|---|
| `#121212` | white | 18.7 |
| `#555555` | `#FAFAFA` | 7.1 |
| `#6B6B6B` | white / `#F7F7F7` / `#F3F3F3` | 5.3 / 5.0 / 4.8 |
| Healthy / degraded / unknown / failure text | its own fill | 7.6 / 6.9 / 5.8 / 6.7 |
| `#CFCFCF` | `#0A0A0A` | 12.7 |
| `#8A8A8A` border | white | 3.5, borders and large numbers only |

`#6B6B6B` is the lightest grey allowed for normal text.

## Type

**Geist** for text and **Geist Mono** for IDs, dataset names and API values. Both are in `fonts/`, under the SIL Open Font License. Serve them from the app itself, not from Google or any other site. System fonts are the fallback.

| Use | Size / line | Weight |
|---|---|---|
| Overview headline | 28 / 34 | 600 |
| Other page headline, stat number | 24 / 30, 24 / 28 | 600 |
| Page title in the top bar | 18 / 24 | 600 |
| Card title | 16 / 22 | 600 |
| Row title, nav | 15 / 20 | 600, nav 400 |
| Lead sentence | 16 / 23 | 400 |
| Base, table, values | 14 / 20 | 400 |
| Captions, table heads | 13 / 18 | 400 |
| Pills, tags | 12 / 16 | 600, tags 400 |
| Buttons | 14 / 20 | 500 |

Letter spacing is `-0.02em`, `-0.03em` from 20px up, and `0` for mono, pills, the safety strip and capital labels. Use `font-variant-numeric: tabular-nums` for times, counts and coordinates. Nothing is smaller than 12px.

## Spacing and shape

- 4px grid. Page padding 24, gap between cards 16, card padding 20 to 28.
- Radius: card 16, large card on phone and portal 20, panel inside a card 12, button 10, banner 8, tag 6, pill full.
- Cards are flat with a 1px line. Only buttons have depth.
- Sidebar 248px.

## Icons

SVG files in `icons/`, 20px in nav, 16px in buttons. `linear` is the default and `bold` marks the active nav item. They use `currentColor`. An icon never carries status by itself. The status marks are drawn in `styles/components.html`.

## Logo

- Use `brand/l40-wordmark-black.svg` in the sidebar, white on black panels. 74px wide in the sidebar.
- The symbol is for the favicon, app icon and large backgrounds.
- **Never put the symbol next to the wordmark.** Together they read as "LL40".
- Use `l40-symbol-small-*` at 24px and under.
