# Shared Terminology, Style, and Notation Guide (Publications 1 and 2)

This document standardises prose spelling, abbreviations, mathematical notation, implementation-status labels, and governance vocabulary across **Publication 1** (*Design and Development of a Locally Adaptable GNSS Correction Platform for Network RTK Services in Nigeria*) and **Publication 2** (*Experimental Evaluation of Multi-GNSS Correction Processing and RTCM-Based Positioning Workflows for a Nigerian GNSS Correction Platform*). It complements the domain-specific GNSS evidence taxonomy in [technical_terminology.md](technical_terminology.md).

---

## 1. Editorial and Language Conventions

| Rule | Standard Adopted Across Both Manuscripts | Disallowed Variants |
|---|---|---|
| English dialect | **British English** throughout prose (`localised`, `modelling`, `parameterisation`, `quantisation`, `artefact`, `catalogue`, `centimetre`, `millimetre`, `kilometre`, `behaviour`, `normalised`, `characterised`, `realised`, `synchronised`, `programme`). | American English in prose (`localized`, `modeling`, `quantization`, `artifact`, `catalog`, `centimeter`, `behavior`). Exact code/repository identifiers inside backticks (e.g., `artifacts_registry.json`, `atmospheric_spatial_model`) and verbatim published citation titles retain their original spelling. |
| Punctuation | Commas, colons, semicolons, parentheses, and hyphens only. | **Zero em dashes** (`U+2014`) in prose, headings, captions, tables, or companion files. |
| Units and numbers | SI units with space before unit (`105.6 km`, `0.558 mm`, `30 s`, `15 deg`); thousands comma for integers `>= 1,000` (`2,880 epochs`, `24,750` epochs); explicit signs for deltas (`+61.9%`, `-56.5%`). | Unspaced units in prose (`105.6km`) or ambiguous percentages without stating the denominator. |
| Unverified values and gaps | Explicit tags: `[EVIDENCE REQUIRED: ...]`, `[AUTHOR CONFIRMATION REQUIRED: ...]`, `[VALUE REQUIRED]`, `[VERIFICATION REQUIRED: ...]`. | Silent estimation, interpolation, or unverified DOI insertion. |
| Platform naming | First mention: **Nigeria Localised GNSS Correction Platform (NLGCP)**; thereafter: `NLGCP`. | Informal nicknames or implying commercial/operational deployment. |

---

## 2. Standardised GNSS and Platform Abbreviations

| Abbreviation | Full Expansion (Define at First Use in Each Manuscript) | Usage Notes |
|---|---|---|
| ADR | Architecture Decision Record | Cite explicitly as `ADR-001` through `ADR-012` (`ADR-013` is planned only). |
| AFREF | African Geodetic Reference Frame | Geodetic context for NIGNET. |
| API | Application Programming Interface | FastAPI read-only control plane (`apps/api`). |
| ARP | Antenna Reference Point | Carried by RTCM `1005`/`1006` (`0.1 mm` resolution). |
| BDS | BeiDou Navigation Satellite System | Constellation letter `C`; `0%` observed in Nigerian archives; RTCM `1124` `DECLARED` only. |
| BKG | Federal Agency for Cartography and Geodesy (Bundesamt für Kartographie und Geodäsie) | Authoritative NTRIP/RTCM reference body. |
| CEP | Circular Error Probable | Explicitly `NOT MEASURED` in current NLGCP records. |
| CNR | Carrier-to-Noise Density Ratio | Encoded in RTCM MSM4 `DF403` (`1 dB-Hz` quantisation). |
| CORS | Continuously Operating Reference Station | Distinguish archived offline CORS data from live external CORS (`BLOCKED_EXTERNAL_ACCESS`). |
| CRC-24Q | 24-bit Qualcomm Cyclic Redundancy Check | Framing integrity polynomial for RTCM 3 messages. |
| DCB | Differential Code Bias | Avoided in `fixed_vrs.py` via code-free carrier-phase ionospheric decomposition. |
| DGPS | Differential Global Positioning System | Code-only differential mode (`Q=4`); never conflate with RTK. |
| DOY | Day of Year | E.g., `2011 DOY 339`, `2024 DOY 026`. |
| ECEF | Earth-Centred Earth-Fixed | Cartesian geodetic coordinate frame `(X, Y, Z)` in metres. |
| EIA | Equatorial Ionisation Anomaly | Primary ionospheric disturbance driver across Nigeria (`4.8 deg N` to `12.5 deg N`). |
| ENU | East-North-Up | Local topocentric frame used for horizontal (`e, n`) and vertical (`u`) errors. |
| FCN | Frequency Channel Number | GLONASS FDMA channel (`-7..+6`, `DF104`), supplied via RTCM `1020`. |
| FDMA | Frequency Division Multiple Access | Legacy GLONASS L1/L2 signal multiplexing requiring FCN and IFB (`1230`) handling. |
| FKP | Flächenkorrekturparameter | Area Correction Parameters (`RTCM 1034/1035`); **Conceptual / Not implemented** in NLGCP. |
| GGA | NMEA-0183 Global Positioning System Fix Data sentence | Used for epoch-0 autonomous VRS rover approximate position (`Q=5` SPP, zero truth leakage). |
| GIM | Global Ionosphere Map | Distributed in IONEX format (Schaer et al., 1998). |
| GNSS | Global Navigation Satellite System(s) | Use singular/plural consistently with grammar. |
| IAR | Integer Ambiguity Resolution | Network IAR (`network_iar.py`) vs. single-baseline LAMBDA IAR. |
| IFB | Inter-Frequency Bias | GLONASS code-phase bias (`RTCM 1230`; omitted on RINEX 2.11). |
| IGS | International GNSS Service | Source of `IGS05`/`IGS08`/`IGS20` reference frames and precision products. |
| IONEX | IONosphere Map EXchange format | Standard grid format for TEC maps. |
| LAMBDA | Least-squares Ambiguity Decorrelation Adjustment | Integer ambiguity search algorithm implemented in RTKLIB (Teunissen, 1995). |
| MAC | Master-Auxiliary Concept | `RTCM 1014`–`1017`; **Conceptual / Not implemented** in NLGCP. |
| MSM4 | Multiple Signal Message Type 4 | RTCM 3.2 compact observation messages (`1074` GPS, `1084` GLONASS, `1094` Galileo, `1124` BeiDou). |
| NIGNET | Nigerian Permanent GNSS Network | OSGoF national geodetic CORS backbone. |
| NRTK | Network Real-Time Kinematic | Multi-station differential carrier-phase positioning. |
| NTRIP | Networked Transport of RTCM via Internet Protocol | RTCM Standard `10410.1` (`v2.0`/`v1.0`). |
| OSGoF | Office of the Surveyor General of the Federation | Custodian of NIGNET. |
| PAR | Partial Ambiguity Resolution | Subset ambiguity resolution; **absent** in pinned `RTKLIB v2.4.2-p13`. |
| PDOP | Position Dilution of Precision | Computed above `15 deg` elevation mask (`monitoring_metrics.py`). |
| PPP-AR | Precise Point Positioning with Ambiguity Resolution | Independent truth engine (`PRIDE PPP-AR 3.2.8`, `ADR-003`). |
| RINEX | Receiver Independent Exchange Format | Observation (`2.11` / `3.02`) and navigation formats. |
| RMS / RMSE | Root-Mean-Square / Root-Mean-Square Error | Always specify horizontal (`2D`), vertical (`V`), or `3D`, and exact epoch count `N`. |
| ROTI | Rate of TEC Index | `5 min` (`300 s`) rolling std of `30 s` ROT (`TECU/min`; Pi et al., 1997). |
| RTCM | Radio Technical Commission for Maritime Services | RTCM Standard `10403.3` (Version 3.2/3.3). |
| RTK | Real-Time Kinematic | Carrier-phase differential positioning with integer ambiguity resolution. |
| SPP | Single-Point Positioning | Code-only standalone positioning (`Q=5`). |
| STEC | Slant Total Electron Content | Estimated per satellite in RTKLIB `est-stec` mode. |
| TEC / TECU | Total Electron Content / TEC Unit | `1 TECU = 10^16 electrons/m^2`. |
| TTFF | Time to First Fix | Reported only where explicitly measured (e.g., Fixed-VRS); `NOT MEASURED` in Phases 14D/14E. |
| VRS | Virtual Reference Station | Distinguish `VRS_GEOMETRY_ONLY` (blocked), `ANCHOR_RELATIVE_FLOAT` (experimental), and `nlgcp-fixed-vrs-v1.0` (experimental, blocked operationally). |
| WAN | Wide-Area Network | External internet transport; latency and packet loss are `NOT MEASURED`. |
| ZTD / ZWD | Zenith Total Delay / Zenith Wet Delay | Tropospheric delay parameters estimated in `est-ztd` and 2-ZWD Network IAR. |

---

## 3. Standardised Mathematical Symbols

| Symbol | Meaning | Units |
|---|---|---|
| $\mathbf{x}_i, \mathbf{x}_{\text{true}}$ | Solved and independent PRIDE PPP-AR ECEF station coordinates | $\text{m}$ |
| $(e_i, n_i, u_i)$ | Local East, North, Up positioning error vector at epoch $i$ | $\text{m}$ |
| $\text{RMS}_H, \text{RMS}_V, \text{RMS}_{3D}$ | Horizontal (2D), vertical, and 3D root-mean-square positioning error | $\text{m}$ or $\text{cm}$ |
| $N_{\text{exp}}, N_{\text{guard\_FIX}}$ | Expected full-day epochs (`2,880` at `30 s`) and blind-guard-accepted FIX epochs | count |
| $A_{\text{FIX}}$ | Guard-accepted FIX availability, $(N_{\text{guard\_FIX}} / N_{\text{exp}}) \times 100\%$ | $\%$ |
| $\Phi_{\text{GF}}$ | Dual-frequency geometry-free carrier-phase combination ($\lambda_1 L_1 - \lambda_2 L_2$) | $\text{m}$ |
| $\lambda_k$ | GLONASS FDMA carrier wavelength for channel $k \in [-7, +6]$ | $\text{m}$ |
| $N_{AB} + N_{BC} - N_{AC} = 0$ | Narrow-lane integer ambiguity triangle closure condition | cycles |
| $\mathbf{Q} = (\mathbf{H}^T \mathbf{H})^{-1}$ | Cofactor matrix of geometry design matrix $\mathbf{H}$ | dimensionless |
| $\Delta \text{RMS}_H$ | Matched-epoch horizontal RMS difference between Direct RINEX and RTCM-mediated runs | $\text{mm}$ or $\text{m}$ |

---

## 4. Non-Negotiable Governance Vocabulary Across Both Publications

Both manuscripts MUST preserve the exact status tokens below without softening or paraphrasing into operational claims:

1. **`OPERATIONAL_APPROVED = FORBIDDEN`** (enforced in PostgreSQL schema CHECK constraints and governance documentation).
2. **Phase 14E:** `CLOSED (ACCEPTED WITH DOCUMENTED LIMITATIONS)`.
3. **Phase 14F:** `PLANNED / NOT STARTED`.
4. **Live Nigerian CORS access:** `BLOCKED_EXTERNAL_ACCESS`.
5. **Physical rover hardware validation:** `BLOCKED_HARDWARE_ACCESS`.
6. **WAN latency, packet loss, jitter, CEP, p99 latency, and Phase 14D/14E TTFF:** `NOT MEASURED`.
7. **BeiDou (`C`) RTCM `1124`:** `DECLARED` only (`0%` observed in Nigerian archives; encoder fails closed).
8. **Operational VRS (`BEST = ZERO`) and atmospheric spatial models:** `FAIL-CLOSED / BLOCKED` for operational promotion.
9. **Security posture:** `SEC-01` through `SEC-13` formally `OPEN` for non-loopback deployment; `SEC-14` `VERIFIED` as a loopback laboratory control.

---

## 5. Publication Boundary Cross-Reference

All boundary assignments between Publication 1 (Architecture, Methodology, Implementation, Maturity) and Publication 2 (Empirical Multi-GNSS, RTCM, NTRIP, Software-Rover, Statistical Evaluation) follow [publication_boundaries.md](publication_boundaries.md). Neither manuscript duplicates the other's primary tables, figures, or research questions; cross-references are explicit and limited to minimal framing context.
