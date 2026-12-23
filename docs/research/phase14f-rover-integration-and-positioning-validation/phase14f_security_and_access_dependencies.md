# NLGCP Phase 14F — Security, External Access, and Hardware Dependencies

**Document Status:** `PLANNED / NOT STARTED` *(Dependency & Blocker Register — No Security Findings Closed or Modified)*  
**Authoritative Security Register:** `research/archive/validation/security_findings_register.json` (`audit_experiment_id = NLGCP-EXP-2026-015`, audit date `2026-11-25`, source `docs/sprints/14-day-beta-sprint/13-day7-backend-security-review.md`)  
**Operational Approval:** **`OPERATIONAL_APPROVED = FORBIDDEN`**  
**Date:** 2026-12-04

---

## 1. Governance Invariant: Security Findings Remain Open

Phase 14E was strictly a software, protocol, and localhost (`127.0.0.1`) archived-data validation phase. **Zero security findings were closed, downgraded, or waived during Phase 14E or during Phase 14E formal closure.**

> **Register Transparency Note:** While the Phase 14E audit specifically tracked the seven findings referenced in the Phase 14E scope (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`), direct inspection of the authoritative machine-readable register (`research/archive/validation/security_findings_register.json`) confirms **13 `OPEN` findings (`SEC-01` through `SEC-13`)** plus **1 verified lab control record (`SEC-14`)**. Of those 13 `OPEN` findings, **9 explicitly carry `blocks_non_loopback_deployment: true`**. All 13 open findings MUST be tracked transparently for Phase 14F and Phase 15 governance.

---

## 2. Complete Phase 15 Security Findings Register & Phase 14F Activity Impact

| Security ID | Severity | Register Status | Blocks Non-Loopback? | Highlighted in Phase 14E Audit? | Summary of Finding | Code Locations | Phase 14F Activities Blocked |
|---|---|---|---|---|---|---|---|
| **`SEC-01`** | **CRITICAL** | `OPEN` | **YES (`true`)** | Yes | Plaintext HTTP Basic Auth & NTRIP v1 `SOURCE <password>` transmit credentials without TLS encryption | `services/correction-service/.../{caster,client,auth}.py` | All non-loopback NTRIP caster/client connections, WAN streaming, live CORS ingestion, field rover streaming |
| **`SEC-02`** | **CRITICAL** | `OPEN` | **YES (`true`)** | Yes | Static in-memory `CredentialStore` holds plaintext env-var passwords (no hashing, rotation, revocation, expiration, or per-mountpoint ACLs); `apps/api` has zero authentication | `services/correction-service/.../{config,auth}.py`, `apps/api/src/nlgcp_api/` | All non-loopback NTRIP or API exposure, multi-user testing, live CORS / field rover control-plane exposure |
| **`SEC-03`** | **HIGH** | `OPEN` | **YES (`true`)** | *(In full register)* | `LocalNtripCaster._accept_loop()` spawns a thread per accepted TCP socket before auth; no pre-auth cap or per-IP brute-force rate limiting | `services/correction-service/.../caster.py` | Any non-loopback / LAN / WAN listener binding |
| **`SEC-04`** | **HIGH** | `OPEN` | **YES (`true`)** | *(In full register)* | Authenticated `POST` and v1 `SOURCE` handlers do not enforce `max_sources` or exclusive single-writer mountpoint locks | `services/correction-service/.../caster.py` | Multi-source or non-loopback caster operation, live CORS push ingestion |
| **`SEC-05`** | **HIGH** | `OPEN` | **YES (`true`)** | *(In full register)* | Go ingestor constructs `&http.Server` with zero `ReadHeaderTimeout`, `ReadTimeout`, `WriteTimeout`, or `IdleTimeout` | `services/gnss-ingestor/cmd/ingestor/main.go` | Any non-loopback Go ingestor binding or live CORS ingestion |
| **`SEC-06`** | **HIGH** | `OPEN` | **YES (`true`)** | Yes | `compose.yml` defaults `POSTGRES_PASSWORD` to `CHANGE_ME`; local NATS JetStream and Redis run without authentication or TLS | `compose.yml` | Non-loopback Compose stack deployment, multi-host staging, live telemetry persistence |
| **`SEC-07`** | **MEDIUM** | `OPEN` | **YES (`true`)** | *(In full register)* | `_read_request_head()` sets per-`recv()` timeout (`5.0 s`) without a cumulative monotonic wall-clock deadline (Slowloris risk) | `services/correction-service/.../caster.py` | Any non-loopback / untrusted-network NTRIP listener |
| **`SEC-08`** | **MEDIUM** | `OPEN` | No (`false`) | Yes | `CasterConfig.allow_unauthenticated_sourcetable` defaults to `True`, disclosing mountpoint metadata and bound port | `services/correction-service/.../config.py` | Restricted-access or authenticated-only pilot deployments (policy decision required before WAN exposure) |
| **`SEC-09`** | **MEDIUM** | `OPEN` | **YES (`true`)** | *(In full register)* | `CasterConfig.client_credentials`, `CasterConfig.source_credentials`, and `ClientConfig.password` lack `repr=False` | `services/correction-service/.../config.py` | Non-loopback deployments where crash dumps/debug traces could leak secrets |
| **`SEC-10`** | **MEDIUM** | `OPEN` | **YES (`true`)** | Yes | `services/correction-service` lacks Dockerfile/Compose definition; CI lacks container vulnerability & secret scanning beyond CodeQL/dependency review | `services/correction-service/`, `apps/api/Dockerfile`, `.github/workflows/` | Containerised non-loopback deployment, staging/pilot release packaging |
| **`SEC-11`** | **LOW** | `OPEN` | No (`false`) | *(In full register)* | `405 Method Not Allowed`, `POST 401/404`, and `SOURCE` rejection paths do not emit structured audit events | `services/correction-service/.../caster.py` | Security observability & audit-trail completeness for non-loopback pilot |
| **`SEC-12`** | **LOW** | `OPEN` | No (`false`) | Yes | `fetch_sourcetable()` returns `(None, "")` on malformed response without incrementing `ClientDiagnostics` error counters | `services/correction-service/.../client.py` | Accurate fault-rate telemetry during live CORS / WAN probe campaigns |
| **`SEC-13`** | **LOW** | `OPEN` | No (`false`) | Yes | `MountpointBroker` drops frames on subscriber queue overflow rather than evicting chronically stalled TCP subscribers | `services/correction-service/.../publisher.py` | Multi-client WAN/cellular streaming reliability under slow/stalled mobile rovers |
| **`SEC-14`** | **INFO** | `VERIFIED_LAB_CONTROL` | No (`false`) | *(Baseline control)* | Eight verified lab security invariants (strict `127.0.0.1` bind, constant-time `hmac.compare_digest`, default TLS verification in Phase 10, non-root containers, immutable `NLGCP_DATA_ROOT`, atomic client slot reservation, fail-closed gates, zero log leaks) | `services/correction-service/`, `research/ntrip_ingestion/` | **Must NOT regress** in any Phase 14F Track A or Track B work |

---

## 3. Strict Non-Loopback & Operational Prohibitions

While **any** of the nine `blocks_non_loopback_deployment: true` findings (`SEC-01`, `SEC-02`, `SEC-03`, `SEC-04`, `SEC-05`, `SEC-06`, `SEC-07`, `SEC-09`, `SEC-10`) remains `OPEN`:

1. **Non-Loopback NTRIP Is Strictly Prohibited:** `LocalNtripCaster`, `apps/api`, `services/gnss-ingestor`, `str2str`, `rtkrcv`, PostgreSQL, NATS JetStream, and Redis MUST remain strictly bound to **`127.0.0.1`** (`localhost`). Binding `0.0.0.0`, LAN interfaces, VPN interfaces, or public IPs is **FORBIDDEN**.
2. **Real Credentials Must Never Be Loaded:** Real Nigerian CORS / NIGNET credentials or external API secrets MUST NEVER be placed in `.env`, CLI arguments, `CasterConfig`, `ClientConfig`, Git commits, or untracked artifacts.
3. **Security Closure Requires Dedicated Verification:** Closing any `SEC-*` finding requires an explicit Phase 15 security implementation, automated security regression tests, and an independent audit sign-off updating `security_findings_register.json` — never ad-hoc edits during positioning research.
4. **Operational Gate Remains Locked:** **`OPERATIONAL_APPROVED = FORBIDDEN`** remains in force even after Track A or Phase 15 security remediation unless a separate formal operational readiness review and explicit authorisation occur (Gate 5).

---

## 4. External Access & Physical Hardware Blockers (Track B)

In addition to security dependencies, Phase 14F **Track B** is blocked by two verified external/physical constraints:

### Blocker 1 — `BLOCKED_EXTERNAL_ACCESS` (Live Nigerian CORS / NIGNET Access)
- **Current State:** No authorised live credentials, institutional data-sharing agreement, or network connectivity to live Nigerian CORS / NIGNET casters exist in this environment.
- **Required Evidence to Clear Blocker:**
  1. Written institutional / operator authorisation for research-only live RTCM ingestion (specifying permitted mountpoints, rate limits, and data governance).
  2. Verified reference frame (`IGS20` / `ITRF2020`), published station coordinates, antenna type/radome, and `DELTA H/E/N` metadata for each live station.
  3. Dedicated secrets management (outside Git and outside plaintext `repr()`/logs) verified only **after** Gate 3 (`SEC-01`, `SEC-02`, `SEC-05`, `SEC-06`, `SEC-09`, `SEC-10`) passes.
  4. Explicit sandbox/network egress approval for controlled live ingestion experiments.

### Blocker 2 — `BLOCKED_HARDWARE_ACCESS` (Physical Multi-GNSS Rover & Surveyed Site)
- **Current State:** No physical multi-GNSS GNSS receiver, calibrated geodetic antenna, serial/USB/TCP rover link, or surveyed known-coordinate test pillar/rooftop is connected or provisioned.
- **Required Evidence to Clear Blocker:**
  1. Provisioned multi-GNSS dual/triple-frequency rover receiver (e.g., u-blox ZED-F9P, Septentrio mosaic-X5, or survey-grade RTK receiver) with recorded firmware version and antenna model (`ANTEX` verified).
  2. Surveyed static test pillar / rooftop monument with independently verified `IGS20` ground-truth coordinates (e.g., 24-hour PRIDE PPP-AR verification) and documented multipath/sky-view environment.
  3. Controlled bench/field safety and logging harness capable of recording raw receiver observables (`.ubx`/`.sbf`/RINEX), raw NMEA/RTK solution logs, received RTCM bytes, and WAN latency/jitter timestamps without modifying raw streams.

---

## 5. Permitted vs Blocked Activity Matrix

| Activity | Track | Loopback-Only (`127.0.0.1`)? | Blocked by `SEC-*`? | Blocked by Access/Hardware? | Current Status |
|---|---|---|---|---|---|
| Offline archived-data `rnx2rtkp` / `convbin` comparison (`v2.4.2-p13` vs modern RTKLIB under approved ADR) | Track A | Yes (offline/local) | No (`SEC-14` preserved) | No (existing archives) / Gate 2 (`<50 km` RINEX 3.04) | **Permitted after Gate 1 (+ Gate 2 for `<50 km`)** |
| Localhost (`127.0.0.1`) `LocalNtripCaster` + `str2str`/`rtkrcv` software-rover tests | Track A | Yes (`127.0.0.1`) | No (`SEC-14` preserved) | No | **Permitted after Gate 1** |
| Controlled archived-data ROTI/PDOP `FalseFixGuard` stress evaluation | Track A | Yes (offline) | No | No | **Permitted after Gate 1** |
| LAN / WAN NTRIP caster exposure or non-loopback API access | Track B | **No** | **YES (`SEC-01`–`07`, `09`, `10`)** | N/A | **BLOCKED (Gate 3)** |
| Live Nigerian CORS ingestion & live wall-clock `rtkrcv` | Track B | **No** | **YES (`SEC-01`, `02`, `04`, `05`, `06`, `09`, `10`)** | **YES (`BLOCKED_EXTERNAL_ACCESS`)** | **BLOCKED (Gates 3 & 4)** |
| Physical multi-GNSS rover bench/field positioning & WAN latency study | Track B | **No** | **YES (all non-loopback `SEC-*`)** | **YES (`BLOCKED_HARDWARE_ACCESS` + `BLOCKED_EXTERNAL_ACCESS`)** | **BLOCKED (Gates 3 & 4)** |
| Commercial / operational RTK correction service | N/A | **No** | **YES (all `SEC-01`–`SEC-13`)** | **YES** | **FORBIDDEN (Gate 5)** |
