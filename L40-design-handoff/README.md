# L40 design handoff

Everything your coding agent needs to put the new design into the NLGCP web app.

## How to use it

1. Put this whole folder inside your project, at `design/L40-design-handoff`.
2. Commit or back up your current work first. Your brief says you have uncommitted changes.
3. Open your **project** folder in VS Code, not only this one. Your agent needs to see both.
4. Open `PROMPT.md`, copy the text under the line, and paste it to your agent.
5. It works one step at a time and stops for you to look. Say "next" when you are happy.

If your agent asks where to look, point it to `AGENTS.md`.

## See the designs

Double click `index.html`. It shows every screen. Click one to open it. No internet needed.

## What is inside

| Folder | What it holds |
|---|---|
| `screens/` | Every screen as a page (`.html`) and a picture (`.png`) |
| `docs/` | Routes, colours, parts and states, wording, accessibility, build steps, open questions |
| `styles/` | Colours and sizes as CSS, plus the shared parts. Open `components.html` to see them |
| `brand/` | L40 logo, app icon and favicon |
| `icons/` | The icons the screens use |
| `fonts/` | Geist and Geist Mono, with their licence |

## Before anyone outside sees it

- The numbers, runs, findings and station checks in these screens are **examples**. The real app must show your real data, or `N/A`.
- The security findings are invented. They are not a review of your system.
- The plans and prices are approved, but nothing takes money. Keep it that way until you have approval to operate.
- Answer the questions in `docs/07-open-questions.md`. Your agent will ask you some of them.
