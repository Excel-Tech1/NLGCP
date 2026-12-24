# Parts and states

`styles/components.html` shows these drawn. `styles/components.css` has the exact CSS.

## Which of your components each part maps to

| Design part | Existing piece | Notes |
|---|---|---|
| Card | `Panel` | 16px radius, 1px line, title 16/22, subtitle 14/20 muted. Drop the index tag |
| Status pill | `StatusBadge`, `StatusPill` | See the table below |
| Provenance tag | `ProvenanceBadge` | Mono, outlined, value exactly as the API sends it |
| Lead card (big headline with one sentence) | `InfoCallout` or a new layout in `Panel` | One per page. The headline comes from real state |
| Failure notice | `AlertNotice` | Uses the lead card, with one retry button |
| Stat strip | `KpiTile`, telemetry strip | Number 24/28. No LED. The caption carries the meaning |
| Label and value rows | `KeyValueGrid` | |
| Tables | `DataTable` | Scrolls inside its own card. Header row stays put |
| Tabs | new, small | These are links to the legacy routes, not local state |
| Safety strip | shell | Moves **above** everything, full width, sticky |

## The five states, and two extras

| State | Shape | Look | Use it when |
|---|---|---|---|
| `HEALTHY` | filled circle | green | The part's **own** status field says so |
| `DEGRADED` | triangle | amber | Attached but idle, lab only, synthetic only |
| `BLOCKED` | bar | black | Stopped on purpose, by policy. Not an error |
| `UNAVAILABLE` | ring | white, outlined | No answer, or not built |
| `UNKNOWN` | dashed ring | grey | Not recognised. The default for any new value |
| neutral | ring | grey | `IDLE`, `RUNNING`, `COMPLETED`, `API 17/17`. Says nothing about health |
| failure | square | red | A run that failed, or the control plane offline |

`COMPLETED` is always neutral. A finished run is history, not health.

RTCM levels: `SYNTHETICALLY_VALIDATED` amber, `REAL_INPUT_VALIDATED` only if the API sends it, `DECLARED ONLY` outlined, `SCAFFOLDED` dashed grey, `BLOCKED` black. The six lifecycle columns stay separate.

## Platform state, on the Overview lead card

Take the state from your existing classifier. Do not write new logic. Only two headlines are drawn. The others follow the same layout.

| State from the code | Pill | Headline |
|---|---|---|
| `AWAITING TELEMETRY` | grey | Waiting for the first answer. *(new)* |
| `CONTROL PLANE OFFLINE` | red | We can't reach the control plane. *(drawn)* |
| `PARTIAL TELEMETRY` | amber | Some checks didn't come back. *(drawn on Infrastructure)* |
| `SUBSYSTEMS DEGRADED OR UNMONITORED` | amber | Some parts are degraded or not monitored. *(new)* |
| `LAB CONTROL PLANE · NON-OPERATIONAL` | black | Running in the lab. Nothing is live. |
| `RESEARCH / LAB ONLY` | amber | Running in the lab. Nothing is live. *(drawn)* |

The sentence under the headline must be built from real counts.

## States every card needs

| State | What to show | Drawn in |
|---|---|---|
| Loading, before the first poll | Card frame and labels, `—` for values, `AWAITING TELEMETRY`. No shimmer that looks like data | **not drawn** |
| Data | | most screens |
| Empty | An icon, a short title, one sentence on when it fills. A count of `0` is real and is shown as `0` | `03-corrections-ntrip`, `04-replay-choose` |
| No answer | `N/A` and `UNAVAILABLE`, the endpoint path, one retry | `03-corrections-not-answering`, `05-experiments-not-answering`, `07-security-not-answering` |
| Some answered | Good cards stay. Only the failed ones change. `API 15/17` turns amber | `02-infrastructure-partial` |
| All silent | Everything `UNAVAILABLE`, map empty, policy limits still shown | `01-overview-offline` |
| Stale, over 35 seconds | Amber `STALE` pill beside the API pill. Keep the last values and their age | pill drawn in `01-overview-offline` |
| Auto refresh paused | Toggle off, label `Paused`, last update time stays | **not drawn** |
| Not live | Grey band under the top bar, sticky | all `04-` and `05-` screens |

For the two that are not drawn, follow the text above and show the owner.

## Replay controls

`screens/console/04-replay-control-states.png` shows all nine. After a click, show "Starting" and wait for the next poll. Never show a success message from the click alone.

| Response | Message |
|---|---|
| 401 | Sign in to use the controls |
| 403 | This account can't start replays |
| 409 | There was nothing to pause |
| 503 | Controls are switched off |
| Quiet during a replay | We don't know if it's still running |

## Buttons

One black button per view at most. Desktop buttons are 36px tall. On phones they are flat pills, 50px tall, with no shadow.
