# Repository, Git Lineage, and Environment Inventory

**Audit Timestamp:** 2026-12-08  
**Repository Path:** `/home/excellence/NLGCP`  
**Audit Mode:** Strictly read-only inspection (zero branches switched/created/deleted, zero source/raw/historical files modified, zero commits or pushes).

---

## 1. Git Repository State & Working-Tree Snapshot

| Property | Verified Value |
|---|---|
| Active Branch | `phase14/multignss-realtime-ntrip-validation` |
| `HEAD` Commit (Full SHA-1) | `a7330a2f3fda82c4bc15002a9380f3b9b89d974f` (`docs: preserve GitHub backup execution report`) |
| Pre-Existing Working-Tree Modifications (Preserved Untouched) | `M CURRENT_WORK.md`, `M EVIDENCE_INDEX.md`, `M PROJECT_STATUS.md`, `?? docs/reports/` *(Workstream A Technical Development Report deliverables from 2026-12-07)* |
| Git Tags | None (`git tag -l` returned empty) |
| Remote Backup Verification | `Excel-Tech1/NLGCP` (`13/13` remote branches synced as of `2026-12-04` at `7345899`; `a7330a2` & Workstream A `docs/reports/` local-only; see `docs/research/github_repository_audit/github_backup_execution_report.md`) |

### Recent Authoritative Commit Chain (`phase14/multignss-realtime-ntrip-validation`)
- `a7330a2` (`HEAD`): `docs: preserve GitHub backup execution report`
- `7345899`: `docs: preserve Phase 14E closure and Phase 14F planning records` (`41` files)
- `d1eef15`: `docs(phase14e): add 22-section validation report and update handoff, status, and evidence index`
- `ba2f3e8`: `feat(phase14e): add multi-GNSS RTCM, loopback NTRIP/str2str/rtkrcv, ROTI/DOP, and validation suite`
- `27fb3b7`: `docs(phase14d-audit): add 20-section scientific closure audit report and update records`
- `9950878`: `docs(phase14d): add 20-section validation report and update handoff, status, and evidence index`
- `5e2f5c4`: `docs(phase14c): update handoff, project status, and evidence index`
- `21c1bc9`: `docs(phase14b): update handoff, project status, and evidence index`
- `51ef8e1`: `Add vanilla orange accent to customer portal` (`integration/main-consolidation-pre-phase14`)
- `2706354`: `Complete NLGCP-E2E-01 integrated end-to-end system validation` (`research/nlgcp-14-day-beta-sprint`)

---

## 2. Protected Historical Git References (All Verified Intact)

### Six Protected Historical Branches
| Branch Reference | Verified SHA-1 | Role |
|---|---|---|
| `refs/heads/main` | `5b5217a0033191134effebe0027d4ee16f70de5f` | Protected primary base branch |
| `refs/heads/integration/main-consolidation-pre-phase14` | `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f` | Pre-Phase 14 consolidation baseline |
| `refs/heads/phase14/historical-replay-runtime` | `21c1bc9f411eebb020b6cff23967e41e3ca334b5` | Phase 14B historical RTCM replay milestone |
| `refs/heads/phase14/gnss-processing-integration` | `5e2f5c45c3993775dca8c42688c061e8ee5c6cd5` | Phase 14C raw RINEX-to-RTCM integration milestone |
| `refs/heads/phase14/generated-rtcm-positioning-validation` | `995087858ef3adec4892e28607987ff10ece8529` | Phase 14D generated-RTCM positioning milestone |
| `refs/heads/phase14d/scientific-closure-audit` | `27fb3b787745efeec75c7d3140edf7da7f72be44` | Phase 14D independent closure audit (origin of Phase 14E) |

### Four Pre-Phase 14 Backup Refs (`refs/backups/pre-phase14/*`)
- `refs/backups/pre-phase14/main` → `5b5217a0033191134effebe0027d4ee16f70de5f`
- `refs/backups/pre-phase14/phase13-customer-portal` → `51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f`
- `refs/backups/pre-phase14/phase13-operations-centre-dashboard` → `27063548e490fa67f5af974a9745d959718031f1`
- `refs/backups/pre-phase14/research-nlgcp-14-day-beta-sprint` → `27063548e490fa67f5af974a9745d959718031f1`

---

## 3. Codebase & Documentation Footprint

Exact file inventory across tracked/workspace directories (excluding `.git`, `node_modules`, `.next`, `.venv`, `__pycache__`, `build`, cache directories):

| Category | Exact Count | Breakdown |
|---|---:|---|
| **Total Code Files** | **461** | `.py`: `323`, `.tsx`: `84`, `.go`: `22`, `.ts`: `20`, `.c`: `6`, `.css`: `2`, `.h`: `1`, `.cpp`: `1`, `.sql`: `1`, `.mjs`: `1` |
| Non-Test Source Files | **356** | Across `apps/`, `services/`, `research/`, `database/`, `scripts/` (`15` Python packages in `pyproject.toml`, `307` strict `mypy` targets) |
| Automated Test Files | **105** | Python (`pytest`: `945` tests in full `RTKLIB_SOURCE` run), Frontend (`Vitest`: `12` files / `66` tests), Go (`30+` tests), CTest (`1/1`) |
| Documentation Files (`docs/`) | **195** | Baseline v1.0 (`24` docs + `12` ADRs + `6` diagrams + `5` runbooks + `2` schemas), phase docs (`10`), sprint reports (`20`), research reports (`73`), Workstream A technical report + `4` appendices + `8` diagrams (`15`), project/operations/architecture/thesis docs |
| Machine-Readable Archive Records (`research/archive/`) | **51** | `21` dataset JSONs, `17` experiment JSONs, `6` JSON Schemas, `4` validation registers (`findings`, `limitations`, `publication_evidence_map`, `security_findings`), `2` provenance files (`software_inventory`, `environment_snapshot`), `1` artifacts registry (`24` artifacts + `311` nested B-02 outputs), `1` repro records file (`6` records) *(total 52 files including schemas)* |

---

## 4. External Data Directories & Mount Status (Explicitly Audited)

| External Path | Expected Role | Mount / Accessibility Status in Current Sandbox (2026-12-08) | Evidence Impact |
|---|---|---|---|
| `${NLGCP_DATA_ROOT}` (`/home/excellence/nlgcp-data`) | Immutable raw GNSS archives (`incoming/`, `raw/`, `external-products/`, ~23 GiB) and processed validation output bundles (`processed/phase14d-*/`, `processed/phase14e-*/`, `processed/rover-benchmark/`, `processed/e2e-validation/`, etc.) | **`UNMOUNTED / NOT ACCESSIBLE`** (`ls: cannot access '/home/excellence/nlgcp-data': No such file or directory`) | Raw binaries and external JSON summaries (`phase14e_validation_summary.json` SHA-256 prefix `440c40afae9f…`) cannot be re-hashed in this sandbox. All metrics are transcribed strictly from committed signed closure audit records (`7345899`, `d1eef15`, `27fb3b7`, `research/archive/`). Per-run fields residing exclusively in the unmounted JSON (e.g., individual non-zero `wall_s` for the 31 fresh Phase 14E runs, per-run Direct `est-stec` FIX counts) are explicitly marked unavailable rather than interpolated. |
| `/home/excellence/RTKLIB` (`RTKLIB_SOURCE`) | Pinned unmodified `RTKLIB v2.4.2-p13` C source tree (`71db0ffa…`) | **`UNMOUNTED / NOT ACCESSIBLE`** | Pinned compiled binaries `/home/excellence/.local/bin/{rnx2rtkp,convbin,str2str}` **were accessible** and SHA-256 verified directly on host during this audit. |
| `/opt/gLAB` | Unmodified `ESA / gAGE-UPC gLAB v6.0.0` (`gLAB_linux`, `source/core/input.c`) | **`UNMOUNTED / NOT ACCESSIBLE`** | Cross-decoding results transcribed strictly from signed B-07, Fixed-VRS, and E2E-01 audit reports and `software_inventory.json`. |
| `/home/excellence/.PRIDE_PPPAR_BIN/pdp3` | Unmodified `PRIDE PPP-AR 3.2.8` (`4907bfe5…`) | Referenced in environment (`PRIDE_PPPAR_BIN`) | Coordinate/ZTD truth results transcribed from committed CSV catalogues (`b04_station_coordinate_catalogue.csv`, `igs20_2024_station_coordinate_catalogue.csv`) and B-04/Phase 3 reports. |
| Workspace `data/` (`data/{raw,metadata,processed,validation}/.gitkeep`) | Repository directory placeholders | Present (empty placeholders by `ADR-009` design; raw data lives outside Git) | Confirms zero raw GNSS datasets committed to Git. |

---

## 5. Verified Software & Experimental Runtime Environment

Sources: `research/archive/provenance/software_inventory.json`, `research/archive/provenance/environment_snapshot_2026-11-26.json`, `compose.yml`, `pyproject.toml`, `apps/web/package.json`, `services/gnss-ingestor/go.mod`, `docs/reports/appendices/Appendix_C_Technical_Evidence_Register.md`, and direct SHA-256 verification.

| Component | Exact Version | Pinned Commit / Image | Verified SHA-256 |
|---|---|---|---|
| Host OS / Kernel | Ubuntu 24.04.1 LTS / Linux `7.0.0-28-generic` (`x86_64`) | N/A | Recorded in `environment_snapshot_2026-11-26.json` |
| Python & Core Packages | Python `3.12.3`; `fastapi 0.141.1`, `numpy 2.5.3`, `matplotlib 3.11.1`, `PyYAML 6.0.3`, `pytest 8.4.2`, `mypy 1.20.2`, `ruff 0.16.4`, `pydantic-settings >=2.7,<3`, `uvicorn >=0.34,<1`, `alembic >=1.14,<2`, `psycopg[binary] >=3.2,<4` | `python:3.12-slim` (`USER 65532:65532`) | `.venv` / `pyproject.toml` |
| Go Toolchain | `go1.25.6 linux/amd64` (host); `go 1.24` (`go.mod`) | `golang:1.24-alpine` → `alpine:3.22` (`USER nlgcp`) | `services/gnss-ingestor/go.mod` (zero external deps) |
| Frontend Stack | `Node v20.20.2`, `npm 10.8.2`, `next 16.3.2`, `react 19.2.8`, `typescript 6.0.3`, `eslint 9.39.5`, `vitest ^3.2.7` | `node:20-alpine` (`USER node`) | `apps/web/package.json` |
| C/C++ Toolchain | `gcc`/`g++ 13.3.0`, `cmake 3.28.3` (C17 / C++20) | N/A | `services/nrtk-engine/CMakeLists.txt` |
| Container Services (`compose.yml`) | `Docker 29.4.3`, `Docker Compose v2.5.0` | `postgis/postgis:17-3.5` (`127.0.0.1:15432`), `nats:2.11-alpine` (`4222`/`8222`), `redis:8-alpine` (`16379`) | All host ports bound strictly to `127.0.0.1` |
| **RTKLIB `rnx2rtkp`** | `v2.4.2-p13` (unmodified) | `71db0ffa0d9735697c6adfd06fdf766d0e5ce807` | `b4a96cd0d5ffc00b44dab3a4fda214318c9f69cccee52128aec8bc26ad4f7d21` *(verified firsthand)* |
| **RTKLIB `convbin`** | `v2.4.2-p13` (unmodified) | `71db0ffa0d9735697c6adfd06fdf766d0e5ce807` | `b575f81ead50bd94184364d7b5d828874878737dc527c849ff751137ac08e278` *(verified firsthand)* |
| **RTKLIB `str2str`** | `v2.4.2-p13` (unmodified) | `71db0ffa0d9735697c6adfd06fdf766d0e5ce807` | `fe60cfeed9c5821444796fcad559dea69df381e10c76f7ae44722f2db1ca21b8` *(verified firsthand)* |
| **RTKLIB `rtkrcv`** | `v2.4.2-p13` (unmodified, isolated build) | `71db0ffa0d9735697c6adfd06fdf766d0e5ce807` | `2b1f2e52a856538dfbc8b869a23e83808e345fb5e9d12332256e6968f97fe8d0` *(closure audit)* |
| **PRIDE PPP-AR `pdp3`** | `3.2.8` (unmodified) | `4907bfe5ba1e9d9faf90414fcf7a2bed5ad44695` | `9e526f55c5ac9b611cc3ba42ae3be7ac34f2f0f31dd32f8a08e9ca55b908ccb7` (`178,876 B`) |
| **ESA/gAGE-UPC gLAB** | `6.0.0` (unmodified) | `NOT_RECORDED` (`/opt/gLAB`) | `ca530155b5f64d9b45e841a0be4ca424d92091f3712754b436fc07cb16931eb8` (`input.c`: `16fd82ea…`) |
| **`pyrtcm`** | `1.2.1` (BSD-3-Clause) | `.venv` package (Phase 14E companion audit) | Verified in `EV14E-02` (`355/355` synthetic frames) |
| **`CRX2RNX` / `RNX2CRX`** | `ver.4.2.0` | Host `/usr/local/bin/` | `CRX2RNX`: `450dc590…`; `RNX2CRX`: `47d7d923…` |
