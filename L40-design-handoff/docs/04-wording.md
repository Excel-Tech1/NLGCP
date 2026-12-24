# Wording

Short, plain, honest. Say what is true now, then what it means. British spelling.

## Names

| Old | New |
|---|---|
| Mission Control | GNSS Monitoring Console |
| NLGCP / Mission Control (brand mark) | L40 wordmark, with "GNSS Monitoring Console" under it |
| Supervisor (shown as the user) | Dr Y.D Opaluwa |

Change only what people see. Leave code names, routes, API names and `.mc-` classes alone. His name is fixed text, because the system has one shared login and cannot tell who signed in.

## Never change without the owner

- The safety strip text.
- `HISTORICAL ARCHIVE — NOT LIVE INGESTION`, `ARCHIVED DATA — NOT LIVE`, `SOFTWARE ROVER — ARCHIVED DATA ONLY`, `READ-ONLY CATALOGUE`
- `SYNTHETIC — NOT VALID FOR SCIENTIFIC RESULTS`
- State, provenance and RTCM level names.
- `Sign-in failed. Check the password and try again.`

## Lines the design depends on

| Where | Line |
|---|---|
| Overview | Running in the lab. Nothing is live. |
| Offline | We can't reach the control plane. / Zero fabricated telemetry. |
| Partial | Some checks didn't come back. / Everything that did answer is still current, so it stays on screen. |
| Services | Services are up, but no station is connected. |
| Stations | *n* stations on record. None are streaming. |
| Unverified station | Kept off the map. / Its coordinates have not been verified, so we don't show where it might be. |
| Map | This map shows where stations stand. It does not show coverage or service area. |
| Engine | It works out geometry, not corrections. |
| Caster | Being switched on is not the same as sending data. |
| Replay finished | Finished means it played to the end, not that the data is good. |
| Rover | Simulated on a computer. Never tested in the field. |
| Diagnostics | Answering means the request came back. It does not mean the part is healthy. |
| Findings silent | We don't know how many findings are open. Don't read this as none. |
| Session ended | Welcome back / Your session ended after 8 hours. Sign in and we will take you back to *page*. |

Lines like "None are streaming" are only for when they are true. Build each from real state, and write the other version too.

The full text of every screen is in its `.html` file.

## Numbers and time

- UTC, and say so. `11:20:04 UTC`.
- `N/A` when there is no value. `0` only when the API said zero.
- Never round a hash, count or coordinate without a way to copy the full value.

## Do not write

Centimetre accurate, nationwide coverage, real time corrections, operational service, all systems operational, uptime, SLA, customer counts, or any accuracy figure.
