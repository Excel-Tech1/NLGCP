# Phase 00 — Git Preservation Audit

**Audit date:** 2026-12-10  
**Repository:** `/home/excellence/NLGCP`  
**Audit mode:** Read-only Git and documentation audit  
**Status:** COMPLETE — no staging, commit, push, reset, clean, stash, amend, deletion, or overwrite performed  
**Authorisation:** Awaiting explicit authorisation before any staging or committing

This audit preserves the current uncommitted work before the Sprint 2026 development phase. The only file created by the audit is this report. No source code, scientific dataset, historical evidence, or tracked file was modified.

---

## A. Git Status Report

| Item | Observed value |
|---|---|
| Current branch | `phase14/multignss-realtime-ntrip-validation` |
| HEAD | `a7330a2f3fda82c4bc15002a9380f3b9b89d974f` |
| HEAD subject | `docs: preserve GitHub backup execution report` |
| HEAD date | `2026-12-04 09:02:04 +0100` |
| Upstream | `origin/phase14/multignss-realtime-ntrip-validation` |
| Ahead / behind upstream | `0 / 0` |
| Staged changes | `0` |
| Modified tracked files | `3` |
| Untracked files at audit start | `76` (`74` work products + `2` LibreOffice lock files) |
| Deleted files | `0` |
| Unmerged / conflicted files | `0` |
| Stashes | `0` |
| Merge / rebase / cherry-pick / revert / bisect in progress | None |
| `git diff --check` | PASS |
| Worktrees | `13`; current branch is checked out only in `/home/excellence/NLGCP` |

**Working-tree summary:** the only tracked modifications are additive documentation updates in `CURRENT_WORK.md`, `EVIDENCE_INDEX.md`, and `PROJECT_STATUS.md`. All other existing work is untracked under `docs/reports/` and `research/publications/`. There are no source, configuration, database, API, frontend, test, or scientific-output changes.

**Post-audit status note:** this report adds one new untracked file, `research/sprint-2026/PHASE_00_GIT_PRESERVATION_AUDIT.md`. The expected post-audit state is therefore `3` modified tracked files and `77` untracked files. Nothing has been staged.

### Protected references verified

| Reference | Observed commit | Recorded baseline | Result |
|---|---|---|---|
| `refs/heads/main` | `5b5217a` | `5b5217a` | Match |
| `refs/heads/integration/main-consolidation-pre-phase14` | `51ef8e1` | `51ef8e1` | Match |
| `refs/heads/phase14/historical-replay-runtime` | `21c1bc9` | `21c1bc9` | Match |
| `refs/heads/phase14/gnss-processing-integration` | `5e2f5c4` | `5e2f5c4` | Match |
| `refs/heads/phase14/generated-rtcm-positioning-validation` | `9950878` | `9950878` | Match |
| `refs/heads/phase14d/scientific-closure-audit` | `27fb3b7` | `27fb3b7` | Match |
| `refs/heads/phase14/multignss-realtime-ntrip-validation` | `a7330a2` | `a7330a2` | Match |
| `refs/backups/pre-phase14/main` | `5b5217a` | `5b5217a` | Match |
| `refs/backups/pre-phase14/phase13-customer-portal` | `51ef8e1` | `51ef8e1` | Match |
| `refs/backups/pre-phase14/phase13-operations-centre-dashboard` | `2706354` | `2706354` | Match |
| `refs/backups/pre-phase14/research-nlgcp-14-day-beta-sprint` | `2706354` | `2706354` | Match |

### Phase 14E evidence verification

The Phase 14E implementation and closure commits `ba2f3e8`, `d1eef15`, and `7345899` are ancestors of HEAD. The Phase 14E working-tree evidence remains clean:

- `docs/research/phase14e-independent-closure-audit/` — 7 tracked files, no modifications.
- `docs/research/phase14e-multignss-realtime-validation/` — 7 tracked files, no modifications.
- `docs/research/phase14e_multignss_realtime_ntrip_validation.md` — tracked, no modifications.
- `research/archive/` — 52 tracked files, no modifications.
- `docs/research/phase14f-rover-integration-and-positioning-validation/` and `docs/research/phase15-empirical-research-design/` — untouched.

### Raw GNSS data verification

- Repository path `data/raw/` contains only the tracked `.gitkeep`; no raw observation payload exists in Git and no tracked raw-data file is modified.
- The immutable external vault is mounted at `/home/excellence/nlgcp-data` at audit time. Its `raw/nignet` archive remains outside Git and was not read, rewritten, moved, or hashed during this audit.
- Repository paths `data/processed/` and `data/validation/` contain only `.gitkeep`; generated scientific outputs are not present as untracked repository content.

---

## B. Modified Files Inventory

`git diff --stat` reports **3 files changed, 21 insertions(+), 0 deletions(-)**.

| File | Change | Content summary | Risk |
|---|---:|---|---|
| `CURRENT_WORK.md` | `+12` lines | Adds the **Workstream A — Technical Development and Implementation Report (2026-12-07)** handoff section referencing the master report, DOCX, appendices, diagrams, and Phase 14E governance state. | Documentation only; additive |
| `EVIDENCE_INDEX.md` | `+8` lines | Adds the Workstream A evidence introduction, evidence table row, and verification hashes/status. | Documentation only; additive |
| `PROJECT_STATUS.md` | `+1` line | Adds the Workstream A master-report row with scope, evidence, and governance status. | Documentation only; additive |

All three diffs were reviewed. They contain no deletions, no executable code, no credentials, no scientific data, and no changes to historical phase records. They currently describe only Workstream A; they do not yet contain a publication-suite entry.

---

## C. Untracked Files Inventory

**Total at audit start:** 76 files — 74 work products plus 2 LibreOffice lock files.

| Area | Work products | Lock files | Total | Work-product size |
|---|---:|---:|---:|---:|
| `docs/reports/` | 14 | 1 | 15 | 6,467,881 B |
| `research/publications/` | 60 | 1 | 61 | 7,439,971 B |
| **Total** | **74** | **2** | **76** | **13,907,852 B (~13.9 MB)** |

Of the 74 work products, 20 are binaries (3 DOCX + 17 PNG; 13,159,698 B) and 54 are text (`.md`, `.csv`, `.bib`; 748,154 B).

### C.1 `docs/reports/` — 15 untracked files

```text
docs/reports/.~lock.NLGCP_Technical_Development_and_Implementation_Report_2026.docx#   102 B   EXCLUDE
docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.md         180,776 B
docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.docx     3,129,597 B
docs/reports/appendices/Appendix_A_Implementation_Status_Matrix.md                 12,724 B
docs/reports/appendices/Appendix_B_Experiment_and_Validation_Register.md            15,781 B
docs/reports/appendices/Appendix_C_Technical_Evidence_Register.md                   8,403 B
docs/reports/appendices/Appendix_D_Outstanding_Limitations_Register.md              8,714 B
docs/reports/diagrams/fig01_overall_architecture.png                                553,725 B
docs/reports/diagrams/fig02_observation_ingestion.png                               368,358 B
docs/reports/diagrams/fig03_processing_pipeline.png                                 327,272 B
docs/reports/diagrams/fig04_nrtk_architecture.png                                   408,383 B
docs/reports/diagrams/fig05_atmospheric_workflow.png                                364,872 B
docs/reports/diagrams/fig06_rtcm_ntrip_delivery.png                                 382,077 B
docs/reports/diagrams/fig07_software_rover_integration.png                          392,145 B
docs/reports/diagrams/fig08_experiment_validation_workflow.png                      315,054 B
```

### C.2 `research/publications/` — 61 untracked files

Root and shared foundation:

```text
research/publications/README.md                                                    12,977 B
research/publications/shared/manuscript_quality_review.md                          15,855 B
research/publications/shared/publication_boundaries.md                              7,592 B
research/publications/shared/references_requiring_verification.md                  12,512 B
research/publications/shared/repository_and_environment_inventory.md               10,554 B
research/publications/shared/research_context.md                                    9,128 B
research/publications/shared/shared_claim_verification_register.md                 28,574 B
research/publications/shared/shared_terminology.md                                 10,490 B
research/publications/shared/technical_terminology.md                               8,536 B
research/publications/shared/verified_references.md                                 7,559 B
```

Publication 1 — Architecture and Development:

```text
research/publications/publication-01-architecture/.~lock.manuscript.docx#             102 B   EXCLUDE
research/publications/publication-01-architecture/architecture_inventory.md         12,619 B
research/publications/publication-01-architecture/author_queries.md                  3,490 B
research/publications/publication-01-architecture/engineering_decisions.md          11,003 B
research/publications/publication-01-architecture/evidence_register.md               8,362 B
research/publications/publication-01-architecture/figures_and_tables_plan.md         7,510 B
research/publications/publication-01-architecture/implementation_status_matrix.md   11,640 B
research/publications/publication-01-architecture/manuscript.docx                 1,681,485 B
research/publications/publication-01-architecture/manuscript.md                     78,313 B
research/publications/publication-01-architecture/manuscript_outline.md             12,495 B
research/publications/publication-01-architecture/proposed_contributions.md          6,199 B
research/publications/publication-01-architecture/references.bib                     9,957 B
research/publications/publication-01-architecture/remaining_evidence_gaps.md         3,131 B
research/publications/publication-01-architecture/research_evidence_report.md       11,405 B
research/publications/publication-01-architecture/figures/fig01_overall_nlgcp_architecture.png                 553,725 B
research/publications/publication-01-architecture/figures/fig02_gnss_ingestion_and_processing_pipeline.png    327,272 B
research/publications/publication-01-architecture/figures/fig03_rtcm_ntrip_delivery_architecture.png          382,077 B
research/publications/publication-01-architecture/figures/fig04_implementation_maturity_and_interaction.png   470,420 B
research/publications/publication-01-architecture/tables/table01_system_requirements.csv                        1,270 B
research/publications/publication-01-architecture/tables/table02_technology_stack.csv                           1,254 B
research/publications/publication-01-architecture/tables/table03_engineering_decisions.csv                      1,697 B
research/publications/publication-01-architecture/tables/table04_implementation_status_matrix.csv               2,145 B
research/publications/publication-01-architecture/tables/table05_verification_evidence.csv                        999 B
```

Publication 2 — Experimental Evaluation:

```text
research/publications/publication-02-experimental/accuracy_and_latency_assessment.md  10,000 B
research/publications/publication-02-experimental/author_queries.md                    3,030 B
research/publications/publication-02-experimental/dataset_inventory.md                11,286 B
research/publications/publication-02-experimental/evidence_register.md                11,537 B
research/publications/publication-02-experimental/experiment_inventory.md             11,400 B
research/publications/publication-02-experimental/figures_and_tables_plan.md           7,254 B
research/publications/publication-02-experimental/manuscript.docx                   1,688,043 B
research/publications/publication-02-experimental/manuscript.md                       66,460 B
research/publications/publication-02-experimental/manuscript_outline.md              11,706 B
research/publications/publication-02-experimental/multignss_results.md               13,162 B
research/publications/publication-02-experimental/ntrip_validation.md                 7,128 B
research/publications/publication-02-experimental/proposed_contributions.md           5,800 B
research/publications/publication-02-experimental/references.bib                      9,546 B
research/publications/publication-02-experimental/remaining_evidence_gaps.md          4,172 B
research/publications/publication-02-experimental/research_evidence_report.md         9,075 B
research/publications/publication-02-experimental/rtcm_validation.md                 11,402 B
research/publications/publication-02-experimental/software_rover_validation.md        6,435 B
research/publications/publication-02-experimental/statistical_assessment.md           7,169 B
research/publications/publication-02-experimental/figures/fig01_experimental_workflow.png                   315,054 B
research/publications/publication-02-experimental/figures/fig02_multignss_network_geometry.png              375,171 B
research/publications/publication-02-experimental/figures/fig03_constellation_performance_comparison.png    361,982 B
research/publications/publication-02-experimental/figures/fig04_rtcm_validation_and_parity.png              370,841 B
research/publications/publication-02-experimental/figures/fig05_ntrip_delivery_and_rover_workflow.png       392,145 B
research/publications/publication-02-experimental/tables/table01_dataset_inventory.csv                        1,476 B
research/publications/publication-02-experimental/tables/table02_phase14e_multignss_results.csv               1,806 B
research/publications/publication-02-experimental/tables/table03_rtcm_validation_matrix.csv                   2,002 B
research/publications/publication-02-experimental/tables/table04_ntrip_validation_ladder.csv                    916 B
research/publications/publication-02-experimental/tables/table05_accuracy_and_latency_ledger.csv              1,728 B
```

---

## D. Publication Deliverables Inventory

The publication suite is a complete, untracked research-evidence and manuscript-planning package. Its own audit date is 2026-12-08 and its baseline is the current branch/HEAD.

| Package | Content files | Key deliverables | Status / notes |
|---|---:|---|---|
| Shared foundation | 10 (README + 9 shared) | `README.md`; research context; repository/environment inventory; publication boundaries; shared claim register; terminology; verified references; references requiring verification; manuscript quality review | `README.md`: 12,977 B, 72 lines, 1,377 words. Shared files: 110,800 B. Registers 40 claims: 18 VERIFIED, 10 PARTIALLY VERIFIED, 5 UNSUPPORTED, 4 REQUIRES AUTHOR CONFIRMATION, 3 NOT APPLICABLE/FORBIDDEN. |
| Publication 1 — Architecture & Development | 22 | `manuscript.md` (78,313 B; 410 lines; 9,449 words), `manuscript.docx` (1,681,485 B), 4 figures, 5 CSV tables, 11 supporting analysis/governance files | Architecture, ADRs, implementation matrix, engineering decisions, proposed contributions, evidence register, figure/table plan, outline, bibliography, evidence gaps, author queries. |
| Publication 2 — Experimental Evaluation | 28 | `manuscript.md` (66,460 B; 328 lines; 8,616 words), `manuscript.docx` (1,688,043 B), 5 figures, 5 CSV tables, 16 supporting analysis/governance files | Experimental inventory, datasets, multi-GNSS/RTCM/NTRIP/software-rover validation, accuracy and latency, statistics, proposed contributions, evidence register, figure/table plan, outline, bibliography, evidence gaps, author queries. |

**Publication boundaries:** Publication 1 owns architecture/development/reproducibility evidence; Publication 2 owns experimental/positioning/RTCM/NTRIP evidence. The shared `publication_boundaries.md` records this anti-overlap split.

**Readiness caveats:** the suite explicitly contains author-confirmation items, references requiring verification, evidence gaps, and `[VALUE REQUIRED]` placeholders. It is an evidence/manuscript-planning package, not a submission-ready manuscript. No publication commit should imply that those gaps are closed.

---

## E. Technical Report Inventory

### E.1 New `docs/reports/` deliverables (all untracked)

| Artifact | Size | Verification |
|---|---:|---|
| `NLGCP_Technical_Development_and_Implementation_Report_2026.md` | 180,776 B | 988 lines; 21,776 words; SHA-256 `3876ac8f2c1082d9ae82bd10ea5463bd1f13ecc3dde9a69ea20e584dc1ab99ab` |
| `NLGCP_Technical_Development_and_Implementation_Report_2026.docx` | 3,129,597 B | Valid Word 2007+ ZIP; SHA-256 `43107cd6c6bb7812d716c07d2952a77ce6df57dcc93f203dd5cacd48176677a0` |
| `appendices/Appendix_A_Implementation_Status_Matrix.md` | 12,724 B | 62 lines; 1,454 words |
| `appendices/Appendix_B_Experiment_and_Validation_Register.md` | 15,781 B | 48 lines; 1,787 words |
| `appendices/Appendix_C_Technical_Evidence_Register.md` | 8,403 B | 58 lines; 603 words |
| `appendices/Appendix_D_Outstanding_Limitations_Register.md` | 8,714 B | 50 lines; 1,107 words |
| `diagrams/fig01_overall_architecture.png` | 553,725 B | PNG |
| `diagrams/fig02_observation_ingestion.png` | 368,358 B | PNG |
| `diagrams/fig03_processing_pipeline.png` | 327,272 B | PNG |
| `diagrams/fig04_nrtk_architecture.png` | 408,383 B | PNG |
| `diagrams/fig05_atmospheric_workflow.png` | 364,872 B | PNG |
| `diagrams/fig06_rtcm_ntrip_delivery.png` | 382,077 B | PNG |
| `diagrams/fig07_software_rover_integration.png` | 392,145 B | PNG |
| `diagrams/fig08_experiment_validation_workflow.png` | 315,054 B | PNG |

The master report and records consistently state `OPERATIONAL_APPROVED = FORBIDDEN`, Phase 14E `CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS`, Phase 14F `PLANNED / NOT STARTED`, `SEC-01`–`SEC-13` `OPEN`, `SEC-14 = VERIFIED_LAB_CONTROL`, `BLOCKED_EXTERNAL_ACCESS`, and `BLOCKED_HARDWARE_ACCESS`.

### E.2 Existing tracked documentation baseline

At audit time `docs/` contains **195 files**: 180 tracked files plus the 15 untracked `docs/reports/` files.

| Documentation area | Files |
|---|---:|
| Top-level `docs/` guidance and phase notes | 15 |
| `docs/architecture/` | 2 |
| `docs/customer-portal/` | 1 |
| `docs/operations/` | 3 |
| `docs/phase13/` | 2 |
| `docs/project/` | 5 |
| `docs/research/` | 78 |
| `docs/sprints/` | 20 |
| `docs/technical-baseline/v1.0/` | 53 |
| `docs/thesis/` | 1 |
| `docs/reports/` (new, untracked) | 15 |

### E.3 Existing Phase 14E evidence (tracked and untouched)

- `docs/research/phase14e_multignss_realtime_ntrip_validation.md` — 61,326 B.
- `docs/research/phase14e-independent-closure-audit/` — `phase14e_independent_closure_audit.md`, `phase14e_evidence_register.md`, `phase14e_metric_reconciliation.md`, `phase14e_phase14f_readiness.md`, `phase14e_audit_summary.md`, `phase14e_formal_closure_record.md`, `phase14e_audit_observations_and_reconciliation.md`.
- `docs/research/phase14e-multignss-realtime-validation/` — `phase14e_completion_report.md`, `phase14e_evidence_register.md`, `phase14e_implementation_audit.md`, `phase14e_limitations_and_remaining_work.md`, `phase14e_scientific_closure_audit.md`, `phase14e_validation_protocol.md`, `phase14e_validation_results.md`.
- `docs/research/phase14d_generated_rtcm_positioning_validation.md` — 40,160 B.
- `docs/research/phase14d_scientific_closure_audit.md` — 37,060 B.
- `docs/research/nlgcp_e2e_system_validation.md` — 74,754 B.
- `docs/research/integer_preserving_fixed_vrs_synthesis.md` — 72,069 B.
- `docs/research/b02_offline_rover_positioning_benchmark.md` — 50,779 B.
- B-03 through B-09 reports remain present under `docs/research/`.

### E.4 Figure duplication note

Five publication figures are byte-identical copies of report diagrams:

| Report diagram | Publication figure | SHA-256 prefix |
|---|---|---|
| `docs/reports/diagrams/fig01_overall_architecture.png` | `publication-01-architecture/figures/fig01_overall_nlgcp_architecture.png` | `9649afa1…` |
| `docs/reports/diagrams/fig03_processing_pipeline.png` | `publication-01-architecture/figures/fig02_gnss_ingestion_and_processing_pipeline.png` | `7a663cbc…` |
| `docs/reports/diagrams/fig06_rtcm_ntrip_delivery.png` | `publication-01-architecture/figures/fig03_rtcm_ntrip_delivery_architecture.png` | `b6a00d06…` |
| `docs/reports/diagrams/fig07_software_rover_integration.png` | `publication-02-experimental/figures/fig05_ntrip_delivery_and_rover_workflow.png` | `177b07f7…` |
| `docs/reports/diagrams/fig08_experiment_validation_workflow.png` | `publication-02-experimental/figures/fig01_experimental_workflow.png` | `ed47e37f…` |

This is useful consistency evidence but adds duplicate binary weight.

---

## F. Sensitive or Excluded Files

### F.1 Must not be committed

| Path | Observation | Action |
|---|---|---|
| `.env` | Exists at repository root (265 B); ignored by `.gitignore` line 1; not tracked. Contents were **not** read. | Never stage; preserve local only. |
| `docs/reports/.~lock.NLGCP_Technical_Development_and_Implementation_Report_2026.docx#` | 102 B LibreOffice lock file; local environment metadata. | Exclude from every commit; do not delete during this audit. |
| `research/publications/publication-01-architecture/.~lock.manuscript.docx#` | 102 B LibreOffice lock file; local environment metadata. | Exclude from every commit; do not delete during this audit. |

### F.2 Credential and secret scan

- No `.pem`, `.key`, `.p12`, `credentials/`, or `secrets/` files were found among the untracked work products.
- No private-key blocks, cloud access keys, GitHub tokens, or live API keys were found in the untracked Markdown, CSV, BibTeX, or DOCX XML text.
- The only credential-like string found is the documented placeholder `POSTGRES_PASSWORD=CHANGE_ME` / `PASSWORD=CHANGE_ME`, which appears as evidence for open security finding `SEC-06`; it is not a live credential.
- No email addresses were found in the untracked deliverables. Absolute local paths such as `/home/excellence/NLGCP`, `/home/excellence/RTKLIB`, and `/home/excellence/nlgcp-data` do appear in the evidence documents; these are environment provenance, not secrets, but should be reviewed before public release.
- DOCX metadata: the master report creator is a role description, not a personal name; the two publication DOCX files have empty title/creator metadata. No sensitive metadata was identified.

### F.3 Generated and ignored content

Ignored/generated content observed by `git status --ignored` includes `.env`, `.venv/`, `__pycache__/` trees, test/type/lint caches, `build/`, `node_modules/`, and generated storage/data trees. These are correctly excluded by `.gitignore` and must not be force-added.

Raw GNSS observations remain outside Git:

- `data/raw/` contains only `.gitkeep`.
- `/home/excellence/nlgcp-data/raw/nignet` is the external raw archive and is not a Git path.
- No raw, processed, or validation GNSS payload is present in the untracked inventory.

---

## G. Proposed Commit Groups

The following structure keeps the technical report, shared publication evidence, and the two publications independently reviewable. It deliberately excludes both lock files, `.env`, ignored caches, and external data. Do not use `git add .`.

### Recommended order and messages

| Order | Suggested commit message | Paths to stage | Exclude |
|---:|---|---|---|
| 1 | `docs(audit): add Phase 00 Git preservation audit` | `research/sprint-2026/PHASE_00_GIT_PRESERVATION_AUDIT.md` | Nothing else |
| 2 | `docs(reports): add 2026 technical development report, appendices, diagrams, and update records` | `docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.md`, `docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.docx`, `docs/reports/appendices/`, `docs/reports/diagrams/`, `CURRENT_WORK.md`, `PROJECT_STATUS.md`, `EVIDENCE_INDEX.md` | `docs/reports/.~lock…` |
| 3 | `docs(publications): add shared evidence and governance foundation` | `research/publications/README.md`, `research/publications/shared/` | Nothing else |
| 4 | `docs(publications): add Publication 1 architecture manuscript and evidence package` | All 22 content files under `research/publications/publication-01-architecture/` | `.~lock.manuscript.docx#` |
| 5 | `docs(publications): add Publication 2 experimental manuscript and evidence package` | All 28 files under `research/publications/publication-02-experimental/` | Nothing else |

### Example staging commands (not executed)

```bash
# Group 1
git add -- research/sprint-2026/PHASE_00_GIT_PRESERVATION_AUDIT.md

# Group 2
git add -- \
  docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.md \
  docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.docx \
  docs/reports/appendices \
  docs/reports/diagrams \
  CURRENT_WORK.md PROJECT_STATUS.md EVIDENCE_INDEX.md

# Group 3
git add -- research/publications/README.md research/publications/shared

# Group 4 (hidden lock file is not matched by these globs)
git add -- \
  research/publications/publication-01-architecture/*.md \
  research/publications/publication-01-architecture/*.docx \
  research/publications/publication-01-architecture/*.bib \
  research/publications/publication-01-architecture/figures \
  research/publications/publication-01-architecture/tables

# Group 5
git add -- research/publications/publication-02-experimental
```

### Mandatory pre-commit checks for each group

```bash
git diff --cached --name-only | grep -F '.~lock.'   # must print nothing
git diff --cached --check                            # must PASS
git status --porcelain=v1 -uall                      # confirm only intended files
```

No commit should be made while either lock file is staged. Close the open LibreOffice documents before staging the DOCX deliverables so the working tree is stable.

### Recommended follow-up before publication submission

The three root records currently mention only Workstream A. Before the publication packages are treated as formally handed off, add a publication-suite entry to `CURRENT_WORK.md`, `PROJECT_STATUS.md`, and `EVIDENCE_INDEX.md` in a separate documentation commit. That requires new edits and is not part of this read-only audit.

---

## H. Risks and Inconsistencies

1. **LibreOffice lock files are not ignored.** Both `.~lock…#` files are untracked and would be captured by an indiscriminate `git add .`. They must be excluded explicitly. They also indicate the DOCX files may still be open; close the editors before staging.
2. **Binary repository weight.** The three DOCX files total 6,499,125 B; the 17 PNG files total 6,660,573 B. There is no `.gitattributes` and no Git LFS policy in the repository. Adding all deliverables adds roughly 13.9 MB of mostly binary content in one sprint. Decide whether to accept the binaries in normal Git or establish a documented LFS/artifact policy before committing.
3. **Duplicate figures.** Five PNGs exist twice (report diagrams and publication figures) with identical SHA-256. This is intentional cross-referencing but doubles binary weight and can drift if only one copy is regenerated.
4. **Publication suite is not in root governance records.** `CURRENT_WORK.md`, `PROJECT_STATUS.md`, and `EVIDENCE_INDEX.md` currently record Workstream A only. The publication README serves as its own handoff, but AGENTS.md expects the root records to reflect material work. Add a publication entry before publication commits are considered complete.
5. **Data-root time-basis mismatch.** The 2026-12-08 publication inventory and the 2026-12-07 master report record `${NLGCP_DATA_ROOT}` as unmounted in their sandboxes. At this audit (2026-12-10) `/home/excellence/nlgcp-data` is mounted and `raw/nignet` is present. This is a time-basis difference, not a scientific change, but it should be verified before final submission.
6. **Local absolute paths in deliverables.** The master report and publication inventory expose `/home/excellence/...` paths as provenance. They are not credentials, but should be redacted or generalised before public release if host details are sensitive.
7. **`.env` present locally.** It is correctly ignored and untracked. Never force-add it, and do not include its contents in evidence.
8. **External raw data is outside Git.** Backup and preservation of `/home/excellence/nlgcp-data/raw/nignet` depend on the external vault, not Git. Committing the publication suite does not preserve or validate those raw files.
9. **Multiple worktrees.** Thirteen worktrees are registered. The current branch is only checked out in the primary worktree, so there is no checkout conflict now. Run all future staging/commit commands from `/home/excellence/NLGCP` and verify `git branch --show-current` before committing.
10. **No history rewrite detected.** All protected references match the recorded baselines; Phase 14E commits remain ancestors; no reset/clean/stash/amend occurred. This audit did not test scientific reproducibility or re-run validation; it only verified repository state and document hashes.
11. **Publication packages are not submission-ready.** Both manuscripts explicitly retain author queries, unverified references, evidence gaps, and `[VALUE REQUIRED]` placeholders. Commit messages and handoff notes should describe them as evidence/manuscript-planning deliverables, not accepted publications.
12. **No source code changes.** There is no reason to run the full scientific or application test suite for this audit. The only verification performed was Git-state inspection, file inventory, checksum validation, `git diff --check`, and credential-pattern scanning.

---

## Preservation outcome

- Current work is fully preserved in place; nothing was reset, cleaned, stashed, deleted, amended, staged, committed, or pushed.
- Existing modified files are additive documentation only.
- All 74 intended work products remain available as untracked files.
- Both lock files and `.env` are explicitly excluded from the proposed commit structure.
- Phase 14E historical evidence, protected references, and raw GNSS data remain untouched.
- Awaiting explicit authorisation before any staging or commit action.
