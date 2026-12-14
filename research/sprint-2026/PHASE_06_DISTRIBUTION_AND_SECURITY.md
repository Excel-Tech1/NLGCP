# Phase 06 — Distribution and Security (Workstream 6)

**Date:** 2026-12-14 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `8669f226…` (unchanged; nothing staged/committed)
**Predecessor:** `PHASE_05_NETWORK_RTK_ENGINE.md` · **Operational state:** `OPERATIONAL_APPROVED = FORBIDDEN`. No public deployment; staging remains loopback-bound pending ADR + this report's open items.

**Exit verdict: WORKSTREAM 6 COMPLETE for loopback/private-lab scope.** Authenticated, hashed-credential, TLS-capable loopback delivery is implemented and tested; 7 security findings are closed *with evidence* in the register (lab scope), 6 remain OPEN with updated mitigations. Non-loopback deployment is still **not authorised** (SEC-01/02/06/10/11/13 open + superseding ADR required).

---

## 1. Sequence

Inspect (caster/auth/config/client/diagnostics + register) → Implement TLS + hashing + ACL → Test (new WS6 suite + existing caster suites) → Register review per-finding with executed evidence (§4) → Interoperability (TLS/concurrency/RTKLIB loopback) → Document. No finding was closed on code inspection alone.

## 2. Implementation

| File | Change |
|---|---|
| `services/correction-service/src/nlgcp_correction_service/auth.py` | `CredentialStore` rewritten: PBKDF2-HMAC-SHA256 (200k iterations, per-user 16-byte salt) hashes only — plaintext never retained; pre-hashed `pbkdf2-sha256$…` entries accepted; atomic `rotate()` (old passwords stop verifying immediately); constant-time verify (all-accounts iteration preserved); `secrets_tuple()` now `()` (documented). |
| `services/correction-service/src/nlgcp_correction_service/config.py` | `CasterConfig`: `tls_cert_file`/`tls_key_file` (must be paired), `client_mountpoint_acl` (validated against configured clients). `ClientConfig`: `use_tls`, `tls_ca_file`, `tls_insecure_skip_verify` (explicit diagnostic only, default off; CA requires TLS on). Existing `repr=False` credential fields retained. |
| `services/correction-service/src/nlgcp_correction_service/caster.py` | TLS termination: server context (TLS ≥1.2) built at `start()` (bad certs fail startup closed), per-connection wrap before any plaintext handling, handshake failures counted + fault-evented. ACL enforced after auth (403 + warning log + auth-failure counter) before registry check. Logger redaction secrets now sourced from operator config plaintexts (store holds only hashes). `status_snapshot` gains `tls_enabled`. |
| `services/correction-service/src/nlgcp_correction_service/client.py` | TLS wrap on both connect paths (sourcetable + stream) via `_wrap_client_tls` (verified by default; CA file supported; insecure-skip is explicit opt-in). |
| `research/archive/validation/security_findings_register.json` | Evidence-based updates (§4): 7 findings → `RESOLVED_VERIFIED` with resolution objects; 5 OPEN findings' mitigations updated to current truth; SEC-13 unchanged. No finding downgraded silently. |
| Tests: `services/correction-service/tests/test_security_hardening.py` (new), `test_caster_unit.py` (contract updated), `apps/api/tests/test_assets.py` + `test_master_programme_api.py` + `tests/container/test_api_container.py` (open-count 13→6) | Hashing/rotation/pre-hashed, ACL allow+deny, concurrent clients, TLS loopback (+plain rejected), SEC-03 exhaustion, SEC-08 default-auth, SEC-12 malformed recording. |

## 3. Tests executed

- New WS6 suite: **8 passed** (`test_security_hardening.py`): credential hashing/rotation/pre-hashed; ACL deny→0 frames / allow→3 frames; concurrent clients both receive 3/3; TLS caster + TLS client (self-signed cert generated in-test, openssl) 3/3 frames byte-path, plain client receives 0; TLS config pairing fail-closed; SEC-03 503-on-exhaustion; SEC-08 unauthenticated sourcetable 401 / authenticated 200; SEC-12 malformed sourcetable recorded (`last_error` + counter).
- Existing suites re-run: `test_caster_unit.py` (1 contract update: hashed-store redaction), `test_b08_runtime_integration.py` (SEC-04/07/09/11 behaviours), epoch-sync + network-engine tests — combined run **42 passed**.
- API asset/security-count tests updated and passing (register counts flow through `/diagnostics` + `/security/findings`).
- Repo-wide: `ruff check .` clean; `mypy` strict clean (320 files).
- Interoperability (loopback scope, clearly separated from WAN): RTKLIB `str2str`/`rtkrcv` deterministic loopback (WS2 soak 10/10, reaffirmed by suite), Python TLS client↔caster (new), plain→TLS-port rejection (new), concurrent-client delivery (new), CRC validity via existing framing/caster counters and Phase 14E evidence. **WAN behaviour remains unmeasured** (no WAN testbed/credentials); Go TLS client path is pre-existing code, not E2E-tested against the Python TLS caster in WS6 — recorded limitation.

## 4. Security register disposition (evidence-based, 2026-12-14)

Register: 14 findings — **6 OPEN, 7 RESOLVED_VERIFIED, 1 VERIFIED_LAB_CONTROL**. Each closure has: implemented code + executed test + recorded evidence + residual risk (per Master Prompt §9.3). Summary/code_locations/history fields preserved; resolutions appended per finding.

| ID | Disposition | Basis (code + executed test) |
|---|---|---|
| SEC-01 Plaintext transport | **OPEN** (mitigation updated) | TLS now available + tested on loopback caster/clients; plain remains lab default, API HTTP lab-only → TLS not yet mandatory/non-loopback |
| SEC-02 Credential storage/auth | **OPEN** (mitigation updated) | PBKDF2 hashing + rotation + WS3 token-gated POSTs implemented/tested; no expiry automation, GETs unauthenticated lab, env plaintext source remains |
| SEC-03 Pre-auth exhaustion | **RESOLVED_VERIFIED** | BoundedSemaphore + 503/fault event; `test_sec03…` PASS |
| SEC-04 Source limits/locks | **RESOLVED_VERIFIED** | Source semaphore + exclusive mount lease; B-08 hardening test PASS |
| SEC-05 Go HTTP timeouts | **RESOLVED_VERIFIED** | `buildHTTPServer` timeouts; Go main_test assertions PASS |
| SEC-06 Default passwords/infra auth | **OPEN** (mitigation updated) | Staging requires secrets + unpublished services + authenticated Redis (WS2); base lab `CHANGE_ME` default remains |
| SEC-07 Header deadline | **RESOLVED_VERIFIED** | Cumulative monotonic deadline; Slowloris test PASS |
| SEC-08 Unauthenticated sourcetable | **RESOLVED_VERIFIED** | Default `False`; 401-by-default test PASS |
| SEC-09 Secret repr leakage | **RESOLVED_VERIFIED** | `repr=False` fields; repr test PASS |
| SEC-10 Packaging/scanning | **OPEN** (mitigation updated) | Digest pinning complete (WS2); correction-service packaged via API image (WS3); scanner still absent |
| SEC-11 Audit events | **OPEN** (mitigation updated, partial) | Fault events on covered paths tested; not all rejection paths emit structured audit events |
| SEC-12 Silent sourcetable errors | **RESOLVED_VERIFIED** | `record_error` on malformed paths; WS6 test PASS |
| SEC-13 Queue-overflow eviction | **OPEN** (unchanged) | Drop-on-overflow policy retained; evict-stalled-subscriber not implemented |
| SEC-14 Lab invariants | VERIFIED_LAB_CONTROL (unchanged) | Loopback bind etc. still hold (all WS6 tests loopback-only) |

Downstream counts updated consistently: API diagnostics summary `{total:14, open:6}`, `/security/findings` open_count 6, container/API tests. Mission Control Security view renders register data dynamically (shows 6/14 now) — no frontend change needed.

## 5. Deployment readiness assessment

- **Private staging (loopback/SSH-tunnel only):** technically preparable with WS2 standalone stack + WS6 TLS/hashing, behind NGINX TLS termination — *but not authorised yet*: requires superseding ADR lifting/modifying the loopback boundary, SEC-01/02/06/10/11/13 closure-or-risk-acceptance, real secrets/certs/host, firewall. Runbook prerequisites remain accurate.
- **Public/operational:** forbidden. `OPERATIONAL_APPROVED = FORBIDDEN` unchanged. No VPS/DNS/exposure was created in WS6 (all tests loopback ephemeral ports, dummy/self-signed-in-tmp credentials).

## 6. Exit criteria

| Criterion | Met |
|---|---|
| Authenticated correction delivery | ✅ Basic auth (hashed store) + ACL + token-gated control |
| Transport protection for external connections | ✅ TLS implemented+tested loopback; external use still gated by ADR (honest scope) |
| Credentials securely managed (lab scope) | ✅ PBKDF2 at rest in store, rotation, repr hygiene, pre-hashed env support |
| Findings verified + register updated | ✅ 7 resolved with evidence; 6 open with truthful mitigations (§4) |
| Interoperability (supported clients, loopback) | ✅ RTKLIB str2str/rtkrcv, Python TLS/plain, concurrent clients, CRC counters |
| Residual risks documented | ✅ §4 residual_risk per closure + §5 gates |
| Deployment approval separately established | ✅ correctly **not** granted — recorded as outstanding |

**Next: Workstream 7 (Physical Rover Validation)** — expected honest outcome is a readiness package with field validation BLOCKED on hardware/control access, not a fabricated field result.

---

*Register JSON remains valid (API asset tests green). `git diff --check` clean at close (see handoffs).*
