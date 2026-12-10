# Standardised Technical Terminology & Evidence Taxonomy

This glossary establishes exact, consistent terminology across **Publication 1** and **Publication 2** so that solution quality tiers, validation maturity levels, geodetic frames, and safety classifications are never conflated.

---

## 1. GNSS Solution & Ambiguity Quality Taxonomy

| Term / Code | Exact Technical Meaning in NLGCP | Critical Manuscript Rule |
|---|---|---|
| **SPP (`Q=5`)** | Single-Point Positioning using broadcast ephemeris and code pseudoranges without differential corrections. | Used for autonomous epoch-0 VRS GGA positioning (zero rover-truth leakage) and baseline comparison. |
| **DGPS (`Q=4`)** | Differential code-based positioning (`posmode=dgps`, `armode=off`). | Never conflate with carrier-phase RTK. |
| **FLOAT (`Q=2`)** | Carrier-phase relative solution with real-valued (unresolved) ambiguity estimates. | Decimetre-to-metre accuracy on `105–488 km` Nigerian baselines (`brdc+saas`); never call FLOAT "RTK FIX". |
| **Raw RTKLIB `Q=1`** | Unaudited epoch where `RTKLIB rnx2rtkp` reports integer ambiguity resolution (`Q=1`). | **Never equate raw `Q=1` with verified centimetre accuracy.** On uncorrected long baselines (`brdc+saas`), raw `Q=1` epochs are wrong-integer false fixes (`184/184` rejected in Phase 14E; `7/7` in B-02 at `1.30–2.43 m`). |
| **Guard-Accepted FIX** | Raw `Q=1` epoch passing all blind `FalseFixGuard` criteria (`min_ratio=5.0`, `min_satellites=6`, `max_age_s=30.0`, `max_formal_sd_3d_m=0.15 m`, `max_jump_from_float_m=0.50 m`, `min_persistence_epochs=3` or `5`, `max_uncorrected_baseline_km=30.0`). | Reported separately from raw `Q=1`. Availability denominator MUST be `guard_accepted_FIX / expected_epochs × 100` (`2,880` for 24 h at `30 s`), never `solved_epochs`. |
| **False-Fix Escape** | Post-hoc truth-referenced audit failure where a guard-accepted FIX epoch has true horizontal error `>0.25 m` or 3D error `>0.40 m` against independent `PRIDE PPP-AR` truth. | Used strictly as an evaluation metric, never fed into the blind guard. |
| **PPP (`Q=6`) / PPP-FLOAT / PPP-AR** | Precise Point Positioning with float ambiguities (`2011` B-04 IGS/CODE Final; `1.35–13.08 mm` multi-day 3D repeatability) or integer ambiguity resolution (`2024` DOY 026 `WUM0MGXRAP`; `<0.6 mm` formal 1σ). | Independent external reference truth (`ADR-003`), never used as the live operational correction path. |

---

## 2. Positioning & Atmospheric Method Terminology

| Term | Definition & Repository Implementation |
|---|---|
| **Single-Base RTK (`brdc+saas`)** | Conventional differential RTK using broadcast Klobuchar ionosphere and Saastamoinen troposphere (`ionoopt=brdc`, `tropopt=saas`, `arthres=3.0`). Yields `0.0%` guard-validated FIX on `105–488 km` Nigerian baselines. |
| **Single-Base RTK (`est-stec`)** | Long-baseline differential RTK estimating slant ionospheric TEC and zenith tropospheric delay per station (`ionoopt=est-stec`, `tropopt=est-ztd`, `arthres=5.0`). Achieved `2.32–3.88 cm` static / `6.71–14.47 cm` kinematic H RMS with `0` escapes across `24,750` guard-accepted FIX epochs in Phase 14E. |
| **Operational Geometry-Only VRS (`VRS_GEOMETRY_ONLY`)** | Phase 7 reviewed diagnostic VRS (`pipeline.py`, `geometry-v3`) applying geometric range relocation with zero atmospheric interpolation (`BEST = ZERO`). Operational delivery is `BLOCKED`. |
| **Experimental Float VRS (`ANCHOR_RELATIVE_FLOAT`)** | Phase 7/B-02 research VRS (`experimental_vrs.py`) combining anchor observations with spatially interpolated atmospheric corrections (`idw2`, `ipp_idw2`, `UNB3m`/`network_ztd`). Improves FLOAT/DGPS RMSE but yields `0.0%` genuine RTK FIX. |
| **Integer-Preserving Fixed-VRS (`nlgcp-fixed-vrs-v1.0`)** | Research VRS (`fixed_vrs.py`) driven by reference-only 2-ZWD Network IAR (`583/583` zero N1 triangle closures) and code-free/DCB-free fixed atmospheric decomposition. Achieved first authentic cm VRS FIX (`2.31–4.68 cm` H, `0` escapes in primary interior configs), but full-day availability is `0.5%–7.4%` at `200–520 km` spacing; operationally `BLOCKED`. |
| **FKP / MAC** | Flächenkorrekturparameter (`RTCM 1034/1035`) and Master-Auxiliary Concept (`RTCM 1014–1017`). **Conceptual / Not implemented** in NLGCP. |
| **ROTI** | Rate of TEC Index (`TECU/min`): 5-minute (`300 s`) rolling standard deviation of 30 s Rate of TEC (ROT) from dual-frequency GPS L1/L2 MW+GF screened carrier phase (`>0.5 TECU/min` denotes disturbed equatorial ionosphere). |
| **PDOP / GDOP / HDOP / VDOP** | Geometric Dilution of Precision computed from $Q = (H^T H)^{-1}$ above `15°` elevation mask for GPS (`G`) and GPS+Galileo (`G+E`) in `monitoring_metrics.py` (standalone GLONASS RK4 DOP not implemented). |
| **PAR (Partial Ambiguity Resolution)** | Resolving a high-confidence subset of ambiguities rather than the full multi-GNSS vector. **Absent in pinned `RTKLIB v2.4.2-p13`**, explaining the Phase 14E `487.6 km` accuracy-vs-FIX trade-off. |

---

## 3. RTCM, NTRIP & Architecture Terminology

| Term | Exact Definition in NLGCP |
|---|---|
| **RTCM 3.2 MSM4** | Multiple Signal Message Type 4 carrying compact pseudoranges (`DF400`, `±8.934 mm` half-LSB), carrier phase (`DF401`, `±0.279 mm` half-LSB), lock-time indicator (`DF402`), and CNR (`DF403`) without Doppler (`1074` GPS, `1084` GLONASS, `1094` Galileo; `1124` BeiDou is `DECLARED` only). |
| **GLONASS FCN (`DF104`)** | Frequency Channel Number (`-7..+6`) required to compute exact GLONASS FDMA carrier wavelengths $\lambda_k = c / (f_0 + k \Delta f)$. Not carried in standalone `1084`; supplied via RTCM `1020`. |
| **Control Plane vs. Correction Plane (`ADR-007`)** | Strict architectural separation between the read-only FastAPI/Next.js web/API plane (`apps/api`, `apps/web`) and the GNSS ingestion, RTCM encoding, and NTRIP transport plane (`services/gnss-ingestor`, `services/correction-service`). |
| **Loopback-Only Boundary (`127.0.0.1`)** | Hardcoded network restriction on `LocalNtripCaster`, `LocalNtripClient`, FastAPI CORS, and `compose.yml` ports forbidding non-loopback exposure until Phase 15 security closure. |
| **Software Rover vs. Physical Rover** | **Software Rover:** Automated local clients (`LocalNtripClient`, `str2str`, `rtkrcv`, `convbin -> rnx2rtkp`) processing archived Nigerian RINEX/RTCM data. **Physical Rover:** Commercial GNSS hardware (e.g., u-blox, Septentrio, Trimble, Leica) on surveyed monuments (`BLOCKED_HARDWARE_ACCESS`). |

---

## 4. Standardised Implementation & Claim Verification Statuses

### Implementation Status Scale (Publication 1)
- **Fully implemented:** Complete production-grade or research-complete implementation verified by tests and/or empirical runs within its documented scope.
- **Partially implemented:** Core code/schema exists, but essential production/runtime capabilities (e.g., live DB/NATS wiring, RBAC, TLS, native RINEX 3.04 ingestion, live daemon) remain incomplete.
- **Experimental:** Research implementation validated offline on archived Nigerian datasets (`experimental_vrs.py`, `fixed_vrs.py`, `network_iar.py`, B-05 causal filters) and explicitly gated off from operational service.
- **Conceptual:** Analysed in architecture/design documentation only (`FKP`, `MAC`, future SSR/PPP-RTK, multi-region Kubernetes HA).
- **Planned:** Formally scoped in Phase 14F/15/16 planning documents with zero execution started (`ADR-013`, Prometheus/Grafana, Phase 15 security remediation, ISO 17123-8 field campaign).
- **Not implemented:** Absent from codebase or present solely as an empty/health stub (`RTCM 1124`, `services/station-monitor`, C++ NRTK solver in `services/nrtk-engine`, standalone GLONASS RK4 DOP, PostGIS spatial columns).

### Scientific Claim Verification Scale (Shared Register)
- **`VERIFIED`:** Direct, unambiguous supporting evidence exists in repository source code, tests, or audited empirical records.
- **`PARTIALLY VERIFIED`:** Real supporting evidence exists, but the claim requires explicit scope qualification (e.g., loopback-only, single-day, descriptive, offline, or provisional).
- **`UNSUPPORTED`:** No adequate evidence exists in the repository (or evidence refutes the claim).
- **`REQUIRES AUTHOR CONFIRMATION`:** Implemented artefact exists, but original engineering rationale or historical context is undocumented in the repository.
- **`NOT APPLICABLE`:** Claim is out of scope or forbidden by governance boundaries (e.g., operational approval, commercial deployment) and must not appear in either manuscript.
