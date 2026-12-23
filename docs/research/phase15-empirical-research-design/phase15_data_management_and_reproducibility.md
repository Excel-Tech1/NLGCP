# Phase 15: Research Data Management and Reproducibility Protocol

**Document ID:** `NLGCP-P15-DMP-004`  
**Phase:** Phase 15 — Empirical Research Design and Experimental Protocol (Documentation Only)  
**Compatible With:** NLGCP B-00 Research Archive (`research/archive/`, `nlgcp archive` CLI) & Technical Baseline Doc 23  
**Date:** 2026-12-04  

> **Non-Mutation Rule:** This protocol defines governance and directory layouts strictly for *future Phase 16 artifacts*. Existing raw datasets under `${NLGCP_DATA_ROOT}`, existing `research/archive/` entries, and preserved Phase 14D artifacts MUST NOT be reorganized, renamed, or modified.

---

## 1. Core Data Governance Invariants

1. **Raw Archive Immutability (`ADR-009`):** All raw GNSS observation files, navigation ephemerides, precise orbit/clock products, and field captures under `data/raw/` and `${NLGCP_DATA_ROOT}/raw/` are **strictly read-only**. Decompression (e.g., Hatanaka `*.24D.Z` -> `*.24O`, `*.rnx.gz` -> `*.rnx`) and derived staging occur exclusively inside isolated experiment staging directories (`processed/phase16/...`).
2. **No Large Binaries or Secrets in Git:** Raw GNSS datasets (`~23 GiB` external vault), derived `.pos`/`.rtcm3` outputs, `.env` files, private keys, and NTRIP credentials are NEVER committed to Git. Only lightweight JSON/YAML manifests, SHA-256 checksum registries, code, scripts, and markdown reports reside in the Git repository.
3. **Authentic vs. Synthetic Contamination Barrier:** Every dataset carries a mandatory `source_classification` enum (`AUTHENTIC_RECORDED_CORS`, `AUTHENTIC_IGS_ARCHIVE`, `AUTHENTIC_FIELD_ROVER`, `DERIVED_DATA`, `SYNTHETIC_NETWORK_IMPAIRMENT`, `SYNTHETIC_TEST_DATA`). The B-00 archive validator (`nlgcp_research_archive.validator`) programmatically blocks any `AUTHENTIC` positioning experiment from referencing `SYNTHETIC_TEST_DATA`.
4. **Full End-to-End Traceability Chain:** Every published figure, table, and numerical claim MUST trace cleanly through:
   `Claim -> Statistical Result -> Output Artifacts -> Experiment Manifest (ID + Config SHA-256 + Git Commit + Execution UTC) -> Pinned Software Binaries -> Input Dataset SHA-256 -> Analysis Script`.

---

## 2. Dataset Identification, Provenance, and Versioning

### 2.1 Dataset Identifier Scheme

Extend the existing B-00 convention (`research/archive/datasets/NLGCP-DATA-<YEAR>-<SEQ>.json`, validated against `research/archive/schema/dataset.schema.json`):

- **Existing Registered Datasets:** `NLGCP-DATA-2011-001..006`, `NLGCP-DATA-2024-001..011`, `NLGCP-DATA-2026-001..004` (preserved unmodified).
- **New Phase 16 Datasets:** Assigned sequential IDs `NLGCP-DATA-2024-012+` (additional 2024 NIGNET dates/PPP truth), `NLGCP-DATA-2025-XXX` / `NLGCP-DATA-2026-005+` (newly acquired IGS/AFREF/Nigerian/field captures).

### 2.2 Mandatory Dataset Acquisition & Provenance Record

Every newly acquired dataset (IGS, BKG, CDDIS, OSGoF, Nigerian university, or field campaign) MUST generate an immutable acquisition record containing:

| Field | Requirement |
|---|---|
| `dataset_id` & `version` | Unique ID + semantic version (`v1.0.0`); immutable raw files never overwrite an existing version—re-downloads increment minor/major version |
| `source_institution` & `acquisition_url_or_authority` | Official source (e.g., `BKG IGS Data Center`, `OSGoF NIGNET`, `CDDIS`, `NLGCP Field Campaign`) and date/UTC of download or capture |
| `license_or_permission_basis` | Explicit data usage rights, citation requirement, or written authorization reference (e.g., `IGS Open Data Policy`, `OSGoF Academic MoU Ref #...`) |
| `station_metadata` | Station 4/9-char ID, monument DOMES/code, receiver model/firmware, antenna IGS code + radome, `ANTENNA: DELTA H/E/N` (`m`), sampling interval (`s`) |
| `coordinate_reference_status` | Controlled enum (`VERIFIED_IGS20_PPP_AR`, `VERIFIED_IGS20_SINEX`, `VERIFIED_IGS08_PPP_FLOAT`, `PROVISIONAL_UNVERIFIED`) + reference frame + coordinate epoch + 3D uncertainty (`mm`) |
| `sha256_manifest` | Complete SHA-256 digest and exact byte size of every raw file (`sha256sum` verified immediately upon acquisition and re-verified before every experiment) |
| `space_weather_context` | Observation date UTC, solar flux `F10.7`, daily max `Kp`, and station `ROTI` summary (populated post-QC) |

---

## 3. Experiment Identification, Configuration Versioning, and Logging

### 3.1 Unique Experiment Run Identifier

Every execution of a Phase 16 experiment MUST generate a globally unique, chronologically sortable run ID compatible with Phase 14D naming and `research/archive/schema/experiment.schema.json`:

```text
EXP-<SUBPHASE>-<PROTOCOL_NUM>-<YYYYMMDDTHHMMSSZ>-<SHORT_UUID6>
Example: EXP-16.1-03-20261215T093000Z-a4f81c
```

### 3.2 Mandatory Experiment Manifest (`experiment_manifest.json`)

Compatible with Technical Baseline Doc 23 (`schemas/experiment-manifest.example.yaml`) and B-00 `experiment.schema.json`, every run directory writes a frozen `experiment_manifest.json` containing:

1. **Identity:** `experiment_id`, `protocol_id` (e.g., `EXP-16.1-03`), `research_questions` (`["RQ-1"]`), `hypotheses` (`["H1"]`), `epistemic_tier` (`SOFTWARE_LOOPBACK` | `SYNTHETIC_NETWORK_IMPAIRMENT` | `ARCHIVED_CORS` | `FIELD_ROVER`), `execution_utc_start`, `execution_utc_end`.
2. **Software & Git Provenance:** `git_commit_sha`, `git_branch`, `git_working_tree_clean` (MUST be `True` for all publication-grade Phase 16 runs; dirty-tree runs are automatically flagged `NON_PUBLISHABLE_DRAFT`), Python version, OS/kernel version, and `uv`/`pip` lockfile SHA-256.
3. **Pinned External Scientific Tools:** Exact path, version string, commit/release tag, and binary `SHA-256` for:
   - `RTKLIB v2.4.2-p13` (`rnx2rtkp` `b4a96cd0…`, `convbin` `b575f81e…`, plus `str2str` / `rtkrcv` if used post-14E);
   - `PRIDE PPP-AR 3.2.8` (`pdp3`);
   - `ESA gLAB v6.0.0` (`gLAB_linux`).
4. **Input Provenance:** Full list of `{dataset_id, relative_path, sha256, byte_size, source_classification}` for every observation, navigation, precise product, and coordinate catalogue file.
5. **Configuration Provenance:** Complete serialized processing parameters (`rtklib.conf`, encoder config, `FalseFixGuardConfig`, impairment profile + PRNG seed) AND its deterministic `config_sha256` (canonical sorted JSON digest).
6. **Output & Analysis Traceability:** Exact list of generated output artifacts (`output_objects: [{path, sha256, bytes}]`), summary metrics JSON hash, and exact `analysis_script` path + commit hash used to evaluate the outputs.

### 3.3 Experiment Logging & Secret Redaction

- Every run writes structured JSONL logs (`run.log.jsonl`) and verbatim subprocess `stdout`/`stderr` captures (`rnx2rtkp.stderr`, `convbin.stderr`, `caster.log`).
- Environment snapshots are captured via `.venv/bin/nlgcp archive provenance capture-env`, strictly restricted to the non-secret allowlist (`LANG`, `LC_ALL`, `TZ`, `NLGCP_DATA_ROOT`, `RTKLIB_SOURCE`, `VIRTUAL_ENV`). Credentials, NTRIP passwords, and API tokens are programmatically stripped (`[REDACTED]`).

---

## 4. Recommended Directory Layout for Phase 16 Artifacts

All heavy Phase 16 outputs reside outside Git under `${NLGCP_DATA_ROOT}/processed/phase16/` (preserving existing `processed/phase14d-rtcm-validation/`, `processed/phase14d-scientific-closure-audit/`, `processed/rover-benchmark/`, and `raw/` completely untouched):

```text
${NLGCP_DATA_ROOT}/                                 # External research vault (NEVER in Git)
├── raw/                                            # IMMUTABLE — NEVER MODIFIED
│   ├── nignet-2011/                                # Existing preserved archives
│   ├── nignet-2024/                                # Existing preserved archives
│   └── phase16-acquired/                           # NEW Phase 16.2/16.3 raw acquisitions (read-only chmod a-w)
│       ├── igs-west-africa/                        # Verified IGS 30s & 1Hz RINEX + SINEX + acquisition.json
│       ├── precise-products-2024/                  # WUM/IGS SP3/CLK/BIA/ERP for multi-season PPP truth
│       └── field-campaigns-16.3/                   # Future physical rover raw logs (if Phase 16.3 authorized)
└── processed/
    ├── phase14d-rtcm-validation/                   # PRESERVED UNTOUCHED
    ├── phase14d-scientific-closure-audit/          # PRESERVED UNTOUCHED
    └── phase16/                                    # NEW ISOLATED PHASE 16 OUTPUT TREE
        ├── staging/                                # Read-only derived decompressed RINEX/nav (SHA-256 indexed)
        ├── phase16_1_software/                     # Software-based experiments (EXP-16.1-01 .. 10)
        │   └── EXP-16.1-03-20261215T093000Z-a4f81c/
        │       ├── experiment_manifest.json
        │       ├── hashes_manifest.sha256
        │       ├── environment_snapshot.json
        │       ├── configs/                        # Exact rtklib.conf, encoder_config.json, impairment.json
        │       ├── rtcm/                           # Generated & NTRIP-captured .rtcm3 streams
        │       ├── reconstructed/                  # convbin RINEX 3.02 outputs
        │       ├── solutions/                      # Direct (A) & RTCM (B) .pos files & -x 2 slip traces
        │       ├── logs/                           # run.log.jsonl, subprocess stderr/stdout
        │       └── summary.json                    # Per-run recalculated metrics
        ├── phase16_2_archived_cors/                # Multi-season & multi-baseline archived runs (EXP-16.2-01 .. 05)
        │   ├── pride_ppp_truth/                    # Independent PRIDE PPP-AR truth solutions + uncertainties
        │   └── EXP-16.2-01-.../
        ├── phase16_3_field_validation/             # Prospective physical rover runs (EXP-16.3-01 .. 04)
        └── phase17_statistical_analysis/           # Seeded statistical outputs, tables, and vector figures
            ├── statistical_diagnostics.json
            ├── statistical_results.json
            ├── tables/                             # Auto-generated Markdown/LaTeX tables
            └── figures/                            # Script-generated SVG/PDF/300-DPI PNG figures

/home/excellence/NLGCP/                             # Git repository (lightweight provenance & code only)
├── research/archive/                               # Existing B-00 registries (appended post-Phase 16)
│   ├── datasets/                                   # NLGCP-DATA-*.json
│   ├── experiments/                                # NLGCP-EXP-*.json
│   └── artifacts/artifacts_registry.json
└── docs/research/
    ├── phase15-empirical-research-design/          # Phase 15 deliverables (this directory)
    └── phase16-empirical-results/                  # Future Phase 16/17 reports (NOT created in Phase 15)
```

---

## 5. Reproducibility Verification Tiers & Archival Backup Protocol

### 5.1 Four-Level Reproducibility Verification Standard

Aligned with B-00 `repro_records.json` and the Phase 14D Scientific Closure Audit:

1. **Level 1 — Bit-Exact Deterministic Reproduction:** Re-running deterministic offline experiments (`EXP-16.1-01`, `16.1-03`, `16.1-08`, `16.2-01..03`) on identical inputs MUST produce identical `SHA-256` hashes for generated `.rtcm3` streams and `rnx2rtkp` `.pos` outputs (as verified `4/4` in Phase 14D closure audit).
2. **Level 2 — Independent Metric Recalculation:** An independent verification script (separate from the experiment runner) parses raw `.pos` and wire-capture logs from scratch and asserts `0` discrepancies (`> 1e-5 m`) against every summary table.
3. **Level 3 — Statistical Seed Reproduction:** Re-executing Phase 17 statistical analysis scripts with documented RNG seeds reproduces every bootstrap CI, $p$-value, and figure identically.
4. **Level 4 — Independent Environment Audit:** Exporting the Git commit tag + pinned tool manifest + dataset SHA-256 manifest + container/lockfile specification enables an external researcher to reconstruct the full pipeline and confirm numerical consistency.

### 5.2 Backup, Integrity Checking, and Long-Term Archival

- **Pre- and Post-Experiment Integrity Gate:** Run `.venv/bin/nlgcp archive verify --verify-nested` before starting any Phase 16 batch and immediately after completion (`exit 0`, `0` hash mismatches required).
- **3-2-1 Backup Strategy for Raw & Processed Research Artifacts:**
  - *Copy 1 (Active Local Vault):* `${NLGCP_DATA_ROOT}` on primary workstation with read-only permissions (`chmod -R a-w`) on `raw/` and completed run directories.
  - *Copy 2 (Local Secondary Media):* Encrypted external SSD mirror synchronized via `rsync --checksum` after each experimental subphase completes.
  - *Copy 3 (Off-Site Institutional / Cloud Cold Archive):* Encrypted off-site backup (university research repository / institutional cloud object storage) of raw acquisitions, final manifests, and Phase 17 analysis bundles; prior to journal submission, deposit non-restricted manifests, analysis scripts, and (where data-sharing permissions allow) anonymized derived `.pos`/summary datasets in a persistent DOI-minting repository (e.g., **Zenodo** or **OSF**) to satisfy journal FAIR data policies.
