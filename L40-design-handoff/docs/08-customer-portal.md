# Customer Portal

A separate product that shares the L40 brand. Do this after the console, and only when the owner says so.

**It is a front end with demo data only.** The brief says there is no backend, no real sign in, no payments and no NTRIP accounts for customers. Keep it that way. Keep it off the public internet until the owner has reviewed every line.

## Screens

| Screen | Route |
|---|---|
| Sign in | `/login` |
| Overview | `/portal` |
| Stations | `/portal/stations`, new. Check first whether one exists |
| Sign up: plan, details, review | `/register`, three steps |
| Plan | `/portal/plan`, new |
| Forgot password | `/forgot-password`, **not drawn**. Restyle the existing page like Sign in |

## Look

- Keep its own scope, `.cp-root`, and its own file. Do not mix it with the console styles.
- Remove the orange accent and black sidebar. It is black and white with a top menu.
- Page `#F7F7F7`, white cards, 20px radius, no lines. Content is 1120px wide at most.
- The black strip says `RESEARCH ONLY — NOT A LIVE SERVICE` and `Nothing here is ready for field work.` It is always visible.

## Plans

Prices approved 24 December 2026.

| Plan | For | Monthly | Yearly | Receivers | Sign ins |
|---|---|---|---|---|---|
| Surveyor | One person working alone | ₦25,000 | ₦250,000 | 1 | 1 |
| Firm | Survey and construction companies | ₦100,000 | ₦1,000,000 | 5 | 5 |
| Institution | Agencies and universities, pays by invoice | ₦350,000 | ₦3,500,000 | 20 | 20 |

A year costs the same as 10 months. Put these in one config file, not spread through the pages.

## Rules

- **Take no money.** No payment provider, no card fields. "To pay today" is always ₦0.
- Keep the `PROPOSED PRICES` label and the line saying live corrections don't exist yet, until the service is approved to open. Removing them is the owner's decision.
- No accuracy, coverage or uptime claims. No customer counts, "most popular" badges or countdowns.
- "Sample Surveys Ltd" and `name@example.com` are made up. Never put real customer data in the demo.
- Do not store passwords typed into the demo.

## Needed before it can be real

Approval to operate, a live station feed, field tests, real accounts, terms and a privacy notice, a payment provider, and answers to questions 11 to 16.
