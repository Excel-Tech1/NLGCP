# NLGCP Phase 14E → Phase 14F Readiness Assessment

**Audit Date:** 2026-12-04  
**Phase 14E Closure Decision:** **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Scope:** Readiness assessment and prerequisite analysis only — **NOT authorization to begin Phase 14F implementation.**  
**Operational Approval:** `FORBIDDEN` (`OPERATIONAL_APPROVED = FORBIDDEN`)

---

## 1. Phase 14F Readiness Matrix

| Area | Assessment | Evidence-Based Rationale |
|---|---|---|
| **Phase 14E implementation** | **Complete** | All planned multi-GNSS RTCM, loopback NTRIP/`str2str`/`rtkrcv`, ROTI/DOP, `FalseFixGuard` denominator, API, and test modules implemented and committed on isolated branch (`ba2f3e8`, `d1eef15`) |
| **RTCM multi-GNSS generation** | **Verified** *(with documented scope limits)* | `1006`, `1020`, `1074`, `1084`, `1094` independently decoded (`0` CRC fails) and reconstructed across `2,880` epochs (`2011` & `2024`); `1005` fallback and optional `1230` unit-tested (`1230` omitted unvalidated on RINEX 2.11; `1124` BeiDou declared only) |
| **NTRIP streaming** | **Partially verified** *(loopback only)* | `100.0%` byte-exact loopback (`127.0.0.1`) delivery, `str2str` pull/push/reconnect, and `rtkrcv` lifecycle verified; **zero WAN/internet, TLS, or multi-client load validation performed** |
| **Historical positioning evaluation** | **Verified** *(with `RTKLIB v2.4.2-p13` limits)* | `56` full-24h runs independently recalculated (`0` discrepancies vs `.pos`), exact Phase 14D regression parity, `0` false-fix escapes; constrained by `MAXPRNGAL=30`, `rinex.c:730` band-6/7/8 overflow, lack of PAR, and ultra-long `105–488 km` archived baselines |
| **Software rover integration** | **Ready** *(for offline/loopback archived experiments)* | Loopback `LocalNtripClient`, `str2str`, and `rtkrcv` transport hooks exist and clean up cleanly; archived scientific accuracy currently routes through `convbin -> rnx2rtkp` because unmodified `rtkrcv` stamps live streams with CPU wall clock (`adjweek()`) |
| **Archived rover and CORS evaluation** | **Ready** *(subject to shorter-baseline RINEX 3.04 dataset acquisition)* | End-to-end archived pipeline is reproducible and validated; shorter `<50 km` multi-GNSS (`G+R+E+C`) verified Nigerian archive is needed to evaluate multi-GNSS FIX availability without `488 km` equatorial decorrelation |
| **Physical rover validation** | **Blocked** | `BLOCKED_HARDWARE_ACCESS` — no physical multi-GNSS receiver (e.g., u-blox ZED-F9P, Septentrio, Trimble) is connected or tested |
| **Live Nigerian CORS integration** | **Blocked** | `BLOCKED_EXTERNAL_ACCESS` — no authorized credentials or live network access to NIGNET / Nigerian CORS casters |
| **Security readiness** | **Blocked** | All `7` pre-existing Phase 15 findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain `OPEN`; `SEC-01/02/06/10` explicitly block non-loopback deployment |
| **Operational deployment** | **Forbidden** | `OPERATIONAL_APPROVED = FORBIDDEN`; Phase 14E is a software and archived-data validation phase only |

---

## 2. Assessment of Proposed Phase 14F Prerequisites

### Prerequisite 1 — Architecture Decision Record (ADR) for Secondary Modern RTKLIB Benchmark

- **Is an ADR required?** **YES (Mandatory).**
- **Technical Justification:** Per repository governance (`AGENTS.md`), pinned `RTKLIB v2.4.2-p13` (`rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`) is the authoritative reproducibility baseline for Phases 3–14E. Introducing a secondary modern RTKLIB branch (e.g., `demo5` or `v2.4.3-b34`) without an ADR would risk silently altering geodetic/solver baselines. An explicit ADR must require running any modern engine **in parallel alongside pinned `v2.4.2-p13`** with separate tool SHA-256 provenance so Phase 14D/14E baselines remain bit-exact reproducible.

### Prerequisite 2 — Technical Implications of Modern RTKLIB (`MAXPRNGAL=36`, RTCM `1230`, PAR)

- **`MAXPRNGAL = 36`:** Recovers the `4/23` modern Galileo satellites (`E31, E33, E34, E36`) currently dropped by `v2.4.2-p13` `convbin`/`rnx2rtkp` (increasing Galileo satellite visibility by ~`17–21%`).
- **Native RINEX 3.x / Safe RINEX 2.11 Band Indexing:** Eliminates the `src/rinex.c:730` `obs->L[3] -> obs->P[0]` buffer overflow discovered in Phase 14E, removing the need for derived band-6/7/8 stripping.
- **Partial Ambiguity Resolution (PAR):** Directly addresses the key scientific trade-off verified in Phase 14E Experiment B (`487.6 km` `EKAK -> ABFC`), where full-vector LAMBDA caused `G+E`/`G+R+E` FIX availability to drop (`4.06%–6.46%`) relative to `G`-only (`14.51%–22.19%`) despite cutting kinematic RMS by `77%–83%`. PAR must be paired with the existing blind `FalseFixGuard` to ensure zero false-fix escapes.
- **RTCM `1230` & GLONASS AR:** Modern RTKLIB decodes RTCM `1230`, enabling empirical testing of GLONASS code-phase bias handling **only once** authentic receiver-calibrated `1230` streams or RINEX 3.04 `GLONASS COD/PHS/BIS` headers are acquired.

### Prerequisite 3 — Short-Baseline (`<50 km`) Verified Nigerian RINEX 3.04 Multi-GNSS Archive

- **Current Archive Gap:** Existing verified Nigerian baselines are `105.6 km` (`EKAK–PHRI`, no Galileo on `PHRI`), `235.6 km` (`ABUZ–OSGF`, 2011 GPS+GLONASS only), and `487.6 km` (`EKAK–ABFC`, GPS+GLONASS+Galileo, zero BeiDou, RINEX 2.11).
- **Target Dataset Criteria for Phase 14F:**
  - Two or more Nigerian CORS stations separated by **`< 50 km`** (ideally `10–40 km`, representative of practical single-base RTK service radius).
  - Native **RINEX 3.04** dual/triple-frequency observations covering **GPS + GLONASS + Galileo (+ BeiDou if tracked)** with authentic `GLONASS COD/PHS/BIS` header records and antenna metadata.
  - Independent **PRIDE PPP-AR** coordinate verification in `IGS20` (with formal repeatability `< 5 mm`) and matching merged multi-GNSS `BRDC` navigation products.

### Prerequisite 4 — Security Closure Required Before Any Non-Loopback NTRIP Activity

Before binding any caster, ingestor, or API beyond `127.0.0.1`, the following open findings in `research/archive/validation/security_findings_register.json` must be formally engineered, tested, and closed in Phase 15:
1. **`SEC-01` (CRITICAL):** Mandatory TLS (HTTPS/NTRIP-over-TLS reverse proxy or native TLS) for all client and source authentication; retire plaintext NTRIP v1 `SOURCE <password>` outside loopback.
2. **`SEC-02` (CRITICAL):** Replace static in-memory plaintext credentials with salted password hashing, rotation/revocation, per-mountpoint ACLs, and authenticated `/api/v1` access control.
3. **`SEC-06` (HIGH):** Remove `CHANGE_ME` Compose password defaults and enable authentication + TLS on NATS JetStream and Redis.
4. **`SEC-10` (MEDIUM):** Containerize `services/correction-service` (non-root) and add CI container vulnerability + secret scanning.
5. **`SEC-08`, `SEC-12`, `SEC-13` (MEDIUM/LOW):** Policy-gate sourcetable exposure, record malformed sourcetable errors in `ClientDiagnostics`, and add chronically stalled subscriber eviction alongside drop accounting.

### Prerequisite 5 — Requirements for Live `rtkrcv` and Commercial Rover Validation

Once authorized external CORS access (`BLOCKED_EXTERNAL_ACCESS`) and physical multi-GNSS hardware (`BLOCKED_HARDWARE_ACCESS`) are obtained:
1. **Live Wall-Clock Synchronization:** Live CORS RTCM streams transmit current GPS-week epochs, naturally resolving the `RTKLIB v2.4.2-p13` `rtkrcv` `adjweek()` wall-clock limitation observed on historical 2011/2024 replay.
2. **Controlled Bench Interoperability Protocol:** Stream NLGCP-generated multi-GNSS RTCM (`1006`, `1020`, `1074`, `1084`, `1094`, plus `1008`/`1033`/`1230` where validated) to at least one commercial multi-GNSS rover (e.g., u-blox ZED-F9P) on a surveyed known-coordinate rooftop/pillar baseline, recording raw NMEA/UBX/RTKLIB solutions, TTFF, FIX availability (`expected_epochs` denominator), false-fix rate, and WAN latency/jitter.

---

## 3. Recommended Sequencing (Advisory Only — Requires Explicit Approval)

1. **Gate 0 (Housekeeping / Minor Erratum):** Optionally correct the Section 15 prose count (`174/174` → `184/184`) in a follow-up housekeeping commit and decide disposition of the two unrelated untracked `docs/research/` directories.
2. **Stage 14F-A (Software & Archived Data — Unblocked Now):** Draft and approve the Secondary RTKLIB Engine ADR; benchmark `demo5`/`v2.4.3-b34` in parallel with pinned `v2.4.2-p13` on existing 2011/2024 archives and any newly acquired `<50 km` verified RINEX 3.04 multi-GNSS Nigerian baseline; verify ROTI/DOP `FalseFixGuard` gates on disturbed-epoch scenarios.
3. **Stage 15-Pre (Security Prerequisite):** Close `SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13` before any non-loopback networking.
4. **Stage 14F-B / Phase 16 (External & Hardware — Currently Blocked):** Execute live CORS ingestion, live wall-clock `rtkrcv`, WAN latency profiling, and physical multi-GNSS rover validation once external credentials and hardware are provisioned.
