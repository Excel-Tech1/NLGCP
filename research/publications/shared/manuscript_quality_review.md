# Dual Manuscript Quality Review and Verification Report

**Review Date:** 8 December 2026  
**Repository Baseline:** Branch `phase14/multignss-realtime-ntrip-validation`, Commit `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`  
**Scope:** End-to-end technical, experimental, academic, and document quality assurance for **Publication 1** (`publication-01-architecture/manuscript.md`, `manuscript.docx`) and **Publication 2** (`publication-02-experimental/manuscript.md`, `manuscript.docx`).

---

## 1. Executive QA Summary

| Quality Dimension | Publication 1 (Architecture) | Publication 2 (Experimental) | Overall Status |
|---|---|---|---|
| **Technical Review** | Pass (all 12 ADRs, 4 planes, exact module paths, stubs, and `SEC-01`–`SEC-14` verified) | Pass (exact RTKLIB/PRIDE/gLAB versions, RINEX 2.11 band-6/7/8 mitigation, RTCM bit quantisation verified) | **PASS** |
| **Experimental Review** | Pass (summary evidence strictly bounded; no duplicate experimental benchmarks) | Pass (56-run Phase 14E reconciliation, `184/184` vs `174/174`, `25/56` `wall_s=0.0`, `0` escapes, `n=1` day limits verified) | **PASS** |
| **Academic Review** | Pass (`9,449` words, `243`-word Abstract, `7` keywords, `28/28` refs matched, `0` fabricated DOIs, `0` em dashes, `0` US prose spellings) | Pass (`8,616` words, `251`-word Abstract, `7` keywords, `27/27` refs matched, `0` fabricated DOIs, `0` em dashes, `0` US prose spellings) | **PASS** |
| **Document Review (DOCX)** | Pass (`1,681,485` bytes, ZIP OK, Times New Roman 12 pt, double spacing, black `#000000`, `4/4` figures, `5` tables, `31` OMML equations) | Pass (`1,688,043` bytes, ZIP OK, Times New Roman 12 pt, double spacing, black `#000000`, `5/5` figures, `5` tables, `15` OMML equations) | **PASS** |
| **Publication Boundaries** | Pass (strictly architectural, methodological, engineering, and maturity focus) | Pass (strictly empirical multi-GNSS, RTCM, NTRIP, software-rover, and statistical focus) | **PASS** |
| **Governance & Integrity** | Pass (`OPERATIONAL_APPROVED = FORBIDDEN` preserved; `4` evidence, `9` author, `1` value placeholders explicit) | Pass (`Phase 14E CLOSED WITH LIMITATIONS`, `Phase 14F PLANNED`; `5` evidence, `1` author, `10` value placeholders explicit) | **PASS** |

**Readiness Verdict:** Both first-draft manuscripts and companion Word (`.docx`) files are **ready for internal author and academic supervisor review**. Neither manuscript is ready for external journal submission until the documented author queries (`author_queries.md`), bibliography DOI/metadata verifications (`[VERIFICATION REQUIRED]`), and high-priority evidence gaps (`remaining_evidence_gaps.md`) are resolved by the research team.

---

## 2. Technical Review

### 2.1 Publication 1 Technical Verification
- **Four-plane architecture & ADRs:** Accurately reflects `docs/technical-baseline/v1.0/` and `ADR-001` through `ADR-012`, explicitly noting that `ADR-013` (multi-GNSS/NTRIP formalisation) remains planned for Phase 14F.
- **Unmodified scientific engines:** Correctly states pinned `RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, and `ESA gLAB 6.0.0`, including the non-destructive staging workaround for `RTKLIB v2.4.2-p13` Galileo bands 6/7/8 (`obs->L[3]` overflow in `src/rinex.c:730`).
- **Implementation honesty:** Explicitly distinguishes implemented components from stubs and non-operational modules:
  - `services/nrtk-engine` and `services/station-monitor` accurately classified as **Not implemented (stubs)**.
  - `FKP` (`1034/1035`) and `MAC` (`1014`–`1017`) accurately classified as **Conceptual / Not implemented**.
  - Operational VRS (`VRS_GEOMETRY_ONLY`, `BEST = ZERO`) and atmospheric spatial models explicitly reported as **Fail-closed / Blocked for operational promotion**.
  - PostgreSQL/PostGIS (`0` PostGIS geometry/geography columns despite extension enablement), CSV-backed Station API, in-process `BoundedEventBus`, unused Redis service, and CP-01 static demo status are all disclosed verbatim.
  - Security posture accurately distinguishes `SEC-01`–`SEC-13` (`OPEN` for non-loopback exposure) from `SEC-14` (`VERIFIED` loopback lab control).
- **Equations & formal architecture notation:** Includes formal expressions for `RTK` double-differenced carrier phase, `GLONASS` FDMA wavelength dependence, `ROTI`, `PDOP`, `FalseFixGuard` availability, and narrow-lane triangle closure, rendered cleanly into native Word OMML (`31` `m:oMath` nodes).

### 2.2 Publication 2 Technical Verification
- **Dataset and reference-frame discipline:** Accurately separates 2011 (`IGS05`/`IGS08`, `9` stations, `DOY 339`) from 2024 (`IGS20`, `4` stations, `DOY 026`), reports the `6.44 mm` horizontal Abuja monument continuity (`OSGF -> ABFC00NGA`), and never pools incompatible reference frames without explicit qualification.
- **RTCM 3.2 bit-level accuracy:** Accurately documents `1005`/`1006` (`0.1 mm` ARP resolution), `1074`/`1084`/`1094` MSM4 (`DF400` `±8.934 mm` code half-LSB, `DF401` `±0.279 mm` carrier-phase half-LSB, `0.558 mm` LSB), `1020` GLONASS FCN injection, `1230` omission on RINEX 2.11, and `1124` BeiDou fail-closed `DECLARED`-only status.
- **Forensic traceability:** Accurately documents the Phase 14D `0.323 m` static `brdc+saas` divergence traced to six knife-edge cycle-slip crossings induced by `0.558 mm` MSM4 carrier-phase quantisation, contrasted against `0.57–2.52 mm` static and `1.52–5.31 mm` kinematic `est-stec` Direct-vs-RTCM parity.

---

## 3. Experimental Review

### 3.1 Verification of Quantitative Integrity (Publication 2)
- **Zero-discrepancy reconciliation:** All 56 Phase 14E `.pos` runs align with `phase14e_metric_reconciliation.md` (`0` positioning discrepancies).
- **`184/184` vs `174/174` false-fix reconciliation:** Explicitly explained (all `184` raw `Q=1` candidates across the `28` `brdc+saas` runs rejected by `FalseFixGuard`, comprising `174` RTCM-mediated and `10` direct-RINEX candidates; `0` escapes across `24,750` guard-accepted FIX epochs).
- **Computational timing provenance:** Explicitly discloses that `25/56` runs carry `wall_s = 0.0` due to manifest resume caching (`phase14e_validation.py:345-351`) and marks unmounted per-run timing summaries from `phase14e_validation_summary.json` (`440c40afae9f...`) as `[VALUE REQUIRED]` rather than fabricating statistics.
- **Negative and trade-off findings preserved:**
  - `487.6 km` accuracy-vs-FIX trade-off (`-77.3%` to `-83.0%` kinematic H RMS reduction and `-30.5%` to `-32.2%` PDOP reduction accompanied by full-vector LAMBDA FIX drop from `14.5%–22.2%` to `4.1%–6.5%` due to absent PAR in `RTKLIB v2.4.2-p13`).
  - `105.6 km` (`EKAK -> PHRI`) GLONASS static `est-stec` regression (`+43.1%` H RMS, `0.0232 m -> 0.0332 m`) and `487.6 km` Galileo Direct-vs-RTCM static divergence (`0.145 m` H / `0.219 m` 3D).
  - Companion monitoring findings `F1`–`F5`, including `0` empirical ROTI/PDOP guard triggers vs `6+6` synthetic validation tests.
- **Statistical honesty:** Explicitly differentiates paired moving-block bootstrap 95% CIs (`40`-epoch blocks, `500` iterations, `seed=20261125` in B-02/B-02 v2/Fixed-VRS; `400` iterations in B-05) from deterministic single-day (`n = 1` day) descriptive summaries in Phases 14D and 14E. Zero fabricated p-values or inferential claims on `n = 1` samples.
- **Unmounted vault transparency:** All values residing exclusively in unmounted `${NLGCP_DATA_ROOT}` files are explicitly flagged `[VALUE REQUIRED]` (`10` occurrences in Pub 2, `1` in Pub 1) and cross-listed in `author_queries.md` and `remaining_evidence_gaps.md`.

---

## 4. Academic Review

### 4.1 Programmatic Prose, Citation, and Terminology Audit
| Check | Publication 1 | Publication 2 | Result |
|---|---:|---:|---|
| Space-delimited total word count (`manuscript.md`) | `9,449` | `8,616` | Appropriate full-length journal first drafts |
| Regex `\w+` token count | `10,572` | `9,790` | Verified |
| Abstract word count (target ~200–250 words) | `243` | `251` | Pass |
| Keyword count (target 5–7 keywords) | `7` | `7` | Pass |
| Numbered main sections (+ References) | `10` + References (`11`) | `12` + References (`13`) | Matches specification |
| Em dashes (`U+2014`) across all Phase 2 files | `0` | `0` | Pass (11 initial drafts fixed) |
| US English spellings in body prose (excl. `code` & Refs) | `0` | `0` | Pass (2 initial `artifacts` fixed in Pub 1) |
| Reference list entries vs. `references.bib` keys | `28 / 28` | `27 / 27` | 100% 1:1 synchronised |
| Uncited entries in References section | `0` | `0` | 100% cited in body text |
| Fabricated DOIs or synthetic citations | `0` | `0` | Pass (all unverified entries marked `[VERIFICATION REQUIRED]`) |
| Explicit editorial placeholders (`EVIDENCE` / `AUTHOR` / `VALUE`) | `4` / `9` / `1` | `5` / `1` / `10` | Pass |

### 4.2 Issues Identified and Resolved During Drafting QA
1. **Em dashes detected in initial drafts:** Programmatic check identified 8 em dashes in `publication-01-architecture/manuscript.md` (`CONF-01`–`CONF-08` list) and 3 in `publication-02-experimental/manuscript.md` (`Path A`–`Path C` list). All 11 were replaced with colons; re-verification confirmed `0` em dashes across all Phase 2 Markdown and BibTeX files.
2. **Abstract and keyword tuning:** Initial drafts had `266`-word (Pub 1) and `280`-word (Pub 2) abstracts with `8` keywords each. Both abstracts were tightened to `243` words (Pub 1) and `251` words (Pub 2), and keywords trimmed to `7` each without losing any numerical or governance precision.
3. **British English consistency:** Initial audit caught `2` prose occurrences of `artifacts` in Pub 1 (`L225`, `L323`). Both were corrected to `artefacts`; re-audit confirmed `0` US prose spellings in both manuscripts.
4. **BibTeX and in-text citation alignment:** Initial audit caught `henning2014noaa` missing from Pub 1 `references.bib` (`27` vs `28`) and `Leandro et al. (2006)` / `Schaer et al. (1998)` uncited in Pub 2 body text. Adding `henning2014noaa` to Pub 1 `references.bib` and citing `(Leandro et al., 2006)` and `(Schaer et al., 1998)` in Pub 2 Section 2 achieved 100% 1:1 alignment (`28/28` and `27/27`).

---

## 5. Document Review (DOCX, Figures, and Tables)

### 5.1 Pandoc 3.1.3 DOCX Structural and XML Audit
Both Word manuscripts were compiled with `pandoc 3.1.3` using a custom OOXML academic reference template (`academic_reference.docx`) and verified directly via Python `zipfile` and `xml.etree.ElementTree`:

| Verification Check | `publication-01-architecture/manuscript.docx` | `publication-02-experimental/manuscript.docx` | Status |
|---|---|---|---|
| File size | `1,681,485` bytes (`1.60 MiB`) | `1,688,043` bytes (`1.61 MiB`) | Pass |
| ZIP archive integrity (`testzip()`) | `OK` (`20` entries) | `OK` (`21` entries) | Pass |
| Font family (`Normal`, `BodyText`, `Title`, `Heading1`–`Heading3`) | `Times New Roman` (`ascii`, `hAnsi`, `cs`, `eastAsia`; zero `*theme` overrides) | `Times New Roman` (`ascii`, `hAnsi`, `cs`, `eastAsia`; zero `*theme` overrides) | Pass |
| Body text size (`Normal`, `BodyText`, `FirstParagraph`) | `12 pt` (`w:sz w:val="24"`) | `12 pt` (`w:sz w:val="24"`) | Pass |
| Line spacing (`Normal`, `BodyText`, `FirstParagraph`, headings) | Double (`w:line="480"`, `w:lineRule="auto"`) | Double (`w:line="480"`, `w:lineRule="auto"`) | Pass |
| Text colour (`Normal`, `BodyText`, `Title`, `Subtitle`, `Heading1`–`Heading5`) | Pure black (`w:color w:val="000000"`); `0` inline colour overrides in `document.xml` | Pure black (`w:color w:val="000000"`); `0` inline colour overrides in `document.xml` | Pass |
| Embedded high-resolution figures (`word/media/`) | `4 / 4` PNGs (`4` `<w:drawing>` nodes) | `5 / 5` PNGs (`5` `<w:drawing>` nodes) | Pass |
| Native Word tables (`<w:tbl>`) | `5` tables | `5` tables | Pass |
| Native OOXML equations (`<m:oMath>`) | `31` equations | `15` equations | Pass |
| Paragraphs (`<w:p>`) | `458` | `604` | Pass |

*Note on Pandoc `styles.xml` palette:* Pandoc 3.1.3 automatically injects unused `skylighting` code-syntax character styles into `word/styles.xml`. Inspection of `word/document.xml` in both manuscripts confirms `0` non-black inline colours and `0` syntax-highlighted coloured runs in the rendered document body.

### 5.2 Figure and Standalone Table Inventory
- **Publication 1 Figures (`4`):** `fig01_overall_nlgcp_architecture.png` (`554 KB`), `fig02_gnss_ingestion_and_processing_pipeline.png` (`327 KB`), `fig03_rtcm_ntrip_delivery_architecture.png` (`382 KB`), `fig04_implementation_maturity_and_interaction.png` (`470 KB`, 300 DPI).
- **Publication 1 CSV Tables (`5`):** `table01_system_requirements.csv`, `table02_technology_stack.csv`, `table03_engineering_decisions.csv`, `table04_implementation_status_matrix.csv`, `table05_verification_evidence.csv`.
- **Publication 2 Figures (`5`):** `fig01_experimental_workflow.png` (`315 KB`), `fig02_multignss_network_geometry.png` (`375 KB`, 300 DPI), `fig03_constellation_performance_comparison.png` (`362 KB`, 300 DPI), `fig04_rtcm_validation_and_parity.png` (`371 KB`, 300 DPI), `fig05_ntrip_delivery_and_rover_workflow.png` (`392 KB`).
- **Publication 2 CSV Tables (`5`):** `table01_dataset_inventory.csv`, `table02_phase14e_multignss_results.csv`, `table03_rtcm_validation_matrix.csv`, `table04_ntrip_validation_ladder.csv`, `table05_accuracy_and_latency_ledger.csv`.

---

## 6. Publication-Boundary Audit

A cross-manuscript check against [publication_boundaries.md](publication_boundaries.md) confirms:
1. **No duplicate research questions:** Publication 1 answers architectural, integration, reproducibility, and implementation-gap questions (`RQ1`–`RQ4`); Publication 2 answers empirical constellation, RTCM, NTRIP, software-rover, and statistical questions (`RQ1`–`RQ5`).
2. **No figure or table duplication:** Zero figures or tables are duplicated across the two manuscripts.
3. **Controlled contextual overlap:** Publication 1 cites headline laboratory verification outcomes only to ground subsystem maturity (Section 7) and explicitly defers empirical benchmarks to Publication 2; Publication 2 summarises the platform architecture in two brief framing paragraphs (Section 3) and explicitly defers ADR/control-plane design details to Publication 1.
4. **Independent standalone value:** Each manuscript can undergo peer review independently without requiring the other to be published first, provided target-journal cross-citation formatting is finalised once submission order is confirmed (`AQ-P1-09`).

---

## 7. Pre-Submission Checklist for Authors and Supervisors

Before submitting either manuscript to a peer-reviewed journal:
1. **Complete author metadata:** Fill author lists, institutional affiliations, ORCIDs, funding, and conflict-of-interest statements (`AQ-P1-01`, `AQ-P2-01`).
2. **Verify unverified bibliography items:** Resolve all `[VERIFICATION REQUIRED]` tags in both `references.bib` files against publisher Crossref/DOI metadata (especially journal volume/issue/pages/DOIs, RTCM 10403.3 / 10410.1 exact edition numbers, `gLAB 6.0.0`, `pyrtcm 1.2.1`, and `Adebomehin (2016)`).
3. **Remount `${NLGCP_DATA_ROOT}` for Publication 2 `[VALUE REQUIRED]` slots:** Extract per-run Direct `est-stec` FIX counts, `31`-run fresh `wall_s` summary statistics, and `2011_abuz_osgf_gr` `1020` / `1084` frame counts from `phase14e_validation_summary.json` (`AQ-P2-03`).
4. **Prioritise submission sequence:** Finalise **Publication 1** first (strongest immediate evidence completeness; requires only author confirmations and reference verification), while running targeted supplementary experiments (multi-day Nigerian datasets across quiet/disturbed ionospheric conditions, short-baseline `<30 km` data, controlled WAN/VPN NTRIP latency benchmarking, and optional `RTKLIB demo5` PAR sensitivity study) to strengthen **Publication 2** (`GAP-P2-01` to `GAP-P2-09`).
