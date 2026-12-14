# Phase 05 — Network RTK Engine (Workstream 5)

**Date:** 2026-12-14 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed)
**Predecessor:** `PHASE_04_GNSS_INGESTION.md` · **Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`; operational VRS remains `VRS_GEOMETRY_ONLY`, atmospheric operational default remains `BEST = ZERO`, FKP/MAC remain unimplemented.

**Exit verdict: WORKSTREAM 5 COMPLETE for the rover-aware streaming engine layer.** The previously stub-only engine concept now exists as a supervised Python service layer (in `services/nrtk-engine`'s place the C++ shell remains an honest STUB — no fake C++ engine was built). It reasons over synchronised observations and rover positions, fails closed, and delegates correction synthesis to the untouched research algorithms. Full-window Fixed-VRS streams remain the sprint/Phase 14E evidence; WS5 adds no new accuracy claims.

---

## 1. Sequence

Inspect (Fixed-VRS/Network-IAR entry points, validation-script plumbing, catalogue coordinates) → Plan (decision/streaming/provider layer, no algorithm rewrite) → Implement (§2) → Integrate (supervised runtime + `/network/status`) → Test (decision/freshness/station-loss/GGA + archived provider smoke) → Verify decisions on verified catalogue geometry + archived window pass-through → Document.

## 2. Implementation

| File | Change |
|---|---|
| `services/correction-service/src/nlgcp_correction_service/network_engine.py` (new) | **Rover intake:** `RoverPosition` (WGS84 geodetic→ECEF via existing `geodetic_to_ecef`), NMEA GGA parser with XOR checksum validation (bad checksum / fix<1 / malformed → rejected, never stale fallback). **Station state:** WS4 `EpochSynchroniser`+`StationMonitor` (usable = fresh + accepted epochs). **Geometry:** shared-ENU projection via existing `enu_2d`; monotone-chain convex hull + ray-casting containment (rover at origin of its own ENU frame). **Decision:** `BLOCKED` (no rover / insufficient usable / outside hull), `CANDIDATE/SINGLE_BASE_CANDIDATE` (outside hull but nearest ≤ limit — candidate only, no stream), `BLOCKED` geometry-only lock (inside hull but experimental not opted in), `ELIGIBLE/FIXED_VRS_EXPERIMENTAL` (inside hull + explicit opt-in). **Streaming:** `process_batch` feeds synchronised observations, re-decides per batch (station loss → re-evaluation → blocked events, no fabricated correction), freshness gate on arrival age, then invokes the provider only when eligible. **Provider protocol** + `ArchivedFixedVrsProvider`: wraps validated 2011-12-05 synthesis (`resolve_reference_network_iar` → `synthesize_fixed_vrs_from_network_field` → `encode_fixed_vrs_to_rtcm`, anchor CGGT, IGS08, planar_lcm) with network-field caching; encodes **only** on `FIXED_VRS_SYNTHESIZED`; unsupported windows return `BLOCKED_UNSUPPORTED_WINDOW`. |
| `apps/api/src/nlgcp_api/runtime.py` | Supervisor now also constructs the engine (13 truth-ready catalogue stations from packaged assets, `EngineConfig()` operational defaults, archived provider over data root) and records `network_engine` ATTACHED/NOT_ATTACHED honestly; detach clears it. |
| `apps/api/src/nlgcp_api/v1_router.py` | `GET /network/status` (attached/mode/catalogue count/observed count; operational false). OpenAPI 31 paths. |
| `apps/api/tests/test_container_contract.py`, `tests/container/test_api_container.py` | Path-count contracts 30→31. |
| `services/correction-service/tests/test_network_engine.py` (new) | 8 tests: GGA parse + checksum rejection; interior rover locked `GEOMETRY_ONLY`; interior+opt-in `ELIGIBLE`; exterior blocked; stale batch generates nothing (provider spy untouched); fresh batch generates + station-loss blocks; GGA flow; archived-provider smoke (skips cleanly without the 2011 archive). |

Algorithm modules themselves (`network_iar.py`, `fixed_vrs.py`, atmospheric, hybrid) were **not modified** — reused as-is, per WS5 mandate.

## 3. Scientific validation performed in WS5 (honest scope)

- **Decision correctness on verified geometry:** rover at OSGF (B-04 IGS08 coords) inside ABUZ/BKFP/CGGT/UNEC quad → inside hull, eligible-only-with-opt-in. Far exterior rover → `OUTSIDE_NETWORK_HULL` blocked. Station loss (4→2 usable) → blocked, no generation. Stale arrivals (2 h > 300 s freshness) → `BLOCKED_STALE`, provider never called. All with injected clocks — deterministic.
- **Archived provider pass-through:** engine at OSGF position over the 2011 quad, stride=60 and stride=10, `max_epochs=3` → synthesis correctly returned `FLOAT_ONLY_NETWORK_UNFIXED` (`NETWORK_IAR_ZERO_FIXED_WINDOWS_FAIL_CLOSED_FLOAT_ONLY` / `NO_OBSERVATIONS_SURVIVED_FIXED_VRS_GATES`), `frames=0`, `inside_hull=true`, operational false. The engine encoded nothing — fail-closed behaviour verified against real archived data, not a synthetic success. (Full-window synthesized streams with genuine FIX remain the prior sprint evidence, §4; small-window subsampling legitimately loses fixed windows.)
- **Not newly validated (explicitly):** short-baseline (`<50 km`) Nigerian control, multi-day/seasonal statistics, physical-rover accuracy, correction age/TTFF as service metrics, PAR comparisons. No datasets for these exist in the archive today; WS5 invented none. Phase 14D/E results are cited at their original scope only.

## 4. Reused evidence (unchanged, not re-claimed)

Fixed-VRS sprint: 583/583 exact-zero N1 triangle closures; genuine cm FIX on authentic windows (e.g. OSGF quad static 14 guard-FIX @4.68 cm H, 0 escapes primary configs) at low full-day availability (0.5–7.4%). Phase 14E: 56 runs, 24,750 guard-FIX, 0 escapes, multi-GNSS trade-offs (487.6 km FIX-rate fall without PAR). Phase 6/B-05: interior atmospheric gains, perimeter `ZERO` wins → operational `BEST = ZERO` retained. HTDP/PDOP/ROTI monitoring: Phase 14E values stand; empirical guard triggers remain 0 (WS5 adds freshness/station-loss gates, which are stream-integrity checks, not positioning guards).

## 5. Tests executed

- `pytest services/correction-service/tests/test_network_engine.py` — **8 passed** (incl. archived smoke on host archive).
- `pytest apps/api/tests` — **65 passed** (runtime attachment now includes engine; path contracts updated).
- Repo-wide `ruff check .` — **clean**; `mypy` strict — **clean (319 files)** (fixed during WS5: generic-dict annotations, min-key typing, import shadow).
- Live runtime check (host TestClient, lifespan): `/network/status` → ATTACHED, `GEOMETRY_ONLY`, 13 catalogue stations, 0 observed; `/runtime/status` network ATTACHED, state AVAILABLE.

## 6. Engine architecture (as built)

```
Observation epochs (WS4 sync/monitor) ─┐
Rover GGA/position ────────────────────┤
                                       ▼
                    NetworkRtkEngine.decide()
              usable stations → ENU hull → strategy (fail-closed)
                                       │
              process_batch: freshness + station-loss re-decision
                                       │
                    CorrectionProvider (protocol)
                    └─ ArchivedFixedVrsProvider (2011 quad, cached IAR field)
                       → synthesize → encode (only on SYNTHESIZED)
                                       │
                    Decision/events → /network/status (read-only)
```

Modes exposed: `GEOMETRY_ONLY` (default, operational lock), `FIXED_VRS_EXPERIMENTAL` (opt-in only, labelled), `SINGLE_BASE_CANDIDATE` (decision only — no live single-base stream service is claimed). FKP/MAC: no code path, documented unsupported.

## 7. Limitations

- Per-epoch streaming synthesis over *live* multi-station feeds is not yet demonstrated: the provider wraps batch synthesis over archived windows (stride/max_epochs bounded). A true epoch-rate network state service remains future work on top of this layer.
- C++ `services/nrtk-engine` remains a STUB by design decision (Python service layer chosen; changing that needs profiling evidence + ADR).
- Rover intake via API (authenticated GGA/session endpoint) is WS6 territory; engine intake is currently in-process (tests/runtime), status is read-only via API.
- No new positioning accuracy is claimed anywhere in WS5.

## 8. Exit criteria

| Criterion | Met |
|---|---|
| Engine receives synchronised observations | ✅ WS4 synchroniser/monitor consumed per batch |
| Rover position influences decisions | ✅ GGA/direct intake → hull/subset/strategy decisions (tested) |
| Network processing supervised | ✅ runtime-attached engine + events + `/network/status` |
| Correction generation traceable | ✅ provider returns synthesis status/reasons/sha/counts; encoding only on SYNTHESIZED |
| Unsupported geometry/invalid data fail safely | ✅ exterior/stale/station-loss/no-provider/bad-GGA tests |
| Performance evaluated vs independent references | ✅ decision validation on B-04 verified coords; archived provider pass-through; prior Phase 14D/E evidence cited at scope (no new accuracy claim) |
| Engine no longer merely a health stub | ✅ service layer implemented+tested (C++ shell honestly remains STUB, documented) |

**Next: Workstream 6 (Distribution & Security).**

---

*No algorithm file was modified in WS5. `git diff --check` clean at close (see handoffs).*
