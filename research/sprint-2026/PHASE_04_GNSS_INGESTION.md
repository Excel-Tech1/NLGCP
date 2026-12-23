# Phase 04 — GNSS Ingestion (Workstream 4)

**Date:** 2026-12-14 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed)
**Predecessor:** `PHASE_03_BACKEND_INTEGRATION.md` · **Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`; live CORS remains `BLOCKED_EXTERNAL_ACCESS` (no authorised source exists — WS4 implements and verifies the *mechanism*, recorded-first, live only when configured with real credentials).

**Exit verdict: WORKSTREAM 4 COMPLETE for recorded-stream ingestion.** The Go binary now actually starts its session (recorded file and live NTRIP modes), epoch synchronisation and station monitoring are implemented with tests, and ingestion status is observable. Live Nigerian CORS remains explicitly blocked pending authorisation.

---

## 1. Sequence

Inspect (Go client/framer/handshake/capture/health, main lifecycle) → Plan (session runner reusing existing pieces; recorded mode first) → Implement (§2) → Integrate (`main` lifecycle + `/status` metrics + compose env) → Test (Go unit/session + live binary E2E) → Verify recorded E2E with authentic 31-frame stream → Document.

## 2. Implementation

| File | Change |
|---|---|
| `services/gnss-ingestor/internal/ntrip/session.go` (new) | `SessionRunner`: **recorded mode** streams a `.rtcm3` file through the existing `Framer` with optional playback pacing; **live mode** dials (TLS/plain per config), writes stream request, validates handshake (`ValidateStreamResponse`), reads via framer with idle-stall detection, reconnects with existing `ReconnectPolicy` bounded by `MaxReconnects`, terminal failures (auth/not-found/forbidden/config) never reconnect. Context-cancellable; metrics snapshot (frames, CRC ok/bad, bytes, message types, attempts, state, timestamps) — never credentials. |
| `services/gnss-ingestor/internal/ntrip/config.go` | `RecordedFile` (`NLGCP_INGESTOR_RECORDED_FILE`) + `PlaybackDelayMs` (`NLGCP_INGESTOR_PLAYBACK_DELAY_MS`); `Validate()` refactored: recorded mode skips host/port/mountpoint requirements, shared timeout/capture checks factored into `validateCommon()` (behaviour for live mode unchanged — existing tests green). |
| `services/gnss-ingestor/internal/health/health.go` | Optional metrics provider; `/status` gains an `ingestion` block when set (omitted honestly when no session). `/ready` semantics unchanged (503 when unconfigured/invalid — WS2-confirmed). |
| `services/gnss-ingestor/cmd/ingestor/main.go` | Starts the session goroutine when a source is configured **and** valid (recorded file or live host); invalid config → no session, problems reported, state `DISCONNECTED`. Graceful shutdown: signal cancels session context, bounded wait (5 s), HTTP shutdown; exit codes preserved. |
| `services/correction-service/src/nlgcp_correction_service/epoch_sync.py` (new) | `EpochSynchroniser`: per-station monotonic tracking with explicit `ACCEPTED/DUPLICATE/OUT_OF_ORDER/GAP/CLOCK_DISCONTINUITY` events, missing-epoch estimates, completeness accounting; `common_epochs()` intersection (never invented epochs); `StationMonitor`: connected-vs-usable via injected clock + freshness window, constellation availability from observation (`UNKNOWN` when none — never fabricated). |
| `compose.yml`, `infrastructure/deployment/compose.deploy.yml` | Pass-through `NLGCP_INGESTOR_RECORDED_FILE` (empty default = health-only, unchanged behaviour). |
| Tests: `internal/ntrip/session_test.go` (new), `services/correction-service/tests/test_epoch_sync.py` (new) | Recorded-file counting (3 frames CRC-ok via synthetic payload — labelled test fixture), live fake-caster session (frames counted, cancel stops), terminal auth failure (exactly 1 attempt, no reconnect); sync gap/duplicate/out-of-order/discontinuity, common-epoch intersection, monitor connected/usable/stale/unknown. |

## 3. Tests executed

- `go vet ./...`, `go test ./...` — **PASS** (all packages incl. 3 new session tests; one initial failure was a test type bug `int` vs `int64` for attempts — fixed in code type, not by weakening assertions).
- `pytest services/correction-service/tests/test_epoch_sync.py` — **3 passed**; Ruff clean; mypy strict clean on new module (fixed variable-shadowing/`dict[str, Any]` annotations during development).
- **Live binary E2E (recorded):** ingestor built and run with `NLGCP_INGESTOR_RECORDED_FILE=<2024 PHRI exp VRS .rtcm3>` → `/status` ingestion block: `mode=RECORDED_FILE, state=COMPLETED, frames_received=31, frames_crc_ok=31, frames_crc_bad=0, bytes=3914, messages {1005:1, 1074:30}`; `/ready` 200 READY; SIGTERM → graceful exit 0.

## 4. Epoch synchronisation & monitoring semantics

Synchroniser watermark never moves backward (out-of-order arrivals recorded, not merged); gaps quantified (`missing = round(delta/interval)-1` when `delta > 1.5×interval`); discontinuities (>24 h jump default) classified separately from gaps; completeness = accepted/expected over observed span. Monitor `usable` requires fresh arrival within window **and** accepted epochs — connection alone never implies usable observations. These are bookkeeping guarantees for WS5 consumption; no GNSS math is claimed here.

## 5. Live-source preparation (gate remains closed)

Live mode is implemented and fake-caster-verified (handshake, auth-failure terminality, framing). **No live source was contacted**: no authorised Nigerian CORS credentials/endpoints exist in this environment (`BLOCKED_EXTERNAL_ACCESS` unchanged). Before any live connection: provider authorisation + credentials via env/secrets (never committed), source compatibility check (mountpoint format/auth/TLS), WS6 security review. The session's fail-closed validation means a misconfigured live attempt cannot start silently.

## 6. Exit criteria

| Criterion | Met |
|---|---|
| Recorded streams enter supervised application | ✅ Go session + `/status` metrics; Python sync/monitor modules |
| Ingestion status observable | ✅ `/status.ingestion` + `/ready` semantics |
| Epoch synchronisation tested | ✅ 3 Python tests (gap/dup/OOO/discontinuity/common) |
| Gaps/interruptions handled | ✅ explicit events + reconnect budget + idle-stall detection (Go) |
| Backend receives identified, time-aligned observations | ✅ synchroniser/monitor API ready for WS5; recorded frames carry station-agnostic stream identity (mountpoint via config) — multi-station live alignment awaits authorised sources |
| Live access explicitly blocked until authorised | ✅ unchanged gate; live mode inert without credentials |

**Next: Workstream 5 (Network RTK engine)** — rover-aware streaming processing over synchronised observations, reusing existing algorithms.

*Known minor cosmetic (pre-existing): `/ready` renders `reason_codes: null` instead of `[]` when configured with no problems (nil slice). Harmless; not changed in WS4 scope.*
