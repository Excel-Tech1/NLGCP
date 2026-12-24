# Phase 5B — Final Deployment Readiness Report (SEC-10 Resolution Sprint)

**Date:** 2026-12-24 · **Branch:** `phase14/multignss-realtime-ntrip-validation` · **HEAD:** `870994b` (working tree = Phase 1+3 sprint state, uncommitted) · **Package:** `/tmp/opencode/phase5-package/nlgcp-phase5-package.tar.gz` SHA-256 `7e11528c…d03` (verified)
**Authorisation respected:** isolated scanner installation only; no application changes, no rebuilds of application images, no Azure contact, no deployment. `OPERATIONAL_APPROVED = FORBIDDEN` unchanged.

## 1. Executive Summary

SEC-10 evidence is now complete for the exact deployment package — and it is **not clean**. Trivy, Gitleaks, pip-audit, npm audit, Grype, and Syft all ran successfully against the exact package and the exact recorded images with same-day vulnerability data. pip-audit is clean (0/21) and Gitleaks' sole hit is a false positive, but the web image carries **CRITICAL vulnerabilities in `next` 16.3.2** (5 CVEs/GHSAs fixed in 16.3.3–16.4.5) plus critical `cross-spawn`/`tar`, and all three images carry substantial HIGH OS-package debt from their pinned bases. Those are confirmed, fix-available, deployment-blocking findings: the web framework is the deployment's entrypoint component, and "tunnel-only" reduces but does not eliminate the exposure (any holder of tunnel/SSH access, or a future bind mistake, reaches it). **Recommendation: STOP** — do not deploy until a bounded dependency-remediation sprint patches the web stack (and refreshes base images), rebuilds, and re-scans clean of CRITICAL/HIGH in the web runtime. Everything else from Phase 4's conditional list is either verified or explicitly pending deployment-day checks on the (currently deallocated) VM.

## 2. Work Completed

Stage 0 inventory + installation proposal (gate) → owner-approved isolated installs (checksum-verified) → Stage 2 package re-verification (976/976) → Stage 3 scans (Trivy FS/config/image×3, Gitleaks package scan, pip-audit, npm audit, Grype×3, Syft SBOM×4) → Stage 4 triage (this report) → Stage 5 local readiness re-verification (renders, NGINX, preflight, epoch bound — all on current code) → Stage 6 Azure reconciliation against supplied portal evidence → Stage 7 findings reconciliation → Stage 8 cost/shutdown review → this consolidated report. No application code, images, Compose, or Azure resources were modified; scan engines ran sequentially (host RAM was tight; one Trivy attempt died with the harness server restart and one with tmpfs disk-quota on the DB cache — both recovered by moving the cache to disk-backed storage and re-running; no results were fabricated from partial runs).

## 3. Package Integrity

Tarball SHA-256 recomputed = expected `7e11528c…d03` ✔. Manifest re-verified file-by-file: **976 entries, 0 missing, 0 mismatched, 0 unexpected**. Sensitive filenames: none (no `.pem`/keys, no non-example `.env`); only the three tracked `*.example` templates. Package (17 MB, uncommitted working tree of HEAD `870994b`) is byte-identical to the Phase 5 gate record — provenance intact.

## 4. Security Scan Results

Tools (all checksum-verified against publisher `checksums.txt` before extraction; installed only under `/tmp/nlgcp-sec10/`): **Trivy 0.77.0**, **Gitleaks 8.30.1**, **Grype 0.124.0**, **Syft 1.58.0**, **pip-audit 2.10.1** (throwaway venv). One install correction occurred transparently: the Gitleaks ARM64 asset was downloaded first, discarded unused, and replaced with linux_x64 before verification/extraction. Vulnerability data freshness: Trivy DB downloaded today (2026-12-24, via mirror.gcr.io; note the DB is ~1.7 GB unpacked — the first attempt failed on the 3.6 GB tmpfs quota and was re-run with a disk-backed cache); Grype DB `v6.1.11` built **2026-12-24T06:22:58Z** (providers captured 2026-12-24T00:18Z) — current. pip-audit queried live PyPI advisories. npm audit queried the live registry. RAM discipline: scanners ran strictly sequentially; available RAM was checked between heavy scans (never below ~1.8 GiB available during runs).

| Scan | Target | CRITICAL | HIGH | MEDIUM | LOW | Other |
|---|---|---|---|---|---|---|
| Trivy FS | package `src/` | 5 | 5 | 12 | 1 | all in `next` 16.3.2 (npm lockfile) |
| Trivy config | package configs | 0 | 0 | 0 | 2 | DS-0026 ×2 (below) |
| Trivy image | API `d773b8f7…` | 0 | 64 | 107 | 90 | UNKNOWN 19 (Debian 13.8 OS pkgs) |
| Trivy image | Web `9f99e215…` | **7** | 62 | 60 | 49 | next×5, cross-spawn, tar + Alpine OS |
| Trivy image | Ingestor `4b4ed103…` | 0 | 40 | 37 | 15 | Alpine 3.22.8 OS pkgs + Go stdlib |
| Gitleaks | package contents | — | — | — | — | 1 finding → false positive (§5) |
| pip-audit | `requirements.lock` (21 pkgs) | 0 | 0 | 0 | 0 | **clean** |
| npm audit | web lockfile | 4 pkgs | 7 | 9 | 0 | 20 packages total (per-package severity; incl. devDeps) |
| Grype | API | 2 | 97 | 107 | 19 | Negligible 55 (perl-base criticals, §5) |
| Grype | Web | 15 | 131 | 84 | 24 | incl. libcrypto3/libssl3 criticals Trivy rates HIGH |
| Grype | Ingestor | 2 | 49 | 17 | 0 | Go stdlib critical + zlib critical |
| Syft SBOM | 3 images + package | — | — | — | — | CycloneDX JSON generated (evidence in `/tmp/nlgcp-sec10/sbom-*.json`) |

## 5. Findings Register

| ID | Severity | Source | Affected | Evidence | Impact | Fix? | Remediation | Blocker |
|---|---|---|---|---|---|---|---|---|
| SEC10-01 | **CRITICAL** | Trivy FS+image, Grype, npm audit (all agree) | `next` 16.3.2 in web image + lockfile | 5 Critical CVEs/GHSAs (e.g. CVE-2026-75604, GHSA-2464-fhr4-w9xw, GHSA-2xp9-vwfh-vxw4, GHSA-673q-mjm6-r5xr, GHSA-vcvr-r3jv-pc5j) + 5 High (fixed 16.3.6/16.4.1/16.4.5) | Web framework is the entrypoint behind NGINX; critical framework CVEs are the highest-risk item in the stack even tunnel-only | Yes — upgrade `next` (pin ≥16.4.1 per advisories) | Dependency-remediation sprint: bump next (+lockfile), rebuild web image, full regression + rescan | **Yes** |
| SEC10-02 | **CRITICAL** | Trivy image, Grype, npm audit | `cross-spawn` 7.0.3, `tar` 6.2.1 in web image | CVE-2026-137199 (cross-spawn →7.1.0), CVE-2026-59873 (tar →7.5.19) | Build/runtime transitive risk in shipped image | Yes | Same upgrade sprint (transitive resolution via lockfile refresh) | **Yes** |
| SEC10-03 | HIGH | Trivy (all imgs), Grype (all imgs) | OS packages: Debian 13.8 (api), Alpine 3.23.4 (web), Alpine 3.22.8 (ingestor) | API H64/M107/L90; Web H62 (incl. busybox CVE-2026-124747/140044); Ingestor H40 (busybox/libcrypto) | Base-image debt; several with fixes, many awaiting Debian/Alpine updates | Partial (base digest bumps) | Refresh pinned base digests to current patched digests, rebuild, rescan; accept residual no-fix items explicitly | **Yes** (with SEC10-01/02) |
| SEC10-04 | HIGH (Grype) / — (Trivy) | Grype only | `perl-base` 5.40.1-6 in API image | CVE-2026-151128/151129 Critical, no fix listed; Trivy rates same pkgs ≤HIGH | Scanner disagreement; perl-base is base-system, reachability in API runtime is minimal | No fix listed | Document as accepted residual if owner agrees; base refresh may clear | No (document) |
| SEC10-05 | HIGH (npm audit pkg-level) | npm audit | Dev/build deps (`brace-expansion`, `js-yaml`, `parse5`, `minimatch`, typescript-eslint chain…) | 20 pkgs (4C/7H/9M) in lockfile incl. devDeps | Mostly build-time only; image scan (SEC10-01/02/03) is authoritative for shipped content | Yes via lockfile refresh | Include in upgrade sprint; verify image-based counts post-fix | With SEC10-01 |
| SEC10-06 | LOW | Trivy config | `apps/web/Dockerfile`, `services/gnss-ingestor/Dockerfile` | DS-0026 no HEALTHCHECK (Compose healthchecks exist for both) | None demonstrated | Yes (add HEALTHCHECK or rely on Compose — already effective) | Optional: add Dockerfile HEALTHCHECK at next touch | No |
| SEC10-F1 | LOW | Manual scan (prior sprint, re-triaged) | 4 lab passwords in `scripts/run_phase7_vrs_sprint.py`, `run_e2e_system_validation.py` | Literals verified; scripts copied into **no** image (Dockerfiles checked) | Lab-credential reuse risk only | Yes | Replace with ephemeral generated creds at next touch | No |
| SEC10-07 | INFORMATIONAL | Gitleaks (8.30.1, package-content mode) | `docs/research/…/phase14e_scientific_closure_audit.md:18` | 1× `generic-api-key`, 8-char match in prose table; redacted review confirms no credential format | None (false positive) | N/A | None; Gitleaks allowlist optional | No |
| SEC10-08 | INFORMATIONAL | pip-audit 2.10.1 (live PyPI) | `apps/api/requirements.lock` | 21 deps audited, **0 vulnerabilities** | Python runtime deps clean at current advisories | N/A | Keep pinned; consider hash-pinning at next lock change (prior F5) | No |
| SEC10-09 | MEDIUM (evidence) | Tool inventory | — | First Trivy run died on tmpfs quota (DB 1.7 GB > tmpfs headroom), recovered via disk cache; one earlier harness restart interrupted a scan — all re-run to completion, no partial results used | None (process) | N/A | None | No |

Scanner disagreement is retained, not suppressed: Grype severities run hotter than Trivy on identical packages (e.g. libcrypto3, perl-base); Trivy is treated as primary, Grype as corroboration. Counts differ by methodology (per-CVE vs per-package); both are reported.

## 6. Local Deployment Verification

Re-verified on current code: both Compose files render (deploy env separation intact — plaintext read token web-only, hash API-only); both NGINX configs pass `nginx -t` (TLS w/ throwaway cert); forwarded-header overwrites and `/api/` deny/carve-out present (static tests); data-root preflight CLI passes on the local fixture root and AUD-14 tests remain green within the API suite; epoch bound (1..2880) present at `v1_router.py:1435`; all three images exist with Phase 5 IDs unchanged and were the exact scan targets. Full suites re-run in Phase 4 on this identical tree (API 108, Web 129, Go PASS, mypy 330 clean) — not repeated wholesale here per instructions, except as noted in §4 table (scans only).

## 7. Azure Readiness (reconciled with supplied portal evidence)

**Portal-verified (as supplied, not independently re-queried):** VM `nlgcp-research-vm` in `NLGCP-Research-RG`, South Africa North, Linux, `Standard_D2s_v5`, public IP `4.221.177.13`, 1 disk, **status Stopped (deallocated)** — therefore no SSH/host/runtime verification is currently possible and none was attempted this sprint. **NSG `nlgcp-research-nsg` as supplied:** priority 100 Allow-SSH-My-IP TCP/22 from `98.97.77.183/32`; platform defaults 65000/65001 allow VNet/load-balancer; 65500 DenyAllInBound — a correct least-exposure shape *if* still effective (effective-rules view + current source-IP validity remain MUST VERIFY when the VM is started by the owner). **Unverified:** effective security rules, VNet/subnet, current public-IP association, disk capacity (recorded 64 GB class), OS patch level, Docker/Compose versions on host, host firewall, data-root state, listeners, backup operation. Repository readiness for the VM (compose, preflight, runbook, shutdown procedure) is verified locally per §6; live verification is deployment-day work requiring the VM to be started by the owner (cost-bearing) — explicitly **not** done here.

## 8. Remaining Deployment Blockers

1. **SEC10-01/02/03 (CRITICAL/HIGH, fixable):** `next` and transitive criticals in the web image, plus base-image OS debt across all three images. Requires a dependency/base-refresh sprint + rebuild + rescan. → Blocks D02-as-PASS and any GO.
2. **AUD-17 benchmark:** full-day processing under 512 MB still unvalidated (no authentic dataset in this sandbox); workload remains formally restricted to short runs.
3. **Azure live verification:** VM is deallocated; NSG effectiveness, disk capacity, host preflight, SSH-from-approved-source, and backup drill on the real stack all pending owner-started VM.
4. **Owner decisions:** SEC-01/SEC-02 tunnel-scope risk acceptance (D13), AUD-04/06/07 residuals, portal exclusion (AUD-21).

## 9. Risk Acceptance Requirements

Explicit owner decisions required (none taken by this sprint): (a) accept SEC-01/SEC-02/SEC-06 OPEN status for tunnel-only scope (or require TLS/Gate-3 closure first); (b) accept AUD-04/06/07/08 Medium residuals for supervised research use; (c) accept AUD-17 short-run restriction until benchmark; (d) accept Grype-only perl-base criticals (SEC10-04) if base refresh doesn't clear them. Items (a)–(d) should be recorded in the deployment authorisation when given.

## 10. Final Recommendation — **STOP**

**STOP — deployment remains blocked.** The scanner evidence is now complete and credible (current DBs, exact package/images), and it contains confirmed CRITICAL findings in the web runtime with available fixes. Per the decision rule, STOP is required while material security blockers remain. The path is short and bounded: (1) dependency-remediation sprint — upgrade `next` to a patched release (≥16.4.1 per advisories), refresh lockfile (clears cross-spawn/tar/brace-expansion etc.), bump base-image digests to patched releases, rebuild all three images; (2) full regression + rescan (Trivy/Grype/npm) targeting zero CRITICAL and zero HIGH *with fixes available* in shipped images; (3) replace the four lab-password literals (SEC10-F1); (4) owner starts the VM from the approved source and executes the Phase 4 deployment-day checklist (§15) incl. AUD-17 benchmark or continued short-run restriction; (5) re-present the gate. Nothing in this sprint authorises deployment.

## 11. Updated Phase 5 Gate Register

| Gate | Description | Status | Evidence / outstanding |
|---|---|---|---|
| D01 | Phase 4 review | **VERIFIED** | Phase 4 report consumed; conclusions spot-reverified this sprint |
| D02 | SEC-10 scanning | **BLOCKED** | Scans complete with current data, but CRITICAL/HIGH findings (SEC10-01/02/03) block; evidence task done, gate fails on findings |
| D03 | Azure SSH/NSG | **BLOCKED** | Portal evidence supplied (NSG shape correct, VM deallocated); live verification pending owner start from approved source |
| D04 | Loopback binding | **VERIFIED** (config) | Compose renders: only NGINX `127.0.0.1` publishes; live confirmation at deployment |
| D05 | Azure disk capacity | **PENDING** | VM deallocated; recorded 64 GB class unverified on host |
| D06 | Host preflight | **PARTIALLY VERIFIED** | Mechanism + CLI verified locally; host execution pending VM |
| D07 | Package integrity | **VERIFIED** | SHA-256 + 976/976 manifest re-verified this sprint |
| D08 | Container images | **VERIFIED** (build) | All 3 built locally, IDs recorded; rebuild required after SEC10-01/03 fixes |
| D09 | Production credentials | **PENDING** | Procedure ready; generation only on deployment approval (by design) |
| D10 | Deployment configuration | **VERIFIED** | Renders + `nginx -t` + static tests |
| D11 | Backup/restore | **PARTIALLY VERIFIED** | Isolated drill PASS (Phase 3); live-stack drill pending VM |
| D12 | Workload restrictions | **VERIFIED** | Epoch bound enforced + runbook scope (benchmark itself BLOCKED under AUD-17) |
| D13 | Owner risk acceptance | **PENDING** | This report's §9 decisions outstanding |
| D14 | Shutdown/cost controls | **PARTIALLY VERIFIED** | Procedure documented (§7/§10 of Phase 5 gate report + below); live cost/state pending VM start |

*Shutdown/cost (Stage 8 reconciliation):* VM is deallocated while stopped (no compute charge; disk/IP/storage charges may still accrue — verify in portal). Historical ~$0.127/hr ≈ $91.44/30 days compute and $200 historical credit are **stale estimates, not current quotes**. Checklist for owner: confirm current price/credit in Cost Management before start; set budget alert; shut down via portal deallocation after sessions; verify "Stopped (deallocated)" state; retain disks (do not delete) while data is needed.

## 12. Files and Evidence Index

Reports: this file; `PHASE_5B_INITIAL_ENVIRONMENT_REPORT.md` (Stage 0 + install proposal). Scan evidence (local, `/tmp/nlgcp-sec10/`): Trivy FS/config/image JSONs, Gitleaks redacted JSON, pip-audit JSON, npm audit JSON, Grype image JSONs ×3, Syft CycloneDX SBOMs ×4 (api/web/ingestor/package). Tool installs: `/tmp/nlgcp-sec10/bin` (trivy 0.77.0, gitleaks 8.30.1, grype 0.124.0, syft 1.58.0 — all checksum-VERIFIED) + `/tmp/nlgcp-sec10/venv` (pip-audit 2.10.1); Trivy cache on disk at `/home/excel/nlgcp-sec10-cache/trivy` (tmpfs quota lesson recorded). No repository source, package, image, or Azure resource was modified by this sprint.
