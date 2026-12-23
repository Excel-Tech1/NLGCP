# Phase 02A — FastAPI Container Stabilisation

- Date: 2026-12-11
- Repository: `/home/excellence/NLGCP`
- Branch: `phase14/multignss-realtime-ntrip-validation`
- Baseline HEAD: `8669f2268bf0567f00115d82ffaade1ef0ba3267`
- Status: implementation and validation complete; this report is the Phase 02A deliverable.
- Scope: repair and validate the existing read-only FastAPI container only.

## 1. Original Failure and Root Cause

The existing API image built successfully but failed at container startup/import:

```text
ModuleNotFoundError: No module named 'nlgcp_rtcm_generation'
```

Reproduction used the pre-Phase 02A image `nlgcp-api-phase01-audit` and an import check equivalent to:

```bash
docker run --rm nlgcp-api-phase01-audit python -c "import nlgcp_api.main"
```

The pre-fix image contained only the `nlgcp_api` package:

- Built wheel: `34,962 B`.
- Installed package contents: `nlgcp_api` only.
- `/app` contents: `pyproject.toml` only.
- The API required `nlgcp_rtcm_generation.registry`, but that package was not present.
- `nlgcp_rtcm_generation.framing` also imports `nlgcp_rtcm_replay`, so replay had to be included as part of a complete RTCM generation dependency.
- The required station CSVs and security register were not copied into the image.
- `_REPO_ROOT = Path(__file__).resolve().parents[4]` resolved outside the repository inside the image.
- The root `pyproject.toml` declared the repository-wide package set, but the Dockerfile copied only `apps/api/src` plus the root metadata.
- `.dockerignore` excluded `research`, including both RTCM packages and the security register.
- Container dependencies were unpinned; the old image resolved FastAPI `0.167.0` while the working local runtime used `0.141.1`.

Consequences:

- Container startup/import failed.
- The image could not serve `/health` or any API route.
- Even if imported, station and security endpoints would not have had authoritative assets.
- Local source execution passed because the repository checkout supplied both the RTCM packages and asset files.

## 2. Resolution Overview and Files Changed

The fix introduces an explicit API container distribution rather than reusing the repository-wide package metadata.

Modified tracked files:

- `.dockerignore`: allowlists only required API/RTCM source and assets.
- `.github/workflows/ci.yml`: adds the `api-container` build/smoke-test job.
- `apps/api/Dockerfile`: multi-stage wheelhouse build, runtime install, asset copy, non-root user, healthcheck.
- `apps/api/src/nlgcp_api/config.py`: adds `api_assets_root`.
- `apps/api/src/nlgcp_api/v1_router.py`: uses fail-closed asset resolution.
- `pyproject.toml`: adds `tests/container` to pytest testpaths and mypy paths.

New untracked files:

- `apps/api/pyproject.toml`: API-only distribution metadata.
- `apps/api/requirements.lock`: pinned 20-package runtime lock.
- `apps/api/src/nlgcp_api/assets.py`: asset resolution and validation.
- `apps/api/tests/test_assets.py`: four asset/security-gate tests.
- `apps/api/tests/test_container_contract.py`: three runtime/OpenAPI contract tests.
- `tests/container/test_api_container.py`: opt-in Docker smoke test.

Tracked diff summary before staging:

```text
6 files changed, 122 insertions(+), 27 deletions(-)
```

No scientific algorithms, raw GNSS data, historical results, Phase 14E records, secrets, or protected Git refs were changed. The public API surface remains 15 paths with the existing read-only contract.

## 3. Safe Packaging Strategy

### 3.1 API distribution

`apps/api/pyproject.toml` builds a single wheel named `nlgcp-api` containing:

- `src/nlgcp_api`
- `src/nlgcp_rtcm_generation`
- `src/nlgcp_rtcm_replay`

Direct runtime dependencies are pinned:

```text
fastapi==0.141.1
pydantic-settings==2.15.0
uvicorn[standard]==0.52.4
```

The full runtime dependency closure is pinned to the versions verified in the local `.venv`:

```text
annotated-doc==0.0.5
annotated-types==0.8.0
anyio==4.14.2
click==8.4.2
fastapi==0.141.1
h11==0.16.0
httptools==0.8.0
idna==3.19
pydantic==2.13.4
pydantic-core==2.46.4
pydantic-settings==2.15.0
python-dotenv==1.2.3
pyyaml==6.0.3
starlette==1.6.0
typing-extensions==4.16.0
typing-inspection==0.4.4
uvicorn==0.52.4
uvloop==0.22.1
watchfiles==1.2.0
websockets==17.0.1
```

### 3.2 Why `nlgcp_rtcm_replay` is included

The API directly imports the RTCM generation registry. The packaging is complete only when that package's import closure is available:

```text
nlgcp_rtcm_generation.framing -> nlgcp_rtcm_replay
```

Including both avoids a container that imports the registry but fails when the generation package is exercised more deeply.

### 3.3 Dockerfile design

`apps/api/Dockerfile` uses a two-stage build:

1. Builder stage:
   - Copies only `apps/api/pyproject.toml`, `apps/api/requirements.lock`, and the three package source trees.
   - Builds the `nlgcp-api` wheel with `pip wheel --no-deps`.
   - Builds all dependencies into `/wheels` from the pinned lock.
2. Runtime stage:
   - Installs offline with `--no-index --find-links=/wheels`.
   - Uses `--no-compile`; the final image contains no pycache files.
   - Copies only the three required assets to `/app/assets`.
   - Sets `NLGCP_API_ASSETS_ROOT=/app/assets`.
   - Drops to UID/GID `65532:65532`.
   - Exposes port `8000`.
   - Adds a Python `urllib` healthcheck against `/health`.
   - Starts `uvicorn nlgcp_api.main:app --host 0.0.0.0 --port 8000`.

No `PYTHONPATH` workaround is used. No repository root metadata is installed at runtime.

### 3.4 Build context restriction

`.dockerignore` was changed from broad exclusion to an allowlist for the packages and assets the image needs. The final build context transferred `4.50 kB` and excluded:

- `.git`, `.github`, `.env`, logs.
- `data`, `storage`, raw archives.
- Tests and node/build caches.
- Unrelated research content except:
  - `research/rtcm_generation/src/**`
  - `research/rtcm_replay/src/**`
  - `research/archive/validation/security_findings_register.json`
  - `docs/research/b04_station_coordinate_catalogue.csv`
  - `docs/research/igs20_2024_station_coordinate_catalogue.csv`

This keeps raw GNSS data and large archives out of the image.

### 3.5 Local workflow preservation

The root `pyproject.toml` remains the source-development configuration. Its package declarations are unchanged. Only pytest testpaths and mypy paths were extended to include `tests/container`. Local editable imports continue to work from the repository checkout.

## 4. Authoritative Asset Management

The API depends on three read-only assets:

| Asset | Repository path | Content | SHA-256 |
|---|---|---|---|
| B-04 station catalogue | `docs/research/b04_station_coordinate_catalogue.csv` | 18 rows / 9 unique stations | `6fbff92e0709626ae427ef61d64e28bdb2553845cac536f245608dca63bc5451` |
| IGS20 2024 station catalogue | `docs/research/igs20_2024_station_coordinate_catalogue.csv` | 4 rows / 4 stations | `7e31d6a617a6f96561e9aea4eefabcb3f7f802e966c0eb479fa344fe42b10f5a` |
| Security findings register | `research/archive/validation/security_findings_register.json` | 14 findings / 13 OPEN | `fb4e48230695b4f01b56af6126d95db53d650c867b11f538a32185702c545957` |

Combined authoritative station count: `13` unique stations.

Security severity counts remain:

```text
CRITICAL: 2
HIGH: 4
MEDIUM: 4
LOW: 3
INFORMATIONAL: 1
Total: 14
Open: 13
Verified lab control: 1
```

### 4.1 Resolution behavior

`apps/api/src/nlgcp_api/assets.py`:

- Defines the three required relative asset paths.
- Uses `NLGCP_API_ASSETS_ROOT` when configured.
- Otherwise searches parent directories for a source checkout containing all three assets.
- Rejects absolute paths and `..` traversal.
- Requires a real file after strict resolution.
- Raises `AssetUnavailableError` for missing, unreadable, or invalid assets.

`Config.Settings` now includes:

```python
api_assets_root: Path | None = None
```

Because the settings prefix is `NLGCP_`, the effective environment variable is:

```text
NLGCP_API_ASSETS_ROOT
```

### 4.2 Fail-closed API behavior

`apps/api/src/nlgcp_api/v1_router.py` no longer derives `_REPO_ROOT` from the module location. Station, diagnostics, and scientific-readiness handlers catch `AssetUnavailableError` and return:

```json
{"detail": "Required API reference assets are unavailable"}
```

with HTTP status `503`.

Verified behavior:

- Source checkout: station count `13`; security summary `{total: 14, open: 13}`.
- Empty asset root: `/api/v1/stations`, `/api/v1/stations/OSGF`, `/api/v1/diagnostics`, and readiness return `503`.
- Partial assets: station catalogue can work independently while security/readiness fail closed.
- Invalid security JSON: diagnostics returns `503`.
- No temporary or absolute asset paths appear in error responses.

No synthetic catalogues, zero-valued security summaries, or silent fallbacks are used.

## 5. Docker Build and Startup

Final build command:

```bash
docker build --no-cache -f apps/api/Dockerfile -t nlgcp-api-phase02a-local .
```

Build evidence:

- Build log: `/tmp/opencode/docker-api-phase02a-build-clean.log`
- Resolved base: `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
- Build context: `4.50 kB`
- API wheel: `nlgcp_api-0.1.0-py3-none-any.whl`
- Wheel size: `96,836 B`
- Wheel SHA-256: `4ec4ceba51436da895aa34ca573aa20161d03ee49a05b26fb6b0c81d49e2ea76`
- Dependencies installed from `/wheels` with no network/index access at runtime.

Final image inspection:

- Image: `nlgcp-api-phase02a-local`
- Image ID: `sha256:7c369e79819c88390563e5252f9cd9d64a9d3d58b35a434fa44648bce3ee3173`
- Created: `2026-12-11T13:51:54.864490351+01:00`
- Size: `62,847,881 B`
- User: `65532:65532`
- Python: `3.12.16`
- Exposed port: `8000/tcp`
- Environment: `NLGCP_API_ASSETS_ROOT=/app/assets`
- Command: `uvicorn nlgcp_api.main:app --host 0.0.0.0 --port 8000`
- Healthcheck: Python `urllib` request to `http://127.0.0.1:8000/health`
- Image inspection evidence: `/tmp/opencode/api-image-inspect-phase02a.json`

The image process binds `0.0.0.0` inside its own network namespace. This is normal container behavior; the validation did not publish the port on a non-loopback host interface.

### 5.1 Container runtime contract

The smoke test started the image with:

```bash
docker run --rm -d \
  -p 127.0.0.1::8000 \
  --read-only \
  --tmpfs /tmp \
  nlgcp-api-phase02a-local
```

This verifies:

- The image runs as non-root.
- The root filesystem can be read-only.
- Only the loopback host interface is used.
- The container becomes healthy without an external database, NATS, Redis, or live correction service.
- The runtime package set imports successfully.

## 6. API Behaviour and Contract

OpenAPI still exposes exactly 15 paths:

```text
/health
/api/v1/stations
/api/v1/stations/{station_id}
/api/v1/health/summary
/api/v1/diagnostics
/api/v1/diagnostics/errors
/api/v1/correction/engine/status
/api/v1/correction/rtcm/stats
/api/v1/caster/status
/api/v1/readiness/scientific
/api/v1/station-monitor/status
/api/v1/replay/status
/api/v1/processing/status
/api/v1/validation/phase14e/status
/api/v1/nrtk/status
```

Validated behavior:

- All GET routes return `200` with authoritative assets present.
- Unknown station `/api/v1/stations/NONEXISTENT99` returns `404`.
- POST `/api/v1/replay/status` returns `405`.
- Stations response count is `13`.
- Diagnostics security summary is `{total: 14, open: 13}`.
- Scientific readiness remains:
  - `operational_approved: false`
  - `operational_classification: FORBIDDEN`
  - `phase7_operational_vrs_mode: VRS_GEOMETRY_ONLY`
  - `phase12_network_boundary: 127.0.0.1_LOOPBACK_ONLY`
- All operational-status endpoints report `operational_approved: false`.
- GET response bodies contain none of:
  - `/home/`
  - `/Users/`
  - `C:\Users`
  - `CHANGE_ME`
  - `password`
  - `secret`

No route was added, removed, or made writable. The API remains separated from correction transport and does not claim operational approval.

## 7. Test Coverage

### 7.1 New tests

`apps/api/tests/test_assets.py` (4 tests):

- Authoritative station and security counts.
- Missing assets fail closed with `503`.
- Partial assets keep station and security gates independent.
- Invalid security register fails closed.

`apps/api/tests/test_container_contract.py` (3 tests):

- Runtime imports of API, RTCM generation registry, and RTCM replay framing.
- OpenAPI exposes 15 paths.
- API remains read-only and operational approval remains false.

`tests/container/test_api_container.py` (1 opt-in test):

- Builds no image itself; runs `NLGCP_API_IMAGE` or `nlgcp-api-phase02a-local`.
- Requires `NLGCP_API_CONTAINER_TEST=1`.
- Starts a read-only, non-root container on a loopback-published port.
- Waits for health, checks all GET paths, asset counts, security counts, read-only behavior, gate values, and path/secret leakage.
- Cleans up the container and emits logs on failure.

### 7.2 Commands and results

Latest saved results:

```text
.venv/bin/python -m pytest apps/api/tests -q
44 passed in 4.61s

NLGCP_API_CONTAINER_TEST=1 \
NLGCP_API_IMAGE=nlgcp-api-phase02a-local \
.venv/bin/python -m pytest tests/container -q
1 passed in 16.58s

.venv/bin/python -m ruff check .
All checks passed!

.venv/bin/python -m mypy
Success: no issues found in 311 source files
```

Saved evidence:

- `/tmp/opencode/pytest-api-phase02a.log`
- `/tmp/opencode/pytest-container-phase02a.log`
- `/tmp/opencode/ruff-phase02a.log`
- `/tmp/opencode/mypy-phase02a.log`

The API test count increased from the Phase 01 baseline of 37 passing tests to 44 passing tests after adding the seven API-level tests.

### 7.3 CI integration

`.github/workflows/ci.yml` adds a sixth job, `api-container`:

- Checks out the repository.
- Installs Python 3.12 and `pytest==8.4.2`.
- Builds `nlgcp-api:ci` from `apps/api/Dockerfile`.
- Runs the container smoke test with `NLGCP_API_CONTAINER_TEST=1` and `NLGCP_API_IMAGE=nlgcp-api:ci`.

Local YAML validation:

```text
jobs: python, go, cpp, web, compose-config, api-container
api-container steps: 5
```

Evidence: `/tmp/opencode/ci-yaml-phase02a.log`.

The workflow was parsed locally, but no GitHub Actions execution occurred in this environment.

## 8. Verification Evidence

### 8.1 Acceptance matrix

| Requirement | Result | Evidence |
|---|---|---|
| Image builds without source-tree hacks | PASS | Final Docker build log |
| Container starts and becomes healthy | PASS | Container smoke test |
| All 15 API paths are present | PASS | OpenAPI and smoke assertions |
| All GET paths return `200` | PASS | Container smoke test |
| Unknown station returns `404` | PASS | Container smoke test |
| POST returns `405` | PASS | Container smoke test |
| Authoritative assets are packaged | PASS | Image asset copies and station count 13 |
| Security counts are correct | PASS | `{total: 14, open: 13}` |
| Missing assets fail closed | PASS | Manual missing-root run and tests |
| No secret/absolute-path leakage | PASS | Smoke test string checks |
| Existing API tests pass | PASS | 44 passed |
| Source runtime behavior preserved | PASS | Local smoke tests |
| Operational approval remains false | PASS | Contract and smoke tests |
| No public interface exposed during validation | PASS | Loopback port publishing only |
| No staged/committed changes | PASS | `git diff --cached` empty |

### 8.2 Missing-asset container evidence

A separate container was started with the same image and `NLGCP_API_ASSETS_ROOT=/app/assets-missing`:

- `/health`: `200`, proving liveness remains independent.
- `/api/v1/stations`: `503`
- `/api/v1/diagnostics`: `503`
- `/api/v1/readiness/scientific`: `503`

All error bodies:

```json
{"detail": "Required API reference assets are unavailable"}
```

Evidence files:

- `/tmp/opencode/missing-stations.json`
- `/tmp/opencode/missing-diagnostics.json`
- `/tmp/opencode/missing-readiness.json`

### 8.3 Local source smoke

The local source runtime was checked after the changes:

- 15 OpenAPI paths.
- All GET routes `200`.
- Unknown station `404`.
- POST `405`.
- Stations `13`.
- Security summary `{total: 14, open: 13}`.
- Readiness `operational_approved: false`.

This confirms that the container-specific packaging did not alter local source behavior.

### 8.4 Other checks

```text
docker compose config --quiet
exit=0

git diff --check
exit=0
```

Evidence:

- `/tmp/opencode/compose-config-phase02a.log`
- `/tmp/opencode/git-diff-check-phase02a.log`

No staging, commit, push, reset, clean, stash, amend, or rebase was performed.

## 9. Limitations and Risks

### 9.1 Full repository test suite

The full pytest suite was not rerun for Phase 02A. Phase 01 evidence showed the suite was not reproducibly green:

- A 420s full run reached `894/945` before tool timeout.
- The remaining run reported `52 passed, 1 failed`.
- `test_str2str_and_rtkrcv_loopback_when_binaries_available` is flaky; it passed in isolation once and then failed three times.

The API acceptance tests, container smoke test, Ruff, and mypy all pass. A green full-repository run remains outstanding and `945/945` must not be claimed until reproduced.

### 9.2 Supply-chain pinning

- `apps/api/Dockerfile` uses the mutable tag `python:3.12-slim`; the final build resolved digest `sha256:5b5fe805...`, but the Dockerfile does not pin that digest.
- `apps/api/requirements.lock` pins versions but does not include hashes.
- The new CI job builds and smoke-tests the image but does not run an image vulnerability scanner or secret scanner.
- SEC-10 and related supply-chain findings remain open.

### 9.3 Runtime limitations

- The local source environment is Python `3.12.3`; the container is Python `3.12.16`. Both are Python 3.12 and resolve the same pinned dependencies, but byte-level reproducibility is not guaranteed.
- Assets are read on request rather than cached. The files are small, but this is not optimised for high request rates.
- Asset hashes are recorded in this report and checked manually; they are not enforced by a runtime hash manifest.
- Updating an authoritative asset requires rebuilding the image to change container behavior.
- The image still installs `pip` in the runtime stage; this is not a functional issue but increases the image and attack surface.
- The API has no authentication by design at this phase and remains loopback-gated.
- No database, NATS, Redis, live NTRIP, correction transport, or scientific processing is wired into the image.
- The container test exercises normal startup and fail-closed asset behavior, but not every possible corrupted-asset variant.
- The `api-container` CI job has not run on GitHub Actions.

### 9.4 Scope limits

Phase 02A deliberately did not:

- Add public deployment or authentication.
- Add Kubernetes, billing, live NIGNET, NTRIP, or correction streaming.
- Implement operational VRS/NRTK.
- Change scientific algorithms or geodetic reference frames.
- Modify raw GNSS data or historical experiment records.
- Modify Phase 14E records.
- Change `OPERATIONAL_APPROVED = FORBIDDEN` or the loopback boundary.

## 10. Recommended Next Task

Recommended next task: **Phase 02B — container supply-chain hardening and Compose runtime integration**, after explicit approval and without starting it as part of Phase 02A.

Recommended sequence:

1. Pin the base image to an immutable digest.
2. Add hash-locked Python dependencies and verify wheel hashes during build.
3. Add image vulnerability and secret scanning to CI.
4. Wire the API into Compose with explicit health/dependency configuration while keeping the API loopback-gated.
5. Keep the API read-only, non-root, and independent of correction transport.
6. Re-run the full repository suite and resolve or quarantine the flaky RTKLIB loopback test with documented evidence.

Phase 02B must not relax the operational or scientific gates.

## Appendix A — Commands Run

```bash
# Full API test suite
.venv/bin/python -m pytest apps/api/tests -q

# Container smoke test
NLGCP_API_CONTAINER_TEST=1 \
NLGCP_API_IMAGE=nlgcp-api-phase02a-local \
.venv/bin/python -m pytest tests/container -q

# Lint and types
.venv/bin/python -m ruff check .
.venv/bin/python -m mypy

# Final image build
docker build --no-cache -f apps/api/Dockerfile -t nlgcp-api-phase02a-local .

# Image metadata
docker image inspect nlgcp-api-phase02a-local

# Compose and whitespace checks
docker compose config --quiet
git diff --check
```

## Appendix B — Final Worktree State

Modified tracked files:

```text
.dockerignore
.github/workflows/ci.yml
apps/api/Dockerfile
apps/api/src/nlgcp_api/config.py
apps/api/src/nlgcp_api/v1_router.py
pyproject.toml
```

New untracked Phase 02A files:

```text
apps/api/pyproject.toml
apps/api/requirements.lock
apps/api/src/nlgcp_api/assets.py
apps/api/tests/test_assets.py
apps/api/tests/test_container_contract.py
tests/container/test_api_container.py
```

Preserved unrelated untracked artifacts:

```text
docs/reports/.~lock.NLGCP_Technical_Development_and_Implementation_Report_2026.docx#
research/publications/publication-01-architecture/.~lock.manuscript.docx#
research/sprint-2026/PHASE_00C_GIT_PRESERVATION_REPORT.md
research/sprint-2026/PHASE_01_REPOSITORY_AUDIT.md
rtkrcv.nav
```

No changes were staged or committed.
