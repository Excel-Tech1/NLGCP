# Phase 15: Research Timeline and Resource Requirements

**Document ID:** `NLGCP-P15-TRR-007`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Date:** 2026-12-04  

> **Cost Honesty Rule:** No equipment, subscription, or fieldwork prices are fabricated. All unverifiable external hardware, CORS subscription, travel, and publication costs are explicitly marked **`Quotation required`**.

---

## 1. End-to-End Research Execution Timeline

The schedule separates **Plan A (Minimum Viable Research: Phases 15 → 16.1 → 16.2 → 17 → 18 Core)** from **Plan B (Extended Research adding Phase 16.3 Physical Field Validation)** so hardware lead times never stall core empirical progress.

```mermaid
flowchart LR
    P15["Phase 15\nResearch Design\n(2 weeks)\n[CURRENT]"] --> P161["Phase 16.1\nSoftware Eval\n(4–5 weeks)"]
    P161 --> P162["Phase 16.2\nArchived CORS Eval\n(5–6 weeks)"]
    P162 --> P17["Phase 17\nStatistical Analysis\n(3–4 weeks)"]
    P17 --> P18["Phase 18\nManuscripts & Submission\n(6–8 weeks)"]
    P161 -. "Parallel Prep (Plan B):\nCORS MoU, Hardware Loan,\nSEC-01..10 Hardening" .-> P163["Phase 16.3 (Plan B)\nPhysical Field Eval\n(6–8 weeks)"]
    P163 -. "Field Stats & PUB-4" .-> P18
```

### Detailed Stage-by-Stage Execution Matrix

| Stage | Tasks | Deliverables | Dependencies | Estimated Duration | Required Personnel | Technical Resources | Financial Requirements | Key Risks & Mitigations |
|---|---|---|---|---|---|---|---|---|
| **1. Phase 15 — Research Design** | Repo/closure audit; central problem & framework; Phase 16.1–16.3 protocol; SAP; DMP; validity; publication & resource plans; supervisor review | 9 Phase 15 docs + geodesy presentation deck (`docs/research/phase15-empirical-research-design/`) | Committed Phase 14D closure audit (`27fb3b7`) | **2 weeks** *(documentation complete pending supervisor sign-off)* | Lead researcher + Research supervisor (review) | Existing workstation + Git repo | `$0` (existing institutional resources) | Scope creep into implementation -> strictly deferred until supervisor approval. |
| **2. Phase 16.1 — Software-Based Evaluation** | Freeze Phase 14E audit decision; execute `EXP-16.1-01..04, 08, 09`; build deterministic loopback impairment proxy for `EXP-16.1-06/07`; execute `EXP-16.1-05, 10` if Phase 14E closed; run archive hash checks | Versioned run bundles under `${NLGCP_DATA_ROOT}/processed/phase16/phase16_1_software/`; Phase 16.1 empirical report | Supervisor approval of Phase 15; Phase 14E commit/audit (for `16.1-05, 10` only) | **4–5 weeks** | Lead researcher; optional software/GNSS peer reviewer | Existing Linux workstation, `.venv`, pinned `RTKLIB v2.4.2-p13`, `ESA gLAB v6.0.0`, `${NLGCP_DATA_ROOT}` | `$0` (all open-source/local tools already installed) | Dirty working tree (`phase14e` draft) causing provenance ambiguity -> commit/audit or isolate clean Phase 16 branch before running. |
| **3. Phase 16.2 — Archived CORS & Rover Evaluation** | Select `12–16` seasonal 2024 NIGNET days already on disk; acquire `WUM/IGS` precise products & public IGS `<30 km` / `1 Hz` archives; run `PRIDE PPP-AR 3.2.8` truth verification; execute `EXP-16.2-01..05`; verify manifests | Verified multi-season `IGS20` truth catalogue; Phase 16.2 artifact bundles; updated B-00 archive registry | Completion of `EXP-16.1-01..03`; internet access to free IGS/BKG/CDDIS/WUM product servers | **5–6 weeks** | Lead researcher + Geodesy advisor (frame/PPP check) | Existing workstation + `PRIDE PPP-AR 3.2.8` + `~30–50 GB` free disk space + external backup SSD | `$0` for public IGS/BKG/WUM archives; external backup SSD (`Quotation required` if not already owned) | CDDIS authentication/rate limits (mitigate via BKG/IGN/WUM mirrors); low multi-station overlap on some 2024 days (mitigate via pre-audit of `198` `≥4`-station days already on disk). |
| **4. Phase 16.3 — Physical CORS & Rover Field Evaluation *(Plan B — Proposed)*** | Secure OSGoF/SOGPOS CORS authorization; remediate `SEC-01..10` & pass superseding ADR; procure/borrow RTK rover kit; obtain ethics/site permits; execute `EXP-16.3-01..04` (HIL + ISO 17123-8 static + cellular drop + kinematic) | Raw field RINEX/NMEA/RTCM logs; 24h `PRIDE PPP-AR` monument truth; Phase 16.3 field validation report | Hardware availability; written CORS access; security hardening (`SEC-01..10`); fieldwork permits | **6–8 weeks** *(excluding external procurement/MoU lead time of 1–4 months)* | Lead researcher + Field survey assistant (2-person safety buddy) + Institutional CORS liaison | Geodetic RTK rover + calibrated antenna/tripod/pole; dual-SIM 4G modem; hardened VPS/server for non-loopback caster | Rover purchase/rental, commercial CORS subscription, SIM data, travel/logistics, VPS hosting: **`Quotation required`** | Equipment/MoU delays -> explicitly decoupled so Plan A (`PUB-1`, `PUB-2`) completes regardless; weather/scintillation -> schedule multi-session windows. |
| **5. Phase 17 — Statistical Analysis** | Run independent raw `.pos` recalculation; compute ACF/$N_{\text{eff}}$, MBB 95% CIs, Wilcoxon/Holm-Bonferroni, `FalseFixGuard` arc-level bounds, Jonckheere-Terpstra, Kaplan-Meier; generate vector figures & Markdown/LaTeX tables | `statistical_diagnostics.json`, `statistical_results.json`, script-generated publication figures/tables, Phase 17 analysis report | Completed Phase 16.1 & 16.2 bundles (Phase 16.3 analyzed independently when ready) | **3–4 weeks** | Lead researcher + Statistical reviewer / supervisor | Existing Python scientific stack (`numpy`, `scipy`, `statsmodels`, `matplotlib`) | `$0` | Over-claiming on autocorrelated epochs -> enforced by pre-registered SAP (`STAT-02..05`) and independent recalculation script. |
| **6. Phase 18 — Manuscript Development & Submission** | Draft `PUB-1` (started in parallel with 16.1) and `PUB-2` (flagship); evaluate go/no-go gate for `PUB-3`; deposit reproducibility bundle on Zenodo/OSF; supervisor review; journal submission & peer-review revisions | Submitted manuscripts (`PUB-1`, `PUB-2`, optional `PUB-3`/`PUB-4`), persistent DOI reproducibility deposit, thesis chapters | Completed Phase 17 figures/tables + supervisor sign-off | **6–8 weeks** *(per primary manuscript to submission; peer review 3–9 months external)* | Lead researcher + Supervisor / co-authors | LaTeX / Markdown tooling, reference manager, Zenodo/OSF (free) | Subscription journals: `$0` (green OA); Gold Open Access APCs if selected: **`Quotation required`** | Journal desk rejection for narrow scope -> mitigated by multi-season 2024 expansion + IGS `<30 km` control + rigorous reproducibility package. |

---

## 2. Dual Resource Plans: Plan A (Minimum Viable Research) vs. Plan B (Extended Research)

### 2.1 Plan A — Minimum Viable Research (Zero Physical Hardware Required)

**Scope:** Executes **Phase 15 → Phase 16.1 → Phase 16.2 (`EXP-16.2-01..04`) → Phase 17 → Phase 18 (`PUB-1` + `PUB-2`, and `PUB-3` if Phase 14E is closed)**.  
**Strategic Value:** Delivers a complete, publishable, academically defensible empirical research programme using resources **almost entirely already in hand**, with zero dependency on physical rover procurement or commercial CORS contracts.

| Resource Category | Item | Current Availability | Source / Support Required | Estimated Cost |
|---|---|---|---|---|
| **Compute & Software** | Existing Linux workstation, Python `.venv`, NLGCP codebase, pinned `RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`, Docker Compose | **Already available** | Local workspace | `$0` |
| **Archived Nigerian GNSS Data** | `NIGNET2011.zip` (`5.82 GiB`, `3,018` files) & `2024` NIGNET archive (`1,290` station-days, `220` BRDC navs) under `${NLGCP_DATA_ROOT}` | **Already available** | Local external vault | `$0` |
| **External Public IGS/WUM Data** | 2024 `WUM/IGS` precise `SP3/CLK/BIA/ERP` (for 12–16 seasonal PPP-AR days) + public IGS West African / `<30 km` / `1 Hz` RINEX + SINEX | **Publicly accessible** (free registration) | Internet connection + free CDDIS/BKG/IGN/WUM access | `$0` |
| **Backup Storage** | Encrypted external SSD (`≥1 TB`) for 3-2-1 backup + institutional cloud archive | **Check local inventory** | Self or host university IT | `Quotation required` (if not owned) |
| **Publication / Archival** | Zenodo/OSF reproducibility deposit + subscription-model peer-reviewed journals (or institutional OA waiver) | **Available** | University library / Zenodo | `$0` (subscription/waiver) or `Quotation required` (Gold OA APC) |

### 2.2 Plan B — Extended Research (Adds Phase 16.3 Physical Field Validation & Additional Nigerian Archives)

**Scope:** Includes **all of Plan A** PLUS **Phase 16.3 (`EXP-16.3-01..04`)**, additional regional Nigerian CORS archives, security hardening for non-loopback operation (`SEC-01`–`SEC-10`), and **`PUB-4`**.

| Resource Category | Item | Current Availability | Source / Support Required | Estimated Cost |
|---|---|---|---|---|
| **Physical GNSS Rover Kit** | Dual/multi-frequency RTK-capable receiver (e.g., u-blox ZED-F9P evaluation kit / Septentrio Mosaic-X5 / commercial survey rover), calibrated geodetic antenna, tripod, tribrach, `2.000 m` pole, batteries | **Not available (`BLOCKED_HARDWARE_ACCESS`)** | University surveying department equipment loan OR research grant purchase/rental | **`Quotation required`** |
| **Authorized Live Nigerian CORS** | Active institutional NTRIP credentials (`NIGNET_OSGOF` / university CORS) OR commercial subscription (`SOGPOS_SACREDION` / `CORSLOCATE_NG`) | **Not available (`BLOCKED_EXTERNAL_ACCESS`)** | Formal MoU via university/supervisor OR paid subscription | **`Quotation required`** |
| **Additional Nigerian Regional Datasets** | Newer 2025–2026 denser Nigerian CORS RINEX (`20–80 km` spacing) + archived dynamic rover tracks | **Not available** | Institutional data-sharing agreement with OSGoF / partner Nigerian universities | `$0` (academic MoU) or **`Quotation required`** |
| **Controlled-Network Infrastructure** | Cloud VPS with static IP, TLS certificate (Let's Encrypt), hardened NLGCP caster (`SEC-01`–`SEC-10` remediated), dual-SIM Nigerian 4G/3G field modem + mobile data plans | **Not deployed** (loopback only) | Cloud provider + Nigerian telecom SIMs + engineering hardening sprint | **`Quotation required`** |
| **Fieldwork & Survey Logistics** | Site access permits, OSGoF control monument descriptions, transport to ≥3 staggered baseline sites, safety gear (hi-vis vests), field assistant stipend | **Not secured** | University research grant + OSGoF / state survey authorization | **`Quotation required`** |

---

## 3. Summary Resource Readiness Split

- **Already Available Now (Zero External Blocker):** Complete NLGCP software stack (`27fb3b7`), pinned `RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`, B-00 `nlgcp archive` provenance CLI, `2011` NIGNET archive (`3,018` files), `2024` NIGNET archive (`1,290` station-days + `220` BRDC navs), and Python statistical stack.
- **Requires Institutional / Supervisor Support (Plan B):** Official introduction letters to OSGoF (NIGNET live/archived access & control monuments), university surveying department hardware loan (or grant funding for RTK rover kit + commercial CORS subscription), institutional ethics exemption letter for fieldwork, and OA publication fee support if Gold Open Access is chosen.
