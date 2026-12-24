# Screens and routes

Each file is in `screens/`, as `.png` to look at and `.html` for exact sizes and wording.

The drawn data is illustrative. Only the layout, wording and states are the design.

## Console

| File | Screen | Route |
|---|---|---|
| `console/01-overview` | Overview, lab running | `/dashboard` |
| `console/01-overview-offline` | Overview, control plane offline | `/dashboard` |
| `console/02-infrastructure-services` | GNSS Infrastructure, Services | `/dashboard/infrastructure` |
| `console/02-infrastructure-stations` | GNSS Infrastructure, Stations | `/dashboard/stations` |
| `console/02-infrastructure-map` | GNSS Infrastructure, Network map | `/dashboard/network` |
| `console/02-infrastructure-partial` | GNSS Infrastructure, two checks failed | `/dashboard/infrastructure` |
| `console/03-corrections-engine` | Correction Services, Engine | `/dashboard/corrections` |
| `console/03-corrections-rtcm` | Correction Services, RTCM messages | `/dashboard/rtcm` |
| `console/03-corrections-ntrip` | Correction Services, NTRIP caster idle | `/dashboard/ntrip` |
| `console/03-corrections-ntrip-lab-test` | Correction Services, NTRIP lab test running | `/dashboard/ntrip` |
| `console/03-corrections-not-answering` | Correction Services, engine not answering | `/dashboard/corrections` |
| `console/04-replay-choose` | Historical Replay, choose a recording | `/dashboard/replay` |
| `console/04-replay-running` | Historical Replay, running | `/dashboard/replay` |
| `console/04-replay-finished` | Historical Replay, finished | `/dashboard/replay` |
| `console/04-replay-saved-runs` | Historical Replay, Saved runs | `/dashboard/replay` |
| `console/04-replay-control-states` | Replay controls, all nine states | state sheet |
| `console/05-experiments` | Experiments & Research, Experiments | `/dashboard/experiments` |
| `console/05-experiments-rover` | Experiments & Research, Software rover | `/dashboard/rover` |
| `console/05-experiments-not-answering` | Experiments & Research, archive not answering | `/dashboard/experiments` |
| `console/06-architecture-map` | Architecture, Map | `/dashboard/architecture` |
| `console/06-architecture-list` | Architecture, List | `/dashboard/architecture` |
| `console/07-security-findings` | Security & Governance, Findings | `/dashboard/security` |
| `console/07-security-diagnostics` | Security & Governance, Diagnostics | `/dashboard/diagnostics` |
| `console/07-security-administration` | Security & Governance, Administration | `/dashboard/administration` |
| `console/07-security-not-answering` | Security & Governance, register not answering | `/dashboard/security` |
| `console/08-sign-in` | Sign in | `/supervisor-login` |
| `console/08-sign-in-wrong-password` | Sign in, wrong password | `/supervisor-login` |
| `console/08-sign-in-slowed-down` | Sign in, slowed down | `/supervisor-login` |
| `console/08-sign-in-paused` | Sign in, paused (HTTP 429) | `/supervisor-login` |
| `console/08-sign-in-session-ended` | Sign in, session ended | `/supervisor-login` |

## Console on a phone

| File | Screen | Route |
|---|---|---|
| `phone/01-overview` | Phone, Overview | `/dashboard` |
| `phone/02-menu-open` | Phone, menu open | shell |
| `phone/03-stations` | Phone, Stations | `/dashboard/stations` |
| `phone/04-replay-running` | Phone, Replay running | `/dashboard/replay` |

## Customer Portal

| File | Screen | Route |
|---|---|---|
| `portal/01-sign-in` | Portal, Sign in | `/login` |
| `portal/02-overview` | Portal, Overview | `/portal` |
| `portal/03-stations` | Portal, Stations | `/portal/stations` new |
| `portal/04-sign-up-plan` | Portal, Sign up 1, choose a plan | `/register` |
| `portal/05-sign-up-details` | Portal, Sign up 2, your details | `/register` |
| `portal/06-sign-up-review` | Portal, Sign up 3, review | `/register` |
| `portal/07-plan` | Portal, Plan | `/portal/plan` new |

## Customer Portal on a phone

| File | Screen | Route |
|---|---|---|
| `portal/01-sign-in-phone` | Portal phone, Sign in | `/login` |
| `portal/02-overview-phone` | Portal phone, Overview | `/portal` |
| `portal/03-stations-phone` | Portal phone, Stations | `/portal/stations` new |
| `portal/04-sign-up-plan-phone` | Portal phone, Sign up 1 | `/register` |
| `portal/05-sign-up-details-phone` | Portal phone, Sign up 2 | `/register` |
| `portal/06-sign-up-review-phone` | Portal phone, Sign up 3 | `/register` |
| `portal/07-plan-phone` | Portal phone, Plan | `/portal/plan` new |

## Brand

| File | Screen | Route |
|---|---|---|
| `brand/logo` | Logo, final | none |
| `brand/identity` | Identity | none |
| `brand/in-use` | Identity in use | none |

## Every route must keep working

| Workspace | Main route | Tabs, on the old routes |
|---|---|---|
| Overview | `/dashboard`, and `/` | none |
| GNSS Infrastructure | `/dashboard/infrastructure` | Services = main, Stations = `/dashboard/stations`, Network map = `/dashboard/network` |
| Correction Services | `/dashboard/corrections` | Engine = main, RTCM messages = `/dashboard/rtcm`, NTRIP caster = `/dashboard/ntrip` |
| Historical Replay | `/dashboard/replay` | Replay = main, Saved runs = a view on the same route, for example `?view=runs` |
| Experiments & Research | `/dashboard/experiments` | Experiments = main, Software rover = `/dashboard/rover` |
| Architecture | `/dashboard/architecture` | Map and List are two views on the same route |
| Security & Governance | `/dashboard/security` | Findings = main, Diagnostics = `/dashboard/diagnostics`, Administration = `/dashboard/administration` |
| Sign in | `/supervisor-login` | none |

A tab route highlights its parent in the sidebar, as it does today. No console route is renamed or removed.

## Where the old Overview panels went

| Old panel | New place |
|---|---|
| API alert banner | Lead card, with Retry |
| Telemetry strip | Stat strip, same eight values |
| Map, inspector, roster | Reference stations card |
| PlatformStatus, SubsystemHealthMatrix, RuntimeNetwork | **Health** list |
| CapabilityOverview, CorrectionSummary gates | **Capability** list |
| HistoricalReplay, GnssProcessing, RtcmTelemetry, NtripActivity | Four activity cards |
| RecentEvents | Fault count in the top bar, details on Diagnostics and the NTRIP caster tab |

The old Station Inspector selects nothing until asked. **Keep that.** The Overview drawing shows OSGF already selected only so you can see the filled state.
