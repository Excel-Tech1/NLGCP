# Phase 5 — Controlled Azure Research Deployment Report (Authorisation Gate)

**Status at writing: DEPLOYMENT NOT EXECUTED.** This document records Stages 0–5 (verification, supply-chain attempt, read-only Azure attempt, local package preparation) and stops at the Stage 5 authorisation gate. No files were transferred to Azure, no remote directories/secrets/services were created or modified, and no Azure configuration was changed. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## 1. Executive Summary

Local readiness is established: all three images build from the exact working tree, Compose/NGINX validate, and the full test suites pass on current code. Two gate items block deployment authorisation today: **D02 (SEC-10 scanner evidence)** — no scanner is available in this environment, installs are prohibited, and CI cannot be triggered for this uncommitted tree without a push; and **D03/D05/D06 (Azure host verification)** — SSH to the recorded VM address timed out from this sandbox (consistent with the NSG source restriction and/or VM state; indistinguishable from here). The verified deployment package (976 files, SHA-256 `7e11528c…`) is staged **locally only** in `/tmp/opencode/phase5-package/`, ready to transfer on approval.

## 2. Exact Source Revision and Deployment Manifest

Branch `phase14/multignss-realtime-ntrip-validation`, HEAD `870994ba2371f82c9d0186af9022b2f2902321a9` — with the critical caveat that the deployable source is the **working tree**, not HEAD: 26 modified tracked files (Phase 1 + Phase 3 sprints + handoffs) and 15 untracked files (new routes/modules/tests/reports/scripts) on top of HEAD. The manifest at `/tmp/opencode/phase5-package/PACKAGE-MANIFEST.json` (976 files, per-file SHA-256, modified/untracked lists, image IDs, lockfile hashes) is the authoritative source record. Package tarball: `nlgcp-phase5-package.tar.gz`, 17 MB, SHA-256 `7e11528cef80ab009a3d5a1a52ec490002235a6c9280f259e49123b1d0de8d03`. Exclusions verified: no `.env*` beyond tracked `*.example` templates, no `.pem`/key files, no `node_modules`/`.next`/caches (gitignored), ingestor sources present.

## 3. Repository State Before and After

Before: HEAD `870994b`, synced with origin; Phase 1+3 modifications + preserved `tsconfig.tsbuildinfo` modification + preserved untracked reports (Phase 1/2/3/4 + original audit). After Stages 0–5: identical except this report (untracked) and local `/tmp` package artifacts. Nothing staged or committed (verified §23/§19 below equivalent — final git state in §16 of the tasking response). Local disk: 116 GB available on the build host.

## 4. Azure VM Verification — **BLOCKED**

One read-only SSH attempt was made to the recorded address (`nlgcpadmin@4.221.177.13`, key file present locally with mode 0400 — contents never read/printed; host-key checking confined to a `/tmp` known_hosts). Result: **connection timed out before authentication**. This is consistent with (a) the recorded NSG source restriction `98.97.77.183/32` not matching this sandbox's egress, (b) the VM being stopped, or (c) the historical public IP having changed — indistinguishable from here, and no workaround was attempted. Consequently VM existence/state, Ubuntu version, CPU/RAM, disk, Docker versions, listeners, firewall, and data-root contents are all **NOT VERIFIED**. No Azure CLI/resource inspection was performed. Historical record (unverified): `nlgcp-research-vm`, Ubuntu 24.04, 2 vCPU/8 GB/64 GB, South Africa North, ~$0.127/hr historical compute estimate (not a current quote).

## 5. NSG and Host Firewall Evidence — **NOT VERIFIED**

No evidence could be obtained (SSH unreachable; no IaC in repo). Repository configuration *requires* loopback-only application binding (`BIND_ADDRESS=127.0.0.1` default, deploy compose) and the runbook mandates NSG deny-except-SSH-from-approved-source before any deployment — but live enforcement is unconfirmed. This is gate item D03 and remains **BLOCKED** until verified from an approved source (or via Azure portal/CLI by the owner).

## 6. Disk and Data-Root Evidence — **NOT VERIFIED (mechanism VERIFIED LOCALLY)**

The preflight mechanism itself is implemented and tested (Phase 3 + §14 re-runs), and the CLI passes against the local fixture root. The Azure host's filesystem, capacity, existing contents, ownership, and dataset inventory are unknown (SSH blocked). D05/D06 cannot pass until inspected on the VM; no remote directory was created or modified in this sprint.

## 7. SEC-10 Scanner Results — **BLOCKED**

No scanner evidence exists for this tree. `trivy`, `gitleaks`, `pip-audit`, `codeql`, and `gh` are all absent from this environment and installing them is prohibited by the sprint rules. The repository CI workflow (`.github/workflows/security.yml`: CodeQL, Trivy fs/config/image, gitleaks) triggers on push to `main`, PRs, and a weekly cron — it cannot scan the current *uncommitted* tree, and pushing is prohibited in this sprint. Findings by severity: **unknown (missing scan ≠ clean scan)**. D02 therefore BLOCKS deployment authorisation until a scan is executed in an approved networked environment (CI on a committed revision, or a networked host) and attached to the deployment record.

## 8. Secret-Generation Verification (procedure only — nothing generated on Azure)

Approved procedure, ready to execute post-approval on the VM: generate supervisor password (≥12 chars, via existing generator script on-host), an independent random read token and an independent random control token (distinctness enforced by the proxy at runtime, §2 of Phase 3 report), a ≥32-char session secret, and random Postgres/Redis/NATS passwords — all written only to the target's `.env.deploy` with mode `0600`; PBKDF2 hashes escaped (`$$`) per template guidance; API receives only the read-token hash. **No production secrets were generated, printed, or transferred in this sprint** (only synthetic `/tmp` test credentials for local E2E, never committed).

## 9. Image Build Results and Digests (Stage 1, local, 2026-12-24T06:08Z)

| Image | Command | Result | ID (local) | Size |
|---|---|---|---|---|
| API | `docker build -f apps/api/Dockerfile .` | PASS | `sha256:d773b8f7…be6d2` | 387 MB |
| Web | `docker build --build-arg NEXT_PUBLIC_NLGCP_API_URL=/control-api -f apps/web/Dockerfile .` | PASS | `sha256:9f99e215…57e5b` | 296 MB |
| GNSS ingestor | `docker build -f services/gnss-ingestor/Dockerfile .` | PASS | `sha256:4b4ed103…392b187` | 21.5 MB |

All base images digest-pinned (unchanged). Local image IDs are the record until images are built/pushed on the target.

## 10. Compose and NGINX Verification

Both Compose files render (`config --quiet`, deploy with synthetic dummy env in `/tmp`); deploy render programmatically verified: only NGINX publishes (`127.0.0.1:18080` in test), API env has read **hash** not plaintext, web env has both tokens, build arg `/control-api`, restart policies present, API memory 512 MB. `nginx -t` PASS for both configs (TLS with throwaway `/tmp` cert). Static tests pin the supervisor carve-out, `/api/` deny, health handling, and forwarded-header overwrites (11 tests). Live boundary behaviour on current code: Phase 4 as-images E2E 17/17 (same tree; no code changed since except reports).

## 11. Container Health — NOT VERIFIED ON AZURE

Locally (Phase 4): API/web healthy through NGINX; health semantics: API `/health` liveness (token-exempt), web `/health` container-internal, NGINX `= /health`→API, proxy `/control-api/health` session-gated token-free. On the VM: unverified (Stage 3 blocked).

## 12. Authentication and Authorisation Tests

Re-run in this sprint's Stage 1 (§14): supervisor session/proxy (15), login throttle (8 unit + route), control-api proxy matrix (19), FastAPI both-token matrix (in 108-run). All pass on current code. Live-VM authentication tests remain deployment-day items (§15 checklist).

## 13. Live Boundary Test Results

Phase 4 as-images E2E (17/17) stands for this identical code tree (no code changed since; only reports added). Not re-run against Azure (blocked, §4).

## 14. Test Evidence (this sprint, exact commands)

| Command | Exit | Passed | Establishes |
|---|---|---|---|
| `pytest apps/api/tests tests/container/test_deploy_nginx_routes.py tests/container/test_deployment_compose.py -q` | 0 | 108 | Phase 1–3 API + static boundary suites on current tree |
| `vitest run` (apps/web) | 0 | 129/129, 19 files | Web incl. throttle/login/proxy |
| `tsc --noEmit --incremental false` | 0 | Clean | Types |
| `eslint` (touched web files) | 0 | Clean | Lint |
| `ruff check` (api, scripts, container tests) | 0 | Clean | Python lint |
| `mypy` (project) | 0 | Clean, 330 files | Strict typing |
| `go vet ./... && go test ./...` (ingestor) | 0 | PASS | Go service |
| Compose renders ×2 | 0 | OK | Config validity + env separation |
| `nginx -t` ×2 | 0 | PASS | NGINX validity |
| Preflight CLI on fixture root | 0 | OK | AUD-14 mechanism |
| Docker builds ×3 | 0 | PASS ×3 | AUD-23 closure incl. web |
| SSH read-only probe (Stage 3) | timeout | — | **BLOCKED** (no host evidence) |
| Scanner runs | — | — | **BLOCKED** (tools unavailable; installs prohibited) |

## 15. Persistence Verification

Configuration-level: data root is a host bind mount (survives recreation), postgres/nats/redis named volumes in deploy compose, outputs under the data root. Demonstrated locally in Phase 4 (seeded run persisted + downloaded byte-identical across the boundary) and Phase 3 restore drill. On-VM persistence: MUST VERIFY at deployment (Stage 7 of the original plan).

## 16. Backup and Restore Evidence

Phase 3 isolated drill PASS (disposable Postgres seed → new `backup.sh` → checksums OK → restore into fresh Postgres + preflight-created root → rows and file hashes identical). Scripts re-inspected this sprint (explicit deploy targeting, no secrets, archive-safety + preflight in restore). Deployment-day drill against the live stack remains a §18 condition.

## 17. Restart Verification

Config-verified (`unless-stopped` ×7, healthchecks intact, no depends_on coupling for API). Host-level reboot/restart survival: MUST VERIFY ON AZURE. No VM reboot attempted (requires separate approval per plan).

## 18. Workload Limitations

AUD-17: full-day processing under the 512 MB cap remains **unvalidated** (benchmark BLOCKED — no authentic dataset in this sandbox). Enforced scope: API rejects `max_epochs` outside int 1..2880; validated scope = short supervised runs (60-epoch E2E shape). Runbook declares this; no full-day claim is made.

## 19. Remaining Security Findings

Open by design/tunnel mitigation: SEC-01, SEC-02, SEC-06 (register; residuals per §7), AUD-04 (CSRF tokens), AUD-06 (session lifecycle), AUD-07 (login audit), AUD-08 (control-token plaintext/rotation), AUD-09/10/11/12/13 (research-scope items), AUD-18, AUD-20 (non-loopback prohibition), AUD-21 (portal labelling), SEC-10 (scanner evidence absent). None is hidden; each has a Phase 3/4 remediation path.

## 20. Azure Cost and Shutdown Procedure

Historical estimate only (~$0.127/hr compute at recording time; not a current quote). Shutdown: stop containers preserving volumes/data (`docker compose down` **without** `-v`), optionally deallocate the VM from the Azure portal/`az vm deallocate` (owner action, separate approval), verify stopped state and that no charges accrue beyond disk. Daily check: portal Cost Management for the resource group during the research window. No resize or paid-service enablement was performed or is proposed.

## 21. Rollback Procedure

(1) Stop services: `docker compose -f infrastructure/deployment/compose.deploy.yml --env-file .env.deploy down` (**never** `-v` — named volumes and the data root are preserved). (2) Preserve `/srv/nlgcp-data` (or configured root) and the latest backup directory untouched. (3) Revert to the previous image tags (recorded in the deployment manifest) and re-run `deploy.sh` (preflight fail-closed) if redeploying the prior version. (4) Confirm no public exposure was introduced at any point (loopback binds only). (5) Deallocate the VM when rollback is complete.

## 22. Final Git State (at gate)

Branch `phase14/multignss-realtime-ntrip-validation`; HEAD `870994b`; nothing staged/committed/pushed. Uncommitted: Phase 1+3 sprint changes + handoffs (as audited in Phase 4), preserved `tsconfig.tsbuildinfo` modification, preserved pre-existing reports, new Phase 1/2/3/4 reports, and this report. Deployment package exists only under `/tmp/opencode/phase5-package/` (not in the repo).

## 23. Explicit Statement of What Was Not Tested

Live Azure anything (VM state, NSG, firewall, disk, Docker versions, SSH from an approved source); SEC-10 scanning (no tools/network path); full-day processing benchmark; TLS termination behaviour (syntax only, throwaway cert); physical rover / field validation (no such path exists in code); operational Network RTK (forbidden claim, not tested, not asserted). Phase 1 boundary E2E was not re-run in this sprint (identical code to Phase 4, where it passed 17/17 as-images; suites re-run green above).

## 24. Deployment Authorisation Gate (Stage 5)

| ID | Condition | Evidence | Status |
|---|---|---|---|
| D01 | Phase 4 conditional approval reviewed | Phase 4 report read; conclusions re-verified against tree | **VERIFIED LOCALLY** |
| D02 | SEC-10 scanner evidence obtained | No scanners available; installs prohibited; CI cannot scan uncommitted tree (§7) | **BLOCKED** |
| D03 | SSH restricted to approved source | SSH timed out from this sandbox; NSG unverifiable (§5) | **BLOCKED** |
| D04 | Loopback binding confirmed | Deploy compose renders NGINX `127.0.0.1` default, others unpublished | **VERIFIED LOCALLY** (live confirmation pending) |
| D05 | Disk capacity sufficient | Host disk unknown (SSH blocked) | **NOT VERIFIED** |
| D06 | Data-root preflight ready | Mechanism tested + CLI PASS locally; host execution pending | **VERIFIED LOCALLY** (host execution MUST VERIFY) |
| D07 | Source package verified | Manifest + hashes + tarball hash (§2) | **VERIFIED LOCALLY** |
| D08 | All three images build | §9 (all PASS this sprint) | **VERIFIED LOCALLY** |
| D09 | Distinct credentials ready | Procedure documented (§8); runtime enforcement tested; generation on Azure pending approval | **NOT VERIFIED** (by design — awaiting authorisation) |
| D10 | Deployment configuration valid | Renders + `nginx -t` (§10) | **VERIFIED LOCALLY** |
| D11 | Backup/restore ready | Phase 3 drill PASS; scripts re-inspected | **VERIFIED LOCALLY** (deployment drill pending) |
| D12 | Workload restrictions documented | Runbook scope + API epoch bound (§18) | **VERIFIED LOCALLY** |
| D13 | Risk acceptance recorded | Owner decision required at this gate | **NOT VERIFIED** |
| D14 | Shutdown/cost controls ready | Procedure documented (§20); live cost/state unknown | **PARTIAL** |

**Gate outcome: STOP — deployment not authorised to proceed.** D02 and D03 are hard blockers requiring (a) an approved scanning path and (b) Azure verification access from an approved source. On explicit owner approval addressing D02/D03 (e.g. “run scanners in CI after committing to a deployment branch” and/or “verify VM from the approved source IP / portal”), Stage 6 may begin.
