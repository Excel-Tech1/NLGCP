# NLGCP Mission Control 2.0 — Full-Project Reality Assessment

**Independent vision-to-implementation cross-reference and evidence-based technical review**

| Field | Value |
|---|---|
| Repository | `/home/excellence/NLGCP` |
| Branch | `phase14/multignss-realtime-ntrip-validation` |
| HEAD (committed) | `8669f2268bf0567f00115d82ffaade1ef0ba3267` (`docs: record Workstream B publication suite…`), 6 ahead of `origin/phase14/multignss-realtime-ntrip-validation`, not pushed |
| Audit date | 2026-12-12 |
| Audit mode | Read-only inspection only. No source, research result, raw data, Phase 14E record, security register, Docker configuration, dependency, or `.env` was modified. No service was launched, no test suite that writes caches/artifacts was executed, nothing was staged/committed/pushed. |
| Worktree state at audit start | **Dirty and preserved:** 27 modified tracked files, ~30 untracked paths (incl. Phase 02A/02B reports, new Mission Control views/routes, `services/station-monitor/monitor.py`, `tests/container/`, `rtkrcv.nav`, `rtkrcv_202612121624.trace`, LibreOffice lock files). `git diff --check` exit 0 at start. All pre-existing changes preserved untouched. |
| Operational state (unchanged throughout) | `OPERATIONAL_APPROVED = FORBIDDEN`; loopback `127.0.0.1` only; live Nigerian CORS `BLOCKED_EXTERNAL_ACCESS`; physical rover `BLOCKED_HARDWARE_ACCESS`; Phase 14F `PLANNED / NOT STARTED` |
| Evidence labels used | **Currently verified** = re-inspected in this audit (file exists, hash/AST/structure checked, or code path read). **Previously verified** = accepted record in `CURRENT_WORK.md`/`PROJECT_STATUS.md`/`EVIDENCE_INDEX.md`/phase reports + closure audits, **not re-executed here**. **Not reverified** = explicitly not re-run. Running the full suites would write caches and could perturb the preserved worktree, contrary to §12 preservation rules. |

> **Central question:** How close is the NLGCP actually built to the NLGCP originally intended?
> **Short answer:** The *offline scientific core* (archived-RINEX QC → single-base/fixed-VRS RTCM generation → loopback NTRIP → RTKLIB software rover → PRIDE truth comparison) is substantial, reproducible, and in places independently audited. The *operational system* originally specified — live CORS ingestion → real-time network processing → rover-driven VRS generation → RTCM/NTRIP delivery to a physical rover over a WAN, under authenticated multi-user control — **does not exist**. The gap is not a missing dashboard. It is the absence of a connected real-time pipeline, live station access, physical rover validation, and deployable security. Mission Control today can honestly display only asset-backed catalogues, archived experiment summaries, loopback-lab status (mostly `NOT_ATTACHED` in the deployed API), and security findings.

---

## 1. Executive Summary

### 1.1 Verdict in one paragraph

NLGCP is currently **a research platform with a strong offline/loopback engineering prototype core** — not a pre-operational correction platform and not an operational Network RTK service. Generation 0 (scientific baseline) and much of Generation 1 (offline NRTK prototype) and Generation 2 (real-time *replay* platform) of the baseline roadmap (`docs/technical-baseline/v1.0/docs/24-technical-roadmap-and-national-expansion-plan.md:11-41`) have credible implementations and archived evidence. Generation 3 (FCT live pilot: commissioned stations, live ingestion, real survey rovers, authentication/device entitlements, measured SLOs — roadmap §4) has **not started in any verifiable form**. Everything downstream of “a rover connects over a network and positions itself” remains blocked, stubbed, or loopback-only.

### 1.2 What is genuinely built (verified by code inspection + archived evidence)

- **Offline GNSS science chain on authentic Nigerian archives** (2011 IGS08/IGS05 RINEX 2.11, 2024 IGS20 RINEX 3.04/Hatanaka): Phase 4 QC, Phase 3/14C/14D/14E single-base RTKLIB processing, Phase 5 multi-baseline offline network experiments, Phase 6 atmospheric extraction/interpolation with LOOCV, Phase 7 geometry-only VRS, B-02/B-03/B-05 benchmarks, integer-preserving Fixed-VRS (`research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py`, 2,604 lines), and 2-ZWD network ambiguity resolution (`network_iar.py`, 1,054 lines: MW wide-lane + IF narrow-lane LAMBDA + triangle loop closure + blind `FalseFixGuard`).
- **Bit-level RTCM 3.2 generation + independent decoding:** encoders for `1005/1006/1007/1008/1020/1033/1074/1084/1094/1230` (+ lab `4095`; `1124` declared only) in `research/rtcm_generation/`; clean-room `spec_decoder.py`; cross-checked against unmodified RTKLIB `convbin`/`input_rtcm3` and ESA gLAB v6.0.0 (B-06/B-07, Phase 14D/E).
- **Loopback NTRIP lab:** `LocalNtripCaster`/`LocalNtripClient` (`services/correction-service/src/nlgcp_correction_service/caster.py` 737 lines, `publisher.py`, `client.py`), pinned RTKLIB `str2str`/`rtkrcv` loopback tests, byte-exact delivery at `127.0.0.1` (proven); WAN delivery (not proven, explicitly `NOT_MEASURED_LOOPBACK_ONLY`).
- **Reference truth:** PRIDE PPP-AR 3.2.8 offline coordinate verification (B-04: 9/9 Mar-2011, 8/9 Dec-2011 stations; RUST unverified) and 2024 IGS20 catalogue (4 stations), giving 13 API stations total.
- **Read-only control plane:** FastAPI GET-only `/api/v1` (14 committed routes + `/health` = 15 paths at HEAD) serving asset-backed station catalogue, caster/engine/readiness/replay/processing/Phase-14E status; Next.js Operations Centre + Customer Portal prototype consuming it browser-side from `127.0.0.1:8000`.
- **Phase 02A/B container repair (uncommitted worktree):** self-contained API image (RTCM import closure, pinned lock, 3 read-only assets, fail-closed 503) and Compose runtime verification — *previously verified* by Phase 02A/02B reports on the then-dirty tree; the tree has since changed further (see §4.3), so that verification does **not** automatically carry to the present worktree. **Not reverified here.**

### 1.3 What is not built / not connected (the decisive findings)

1. **`services/nrtk-engine` is a stub, by its own declaration.** `services/nrtk-engine/src/main.cpp:11-27` prints `"maturity": "STUB"`, `"gnss_processing_implemented": false`. It has no network processing, no ambiguity resolution, no RTCM, no streaming. Reusable NRTK algorithms exist only as offline Python research code (§8).
2. **No live ingestion path is wired.** The Go ingestor binary (`services/gnss-ingestor/cmd/ingestor/main.go`) hosts only the HTTP health boundary; it validates NTRIP config but never starts the NTRIP client/capture code in `internal/ntrip/` (client, framing, reconnect exist as a library, disconnected from `main`). No authorised live CORS credentials/source exist; status is honestly `BLOCKED_EXTERNAL_ACCESS`.
3. **The deployed API never attaches the replay/processing engines.** `apps/api/src/nlgcp_api/main.py` (84 lines) creates the FastAPI app and includes the router; it never assigns `control_plane_state.replay_orchestrator`, `processing_manager`, `attached_caster`, or `event_bus` (all default `None` in `ControlPlaneState`, `v1_router.py:136-158`). Assignments occur only in scripts/tests (`scripts/run_phase14_historical_replay.py:139-141`, `apps/api/tests/test_v1_api.py:196,249`). Consequence: in Docker, `/replay/status` and `/processing/status` always return the `NOT_ATTACHED`/`IDLE` fallback, caster endpoints report detached, and **Mission Control cannot start, pause, or observe a replay/processing run** — the API is GET-only with no control endpoints at all.
4. **PostgreSQL, NATS, Redis are containerised but not in the runtime path.** Migrations exist (4 Alembic revisions, 16 tables claim) but the HEAD API serves CSV/JSON assets, not SQL. NATS has contracts + a TCP probe (`services/correction-service/src/nlgcp_correction_service/events.py:249-325`) and an in-process `BoundedEventBus`; there is no JetStream publisher implementation consuming it. Redis has **zero** application consumers (grep: no `redis` in correction-service). The worktree adds socket probes (`apps/api/src/nlgcp_api/infrastructure.py`, untracked) including `DRIVER_UNAVAILABLE` for Postgres in-container — honest, but still a probe, not integration.
5. **FKP and MAC are not implemented at all** — zero code, zero RTCM 1014–1017/1034/1035 encoders (verified by grep across `research/` + `services/`; only conceptual mentions in publication docs, e.g. `research/publications/shared/technical_terminology.md:30`). `1033` in the codebase is the receiver/antenna descriptor, unrelated to FKP.
6. **No physical rover has ever consumed a stream.** All “rover” results are RTKLIB software rovers (`rnx2rtkp` offline, `rtkrcv`/`str2str` loopback) against PRIDE truth. Phase 14F (rover integration & field validation) is planned/not started. There are no surveyed control points, no receiver test, no WAN latency/packet-loss measurements.
7. **Security formally blocks any non-loopback deployment:** 13 of 14 findings `OPEN` in `research/archive/validation/security_findings_register.json` (SEC-01/02 CRITICAL … SEC-14 `VERIFIED_LAB_CONTROL`). Several lab mitigations exist in code (Go timeouts now present in `main.go:18-32`; caster `repr=False`, pre-auth cap, `allow_unauthenticated_sourcetable=False` default in `config.py`) but the register has not been superseded — formally OPEN is the only defensible status (§14).
8. **Scientific scope is narrow:** essentially two verified days carry almost all quantitative claims (2024-01-26 DOY 026; 2011-12-05, plus 2011-03-20 supporting Fixed-VRS), on long baselines (105.6–716 km; no `<50 km` Nigerian RINEX 3.04 control), without seasonal/multi-day statistics. Genuine cm-level FIX exists (single-base `est-stec` and Fixed-VRS, `FalseFixGuard`-audited, 0 escapes in Phase 14D/E) but at low full-day availability for VRS (0.5–7.4% in Fixed-VRS sprint; 4–22% long-baseline multi-GNSS in Phase 14E) — a research result, not a service SLO.

### 1.4 Answers to the 17 mandated questions (summary; defended in §§17–22)

1. **Originally intended:** a national, source-independent, fail-closed Network RTK/VRS correction service in validated local cells anchored to NIGNET geodetic truth, delivered by RTCM/NTRIP to authenticated rovers, with a separate web control plane (baseline docs 01/03/08/13/15/16; ADR-001…012).
2. **Genuinely built:** the offline/loopback scientific chain above + read-only control plane + containerised (worktree) API/web images. Not the live service.
3. **Scientifically credible:** archived-data single-base and Fixed-VRS results with PRIDE truth, independent RTCM decoding, loop-closure and false-fix audits (Phase 14D closure audit + Phase 14E independent closure audit), within stated single-day/long-baseline limits.
4. **Implemented but disconnected:** Go NTRIP client library, Python replay/processing managers vs deployed API, Postgres schema vs asset-backed API, NATS contracts vs in-process bus, Redis container, correction-service (no Dockerfile at HEAD; tests/scripts run from source).
5. **Merely experimental:** Fixed-VRS synthesis, causal atmospheric filters (B-05), network IAR windows, FKP/MAC (conceptual only), Customer Portal.
6. **Reusable NRTK code?** Yes — substantial offline Python (network IAR, Fixed-VRS, atmospheric, QC, RTCM) is reusable as the algorithmic core; the real-time streaming engine, session/rover-position handling, epoch synchronisation service, and C++ engine must still be built/integrated. Do not rebuild the science; build the runtime around it.
7. **Longest working workflow:** archived RINEX → QC → single-base (or Fixed-VRS) RTCM generation → `127.0.0.1` NTRIP → `convbin` reconstruction → RTKLIB software rover → PRIDE-truth scoring (Phase 14D/E, 16 + 56 full-day runs). It stops at the software rover on loopback. No step involves a live station, a WAN, or hardware.
8. **What prevents delivery to a real rover?** Simultaneously: no live/captured real-time station feed, no real-time network engine/session service, no non-loopback authenticated caster (SEC-01/02 + fail-closed loopback bind), and no physical rover/field validation.
9. **Biggest technical bottleneck:** absence of a connected real-time pipeline (ingestion→epoch sync→network state→rover-driven correction generation→distribution) as a running service.
10. **Biggest scientific bottleneck:** evidence narrowness — single verified days, long baselines only, no short-baseline control, no multi-day/seasonal generalisation, no empirical guard-trigger/field data.
11. **Biggest application/infrastructure bottleneck:** disconnected runtime (unattached managers, health-only ingestor, probe-only infrastructure, browser-loopback API URL, `restart: no`, no TLS/auth/RBAC, correction-service unpackaged).
12. **Mission Control should display today:** verified asset catalogues (stations/frames/provenance), archived experiment/validation summaries with explicit limitations, loopback-lab status honestly labelled detached/lab-only, security findings read-only, architecture documentation labelled as-documented-vs-built. Nothing implying live coverage.
13. **Defer:** live maps/coverage, caster/replay/processing *control* actions, rover/device management, subscriptions/usage, any “run experiment/replay” execution UI, FKP/MAC presentation as capabilities.
14. **Develop next:** freeze/commit the Phase 02A/B + Mission Control worktree as a reproducible baseline; attach/replace managers behind a supervised service design; wire ingestor client→bus→processing in a loopback real-time replay service; then live-source pilot + physical rover campaign (§21).
15. **Private staging requires:** committed reproducible images, attached runtime services, TLS + real authN/Z, secrets management, locked-down loopback→private-network exposure decision (ADR), monitoring/backup/restore, and closure plan for SEC-01…13 — see §19/§21 Priority 7 exit criteria.
16. **Operational service additionally requires:** commissioned stations with verified coordinates, live ingestion SLOs, real-time NRTK engine validation, multi-day/seasonal field accuracy statistics on control points with physical receivers, WAN performance evidence, 24×7 operations — none exists yet.
17. **Correct engineering order?** Broadly yes for science-first sequencing (truth → QC → atmospheric → VRS → RTCM/NTRIP lab → replay → multi-GNSS), and correctly fail-closed throughout. The deviation is at the application layer: frontend Mission Control/Customer Portal advanced ahead of backend runtime integration, so presentation now runs ahead of connectable functionality. Re-sequence integration before further UI (§21).

---

## 2. Original NLGCP Vision

Sources: `docs/technical-baseline/v1.0/docs/01…24` (baseline date 2026-08-21), ADR-001…012 (`docs/technical-baseline/v1.0/adr/`), `docs/project/RESEARCH_OBJECTIVES.md`, `README.md`. Later phase reports were **not** treated as the definition of original intent except where they record approved scope changes (§3).

### 2.1 Problem and product definition

Nigeria has NIGNET geodetic backbone infrastructure but sparse geometry for homogeneous centimetre RTK; long single baselines decorrelate ionosphere/troposphere/orbit errors, and a single nationwide interpolation surface would misrepresent low-latitude atmospheric gradients (doc 01 §2). NLGCP shall therefore (doc 01 §3, verbatim intent):

1. ingest **live** observations from NIGNET + partner/private + platform-owned CORS (source-independent, ADR-001);
2. preserve raw RINEX/RTCM + station metadata (immutable archive, ADR-009);
3. synchronise, QC and process multi-station observations;
4. provide single-base RTK where suitable;
5. produce network/VRS corrections **within validated regional cells** (ADR-008: local cells, national control — not one monolithic network);
6. refuse/downgrade when integrity fails (ADR-011 fail-closed);
7. encode/distribute via standard protocols, primarily RTCM over NTRIP;
8. expose a **separate** web/API control plane (users, organisations, devices, coverage, subscriptions, operations) — explicitly **never in the correction path** (ADR-007; doc 01 §4, §9 invariant: `CORS → Ingestion → bus → QC/epoch → NRTK engine → integrity → RTCM → NTRIP → Rover`, control plane adjacent);
9. preserve replayability (raw + config + versions + metrics retained);
10. scale Abuja/FCT pilot → regional cells → national coverage.

Users: surveyors/geospatial firms, construction/mining/agriculture/hydrography, government mapping, universities, CORS partners, platform operations (doc 01 §5). Success (doc 01 §8): *“an authorised rover can connect using standard NTRIP, be routed to a valid service, receive timely corrections, achieve statistically validated positioning performance within the supported coverage area…”* — i.e. the acceptance test is a **rover-centric field result**, not a dashboard.

### 2.2 Intended GNSS/NRTK architecture

- **Modes (doc 03):** A single-base (fallback/short-baseline, pilot-derived max distance); **B VRS/NRTK primary** (network ambiguity solution → spatial residuals → interpolation to virtual rover location → RTCM); C degraded/no-correction (never fake-green); D offline PRIDE PPP-AR for coordinates/validation (ADR-003, not the live path). RTKLIB supplies standard mechanics (ADR-002); the project NRTK engine owns eligibility/topology, epoch-sync policy, residual extraction, interpolation-model selection, low-latitude adaptation, VRS construction, hybrid decision, integrity (doc 03 §5; doc 13 §§2–6: station selection, common epochs, slip/outlier handling, ambiguity candidates, integer validation, residual generation only from accepted states, controlled reconfiguration on station loss, sparse-network experiments).
- **VRS lifecycle (doc 15):** rover authenticates → caster receives approximate position (GGA flow) → router selects validated cell → engine chooses station set/network state → interpolate to virtual location → encode RTCM → continuous integrity/latency checks → session record (stations used, model/config, transitions, latency) retained under privacy policy. Hybrid rule: `VRS if network integrity acceptable; elif eligible single-base; else degraded/unavailable`, with hysteresis. FKP/MAC are **not** in the baseline product definition — doc 03/13/15 specify VRS as the chosen representation; FKP/MAC/SSR appear only as literature/future context in later publication planning (§3). Any claim that FKP/MAC were original deliverables would be inaccurate.
- **Atmosphere (doc 14):** spatial error modelling within cells, parameters pilot-derived (no hard-coded unvalidated thresholds — a recurring baseline rule, doc 01 §10).
- **Distribution (doc 16):** RTCM 3.x over NTRIP v2; caster/rover interoperability is a requirement, not an assumption.
- **Infrastructure (docs 05/08/10/19/20/22):** Go persistent ingestion (ADR-004), NATS JetStream backbone (ADR-005), PostgreSQL/PostGIS authoritative store (ADR-006), Docker Compose pilot → Kubernetes only at justified scale (ADR-010), observability/SLOs/runbooks, HA/DR at national stage. Hybrid VRS-primary/single-base-fallback (ADR-012).

### 2.3 Roadmap generations (doc 24)

Gen 0 scientific baseline → Gen 1 offline NRTK prototype (exit: measurable improvement/limits with hold-out validation) → Gen 2 real-time replay platform (exit: deterministic live-like pipeline independent of continuous external CORS) → Gen 3 FCT live pilot (exit: limited production pilot accepted vs accuracy/latency/resilience) → Gen 4 multi-city → Gen 5 national infrastructure. Per-region expansion gate requires rights audit, validated coordinates, geometry, offline + live acceptance, rover/control field acceptance, ops readiness, published polygon/limitations (doc 24 §7). §19 assesses each generation against this exit language.

---

## 3. Evolution of Project Scope

Distinguishing original / later-approved / experimental / proposed / abandoned per the audit mandate:

| Period / artefact | Scope change | Status |
|---|---|---|
| Baseline v1.0 (2026-08-21, docs 01–24 + ADR-001…012) | Full live NRTK/VRS service vision above; Gen 0–5 roadmap; pilot-derived thresholds deliberately unfrozen | **Original requirements (authoritative)** |
| Phases 0–5 (engineering foundation → offline NRTK pilot, DOY 026) | Gen 0/1 execution; honest negative results preserved (Phase 5: nearest single reference beat network mean; Phase 6: `BEST = ZERO`, no interpolator promoted) | Approved research execution; operational defaults locked fail-closed |
| Phases 6–8 (atmosphere/VRS/hybrid decision) | Operational VRS frozen at `VRS_GEOMETRY_ONLY`/`ZERO`; experimental VRS separated from operational pipeline (`research/vrs_generator/.../pipeline.py` vs `experimental_vrs.py`) | Approved guardrail; experimental tier ≠ service |
| Phase 11/12 + Days 1–7 beta sprint | RTCM encoders + loopback NTRIP lab; beta explicitly *internal synthetic engineering beta only* (Day 1 audit: “operational correction beta NOT SUPPORTABLE”) | Approved lab scope; public service explicitly not claimed |
| B-00…B-09 + Fixed-VRS sprint (Nov 2026) | Archive/provenance foundation; coordinate verification; causal atmospheric filters; network IAR + `FalseFixGuard`; multi-GNSS RTCM + independent decoders; backend runtime (contracts/endpoints); Stage-A recorded CORS ingestion; integer-preserving Fixed-VRS as **separately selectable research engine** leaving operational modules untouched | Later-approved research + lab integration; operational locks retained |
| E2E-01, Phase 13 (Ops Centre + Customer Portal CP-01) | Read-only Mission Control 2.0 (dark theme at commit) + separate customer-portal frontend prototype on local demo state; **no backend/auth/provisioning** | Approved frontend scope; explicitly not a product backend |
| Phases 14A–14E | Historical replay runtime (14B), raw-RINEX GNSS processing integration (14C), generated-RTCM positioning validation (14D + closure audit), multi-GNSS/real-time loopback validation (14E, closed accepted-with-limitations); Phase 14F planned | Approved validation programme; loopback/historical only |
| Workstreams A/B (reports + dual publications) | Consolidation/manuscript planning; claim register explicitly marks “C++ live NRTK + FKP/MAC” **UNSUPPORTED** (`research/publications/shared/shared_claim_verification_register.md` CLM-03) | Documentation; **not submission-ready**, author confirmations outstanding |
| Phase 15 empirical research design docs; SSR/PPP-RTK; FKP/MAC literature review | Future research directions only | **Proposed/experimental — not requirements, not implemented** |
| Phase 00/00C, 01, 02A, 02B (Dec 2026) | Git preservation; repository audit (`NOT READY FOR CONTABO OR OPERATIONAL DEPLOYMENT`); API container stabilisation; runtime verification — all **uncommitted worktree** at audit time | Current hardening track; Phase 02C not started |
| Worktree Mission Control rework (uncommitted) | Monochrome tokens/fonts, 7-workspace nav (`apps/web/components/shell/nav-config.ts`), 9 new API routes, new views (`InfrastructureView`, `ArchitectureView`, `ExperimentsView`, `HistoricalReplayView`, `SoftwareRoverView`, `SecurityView`), `infrastructure.py` probes, station-monitor CLI | **In-progress, unverified** — classified IMPLEMENTED/INTEGRATION PENDING in this audit, not VERIFIED |

**Abandoned/superseded:** nothing in the baseline was formally abandoned by ADR. Two softer supersessions matter: (a) early non-causal atmospheric leveling (`common_arc`/`nighttime`, LIM-004) was superseded for real-time purposes by B-05 causal filters, but remains in offline results; (b) `ANCHOR_RELATIVE_FLOAT` experimental VRS (`experimental_vrs.py:122`) was shown to yield 0 genuine FIX and was superseded *as a research direction* by Fixed-VRS — it was never the operational path. No ADR supersedes ADR-001…012; consequently the live-service vision remains the governing requirement against which §§5–16 measure the build.

**Documentation lag (both directions) — a recurring audit finding:**

- `docs/research/LIMITATIONS_REGISTER.md` (2026-11-26) still states “zero genuine FIX”, “no independent MSM4 decoder”, “GPS-only VRS” (LIM-001/006/007) — partially overtaken by B-03/Fixed-VRS/B-06/B-07/Phase 14E, but the register was never updated. Treat it as a dated snapshot, not current truth.
- Conversely, `research/rtcm_generation/.../registry.py` still caps every family at `SYNTHETICALLY_VALIDATED` (1124 `DECLARED`) even though `1005/1006/1020/1074/1084/1094` were later exercised on authentic archives via `multignss_rtcm.py`. Registry status lags evidence; Phase 14E evidence is the stronger source, but neither justifies `OPERATIONALLY_APPROVED`.
- The security register lags lab mitigations already in code (§14). Formal status governs.

---

## 4. Current Repository and Architecture

### 4.1 Committed baseline vs worktree (must not be conflated)

| | Committed HEAD `8669f22` | Worktree at audit (preserved, uncommitted) |
|---|---|---|
| API routes | 14 × `/api/v1` GET + `/health` = 15 paths (Phase 01/02B count) | +9 GET routes (`/stations/health`, `/infrastructure/status`, `/architecture`, `/experiments`, `/datasets`, `/replay/datasets`, `/processing/datasets`, `/validation/rover/status`, `/security/findings`) = 24 v1 routes; `v1_router.py` 639→951 lines |
| API container | **Broken at startup** (`ModuleNotFoundError: nlgcp_rtcm_generation`) per Phase 01 audit §1 | Fixed by Phase 02A packaging (`apps/api/Dockerfile` modified, untracked `pyproject.toml`/`requirements.lock`/`assets.py`) — previously verified, not reverified here |
| Compose | `api` with no `depends_on`; loopback ports only | + `depends_on: service_healthy` on postgres/nats/redis/gnss-ingestor **and** probe env URLs (`git diff compose.yml`). This *changes* Phase 02B-verified behaviour (api+web alone, healthy without dependencies) and contradicts its own comment (“never requires these services”). **Regression risk — see §13.4.** |
| nrtk-engine `main.cpp` | Phase-1 health shell | Modified only to print honest `STUB` JSON (still a stub) |
| Web | Dark Mission Control 2.0 + Customer Portal (Phase 13) | Monochrome token overlay (`--mc-*`, Source Sans 3/IBM Plex Sans/Mono stacks in `apps/web/app/style.css`), 7-workspace nav, 6 new views + 6 new dashboard routes — all untracked/modified, tests untracked |
| Docs | Workstreams A/B committed | `CURRENT_WORK.md`/`PROJECT_STATUS.md`/`EVIDENCE_INDEX.md` modified (Phase 02A/B entries); Phase 00C/01/02A/02B reports untracked |

**Implication:** any statement of the form “the system does X” in this report specifies HEAD, worktree, or script/test context. Phase 02B’s runtime PASS applies to the worktree *as it was on 2026-12-11*; subsequent uncommitted changes (notably Compose `depends_on`, 9 new routes/views influencing bundle/behaviour) invalidate direct carry-over. Status: **previously verified, currently not reverified.**

### 4.2 Component map (inspected)

```
Offline science (Python research packages, run from source/scripts):
  research/gnss_qc ─┐
  research/single_base_rtk (pinned RTKLIB rnx2rtkp) ─┤
  research/network_rtk (Phase 5: multi-baseline rnx2rtkp orchestration)
  research/atmospheric_spatial_model (Phase 6 + B-05 causal filters)
  research/vrs_generator (operational GEOMETRY_ONLY pipeline.py;
                          experimental_vrs.py ANCHOR_RELATIVE_FLOAT;
                          fixed_vrs.py Fixed-VRS; network_iar.py 2-ZWD IAR)
  research/hybrid_decision_engine (Phase 8 policy/decision)
  research/rtcm_generation (encoders, spec_decoder, native RTKLIB/gLAB adapters)
  research/rtcm_replay (Phase 9 framing/replay) ─┐
  research/ntrip_ingestion (Phase 10 client/capture, B-09 providers/Stage-A)
  research/rover_benchmark (B-02) · research/research_archive (B-00) · research/archive (registers)

Loopback runtime (Python, services/correction-service, NOT containerised):
  caster.py / publisher.py / client.py / mountpoints / diagnostics / auth
  gnss_processing.py (Phase 14C GnssProcessingManager, 1,849L)
  historical_replay.py (Phase 14B orchestrator FSM, 869L)
  multignss_rtcm.py (Phase 14E, 1,008L) · realtime_streaming.py (944L)
  rtcm_positioning_validation.py (Phase 14D, 1,363L) · phase14e_validation.py (962L)
  events.py (nlgcp.events.v1 + BoundedEventBus + NATS probe/config)
  decision_bridge.py (Phase 8→11 handoff)

Control plane (containerised in worktree):
  apps/api (FastAPI GET-only, asset-backed; managers attachable only by scripts/tests)
  apps/web (Next.js Ops Centre + Customer Portal; browser→127.0.0.1:8000)
  services/gnss-ingestor (Go: health HTTP server in main; NTRIP client library unwired)
  services/nrtk-engine (C++ STUB) · services/station-monitor (untracked CLI classifier)

Infrastructure containers (compose.yml): postgres(postgis:17-3.5) · nats:2.11-alpine ·
  redis:8-alpine — defined + healthchecked; application wiring: see §13.
External pinned tools (host, not in images): RTKLIB v2.4.2-p13 (rnx2rtkp sha256
  b4a96cd0…, convbin b575f81e…; `research/single_base_rtk/.../rtklib.py:16-19`),
  PRIDE PPP-AR 3.2.8, ESA gLAB v6.0.0 (/opt/gLAB), CRX2RNX.
Data: ${NLGCP_DATA_ROOT} (=/home/excellence/nlgcp-data, present at audit;
  phase14e summary sha256 prefix 440c40afae9f… matches closure record — currently verified existence/hash only).
```

### 4.3 Architecture conformance to baseline

Conforms: control/correction plane separation (ADR-007) is genuinely honoured — indeed over-honoured: corrections never transit the API (API is GET-only; correction plane is script-driven loopback TCP). Source-independent provider catalogue exists as data (B-09 providers) though no live adapter runs. Immutable raw archive honoured (`nlgcp archive verify` previously PASS; raw under data root, derived under `processed/`). Fail-closed integrity (ADR-011) is the project’s strongest architectural trait and is consistently implemented in research/lab code.

Diverges: ADR-002/004/005/006 name RTKLIB/C++ core, Go ingestion, JetStream, Postgres as the *runtime* — in the built system these are respectively an external offline binary, a health server + unwired library, contracts/probe + in-process bus, and DDL-only. The baseline’s real-time data plane (§2.2 invariant chain) has no running implementation; what runs continuously (in Docker) is only the read-only catalogue/control plane. That inversion — control plane containerised, correction plane script-invoked — is the correct diagnosis to carry into Mission Control design (§18).

---

## 5. Implementation Inventory

Classification key (§3 of mandate): VERIFIED / IMPLEMENTED / PARTIAL / EXPERIMENTAL / INTEGRATION PENDING / DOCUMENTED / STUB / NOT IMPLEMENTED / BLOCKED / RESTRICTED. Multiple tags allowed. “Evidence” = strongest inspected artefact; full experiment numbers in §§6–12, 15.

| # | Component | Classification | Evidence (inspected) | Notes |
|---|---|---|---|---|
| 1 | Station catalogues (2011 B-04 + 2024 IGS20) | VERIFIED (archive truth) / IMPLEMENTED (API) | `docs/research/b04_station_coordinate_catalogue.csv` (18 rows), `igs20_2024_station_coordinate_catalogue.csv` (4 rows); `v1_router.py` catalogue loader dedupes to 13 stations | Frames IGS05/IGS08/IGS20 kept native; no silent frame change |
| 2 | Historical archive (RINEX 2011/2024, nav, products) | VERIFIED (previously) | B-00 archive (`research/archive/`, 18 datasets, 311 nested B-02 outputs, `nlgcp archive verify` PASS previously) | Data root present at audit; full re-verify not re-run |
| 3 | PRIDE PPP-AR coordinate verification (B-04) | VERIFIED (offline truth) | B-04 reports; catalogue `classification`/`truth_ready` per station-window | External binary/process; not a service |
| 4 | GNSS QC engine (Phase 4) | VERIFIED (archive) / INTEGRATION PENDING (live) | `research/gnss_qc` (engine/classify/profiles; 1,290 sessions run previously) | No live stream to QC; thresholds provisional (LIM-012) |
| 5 | Single-base RTK (Phase 3 + 14C/D/E) | VERIFIED (offline, archived) | `research/single_base_rtk` runner/rtklib provenance; Phase 14D 16 runs, 14E 56 runs vs PRIDE truth | Long baselines only; `est-stec` required for FIX (§7) |
| 6 | RTKLIB integration | VERIFIED (pinned offline) | `rtklib.py` recorded tag/commit/sha + fail-closed hash assert; convbin/str2str/rtkrcv loopback uses | Upstream bugs documented, worked around in staging, binaries unmodified (§15) |
| 7 | Phase 5 network experiments | EXPERIMENTAL (complete pilot) | `research/network_rtk/runner.py` (747L): admission+geometry+overlap+parallel **per-baseline** `rnx2rtkp` | Not a network solver (§8.1) |
| 8 | Atmospheric model (Phase 6) | VERIFIED negative result / EXPERIMENTAL | `research/atmospheric_spatial_model` (22 src modules): STEC/VTEC/SLM-IPP/ROTI, UNB3m/Niell, LOOCV; `BEST=ZERO` | No interpolator promoted; perimeter `ZERO` wins |
| 9 | Causal filters (B-05) | EXPERIMENTAL (validated offline) | `causal_iono.py` (860L) + `causal_tropo.py`; DCB/IONEX calibration results previously verified | Not wired into any real-time generator service |
| 10 | Operational VRS pipeline (Phase 7) | VERIFIED geometry-only / RESTRICTED operationally | `pipeline.py` + `models.py:145` `"mode":"VRS_GEOMETRY_ONLY"`; correction gate zero-only | By design produces no operational corrections |
| 11 | Experimental VRS (floating) | EXPERIMENTAL (superseded) | `experimental_vrs.py` `ANCHOR_RELATIVE_FLOAT`; B-02: FLOAT gains interior, 0 genuine FIX | Kept for comparison; not a service |
| 12 | Fixed-VRS synthesis | EXPERIMENTAL (authentic-data validated) | `fixed_vrs.py` (2,604L): exact relativistic geometry, 2-ZWD field, `planar_lcm/idw2/ipp_idw2`, FDMA handling, `encode_fixed_vrs_to_rtcm`; `network_iar.py` closures | Offline batch synthesis; no rover-driven session service (§10) |
| 13 | Network IAR + FalseFixGuard | EXPERIMENTAL→VERIFIED components (offline) | `network_iar.py`: MW/IF LAMBDA, `solve_if_narrowlane_two_zwd`, loop closure, `audit_rover_fix_stream` | Reference-only windows; not a streaming network state (§8) |
| 14 | Hybrid decision engine (Phase 8) | IMPLEMENTED (research) / INTEGRATION PENDING (runtime) | `research/hybrid_decision_engine/decision.py` (639L) policy v1.0; `decision_bridge.py` in correction-service | Live decision loop (per-epoch, per-rover) does not exist |
| 15 | RTCM encoders | VERIFIED (synthetic + authentic exercise) | `research/rtcm_generation/messages.py` (1,222L), `registry.py` statuses capped `SYNTHETICALLY_VALIDATED` | `1124` DECLARED/no encoder; `1230` spec-decoder only (RTKLIB unsupported) |
| 16 | RTCM independent decoding | VERIFIED | `spec_decoder.py` clean-room; native RTKLIB + gLAB adapters; B-06/B-07 15/15 previously | gLAB: CRC+1005/1006/1008 only; MSM4 unsupported there |
| 17 | RTCM replay (Phase 9 + 14B) | VERIFIED (loopback transport) / INTEGRATION PENDING (deployed API) | `research/rtcm_replay` + `historical_replay.py` FSM + `scripts/run_phase14_historical_replay.py` (uvicorn in-process attach) | Deployed API cannot drive it (§4.1, §13) |
| 18 | GNSS processing integration (14C) | VERIFIED (script/CLI loopback) / INTEGRATION PENDING (API) | `gnss_processing.py` `GnssProcessingManager`; `scripts/run_phase14c_gnss_processing.py` (--smoke, no uvicorn attach) | Same deployment gap as replay |
| 19 | Multi-GNSS RTCM + realtime loopback (14E) | VERIFIED (loopback/archived) | `multignss_rtcm.py`, `realtime_streaming.py`, `phase14e_validation.py`; summary JSON present, hash prefix matches closure | §11/§15 |
| 20 | NTRIP lab caster/client (Phase 12) | VERIFIED (loopback) / RESTRICTED (non-loopback forbidden) | `caster.py`/`auth.py`/`config.py` loopback fail-closed validation | No TLS/prod auth; SEC-01/02 OPEN |
| 21 | Go gnss-ingestor binary | STUB (runtime) + IMPLEMENTED library (unwired) | `main.go`: health mux only; `internal/ntrip/client.go` full client never called from main | Biggest single disconnect (§4.1) |
| 22 | Python NTRIP ingestion (Phase 10/B-09) | IMPLEMENTED (recorded/loopback) / BLOCKED (live) | `research/ntrip_ingestion` client/capture/providers; Stage-A 31/31 recorded frames previously | Stage-B fail-closed `BLOCKED_EXTERNAL_ACCESS` |
| 23 | C++ nrtk-engine | STUB | `main.cpp:11-27` self-declared; `health.c` returns `"ok"` | Falsifies any “real-time C++ engine” claim (CLM-03 UNSUPPORTED) |
| 24 | Station monitor | IMPLEMENTED (untracked CLI) / DOCUMENTED claim of live daemon = false | `services/station-monitor/monitor.py` classifies all stations `HISTORICAL_ARCHIVE_OFFLINE`; API `/stations/health` (worktree) same honesty | No daemon, no live feed — correctly labelled |
| 25 | FastAPI control plane | VERIFIED (HEAD 15 paths, read-only) / IMPLEMENTED-unverified (worktree +9) | `v1_router.py`, `main.py` GET-only CORS, generic 500, nosniff/DENY headers | Zero auth (by lab design); managers unattached (§13) |
| 26 | PostgreSQL/PostGIS | DOCUMENTED+DDL IMPLEMENTED / INTEGRATION PENDING | 4 Alembic revisions; `database/migrations/001_enable_postgis.sql` | HEAD API never queries it; worktree probe-only, driver absent in image |
| 27 | NATS JetStream | PARTIAL (contracts/probe) / INTEGRATION PENDING | `events.py` config+probe+subjects; `BoundedEventBus` in-process | No publisher/subscriber wire implementation in app path |
| 28 | Redis | DOCUMENTED (container) / NOT IMPLEMENTED (app) | `compose.yml` service+healthcheck only | No client code anywhere in services |
| 29 | Mission Control (Ops Centre) | VERIFIED prototype (HEAD, dark) / IMPLEMENTED-unverified (worktree monochrome) | `apps/web` components/views; TelemetryProvider polls snapshot endpoints browser-side | Read-only; no control actions exist to offer |
| 30 | Customer Portal | EXPERIMENTAL prototype | `apps/web/app/(customer)/`, `lib/portal` local state | No backend/auth/payment/provisioning (explicit) |
| 31 | FKP | NOT IMPLEMENTED (conceptual) | Publication docs only; zero code/encoders (grep-verified) | RTCM 1034/1035 absent |
| 32 | MAC | NOT IMPLEMENTED (conceptual) | As FKP; RTCM 1014–1017 absent | — |
| 33 | Physical rover integration | NOT IMPLEMENTED / BLOCKED | Phase 14F planned; `BLOCKED_HARDWARE_ACCESS` in all status payloads | Software rover only (§12) |
| 34 | Live CORS ingestion | BLOCKED | B-09 Stage-B gate; ingestor unwired; no credentials | `BLOCKED_EXTERNAL_ACCESS` |
| 35 | AuthN/Z, TLS, RBAC | NOT IMPLEMENTED (lab substitutes only) | Constant-time Basic (lab), loopback bind, `allow_credentials=False`, GET-only | SEC-01/02/06 OPEN block non-loopback |
| 36 | Container deployment (api+web) | VERIFIED previously (02B, dirty tree then) / NOT REVERIFIED (tree changed) | Phase 02A/B reports | HEAD image broken; worktree fixed but uncommitted; `restart: no`; no digest pin/scanner |
| 37 | Correction-service packaging | NOT IMPLEMENTED (no Dockerfile/Compose at HEAD) | SEC-10; runs from source/venv/scripts | Cannot deploy the actual correction plane as a container today |

Counts inspected: research Python packages total ~150 files (network_rtk 16, atmospheric 34, vrs_generator 16, hybrid 17, rtcm_generation 20, rtcm_replay 24, ntrip_ingestion 28, single_base 26, gnss_qc 10, rover_benchmark 6 incl. tests); correction-service 19 source modules; API 14 modules; Go 21 files; C++ 4 files. File counts prove *existence*, not function — function claims above rest on code-path reading + archived run evidence, per mandate.

---

## 6. GNSS Infrastructure Assessment

**Station catalogue & provenance — VERIFIED for archives.** Two coordinate catalogues with native frames/epochs/antenna/receiver/processing-mode/hash provenance: B-04 2011 (windows Mar IGS05 + Dec IGS08, PRIDE PPP-AR 3.2.8, antenna ΔH 0.171 m) and IGS20 2024 (4 stations, epoch 2024.070). API dedupes to 13 stations. Southern-Nigeria provisional coordinates (11 codes, RINEX approximate positions) were correctly **never promoted** (`AUDIT_BLOCKED_COORDINATE_PROVENANCE`) — good provenance discipline; they must not appear in Mission Control as verified stations.

**Observation availability — archived only.** 2024: 1,290 canonical station-days inventoried, 266 days ≥2 stations, but only DOY 026 passes verified-coordinate gates for ≥3-station work (`PROJECT_STATUS.md` Phase 2/3/5). 2011: 3,018 files/11 stations audited, with silent Dec-2011 RUST L2/P2 outage caught by QC. Constellations in archives: 2011 GPS+GLONASS; 2024 GPS+Galileo+GLONASS; **zero BeiDou** — correctly reason `1124` is declared-only.

**Live connectivity — BLOCKED, honestly.** No authorised NIGNET/partner feed, no credentials, Stage-B gate fail-closed, Go client unwired, Python Stage-A limited to recorded file replay (31/31 frames, previously verified). Station health today is therefore *catalogue classification* (`HISTORICAL_ARCHIVE_OFFLINE` / `UNAVAILABLE_NO_LIVE_FEED`), not monitoring. **The platform cannot ingest or manage real observations continuously.** Any Mission Control “live stations/coverage” would be fabrication; the worktree `/stations/health` + `station-monitor/monitor.py` correctly refuse to imply otherwise.

**Persistence:** immutable raw archive under data root + B-00 machine-readable registers + JSON/CSV asset copies baked toward the API image (worktree). Postgres station-registry DDL exists but the running catalogue source is files (§13). Backup/DR for the data root is documented as practice (hash verification), not as a tested restore — no evidence of restore drills was found. Classify backup/recovery **DOCUMENTED, not validated**.

---

## 7. Single-Base RTK Assessment

**Implemented & verified offline.** Pinned RTKLIB v2.4.2-p13 `rnx2rtkp` (recorded sha256 enforced fail-closed, `rtklib.py` `assert_recorded_rtklib`) via `research/single_base_rtk` (pipeline/runner/conversion/nav/solution) and reused by correction-service processing/validation. Modes exercised: `standard_brdc_saas` (FLOAT-only on these long equatorial baselines) and `long_baseline_est_stec`+`est-ztd` (ionosphere estimated), `pos2-slipthres=0.050 m` retained after forensic sensitivity analysis.

**Demonstrated accuracy (previously verified, Phase 14D/E closure-audited; not re-run here):**

- 2024 EKAK→PHRI (105.6 km): `est-stec` static H RMS ≈0.026 m, kinematic ≈0.083 m (RTCM-mediated vs direct differ by only 2.52 mm static / 5.31 mm kinematic H RMS — i.e. RTCM transport adds negligible error vs direct RINEX processing); guard-validated FIX 866–1,065 epochs, 0 escapes.
- 2011 CGGT→OSGF (216.3 km): static ≈0.039 m, kinematic ≈0.145 m; 563–590 guard FIX, 0 escapes.
- Phase 3 heritage: DOY026 baselines FLOAT-only under standard config (0.968 m H RMSE EKAK–PHRI) — the `est-stec` requirement for FIX at these lengths/iono conditions is itself a finding, not a defect.

**Reproducibility:** configs hashed (`config_sha256`, processing manifests), 4/4 bit-exact `.pos` reproduction in 14D closure audit, archive SHA gates. **Limits:** baselines are long (≥105 km); no short-baseline `<50 km` Nigerian control exists, so “single-base works” is proven where it is hardest for FIX availability yet unproven in the short-baseline regime where a fallback service would actually operate; two days only; software rover only. Classification: **VERIFIED offline research capability; INTEGRATION PENDING as a service mode; NOT validated as field RTK.**

---

## 8. Network RTK Engine Assessment

### 8.1 What exists — three distinct artefacts that must not be conflated

**(a) `research/network_rtk` (Phase 5) — orchestration, not a network solver.** `runner.py` plans experiments (QC admission → geometry → common-epoch overlap → fingerprints) then executes **independent per-baseline** `rnx2rtkp` runs in parallel and compares metrics/residuals (`.pos`-derived ENU residuals; satellite-level fields explicitly null with reasons in `residuals.py`). There is no joint double-difference network adjustment, no network ambiguity state, no correction field. Its honest Phase-5 result — nearest single reference outperformed the network mean on DOY 026 — stands. Classify: **IMPLEMENTED research harness; DOCUMENTED pilot; not an NRTK engine.**

**(b) `research/vrs_generator/network_iar.py` + `fixed_vrs.py` (B-03/Fixed-VRS) — genuine offline network algorithms.** MW wide-lane + IF narrow-lane LAMBDA (custom LTD L/Z reduction, ratio test), 2-ZWD IF solution, triangle loop-closure validation (583/583 exact-zero N1 closures on authentic 2011 windows, previously verified), `FalseFixGuard` blind audit; Fixed-VRS adds clock-consistent relativistic geometry, continuous integer SD datum, common auxiliary-subset selection, handover LLI flagging, GLONASS FDMA FCN handling, and RTCM encoding via existing B-06 encoders. This is real computational science and the project’s most valuable reusable asset. **But** it runs as offline batch synthesis over archived windows with a *chosen* virtual/target station — there is no streaming epoch-synchronised network state, no per-rover session, no GGA-driven placement, no station-loss reconfiguration service (handover logic exists in synthesis; a live topology service does not).

**(c) `services/nrtk-engine` (C++) — STUB.** Self-declared (§5 #23). Anyone describing NLGCP as having a “C++ real-time NRTK engine” is contradicted by the binary’s own `--status` output. CLM-03 in the publication claim register already marks this UNSUPPORTED; this audit concurs.

### 8.2 Capabilities checklist (mandate §4.3)

| Capability | Present? | Where / caveat |
|---|---|---|
| Multi-reference processing | Partial (offline) | (a) parallel baselines; (b) reference-network windows over archives |
| Network ambiguity resolution | Yes (offline reference-only) | 2-ZWD NL LAMBDA in `network_iar.py`; windows, not continuous state |
| Double-difference network solution | Partial | DD ambiguities inside IAR windows; no joint network adjustment engine |
| Atmospheric error estimation | Yes (offline) | Phase 6/B-05 `STEC/ZWD` fields feeding (b); operational default still `ZERO` |
| Spatial interpolation | Yes (offline) | `planar_lcm/idw2/ipp_idw2` (+ Phase 6 zero/nearest/IDW/planar LOOCV) |
| Correction generation | Yes (offline synthesis) | Fixed-VRS→RTCM bundles; single-base→RTCM in 14C/E |
| Rover-dependent workflow | **No** | Target station pre-chosen; no GGA session, dynamic VRS placement, or caster-integrated generation |
| Real-time network processing | **No** | Batch scripts; loopback *streaming of pre-generated/generated-after-the-fact* streams is not real-time network estimation |
| Network health management | Partial (offline admission) | QC admission + hull/geometry gates; no live health service (§6) |
| Failure handling | Partial (fail-closed gates) | Hull block, subset/handover rules, `FalseFixGuard`; no live reconnection/reconfiguration service |

**Answer to Q6:** reusable engine *algorithms* substantially exist in Python; the *engine* (long-running, streaming, rover-aware service) does not and must be developed — by wrapping/integrating (b) behind a real-time runtime (§21 Priority 4), not by rewriting the mathematics and not by pretending the C++ shell is it. Performance note: Python batch throughput is adequate for research/replay; live epoch-rate network estimation (1 Hz-class, multi-station) is unmeasured and cannot be claimed.

---

## 9. Atmospheric Modelling Assessment

**Implemented:** Phase 6 extraction (GF/MW arc STEC, SLM-IPP VTEC, ROTI, Saastamoinen/Niell tropo, UNB3m) + interpolation (`interpolate` zero/nearest/IDW/planar/barycentric) with identical-sample LOOCV; B-05 strictly causal iono/tropo filters with CODE/CAS DCB+IONEX calibration. **Validation (previously verified):** interior-hull LOOCV gains +26–30% (Phase 6; causal B-05 +27.5–30.4%, DCB/IONEX VTEC RMSE −62…−89%, causal 1-step ZWD 3.63 mm RMSE) — but perimeter/extrapolation folds are won by `ZERO`, and the only fully-verified 2024 network is perimeter geometry. Hence operational `BEST = ZERO` is the scientifically correct promotion decision to date.

**Suitable for Network RTK?** As an offline research model family: yes, with measurements and hold-out discipline. As a validated real-time correction source: **no** — no streaming causal-filter service is wired into Fixed-VRS generation as a running pipeline (Fixed-VRS uses its own fixed atmospheric decomposition from network IAR; B-05 filters were benchmarked, not productised), seasonal/scintillation generalisation is single-day-bound (post-sunset ROTI disturbances documented; kinematic errors remain ~1 m in worst evening windows in B-02), and no field truth beyond PRIDE ZTD/coordinate comparisons exists. Classify: **EXPERIMENTAL, partially validated; operational promotion correctly withheld.** The audit endorses retaining `BEST=ZERO` until multi-day interior+perimeter evidence with short baselines exists (§21 P4/P6).

---

## 10. VRS / FKP / MAC Assessment

| Mode | Implementation truth | RTCM | Real-time / rover-driven | Independent validation |
|---|---|---|---|---|
| **Operational VRS** (Phase 7 `pipeline.py`) | Geometry-only by design (`VRS_GEOMETRY_ONLY`, zero correction gate) | Bridge exists (`rtcm_bridge.py` experimental) | No | Geometry pilots reviewed; **positioning deliberately not performed** operationally |
| **Experimental float VRS** | Offline python; interior FLOAT gains (2011 OSGF kin H −56.6%), **0 genuine FIX**, 7 false `Q=1` proven wrong-integer | `1005+1074` (GPS) | No | B-02 52×24h runs vs PRIDE; leakage-controlled |
| **Fixed-VRS** | Offline synthesis (most mature): first genuine cm FIX on authentic data (e.g. 2011-12-05 quad `planar_lcm` static 14 guard-FIX at 4.68 cm H / kinematic 25 FIX, 0 escapes in primary configs; full-day availability low 0.5–7.4%) | `1005/1006+1020+1074/1084/1094` (+1230 spec-only contexts) via B-06 encoders; 3-decoder PASS | **No** — pre-chosen target, batch windows; no GGA session service | PRIDE truth + bootstrap CIs; 3-decoder cross-check; escape clusters forensically dissected (honest) |
| **FKP** | **Not implemented** (conceptual; note in Fixed-VRS report that planar gradients are mathematically subsumed by `planar_lcm` VRS for research purposes) | 1034/1035: **absent** | No | None |
| **MAC** | **Not implemented** | 1014–1017: **absent** | No | None |

Mandate warning applied: RTCM *message* generation (e.g. emitting an MSM4 stream) is not proof of a VRS/FKP/MAC *service*. NLGCP proves the former for VRS-flavoured synthesis; it does not prove the latter for any mode. Fixed-VRS’s matplotlib-free, fail-closed hull behaviour (2024 PHRI exterior `BLOCKED_INVALID_GEOMETRY`) is exactly the integrity behaviour a service would need — as a batch gate, not yet a session service.

---

## 11. RTCM and NTRIP Assessment

**Messages (registry truth vs exercised truth).** Encoders exist for 1005, 1006, 1007, 1008, 1020, 1033, 1074, 1084, 1094, 1230, 4095-lab; 1124 declared-only. Authentic-archive exercise (Phase 14E, previously verified): 1006 (ΔH 0.1710 m exact, else 1005 fallback), 1020 (authentic FCNs −7…+6), 1074/1084/1094 (+1230 honestly omitted on RINEX 2.11). Synthetic-only validated: 1007/1008/1033/1230/4095. Encoding accuracy: PR RMS ≈5.17 mm, phase RMS ≈0.17 mm, ARP ≤0.062 mm error, `convbin` 2,880/2,880 epoch reconstruction — strong protocol evidence.

**Decoders/interoperability.** Three families: clean-room `spec_decoder` (zero shared code with encoders/Phase-9 CRC), unmodified RTKLIB `convbin`+native `input_rtcm3`, ESA gLAB v6.0.0 (CRC-24Q + 1005/1006/1008 only; MSM4 unsupported; upstream `input.c:864` bug documented). `pyrtcm` appears in Phase 14E closure evidence (synthetic 355/355). **No commercial receiver has decoded any of this.** RTKLIB drops E31/E33/E34/E36 (`MAXPRNGAL=30`) and lacks 1230 — documented, acceptable for research, must be disclosed for any service claim.

**NTRIP.** Lab caster/client (v1/v2, sourcetable, Basic auth constant-time, bounded broker/queues, backoff/reconnect) + RTKLIB `str2str` pull/push/outage-reconnect + `rtkrcv` NTRIP+TCP loopback — all **loopback-proven**: 100% byte-exact, 0 CRC failures (5,784-frame 2011 and 8,662-frame 2024 streams; p95 3.7–13.1 ms *loopback*). **What loopback proves:** framing, auth logic, broker fan-out, client resilience, RTKLIB interop on one host. **What it does not prove:** WAN latency/jitter/loss, NAT/firewall traversal, caster scaling/concurrency under real rovers, TLS behaviour, credential lifecycle, multi-source contention, or availability. Phase 14E correctly labels WAN `NOT_MEASURED_LOOPBACK_ONLY`; Mission Control must preserve that label verbatim wherever caster/NTRIP status appears. Non-loopback bind is fail-closed in code (`config.py` `_validate_loopback_host`) — a lab control (SEC-14), not a deployment capability.

---

## 12. Rover Integration Assessment

- **Software rover workflows: extensive & verified (offline/loopback).** `rnx2rtkp` direct + RTCM-mediated (Baseline B reconstructs base RINEX *only* from NTRIP-received bytes + decoded ARP — good anti-leakage design), B-02 benchmark (52×24h), B-03/Fixed-VRS runs, 14D (16 runs), 14E (56 runs, 24,750 guard-accepted FIX epochs, 0 escapes — closure-audited), `rtkrcv` live-loopback streaming (15 epochs, `rspntrip_c: response ok`).
- **Physical receiver: never used.** No make/model test, no firmware interop, no antenna/cabling/field procedure evidence anywhere. `BLOCKED_HARDWARE_ACCESS` is accurate.
- **Independent control: PRIDE PPP-AR coordinates** serve as truth for station-based tests (strong for station-as-rover experiments). There are **no surveyed ground control points** enabling an independent field-accuracy claim for a moving rover in the field.
- **Recorded metrics:** FIX availability (with corrected expected-epoch denominator after 14D audit found the `len(epochs)` caveat on partial sessions), guard accept/reject true-error distributions, ROTI (99.83% coverage) and DOP/GNSS-geometry analyses (G+E PDOP −30…−32%). Correction age/TTFF as *service* metrics: not measured (no service). ROTI/PDOP guard gates: synthetically unit-tested, **0 empirical triggers** across 56 runs — wired monitoring, unproven as protection. Do not present them as validated guards.

Classification: software rover **VERIFIED (archived/loopback)**; physical rover **NOT IMPLEMENTED + BLOCKED**; field accuracy **NOT CLAIMED anywhere credibly — keep it that way.**

---

## 13. Application and Backend Assessment

### 13.1 FastAPI (`apps/api`)

HEAD: 14 GET `/api/v1` routes + `/health`, all read-only, unauthenticated, loopback-CORS, GET-only methods, generic error bodies, security headers (worktree `main.py` adds request-id/nosniff/DENY/referrer logging — implemented, unverified). Payloads consistently carry `operational_approved=false`, `FORBIDDEN`, `127.0.0.1_LOOPBACK_ONLY`, `VRS_GEOMETRY_ONLY`. Asset-backed (CSV/JSON in image, fail-closed 503 worktree) — hence healthy without DB/NATS/Redis at HEAD (Phase 02B previously verified). **AuthN/Z: none** — acceptable only as a loopback lab control plane; any staging needs real authentication (§14).

Worktree (+9 routes, `infrastructure.py` probes, master-programme tests — all untracked): endpoints are honest probes/catalogue serialisations, AST-valid, but **not yet verified end-to-end** (no Phase 02B-equivalent run; this audit did not execute them). Classify worktree API additions **IMPLEMENTED / INTEGRATION PENDING verification**.

### 13.2 The attachment gap (most important backend finding)

`ControlPlaneState` defaults everything to `None` (`v1_router.py` dataclass); `main.py` attaches nothing; grep proves assignments exist only in `scripts/run_phase14_historical_replay.py`, `scripts/run_e2e_system_validation.py`, and tests. Therefore:

- Dockerised API ⇒ caster `NOT_ATTACHED`, replay `IDLE` fallback (with fallback dataset list), processing `IDLE` fallback, Phase-14E `UNAVAILABLE` unless summary injected (it is not, in `main.py`), `database/nats/ingestor_status = UNKNOWN` at HEAD (worktree probe endpoint can improve NATS/Redis/ingestor labels when Compose-stacked, Postgres remains `TCP_REACHABLE_DRIVER_UNAVAILABLE` in-image by design).
- The Phase 14B/C record language (“attached `processing_manager`”) describes the **script-hosted** process, not the containerised service. Both were true in their contexts; conflating them in Mission Control would mislead operators.

This is not a bug in the research code — scripts genuinely drive loopback demos. It is an **integration absence**: no supervised service lifecycle owns replay/processing/caster in the deployed topology, and no (authenticated) control verbs exist to drive them. Mission Control must be designed around that fact (§18), and Priority 2 (§21) fixes it before any “play replay” UI.

### 13.3 Frontend (`apps/web`)

HEAD (Phase 13): Operations Centre (8 routes) + Customer Portal (11 routes incl. auth prototypes), TelemetryProvider polling the snapshot endpoints every 15 s browser-side, explicit offline states (Phase 02B browser-verified previously: API-down ⇒ `CONTROL PLANE OFFLINE`, no fabricated telemetry, recovery on restart). Customer Portal is local-state demo data by explicit design.

Worktree: monochrome token system + Source/IBM Plex stacks (system fallbacks; no webfont dependency added — matches “no external fonts” heritage), 7-workspace nav collapsing legacy routes, new views consuming new endpoints via `useEndpoint` (GET-only, abort-safe, explicit unavailable states) except `HistoricalReplayView`, which reads telemetry snapshot (thus still hostage to §13.2). Untracked tests (`master-programme-views.test.tsx`) exist; **not re-run here**. Classify: **IMPLEMENTED (worktree), verification pending.** Design-direction assessment in §18 — the tokens satisfy the requested monochrome/Plex direction *on paper*; whether the rendered product achieves “generous whitespace, restrained colour” needs the browser QA that Phase 02B performed for the old theme and that has not been repeated for the new views.

### 13.4 Containers & Compose

- **HEAD:** API image builds but crashes on import (Phase 01 §1.3) ⇒ HEAD Compose `api` is **not deployable**. Web image previously healthy. Postgres/NATS/Redis/ingestor images defined; correction-service & nrtk-engine have **no Compose services**.
- **Worktree Phase 02A/B (previously verified):** API image fixed (self-contained wheel + RTCM closure + pinned lock + assets; 62.8 MB; UID 65532), no-cache builds pass, loopback-only publication, manual restart recovers, forced kill stays down (`restart: no`), clean `down`. Limitations carried forward: base images **not digest-pinned**, **no scanner**, CI job added but not executed on GitHub Actions (per record), full suite `945/945` **unreproduced** (Phase 01 found timeout + flaky `str2str/rtkrcv` test under load — that discrepancy stands unresolved).
- **Worktree Compose regression (currently verified by diff):** adding `depends_on: service_healthy` (postgres/nats/redis/ingestor) to `api` contradicts the adjacent comment and Phase 02B posture. `docker compose up api web` would now *require* the full healthy stack (and data-root subdir binds with `create_host_path: false`), breaking the verified minimal topology and making “API healthy without dependencies” false. Either the probes should inform a *status* overlay while `api` stays dependency-free (recommended, Priority 1), or the topology change needs its own verification report. **Do not commit this hunk silently.**
- **Reproducibility:** API packaging improved markedly (lockfile, allowlist `.dockerignore`, wheelhouse). Remaining gaps: unpinned bases, Python 3.12.16-in-image vs 3.12.3 venv drift (Phase 01 toolchain table), browser-baked `127.0.0.1:8000` (no `NEXT_PUBLIC_NLGCP_API_URL` wiring, no server-side proxy — Phase 02B §9), `NLGCP_DATA_ROOT` subdirs must pre-exist. A private-staging topology cannot use a browser-loopback URL (§21 P7).

### 13.5 Database / NATS / Redis / Go (runtime truth)

| Subsystem | Migrations/code | Runtime wiring | Audit classification |
|---|---|---|---|
| PostgreSQL/PostGIS | 4 Alembic revisions (`8a8bd64d3102` baseline → `45cf…` registry → `5d50…` provenance → `9c4a7e2f1b08` B-08 control plane); E2E previously verified live apply + `OPERATIONAL_APPROVED` CHECK constraints + 16 tables | HEAD API: none. Worktree: optional psycopg count probe; image has no driver ⇒ `DRIVER_UNAVAILABLE` | Schema VERIFIED (previously, live E2E); application INTEGRATION PENDING |
| NATS JetStream | `events.py` contracts/subjects/config/probe; Compose `nats:2.11` | E2E previously: raw TCP PUB/SUB 10/10 (server works). App: `BoundedEventBus` in-process only; Go config carries `NATSURL` field, no publisher | PARTIAL / INTEGRATION PENDING |
| Redis | Compose `redis:8` + PING (E2E previously `+PONG`) | **No application client code found** | NOT IMPLEMENTED (app) |
| Go ingestor | Full `internal/ntrip` client/capture/reconnect + health reporters + timeouts (worktree `health.go` touched) | `main.go` never starts client/capture or NATS publish; `/ready` can say READY while `DISCONNECTED` (Phase 01 §1.4) — semantics to fix before any staging | STUB runtime / IMPLEMENTED library |

---

## 14. Security and Governance Assessment

**Register (governing record, unmodified by this audit):** `research/archive/validation/security_findings_register.json` — 14 findings: SEC-01 CRITICAL (plaintext Basic/SOURCE credentials, no TLS), SEC-02 CRITICAL (plaintext static in-memory store; API zero auth), SEC-03 HIGH (pre-auth thread spawn), SEC-04 HIGH (source limits/locks), SEC-05 HIGH (Go server timeouts — *now mitigated in worktree/HEAD code* `main.go:18-32`, register stale), SEC-06 HIGH (`POSTGRES_PASSWORD:-CHANGE_ME`, unauthenticated NATS/Redis), SEC-07 MEDIUM (per-recv vs cumulative header deadline), SEC-08 MEDIUM (unauthenticated sourcetable default — *now `False` in `config.py`*), SEC-09 MEDIUM (`repr` secret leak — *now `repr=False`*), SEC-10 MEDIUM (no correction-service container, no vuln/secret scanning), SEC-11 LOW (audit events), SEC-12 LOW (silent sourcetable parse failure), SEC-13 LOW (queue-overflow drop policy), SEC-14 INFORMATIONAL `VERIFIED_LAB_CONTROL` (loopback bind, constant-time compare, TLS-verify default in Phase-10 client, non-root containers, etc.). 13 OPEN / 1 VERIFIED_LAB_CONTROL; 12 findings `blocks_non_loopback_deployment=True`.

**Discrepancy handling (mandate: preserve findings, show disagreement):** B-08 lab mitigations for SEC-03/04/05/07/09/11 exist in current code (pre-auth cap `max_pre_auth_connections`, `repr=False`, Go timeouts, sourcetable default flipped) yet the register still says OPEN. Correct audit posture: **formally OPEN until a superseding register revision with retest evidence is approved**; mitigations noted as lab-level, loopback-scoped, unverified for non-loopback. The worktree does not (and this audit must not) quietly close findings.

**Verified controls:** strict `127.0.0.1` bind fail-closed (caster, client, API CORS allowlist refusing `*`, Compose loopback port publication), constant-time auth compare, bounded queues/connections/timeouts (lab), non-root API image UID/GID 65532 (02A), generic error payloads + request-id logging (worktree), secret-redaction in events/logs (Phase 14E `str2str` log redaction previously), `.env` ignored/not read in audits, no secrets in git history per Phase 00C.

**Open exposure if deployed as-is beyond loopback:** credential interception (SEC-01), credential store compromise/rotation absence (SEC-02), default DB password (SEC-06, also present in worktree Compose diff — must parameterise before any staging), unauthenticated API + infrastructure probes, no TLS termination/reverse-proxy design, no image scanning/digest pinning (SEC-10 corollary), no backup/restore proof.

**Governance verdicts (all concur, unchanged):** private *loopback lab* use: permitted under current controls. Private staging on a host/network: **not yet permissible** — requires §21 P7 exit criteria + explicit ADR lifting/modifying the loopback boundary. Public exposure / operational approval: **FORBIDDEN**. Phase 14F live/hardware tracks remain gated. This audit modifies no security record.

---

## 15. Scientific Evidence Assessment

### 15.1 Phase 14D (generated-RTCM positioning) + closure audit — **Accepted with documented limitations; credible within scope**

Design strengths: authentic full-day pairs (2011 CGGT→OSGF 216.291 km IGS08; 2024 EKAK→PHRI 105.553 km IGS20) chosen for verified PRIDE coordinates; Baseline B from NTRIP-received bytes only (anti-leakage); 2,880/2,880 matched epochs; independent `.pos` recalculation (0 discrepancies/16 runs in closure audit); FIX denominator flaw found and disclosed; MSM4-quantisation forensic (G04 ΔGF 0.050272 m raw → 0.049895 m after MSM4 → +5 knife-edge crossings; `pos2-slipthres` sweep proving the threshold must stay 0.050 m); `FalseFixGuard` 49/49 false fixes blocked, 0/6,191 escapes. Weaknesses (all self-documented): 2 days, long baselines, GPS-only in 14D proper, `brdc_saas` divergence (0.32/0.83 m) explained but shows configuration sensitivity near slip thresholds, no field/control-point validation. **Claims supported:** RTCM-mediated ≡ direct processing to mm-level under `est-stec`; guard prevents false-FIX acceptance on these runs. **Not supported:** any general RTK accuracy claim beyond these baselines/days/configs.

### 15.2 Phase 14E (multi-GNSS + realtime loopback) + independent closure — **Closed accepted-with-limitations; credible within scope**

Strengths: 56 full-day runs independently recalculated (0 `.pos` discrepancies; summary JSON hash prefix `440c40afae9f…` currently re-verified present at data root); honest trade-offs published (2024 ABFC 487.6 km: G+R+E cuts kinematic H RMS −83% yet full-vector LAMBDA FIX falls to 4.06–6.46% without PAR — multi-GNSS helps FLOAT accuracy, hurts naive FIX rate; a result many projects would have buried); reconciled `184/184` (not prose `174/174`) `brdc_saas` false-fix rejections; `25/56 wall_s=0.0` resume-provenance disclosed (timing only); ROTI/PDOP gates **0 empirical triggers** disclosed. Upstream RTKLIB `rinex.c:730` Galileo band-overflow forensically isolated and worked around in derived staging (raw untouched, binary unmodified) — exemplary handling. Weaknesses: same 2-day scope, no `<50 km` multi-GNSS control, loopback-only transport, software rover only, no PAR comparison, no WAN, guard-trigger empirics absent. Phase 14F plan correctly gates these gaps rather than eliding them.

### 15.3 Supporting programme (B-00…B-09, Fixed-VRS, E2E-01, Phases 3–13)

| Claim family | Supported? | Basis / limit |
|---|---|---|
| PRIDE-verified 2011/2024 coordinates as truth | **Fully** (offline) | B-04 PPP-AR; RUST unverified excluded |
| QC catches real outages (RUST L2=0, corrupt RINEX) | **Fully** (archive) | Phase 4 + E2E; thresholds provisional for field |
| Phase 6 interpolators beat ZERO generally | **Not supported** — correctly not claimed | LOOCV perimeter `ZERO` wins; interior-only gains |
| B-05 causal filters improve VTEC/ZWD offline | **Partially→Supported** (archive, interior) | −62…−89% VTEC RMSE w/ DCB; perimeter still ZERO |
| Float VRS improves interior FLOAT | **Supported** (2011 interior) | B-02 +56% kin H; 2024 extrapolation small; 0 FIX |
| Fixed-VRS genuine FIX + loop closures | **Supported** (selected windows/days) | 583/583 closures; low full-day availability; escape clusters disclosed |
| RTCM protocol correctness (3 decoders) | **Fully** (protocol) | ≠ positioning correctness (own caveat, endorsed) |
| Loopback NTRIP byte-exactness/resilience | **Fully** (loopback) | ≠ WAN/internet distribution |
| Live CORS / WAN latency / physical rover accuracy | **Unsupported** | No measurements exist; correctly blocked |
| Empirical ROTI/PDOP protection | **Not sufficiently supported** | 0 triggers; synthetic tests only |
| BeiDou benefit; universal multi-GNSS FIX gain | **Unsupported** | 0 BeiDou obs; 14E shows FIX trade-off |
| `945/945` full-suite pass (current tree) | **Not reproduced** | Phase 01: timeout/flake; 02A/B did not rerun full suite |

Statistical strength overall: careful descriptive statistics with bootstrap CIs on selected windows (Fixed-VRS/B-02/B-05), exact-integer closure checks, and independent recalculation — stronger than typical for a pre-operational project. Inferential strength is limited by **n_days ≈ 2–3** and baseline-length coverage (105–716 km, nothing `<50 km`): no seasonal, multi-day variance, or short-baseline variance components can be estimated. Reproducibility: configs/hashes/manifests pinned; two known provenance blemishes (`wall_s=0.0` resumes; `rtkrcv.nav` stray artefact in repo root — preserve, do not silently delete; add to `.gitignore` hygiene in Priority 0/1).

---

## 16. End-to-End Workflow Assessment

Chain: Satellites → CORS → Ingestion → QC → Station Mgmt → Network Engine → Atmosphere → Correction Gen → RTCM → NTRIP → Rover → Solution → Independent Validation

| Stage | Exists? | Actual data flow today | Evidence | Blocker to next stage |
|---|---|---|---|---|
| Satellites/signals | External | Recorded in archives (G/R/E; no BDS) | RINEX headers, B-06 audit | — |
| Reference stations/CORS | Archive only | 2011/2024 files on disk; catalogues in git/API assets | §6 | No live/commissioned feed |
| Observation ingestion | **Script/offline only** | File staging (CRX2RNX, band-strip derived copies) → parsers; Go/Python NTRIP clients unwired/unused live | 14C staging; B-09 Stage-A file ingest | Go main never starts client; no source credentials |
| Quality control | Yes (offline) | Phase 4 profiles on files; FAIL-closed in processing manager | 1,290 sessions; RUST rejection | No stream to QC; thresholds provisional |
| Station management | Catalogue only | CSV assets → API; Postgres DDL unused; health = offline classifier | §6/§13 | No registry service, no live health |
| Network processing engine | **Offline algorithms only** | IAR windows / parallel baselines in batch scripts | §8 | No streaming network state service |
| Atmospheric modelling | Offline fields | Phase 6/B-05/Fixed-VRS decompositions in batch | §9 | No real-time causal service wired to generation |
| Correction generation | Yes (batch synthesis) | Single-base (14C/E) + Fixed-VRS bundles → `.rtcm3` files | 14D/E streams hashed | No rover-driven session generation |
| RTCM encoding | Yes | Bit-level encoders + CRC-24Q framing | §11 | Registry status lags; 1124 absent |
| NTRIP distribution | Loopback only | `LocalNtripCaster` on 127.0.0.1 from scripts; `str2str`/`rtkrcv` loopback | Byte-exact loopback | Fail-closed loopback bind; SEC-01/02; no WAN evidence |
| Physical rover | **Absent** | — | — | No hardware, no control points |
| Positioning solution | Software only | RTKLIB `rnx2rtkp`/`rtkrcv` `.pos` vs PRIDE truth | 16+56 runs closure-audited | No receiver interop evidence |
| Independent validation | Yes (offline truth) | PRIDE PPP-AR coordinates; closure audits recalc `.pos` | B-04; 14D/E audits | No field campaign |

**Longest genuine end-to-end workflow (currently supported, script-hosted):**
`archived RINEX (2011-12-05 / 2024-01-26) → Phase-4 QC → [single-base `est-stec` RTKLIB and/or Fixed-VRS 2-ZWD synthesis] → RTCM 1006/1020/1074/1084/(1094) → LocalNtripCaster (`127.0.0.1`) → LocalNtripClient/str2str → convbin RINEX-3.02 reconstruction → RTKLIB software rover → PRIDE-truth scoring + FalseFixGuard audit`.
A second genuine (transport-only) workflow: `pre-generated `.rtcm3` → HistoricalReplayOrchestrator (script-hosted uvicorn) → caster/EventBus → client`.
**Where it stops:** at the software rover on loopback. The first missing link for a real service is *before* generation (live synchronised network state + rover session), and the last missing links are WAN distribution + hardware. The Dockerised Mission Control path (browser→API→assets) is a parallel observability loop that **observes none of the above live** (§13.2).

---

## 17. Vision-versus-Implementation Matrix

Classes per §5. “Sci. val.” = scientific validation strength; “Ops” = operational readiness. Evidence already cited in §§5–16; repeated tersely here.

| # | Intended capability | Original objective (baseline) | Current implementation | Evidence | Integration | Sci. val. | Ops | Gap |
|---|---|---|---|---|---|---|---|---|
| 1 | GNSS reference station infrastructure | Verified stations in cells, national anchoring (01/05) | Archive catalogues 13 stations; DDL registry unused | B-04/IGS20 CSVs; §6 | Catalogued, not managed-live | Coordinates verified | None (no live stations) | Commissioned/low-latency stations + registry service |
| 2 | Live CORS ingestion | Continuous multi-provider ingest (01§3.1, ADR-001/004) | Go health shell + unwired client lib; Python Stage-A file replay | `main.go`; B-09 | **Disconnected** | N/A | Blocked | Start client in main, credentials, source pilot (§21 P3) |
| 3 | Historical archive mgmt | Immutable raw + replayable provenance (ADR-009) | B-00 registers, SHA verify, API assets | `research/archive/` | Integrated (files) | Verified previously | Lab-ready | Routine verify + restore drills; commit worktree assets |
| 4 | Observation QC | Stream QC + station health (11) | Phase-4 file QC | `research/gnss_qc` | Offline-integrated | Archive-validated; thresholds provisional | Lab | Streaming QC service + field calibration |
| 5 | Single-base RTK | Mode A fallback/short service (03) | Offline RTKLIB chain, `est-stec` | §7 | Script-integrated | Verified (2 days, long baselines) | Research | Short-baseline control + live mode service |
| 6 | Network RTK engine | Mode B primary; doc13 network state | Python IAR/Fixed-VRS batch; C++ STUB | §8 | **Not integrated as service** | Algorithms validated offline | None | Real-time engine service (reuse Python core) |
| 7 | Atmospheric modelling | Cell spatial models (14) | Phase6/B-05 offline fields; op. default ZERO | §9 | Batch-integrated | Interior validated; perimeter ZERO | Research | Causal streaming service + multi-day proof |
| 8 | VRS | Rover-driven virtual reference (15) | Geometry-only operational; Fixed-VRS batch experimental | §10 | Disconnected (no session svc) | Genuine FIX offline, low availability | None | GGA session + caster-integrated generation |
| 9 | FKP | Literature/future (not baseline MVP) | None | Grep-verified absence | — | None | None | Only if product decision + ADR; defer |
| 10 | MAC | Literature/future | None | Grep-verified absence | — | None | None | As FKP |
| 11 | RTCM generation | Standards streams (16) | Encoders + authentic exercise | §11 | Integrated (batch/loopback) | Protocol-verified 3 decoders | Lab | Registry promotion evidence; receiver interop |
| 12 | NTRIP caster/delivery | Authorised rover delivery (16) | Loopback lab caster/client/str2str/rtkrcv | §11 | Loopback-integrated; WAN absent | Loopback-proven | Lab-only (RESTRICTED) | TLS/auth/scale/WAN validation |
| 13 | Software rover | Validation harness (21) | RTKLIB offline+loopback rovers | §12 | Integrated (validation) | Verified vs PRIDE | N/A | Keep as harness; add PAR-era comparisons (14F) |
| 14 | Physical rover | Field acceptance (24 Gen3 gate) | None | Phase 14F planned | — | None | Blocked (hardware) | Receiver + control-point campaign |
| 15 | Mission Control | Ops control plane, adjacent (01§8/17) | Read-only web prototype; worktree 7ws | §13.3 | Frontend↔API (assets) integrated; ↔engines disconnected | N/A | Lab prototype | Truthful scoping (§18); backend first |
| 16 | FastAPI | Control-plane API (17) | 15 HEAD / 24 worktree GET paths | §13.1 | Asset-integrated; engine-disconnected | N/A | Lab | Attach services or relabel; auth for staging |
| 17 | PostgreSQL | Authoritative store (ADR-006) | DDL 4 revs; probe (worktree) | §13.5 | **Disconnected** | N/A | Container only | Repository wiring + migration gate in CI/deploy |
| 18 | Redis | Cache/state (stack) | Container only | §13.5 | **Absent** | N/A | None | Decide use-case or remove from topology claims |
| 19 | NATS JetStream | Real-time backbone (ADR-005) | Contracts+probe; in-process bus | §13.5 | Partial/disconnected | Transport server prev. verified | Lab | Wire publisher/consumers or formally defer |
| 20 | Security & governance | Fail-closed, authenticated service (18) | Lab controls; 13 OPEN findings | §14 | Loopback-enforced | Lab invariants verified | **Blocks non-loopback** | SEC closure plan + TLS/RBAC/secrets (§21 P7) |
| 21 | Private staging deployment | Gen3 pilot precursor (24) | Loopback Docker api+web (worktree, prev. verified) | 02A/B reports | Partial (no correction plane container) | N/A | **Not ready** | §21 P1+P2+P7 exits |
| 22 | Public correction service | National service (Gen5) | None | — | — | — | Forbidden | Decades-of-work gap closed only via Gen3→5 gates |

---

## 18. Mission Control Product Assessment

**Design direction check.** Requested: monochrome command centre, black/white/grey, Source Sans 3 + IBM Plex Sans, IBM Plex Mono for data, whitespace, hairlines, restrained status colour, no SaaS gloss. HEAD ships the opposite (dark `#16171b` + blue accent + Inter/JetBrains stacks, Phase 13 tokens). The **uncommitted worktree** already implements the requested direction (`--mc-*` light monochrome tokens; `--font-head/--font-ui` Source→Plex fallback chain; `--font-mono` IBM Plex Mono; success/warning/danger/info muted). Audit position: direction endorsed (it suits a safety-label-heavy engineering console and matches the Customer Portal’s already-approved monochrome heritage), implementation **not yet verified** (no browser QA, bundle, or test re-run in this audit). Recommend: finish + verify the worktree theme as *one* consolidated change with Phase 02B-style browser evidence before adding features. Do not redesign again on top of an unverified redesign.

**Workspace-by-workspace recommendation** (given §13.2: in Docker the API reports engines detached):

| Workspace (worktree nav) | Verdict | Rationale / honest content today |
|---|---|---|
| 1 Overview | **Keep — redesign content, defer “platform health” theatre** | Show: operational FORBIDDEN banner, asset counts (13 stations), SEC totals (14/13 OPEN), Phase 14E *archived* headline metrics labelled single-day/loopback/software-rover, API connectivity state. Remove/avoid: uptime, coverage, live-throughput, caster “health” implying attached streams (it will read detached — show exactly that). |
| 2 GNSS Infrastructure | **Keep as catalogue viewer; defer live map/coverage** | Stations table w/ frame/epoch/provenance/truth-ready (real API), health endpoint honestly `HISTORICAL_ARCHIVE_OFFLINE`. No coverage polygons, no live constellation availability (UNKNOWN), no station “online” dots. Legacy Stations/Network views consolidate here; don’t duplicate. |
| 3 Correction Services | **Consolidate (corrections+rtcm+ntrip) — build controls only after backend** | Today honestly showable: engine *policy* (`VRS_GEOMETRY_ONLY`, `BEST=ZERO`), registry families with synthetic-vs-authentic labels, caster `NOT_ATTACHED`/loopback-lab counters (zero). Deferred: mountpoint provisioning, client sessions as live ops, any enable/disable. Needs attached caster service + authz first (P2/P7). |
| 4 Historical Data Replay | **Keep as evidence viewer; DEFER execution UI** | Genuinely possible today *via scripts*: replay 3 verified streams (2,641-frame Fixed-VRS; 31-frame exp-VRS; 2,879-frame causal) + 14C raw processing smoke — but only from the script-hosted process with in-process attach. A browser “Start/Pause” would need: supervised attached manager in the deployed API/service, authenticated control endpoints (currently GET-only by design), run-state persistence, and safety review. Until then: dataset catalogue + archived run summaries + link-out runbook. **Do not ship play buttons wired to nothing.** (Worktree `HistoricalReplayView` reading telemetry is the right read-only shape.) |
| 5 Experiments & Research | **Keep read-only catalogue; defer run/psuedo-lab actions** | Phase 14D/E summaries, B-series register, software-rover results (worktree `/experiments` + `/validation/rover/status` shape is appropriate). Label every metric with dataset/baseline/config/validation-class. No “launch experiment” buttons. |
| 6 Architecture | **Keep as documentation view — fix truthfulness** | Worktree `/architecture` is a hard-coded tuple in `v1_router.py` (~§13). Useful *iff* maturity labels match this audit (STUB ingestor runtime, probe-only Redis, detached managers). Prefer generating from a single reviewed source (or link the Appendix-A matrix) over a second hand-maintained copy that will drift. Mark DOCUMENTED vs BUILT per component. |
| 7 Security & Governance | **Keep read-only findings viewer; defer remediation actions** | Worktree `/security/findings` + view is exactly right in scope. Show SEC-01…14 severities/status verbatim, loopback/FORBIDDEN invariants. No “close finding”, no scanner claims until tooling exists (SEC-10). |

**Cross-cutting rules:** (1) every number traces to an asset/endpoint — no client-side invention, no demo telemetry anywhere in Ops (Customer Portal demo data must stay clearly quarantined under `/portal`); (2) safety labels (`FORBIDDEN`, `VRS_GEOMETRY_ONLY`, `BEST=ZERO`, `SYNTHETICALLY_VALIDATED`-where-applicable, loopback) never below fold/hidden on mobile (Phase 13 responsive lesson — re-verify for new theme); (3) monochrome + Plex as above, status colour only for status; (4) interactive = filters/tabs/dataset selection/refresh only, until P2/P7 backend exists; (5) consolidate legacy routes (stations/network→Infrastructure; rtcm/ntrip→Correction Services; diagnostics/administration→Security) as the worktree nav already maps — keep URLs working, stop growing route count.

**Historical Replay — what is genuinely possible (mandate §8):** datasets, CRC/SHA guards, FSM orchestrator, loopback caster+EventBus, CLI `--smoke`, and archived `.rtcm3` streams all exist and were previously smoke-verified. Missing for a frontend execution feature: deployed-service ownership of the orchestrator, control API + auth, concurrency/single-run policy in service form, browser-visible run telemetry beyond polling a detached snapshot, and failure/orphan-process supervision. That is a Priority-2 backend task (§21), estimated as integration work around existing code — not new science.

---

## 19. Progress and Readiness Assessment

Percentages are avoided as primary measures (they invite false precision). Where a range aids planning, the denominator is stated. Research ≠ software ≠ integration ≠ validation ≠ operations.

| Dimension | Research | Software | Integration | Sci. validation | Operational readiness | Basis |
|---|---|---|---|---|---|---|
| Research foundation | **Substantial** | — | — | Single/few-day bounded | — | §15: strong methods, narrow n_days |
| GNSS processing (offline) | Substantial | Implemented (scripts) | Script-integrated | Verified archived | Lab only | §7, §16 |
| Network RTK engine | Algorithms strong | Batch Python; C++ stub | **Not integrated** | Offline windows | None | §8 |
| Atmospheric modelling | Substantial | Offline modules | Batch only | Interior yes; perimeter ZERO | Withheld (correct) | §9 |
| VRS/FKP/MAC | VRS research yes; FKP/MAC none | Fixed-VRS batch | No session svc | Offline FIX proven (low avail.) | None | §10 |
| RTCM generation | Complete-ish (ex-1124) | Encoders+decoders | Batch/loopback | Protocol-verified | Lab | §11 |
| NTRIP delivery | Lab-complete | Caster/client/str2str | Loopback only | Loopback-proven | Lab-only/restricted | §11 |
| Live CORS ingestion | Assessed (B-09) | Client libs; binary stub | **Disconnected** | Recorded-only | **Blocked** | §6 |
| Rover integration | Software: done | RTKLIB harness | Loopback | Vs PRIDE truth | Field: none | §12 |
| Application/backend | — | API/web implemented | **Assets yes; engines/infra no** | N/A (02A/B partial) | Loopback lab only | §13 |
| Mission Control | — | Prototype (+worktree) | Read-only assets | Browser prev. verified (old theme) | Lab prototype | §18 |
| Security/governance | Findings complete | Lab controls | Loopback enforced | SEC-14 lab invariants | **Blocks staging** | §14 |
| Private deployment | — | api+web worktree images | Correction plane unpackaged | 02B prev. verified (stale tree) | **Not ready** | §13.4 |
| Operational service | — | — | — | — | **Forbidden/not started** | Gen3+ gates |

**Generation mapping (doc 24 exits):** Gen 0 **exit met** (reproducible offline env + validated datasets). Gen 1 **exit substantially met for thesis purposes** (measurable improvement *and* limits with hold-out: interior FLOAT/Fixed-VRS gains, perimeter ZERO, low FIX availability quantified) — with the caveat that “prototype” means batch scripts. Gen 2 **partially met**: recorded replay + lab caster + observability exist, but “live processing timings / deterministic live-like pipeline” as a *running service* is not demonstrated (script demos ≠ pipeline service). Gen 3 **not started**. Gen 4/5 not applicable yet.

**Concise overall:** research ~Gen1.5/5, integrated-system maturity ~Gen2-minus (transport lab without runtime), operations 0/5. Any single-number “% complete” would average away the very distinctions the mandate requires; the table above is the assessment.

---

## 20. Critical Gaps and Risks

**Blocking gaps (in dependency order):**
G1. No live/realtime data plane service (ingestor unwired → no synchronised network state → no rover-driven generation). G2. Deployed API detached from replay/processing/caster (Mission Control observability illusion risk). G3. No non-loopback security posture (SEC-01/02/06 et al.; Compose default password; no TLS/RBAC). G4. No physical rover / control-point field evidence; no `<50 km`, multi-day, seasonal datasets. G5. Correction plane unpackaged (no container/service lifecycle); Compose worktree `depends_on` regression; unpinned bases/no scanner. G6. Backend stores/buses probe-only (Postgres/NATS/Redis) — scaling/multi-instance claims currently baseless. G7. Full-suite `945/945` unreproduced; flaky loopback binary test unresolved (Phase 01 vs 14E records conflict — trust Phase 01’s dated rerun + 02A/B “not rerun” over the older claim).

**Risks if ignored:** (R1) UI-first drift — polished Mission Control implying live service (reputational/safety: users trusting corrections); mitigated by §18 labelling. (R2) Worktree loss — the entire 02A/B + MC2.0 improvement is uncommitted on a divergent branch; Phase 00C discipline must be repeated deliberately (this audit stages nothing). (R3) Threshold/camera-ready overclaim in publications (Workstream B already guards via claim register — keep). (R4) Silent frame/coordinate mixing (11 southern provisional codes; IGS05/08/20 epochs) if catalogue UI flattens frames. (R5) Credential/default-password leakage when staging hastily (SEC-06). (R6) RTKLIB-version lock-in (PAR absence caps long-baseline FIX; E31/E33 drops) — future ADR needed before engine upgrades (cf. 14F Gate 1). (R7) Data-root dependence: results live largely outside git (`nlgcp-data`); hash registers mitigate, but off-host backup/restore remains unproven.

---

## 21. Prioritised Engineering Roadmap

Challenge to existing roadmaps (Phase 01 P0–P2/BLOCKED, Phase 14F tracks, doc 24 generations): order is broadly right, but three corrections apply — **(i)** backend attachment (P2 below) must precede any Mission Control execution features (Phase 13/14 UI ran ahead); **(ii)** FKP/MAC must be removed from near-term roadmaps (no requirement, no code, VRS chosen); **(iii)** “containerise correction-service” and a real-time replay *service* (Gen 2 exit) are prerequisites for staging, not polish. Parallelisable tracks marked ∥.

### Priority 0 — Preservation & unblock decisions (days; no new science)
- **Objective:** make the current truth committable and unambiguous. **Reuse:** Phase 00C procedure. **Tasks:** review + commit/stash-decide the 27-file worktree deliberately (incl. resolving Compose `depends_on` regression §13.4 — revert or verify+document); `.gitignore` hygiene for `rtkrcv.nav/.trace` (preserve files, stop tracking risk); decide Redis purpose (wire or remove from claims/topology); ADR note: FKP/MAC deferred (no code), SSR future-only. **Verify:** `git diff --check`, `compose config`, asset hashes. **Exit:** clean, reviewed baseline commit(s); branch pushed only on explicit instruction. **Risk:** committing unverified MC views as “done” — label WIP honestly in messages.

### Priority 1 — Application stabilisation (1–2 weeks) ∥ P0 tail
- **Objective:** reproducible HEAD-equivalent runtime. **Reuse:** 02A packaging. **Tasks:** digest-pin bases, add image scan (SEC-10 partial), fix `/ready` semantics (ingestor not READY when DISCONNECTED+unconfigured), make `NEXT_PUBLIC_NLGCP_API_URL` a real Compose/build input *or* add server-side proxy (staging needs this), `restart:` policy decision for lab, rerun full suite in clean env and resolve `str2str/rtkrcv` flake (quarantine with issue if needed — do not claim 945 until reproduced). **Exit:** fresh-clone `make check` + Compose api/web (and ingestor) smoke green from committed tree; versions recorded. **Deps:** P0.

### Priority 2 — Backend & infrastructure integration (2–4 weeks) — *the critical path*
- **Objective:** one supervised loopback runtime owning caster+replay+processing, observable by Mission Control truthfully. **Reuse:** `HistoricalReplayOrchestrator`, `GnssProcessingManager`, `LocalNtripCaster`, `BoundedEventBus`, scripts’ attach pattern. **Tasks:** extract service lifecycle (attach in `main`/lifespan or companion service) with single-instance guard, graceful shutdown/no orphans; wire Go ingestor `main` to actually run client→capture→(NATS or file/bus) for recorded/loopback sources; decide NATS: implement minimal JetStream publisher for `nlgcp.events.v1` *or* formally keep in-process bus and downgrade ADR-005 claims to roadmap; wire Postgres repository for stations *or* formally keep asset-backed catalogue (pick one source of truth — currently assets win in practice); add authenticated control endpoints **only if** execution UI is approved (separate security review), else keep GET-only and label replay view accordingly. **Verify:** scripted loopback replay/processing driven *through the deployed service topology* (not ad-hoc uvicorn), browser shows matching state, kill/restart leaves no orphans. **Exit:** Docker topology demonstrates §16 workflow recoverably. **Deps:** P1. ∥ P3 source procurement paperwork.

### Priority 3 — GNSS infrastructure & live ingestion (external-dependent; start ∥ P2)
- **Objective:** first authorised live (or high-fidelity recorded-stream) source. **Reuse:** B-09 provider catalogue, Phase-10 client/capture hardening, Stage-A path. **Tasks:** rights/credentials for one NIGNET/partner feed (or commissioned station), schema/coordinate verification for its stations, Go ingestor live run with capture→QC→health metrics, latency/age instrumentation. **Exit:** ≥1 live station streaming with measured completeness/latency for a defined trial window; fail-closed behaviour on loss demonstrated. **Deps:** provider authorisation (**BLOCKED** until then); P2 ingest wiring. **Risk:** provider CORS may be VRS-only/FKP — compatibility check before assuming single-base observation access.

### Priority 4 — Network RTK engine recovery & completion (4–8 weeks research-engineering)
- **Objective:** turn batch algorithms into areal-time-capable engine service (Python first; C++ only if profiling demands, via new ADR — do not resurrect stub by incremental accretion). **Reuse:** `network_iar.py`, `fixed_vrs.py`, B-05 causal filters, Phase-8 decision policy, admission/hull gates. **Tasks:** streaming epoch synchroniser (multi-station, slip/outlier gates), continuous network-state/IAR service, rover-session API (GGA→cell→station set→virtual obs→RTCM) integrated with caster, station-loss reconfiguration, causal atmosphere feed (promote only with multi-day evidence, §9), PAR evaluation plan (14F Gate 1: modern RTKLIB build in isolation, regression vs pinned). **Verify:** replay-driven real-time harness (recorded streams at rate) + archived accuracy regression (14D/E parity), FIX/age/latency metrics. **Exit:** rover-position-driven Fixed-VRS generated *by the service* from synchronised multi-station input, loopback-delivered, scored vs PRIDE. **Deps:** P2 runtime, P3-or-recorded-stream input.

### Priority 5 — Correction generation & distribution hardening (∥ P4 tail)
- **Objective:** distributable, interoperable streams. **Tasks:** promote registry statuses only with authentic+receiver evidence; TLS NTRIP + credential lifecycle (hashed store, rotation, ACLs — SEC-01/02 design), sourcetable/auth hardening (SEC-03/04/07–09/11–13 retest), concurrent-client/soak + WAN-emulated (latency/loss) testing, receiver interop matrix (start with one commercial receiver, §12). **Exit:** non-loopback *private-network* caster passes security retest + WAN-emulation + receiver decode. **Deps:** P7 security design starts earlier (parallel design, serial enforcement).

### Priority 6 — Physical rover & field validation (Phase 14F Track B + Phase 16)
- **Objective:** first field accuracy claim. **Tasks:** procure receiver(s), surveyed control points (short `<50 km` baselines included), multi-day/seasonal campaigns, correction-age/TTFF/FIX logging, independent check surveys, empirical ROTI/PDOP guard validation. **Exit:** statistically reported field accuracy vs distance/day-type with control truth. **Deps:** P3/P4/P5; hardware (**BLOCKED** until funded). ∥ dataset acquisition for `<50 km` RINEX 3.04 control (Gate 2) can precede hardware.

### Priority 7 — Private staging & operational readiness (gate, not a sprint)
- **Entry requires:** P1 committed reproducible images (pinned/scanned), P2 integrated runtime, TLS+authN/Z+secrets (no `CHANGE_ME`), reverse-proxy/network-boundary ADR superseding loopback-only *explicitly*, monitoring/logging/alerting, backup+tested restore (data root + DB), runbooks, SEC-01…13 closure-or-accepted-risk record with retest, load/soak + failure drills. **Only then** private staging; public/operational additionally requires P3–P6 exits + Gen3 pilot acceptance (accuracy/latency/resilience SLOs, doc 24 §4/§7). Kubernetes remains unjustified until multi-node evidence (ADR-010).

**Explicit non-goals until gates pass:** FKP/MAC implementation, SSR/PPP-RTK product, billing/subscriptions backend, public caster, national coverage claims, Mission Control *control* actions.

---

## 22. Final Technical Verdict

**NLGCP today is best described as a research platform — specifically, a research platform that has matured into an integrated offline/loopback engineering prototype.**

It is **not** a pre-operational GNSS correction platform: that label would require a connected real-time pipeline capable, in a private staging topology, of delivering corrections to a receiver — P2–P5 above do not exist yet, and the security register forbids the exposure such a platform implies. It is certainly not an operational Network RTK service (Gen 3–5 gates unmet on every axis: stations, engine service, field validation, SLOs, security).

Defence in one line per pillar: *Science* — archived-data chain with PRIDE truth, independent decoders, closure audits, and honestly negative results (ZERO, low VRS FIX availability, PAR-less FIX trade-off) is credible and reusable. *Engineering* — encoders, caster lab, replay/processing scripts, and read-only control plane work in their loopback/script contexts; the deployed system disconnects exactly where a service must connect (ingestor main, API attachment, DB/NATS/Redis wiring, correction-plane packaging). *Operations* — nothing runs live, nothing reaches a rover, nothing is authenticated for a network; every status payload correctly says so (`FORBIDDEN`, `BLOCKED_*`, `NOT_ATTACHED`). A project whose own instruments consistently refuse operational claims should be believed.

**Are we progressing in the correct order?** Scientifically, yes — truth before corrections, negatives preserved, fail-closed throughout; that discipline is NLGCP’s principal asset and must not be traded for demo velocity. UI (Mission Control worktree, Customer Portal) advancing ahead of runtime integration is the one sequencing error to correct now (§21 P2 before §18 execution features). Fix the connection, keep the honesty, and the existing research core gives NLGCP a shorter path to Gen 3 than most CORS-startup codebases — but the path still runs through live stations, a real-time engine service, and a field campaign that have not yet begun.

---

## 23. Evidence References and Source Inventory

**How to read:** [C] currently verified in this audit (inspected 2026-12-12) · [P] previously verified (record + closure audits; not re-executed — re-execution would violate preservation rules) · [N] not reverified / no evidence found.

### 23.1 Governance & baseline
- `AGENTS.md`, `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md` [C — dirty worktree versions read; preserved unedited by this audit per mandate §12/final instruction]
- `docs/technical-baseline/v1.0/docs/01,03,13,15,24`, ADR-001…012 [C]
- `docs/project/RESEARCH_OBJECTIVES.md`, `README.md`, `SECURITY.md`, `CONTRIBUTING.md` [C]

### 23.2 Phase/Gate records
- Phase 14D report + closure audit: `docs/research/phase14d_generated_rtcm_positioning_validation.md`, `phase14d_scientific_closure_audit.md`; data-root `phase14d_combined_validation_summary.json` (79,330 B, present) [P for numbers; C for existence]
- Phase 14E report + closure: `docs/research/phase14e_multignss_realtime_ntrip_validation.md`, `docs/research/phase14e-independent-closure-audit/*`; `phase14e_validation_summary.json` 236,809 B sha256 `440c40afae9f…` matches closure prefix [C existence/hash; P for 56-run numbers]
- Phase 14F plan: `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_scope_and_objectives.md` (`PLANNED / NOT STARTED`) [C]
- Phase 00/00C preservation: `docs/research/...` (5045afb) + `research/sprint-2026/PHASE_00_GIT_PRESERVATION_AUDIT.md`, `PHASE_00C_GIT_PRESERVATION_REPORT.md` (untracked) [C]
- Phase 01 audit: `research/sprint-2026/PHASE_01_REPOSITORY_AUDIT.md` (694L; `NOT READY FOR CONTABO…`; 945 unreproduced) [C read; P findings]
- Phase 02A: `research/sprint-2026/PHASE_02A_API_CONTAINER_STABILISATION.md` (untracked; worktree packaging) [C read; P verification]
- Phase 02B: `research/sprint-2026/PHASE_02B_CONTAINER_RUNTIME_VERIFICATION.md` (541L; api+web runtime, restart/kill, CDP 13/13) [C read; P — **stale vs current worktree**, §4.1]
- Workstreams A/B: `docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.md` + appendices A–D; `research/publications/**` incl. claim register CLM-03 UNSUPPORTED [C]

### 23.3 Research code (all [C] inspected by file/AST/grep; numbers [P] unless noted)
- QC `research/gnss_qc/` · Single-base `research/single_base_rtk/` (`rtklib.py` pinned sha) · Network `research/network_rtk/` · Atmosphere `research/atmospheric_spatial_model/` · VRS `research/vrs_generator/` (`pipeline.py`, `experimental_vrs.py`, `fixed_vrs.py`, `network_iar.py`, `rtcm_bridge.py`) · Hybrid `research/hybrid_decision_engine/` · RTCM `research/rtcm_generation/` (`registry.py` statuses, `spec_decoder.py`, native adapters) · Replay `research/rtcm_replay/` · Ingestion `research/ntrip_ingestion/` · Benchmark `research/rover_benchmark/` · Archive `research/research_archive/`, `research/archive/` (datasets/experiments/artifacts/validation registers)
- Limitation/validation registers: `docs/research/LIMITATIONS_REGISTER.md` (2026-11-26, stale items flagged §3), `VALIDATION_REGISTER.md`, `EXPERIMENT_CATALOGUE.md`, `DATASET_CATALOGUE.md` [C]

### 23.4 Runtime code [C]
- Correction service: `services/correction-service/src/nlgcp_correction_service/` — `caster.py`, `publisher.py:339-343` (experimental-mode gate), `client.py`, `config.py` (loopback fail-closed, `repr=False`, pre-auth cap), `events.py:249-325` (NATS config/probe; `BoundedEventBus:326`), `gnss_processing.py`, `historical_replay.py`, `multignss_rtcm.py`, `realtime_streaming.py`, `rtcm_positioning_validation.py`, `phase14e_validation.py`, `decision_bridge.py`, `monitoring_metrics.py`, `diagnostics.py`, `auth.py`, `mountpoints.py`
- API: `apps/api/src/nlgcp_api/main.py` (no manager attachment [C]), `v1_router.py` HEAD 14 routes / worktree 24 routes (`@v1_router.get` lines 220–916 worktree), `ControlPlaneState` defaults None, `assets.py` (untracked), `infrastructure.py` (untracked probes), `config.py`; tests `apps/api/tests/` (+ untracked `test_assets/test_container_contract/test_master_programme_api`)
- Web: `apps/web/app/layout.tsx`, `style.css` (HEAD dark tokens vs worktree `--mc-*`/Plex [C diff]), `components/shell/nav-config.ts` (7 workspaces), `components/shell/TelemetryProvider.tsx`, `lib/api/config.ts` (`API_ENDPOINTS`, browser `127.0.0.1:8000` fallback), `lib/api/useEndpoint.ts` (untracked), `components/views/*` (13 views; 6 new untracked), Customer Portal `(customer)/` + `lib/portal/`
- Go: `services/gnss-ingestor/cmd/ingestor/main.go` (health-only mux; timeouts `buildHTTPServer`), `internal/health/`, `internal/ntrip/{client,config,capture,framing,handshake,reconnect,sourcetable}.go` (library unwired from main [C])
- C++: `services/nrtk-engine/src/main.cpp:11-27` STUB self-declaration, `health.c`, `CMakeLists.txt`, `tests/health_test.c` [C]
- Station monitor: `services/station-monitor/monitor.py` (untracked; `HISTORICAL_ARCHIVE_OFFLINE`) [C]
- DB: `database/alembic/versions/{8a8bd64d3102,45cf4a80f5ae,5d50ff0e583d,9c4a7e2f1b08}.py`, `database/migrations/001_enable_postgis.sql` [C]
- Containers: `compose.yml` HEAD vs worktree `depends_on` diff [C], `apps/api/Dockerfile` (modified), `apps/web/Dockerfile`, `.dockerignore` (modified), `tests/container/` (untracked), `.github/workflows/ci.yml` (modified; `api-container` job per 02A [P])
- Scripts: `scripts/run_phase14_historical_replay.py` (uvicorn attach [C]), `run_phase14c_gnss_processing.py`, `run_phase14d_rtcm_validation.py`, `run_phase14e_multignss_realtime_validation.py`, `run_e2e_system_validation.py`, `run_fixed_vrs_validation.py`, `run_b02…b09` series [C existence; [P] results]

### 23.5 Security [C read; unmodified]
- `research/archive/validation/security_findings_register.json` SEC-01…14 (13 OPEN, SEC-14 VERIFIED_LAB_CONTROL) — full text §14. Code mitigations vs register discrepancies itemised there. `SECURITY.md` [C].

### 23.6 Git state [C 2026-12-12]
- `git status --short --branch`: `phase14/multignss-realtime-ntrip-validation…origin/... [ahead 6]`; 27 modified tracked files (1017 insertions, 218 deletions per `git diff --stat` at audit start, incl. `.dockerignore`, `ci.yml`, `CURRENT_WORK/EVIDENCE_INDEX/PROJECT_STATUS`, `apps/api/{Dockerfile,config,main,v1_router}`, `apps/web/{layout,ops-dashboard,style, MissionControlShell,NavIcon,nav-config,CorrectionsView, api config/types, navigation test}`, `compose.yml`, `pyproject.toml`, correction-service `{client,config,realtime_streaming}`, gnss-ingestor health, nrtk-engine `main.cpp`); untracked incl. `apps/api/{pyproject.toml,requirements.lock,assets.py,infrastructure.py,tests×3}`, `apps/web/app/dashboard/{architecture,experiments,infrastructure,replay,rover,security}/`, 6 new views, 2 overview panels, `useEndpoint.ts`, `master-programme-views.test.tsx`, Phase 00C/01/02A/02B reports, `services/station-monitor/monitor.py`, `tests/container/`, `rtkrcv.nav`, `rtkrcv_202612121624.trace`, 2 LibreOffice locks. `git log -8`: `8669f22` HEAD … `7345899` (14E closure preservation) … `a7330a2` origin. `git diff --check` exit 0. **Nothing staged/committed/pushed by this audit; dirty state preserved byte-for-byte to the extent of read-only operations (AST parse only, no bytecode writes).**

**Addendum (final check, same day):** the final `git status` showed three further paths that were absent at audit start and were **not created by this audit** (concurrent external work in the shared worktree, timestamps 17:35): modified `.gitignore` (+`.env.deploy`, certs, `backups/` ignores), untracked `infrastructure/deployment/` (`compose.deploy.yml`, `nginx.conf`, `.env.deploy.example`, `certs/`, `scripts/`), and untracked `runbooks/CONTABO_DEPLOYMENT.md`. They were preserved untouched and are **outside this audit's assessed scope** (deployment/topology claims in §§13–14/21 refer to `compose.yml` + Phase 02A/B state); the owning agent should assess/commit them under Priority 0/1 discipline. This report itself appears in that final status as the sole audit-created untracked file.

### 23.7 Explicitly not verified / not accessed
- Full pytest/Vitest/Go/CTest suites, Docker builds/runs, live DB/NATS/Redis connections, RTKLIB/PRIDE/gLAB binary executions, `.env` contents (never read), `${NLGCP_DATA_ROOT}` raw-file rehash beyond summary existence/hash, GitHub Actions execution of the new CI job, browser rendering of the worktree theme/views. Each “previously verified” number above carries that caveat. Data-root summary `.pos` counts observed (14E dir: 116 `.pos`; 14D: 16 `.pos`) were **not** used to re-derive results.
- No evidence found for: FKP/MAC code, physical receiver tests, WAN measurements, live station streams, JetStream app publisher, Redis app client, correction-service container, digest pinning/scanner, restore drills, multi-day/seasonal field statistics. Absence claims rest on repo-wide grep + code-path reading (§5), the strongest read-only method available; if artefacts exist outside this repository/data-root, they could not be verified here.

---

*End of assessment. Companion action per mandate: none beyond this report. `CURRENT_WORK.md` / `PROJECT_STATUS.md` / `EVIDENCE_INDEX.md` intentionally **not** edited in this audit (mandate §11–12 + final instruction: evidence inventory updated only within this report; worktree handoff files already carry unrelated uncommitted changes that must be disentangled by the owning implementation agent in Priority 0).*
