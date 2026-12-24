# Questions for Dr Opaluwa

The design had to assume these. The app should follow the real answer.

## Needed before or during the build

| # | Question | What the design assumes |
|---|---|---|
| 1 | Is the real list 13 stations, and which are verified? | 11 published NIGNET stations are verified. EKAK00NGA and PHRI00NGA are not |
| 2 | Which 17 endpoints make up the API count? | The grouping on Diagnostics is a guess |
| 3 | Does the replay API send progress and gaps? | Yes. If not, remove the bar and the gap count |
| 4 | Which RTCM families exist, and at what level? | Seven examples from the public standard |
| 5 | What must pass before going live? | Five checks, read from the brief |
| 6 | What does `ATMOS BEST = ZERO` mean in plain words? | No atmospheric correction is applied |
| 7 | Do the 18 architecture parts match the audit? | 11 built, 3 partly, 4 not built |
| 8 | What are the real sign in wait times? | 28 seconds and 15 minutes are placeholders |
| 9 | Should the sidebar say `READ-ONLY` when replay controls exist? | Yes, as today |
| 10 | Is the phone for quick checks or for everything? | Everything |

## Left out on purpose. Is that all right?

- The overall platform badge is on the Overview only, not in the top bar of every page.
- API response time is not in the top bar. It could go on Diagnostics.
- The API address is not in the sidebar.
- The old `READ-ONLY · NO AUTH (LAB)` pill is now an "Access" row. In deployed builds it says "Signed in". For lab builds without a password, use "No sign in (lab)".

## Before the portal goes public

| # | Question |
|---|---|
| 11 | May customers see the station list and positions? |
| 12 | Can customers create their own accounts, or is it by invitation? |
| 13 | Do prices include VAT? |
| 14 | Can the system enforce 1, 5 and 20 receivers? |
| 15 | Can you email customers before charging them? The screens promise it |
| 16 | What terms and privacy notice apply? None are written yet |

## Worth fixing in the system itself

One shared password means the app cannot tell who did what. Showing Dr Opaluwa's name does not change that. Separate sign ins would.

NVIDIA sells a chip called L40, and L40 is also a national survey station name. Check the name with a trademark adviser before using it publicly.
