# NLGCP Dual-Publication Research Evidence & Manuscript Planning Suite

**Project:** Nigeria Localised GNSS Correction Platform (NLGCP)  
**Audit Date:** 2026-12-08  
**Scope:** Strictly read-only, evidence-driven research foundation for **two independent academic publications** — zero source code modified, zero historical reports or datasets altered, zero commits or pushes performed.

---

## Executive Audit Summary

| # | Audit Dimension | Verified Value / Assessment |
|---:|---|---|
| **1** | **Current Repository Commit & Branch** | Branch: `phase14/multignss-realtime-ntrip-validation` · `HEAD`: `a7330a2f3fda82c4bc15002a9380f3b9b89d974f` *(all 6 protected historical branches & 4 `refs/backups/pre-phase14/*` refs verified untouched; `${NLGCP_DATA_ROOT}` unmounted in current sandbox)* |
| **2** | **Codebase & Documentation Examined** | **`461`** total code files inventoried (`356` non-test source files + `105` test files across Python, TypeScript/React, Go, C/C++, SQL, CSS), **`195`** documentation files (`docs/`), and **`52`** machine-readable archive files (`research/archive/`) |
| **3** | **Experiment Records Examined** | **`30`** discrete experimental/validation records (**`17`** B-00 registered `NLGCP-EXP-2026-001`–`017` + **`13`** post-B-00 milestones through Phase 14D & Phase 14E closure audits), spanning `>170` full-24h `RTKLIB` runs + `72` `PRIDE PPP-AR` runs |
| **4** | **Datasets Identified** | **`21`** B-00 registered datasets (`NLGCP-DATA-2011-001..006`, `2024-001..011`, `2026-001..004`: `18` available/verified + `3` unavailable at B-00 freeze, with 2011 SP3/CLK & 2024 DOY 026 DCB/IONEX later acquired in B-04/B-05 while live CORS `2026-004` remains `BLOCKED`), plus **`13`** `PRIDE PPP-AR`-verified Nigerian station coordinate truth records (`9` 2011 + `4` 2024) |
| **5** | **Verified Claims (`VERIFIED`)** | **`18`** *(of `40` audited claims in [shared_claim_verification_register.md](shared/shared_claim_verification_register.md))* |
| **6** | **Partially Verified Claims (`PARTIALLY VERIFIED`)** | **`10`** *(require explicit loopback, single-day, offline, descriptive, or provisional scope qualification)* |
| **7** | **Unsupported Claims (`UNSUPPORTED`)** | **`5`** *(C++ live NRTK/FKP/MAC; non-loopback security readiness; universal multi-GNSS/BeiDou gains; low-latency WAN NTRIP; empirical ROTI/PDOP guard triggers)* |
| **8** | **Claims Requiring Author Confirmation** | **`4`** *(covering `8` undocumented/divergent engineering rationales `CONF-01`–`CONF-08` in [engineering_decisions.md](publication-01-architecture/engineering_decisions.md))* |
| — | **Not Applicable / Forbidden Claims** | **`3`** *(`OPERATIONAL_APPROVED` readiness; Phase 14F execution; live CP-01 customer portal auth/billing)* |
| **9** | **Strongest Contributions — Publication 1** | (a) Four-plane, fail-closed, control/data-separated GNSS platform architecture (`ADR-001`–`ADR-012`) enforced end-to-end across code, REST APIs, Mission Control 2.0, and PostgreSQL `CHECK` constraints (`operational_approved = false`); (b) localised regional service-cell & pilot-derived adaptability for sparse equatorial CORS (`ADR-008`); (c) non-destructive integration of unmodified pinned scientific tools (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`); (d) cryptographic B-00 reproducibility archive (`6` JSON schemas, `nlgcp archive verify`). |
| **10** | **Strongest Contributions — Publication 2** | (a) Millimetre-level Direct-vs-RTCM `1005+1074` positioning parity (`0.57–2.52 mm` sta / `1.52–5.31 mm` kin under `est-stec`) paired with the forensic bit-level `G04` `abs(ΔGF) ≈ 0.050 m` MSM4 quantization proof; (b) `56`-run multi-GNSS empirical trade-off characterization (`2011 G+R` `-56.5%` kin 3D & `61.9%` FIX; `2024 ABFC 487.6 km` `G+E`/`G+R+E` `-77.3%` to `-83.0%` kin H vs. full-vector LAMBDA FIX drop without PAR) + upstream `RTKLIB rinex.c:730` overflow discovery; (c) zero-escape blind `FalseFixGuard` across `24,750` FIX epochs & reconciled `184/184` false-fix rejections; (d) 4-decoder RTCM audit + `583/583` zero N1 triangle closures & first authentic cm Fixed-VRS FIX (`2.31–4.68 cm` H). |
| **11** | **Major Evidence Gaps** | (1) Single-day macro sample (`n = 1` day/pair, `2` dates) & zero inferential statistics in Phase 14D/14E (`219/220` 2024 days lack PRIDE truth); (2) zero `<50 km` native RINEX 3.04 or `1 Hz` Nigerian datasets; (3) `0%` BeiDou observations (`1124` declared only) & `1230` omitted on RINEX 2.11; (4) `127.0.0.1` loopback-only NTRIP (`WAN latency/loss = NOT MEASURED`), `BLOCKED_EXTERNAL_ACCESS` (zero live CORS), and `BLOCKED_HARDWARE_ACCESS` (zero physical rovers / ISO 17123-8 field tests); (5) `0` empirical ROTI/PDOP guard triggers; (6) `25/56` Phase 14E `wall_s = 0.0` timing gap, `CEP`/`p99`/Phase 14D-E `TTFF` `NOT MEASURED`, and `SEC-01`–`SEC-13` formally `OPEN`. |
| **12** | **Which Publication Is Stronger Today & Recommended Writing Order** | **Publication 1 (Architecture & Development) has the stronger immediate evidence foundation** — its architectural, ADR, code, schema, security-audit, and reproducibility evidence is already ~90% complete inside the repository (needing only author confirmation of `CONF-01`–`CONF-08` and systematic literature verification). **Recommended Order:** Write & submit **Publication 1 first**, while executing **Phase 14F Track A + multi-season 2024 `PRIDE PPP-AR` expansion** to give **Publication 2** inferential multi-day statistical power (`STAT-01`–`STAT-08`), `<50 km` baselines, and PAR comparisons before journal submission. |
| **13** | **Outstanding Work Required Before Journal Submission** | **For Publication 1:** (1) Resolve `CONF-01`–`CONF-08` with authors; (2) verify `23` incomplete bibliographic entries (`RVREF-01`–`23`) and add developing-region CORS/NRTK literature (Priority Areas 6 & 12); (3) produce publication-grade vector figures (`Fig. 1`–`4`). **For Publication 2:** (1) Mount `${NLGCP_DATA_ROOT}` to transcribe full 64-hex `phase14e_validation_summary.json` digest & per-run Direct FIX / fresh `wall_s` values; (2) authorize & run **Phase 14F Track A** (`ADR-013` parallel modern RTKLIB w/ PAR & `MAXPRNGAL>=36`, fixes `F1`–`F5`, cold-start `wall_s`, `CEP`/`p99`/`TTFF`, and empirical ROTI/PDOP trigger test `RQ-A3`); (3) acquire `<50 km` RINEX 3.04 dataset (Gate 2) and expand 2024 `PRIDE PPP-AR` truth to `M >= 12–16` days (`EXP-16.2-01`) for Phase 15 `STAT-01`–`STAT-08` inference; (4) verify `RVREF` references & add PAR/multi-GNSS/IFB literature. *(Note: Phase 15 security remediation `SEC-01`–`SEC-13` & Phase 16 physical rover/live CORS fieldwork remain strictly required before any live/field paper or operational claim.)* |

---

## Governance Invariants Enforced Throughout This Suite

- **Phase 14E Closure Decision:** `CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS` (original `d1eef15` report and `440c40afae9f…` empirical JSON preserved unmodified; `184/184` vs `174/174` reconciled transparently).
- **Phase 14F Status:** `PLANNED / NOT STARTED` (Track A `READY WITH CONDITIONS`; Track B `BLOCKED`).
- **Operational Approval:** `OPERATIONAL_APPROVED = FORBIDDEN`; `127.0.0.1` loopback-only; `BLOCKED_EXTERNAL_ACCESS`; `BLOCKED_HARDWARE_ACCESS`.

---

## Directory Structure & Navigation

### Shared Evidence & Governance (`shared/`)
- [research_context.md](shared/research_context.md) — Nigerian GNSS problem context, programme evolution, and governance boundaries.
- [repository_and_environment_inventory.md](shared/repository_and_environment_inventory.md) — Exact Git branch/HEAD, protected refs, code counts, unmounted external vault status, and pinned binary SHA-256s.
- [technical_terminology.md](shared/technical_terminology.md) — Standardized GNSS quality, method, RTCM/NTRIP, implementation, and claim-verification taxonomies.
- [verified_references.md](shared/verified_references.md) — `23` references with complete verified bibliographic/URL metadata in the repository (`VREF-01`–`23`).
- [references_requiring_verification.md](shared/references_requiring_verification.md) — `23` incomplete/unverified repository citations (`RVREF-01`–`23`) + `12` priority missing literature areas.
- [publication_boundaries.md](shared/publication_boundaries.md) — Anti-overlap ownership matrix ensuring Publication 1 and Publication 2 remain distinct and independently publishable.
- [shared_claim_verification_register.md](shared/shared_claim_verification_register.md) — Master `40`-claim audit register (`18` VERIFIED, `10` PARTIALLY VERIFIED, `5` UNSUPPORTED, `4` REQUIRES AUTHOR CONFIRMATION, `3` NOT APPLICABLE).

### Publication 1: Architecture & Development (`publication-01-architecture/`)
- [research_evidence_report.md](publication-01-architecture/research_evidence_report.md) — Evidence synthesis across all `16` Publication 1 investigation themes.
- [architecture_inventory.md](publication-01-architecture/architecture_inventory.md) — Exact component, tech-stack, database (`12` domain tables, `13` SQL `CHECK`s, `0` PostGIS spatial cols), API (`15` GET routes), frontend, GNSS engine, and security inventory.
- [implementation_status_matrix.md](publication-01-architecture/implementation_status_matrix.md) — Complete 6-tier status matrix (`Fully implemented` through `Not implemented`).
- [engineering_decisions.md](publication-01-architecture/engineering_decisions.md) — `ADR-001`–`ADR-012`, `5` post-baseline decisions, planned `ADR-013`, and `8` undocumented choices flagged `REQUIRES AUTHOR CONFIRMATION` (`CONF-01`–`08`).
- [proposed_contributions.md](publication-01-architecture/proposed_contributions.md) — Defensible architectural, engineering, GNSS integration, local adaptability, and reproducibility contributions.
- [manuscript_outline.md](publication-01-architecture/manuscript_outline.md) — Detailed 9-section academic outline with RQs, evidence mapping, limitations, and references.
- [evidence_register.md](publication-01-architecture/evidence_register.md) — Publication 1 synchronized `21`-claim traceability register.
- [figures_and_tables_plan.md](publication-01-architecture/figures_and_tables_plan.md) — Blueprints for `4` figures (incl. System Architecture & Processing Pipeline) and `6` tables.

### Publication 2: Experimental Evaluation (`publication-02-experimental/`)
- [research_evidence_report.md](publication-02-experimental/research_evidence_report.md) — Synthesis of all experimental findings + complete Phase 14E Scientific Audit.
- [dataset_inventory.md](publication-02-experimental/dataset_inventory.md) — All `21` B-00 datasets, verified 2011/2024 station truth catalogues, and exact baseline distances.
- [experiment_inventory.md](publication-02-experimental/experiment_inventory.md) — All `17` B-00 registered experiments + `13` post-B-00 milestones through Phase 14E.
- [multignss_results.md](publication-02-experimental/multignss_results.md) — Complete Phase 14E `56`-run breakdown (`G`, `G+R`, `G+E`, `G+R+E`, BeiDou absence), `184/184` vs `174/174`, `25/56` `wall_s=0.0`, and ROTI/DOP audit.
- [rtcm_validation.md](publication-02-experimental/rtcm_validation.md) — Complete `12`-message RTCM matrix (`1005`–`4095`, `1124` declared-only), 4-decoder audit, and Phase 14D `G04` forensic quantization analysis.
- [ntrip_validation.md](publication-02-experimental/ntrip_validation.md) — `LocalNtripCaster`/`Client` audit and explicit 6-level validation ladder (Levels 1–4 verified loopback; Levels 5–6 unperformed/blocked).
- [software_rover_validation.md](publication-02-experimental/software_rover_validation.md) — Audit of Path A (`convbin -> rnx2rtkp`), Path B (`str2str`), Path C (`rtkrcv` & `adjweek()`), and physical rover `BLOCKED_HARDWARE_ACCESS` boundary.
- [accuracy_and_latency_assessment.md](publication-02-experimental/accuracy_and_latency_assessment.md) — Traceable audit of all positioning, FIX, TTFF, latency, compute, and continuity metrics with explicit `NOT MEASURED` declarations.
- [statistical_assessment.md](publication-02-experimental/statistical_assessment.md) — Inferential (block-bootstrap CIs) vs. descriptive (`n=1` Phase 14D/14E) assessment, reproducibility audit, and Phase 15 SAP `STAT-01`–`STAT-08` roadmap.
- [proposed_contributions.md](publication-02-experimental/proposed_contributions.md) — Defensible experimental, multi-GNSS, RTCM/NTRIP, software-rover, and quantitative performance contributions.
- [manuscript_outline.md](publication-02-experimental/manuscript_outline.md) — Detailed 9-section academic outline with RQs, evidence mapping, limitations, and references.
- [evidence_register.md](publication-02-experimental/evidence_register.md) — Publication 2 synchronized `28`-claim traceability register.
- [figures_and_tables_plan.md](publication-02-experimental/figures_and_tables_plan.md) — Blueprints for `6` figures and `6` tables with explicit `[VALUE REQUIRED]` / `NOT MEASURED` placeholders.
