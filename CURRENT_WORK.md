# Current Work

## L40 frontend redesign — Phase 0 audit complete, awaiting owner approval (2026-12-25)

Read-only Step 0/Phase 0 executed at HEAD `89474a2` (tree clean at start; handoff actually at repo-root `L40-design-handoff/`, 170 tracked files — not `design/L40-design-handoff/` per its README, conflict C-1). Read handoff `AGENTS.md` + all `docs/01–08`. Baseline: Vitest **129/129 (19 files)**, `tsc` clean, ESLint clean, production build PASS (29 routes). All handoff console routes already exist; 17-endpoint snapshot verified in `lib/api/client.ts`; replay progress real but **no gap-count field**; sign-in throttle real values (1s→30s cap, 429 at 10/15min) differ from design placeholders; installed Next is 16.3.2 vs declared 16.4.5. Reports: `L40_PHASE_0_FRONTEND_ARCHITECTURE_AND_DESIGN_AUDIT.md` + `L40_FRONTEND_IMPLEMENTATION_PLAN.md` (conflicts C-1…C-8, questions Q-1…Q-9, tests-to-change table). No application files modified; nothing staged/committed. Build regenerated `apps/web/next-env.d.ts` + `tsconfig.tsbuildinfo` (left in place, owner decision Q-9). **STOP before Phase 1/Step 1 pending owner answers/approval.** `OPERATIONAL_APPROVED = FORBIDDEN`.


## Git committed + AUD-17 benchmark executed (2026-12-25)

Committed everything as `89474a2` (39 files, tree clean at commit time). AUD-17 full-day benchmark then executed inside the deployed API container on staged DOY011 (EKAK→PHRI, QC ACCEPT 2,880 epochs; DOY026 parity set not staged): static×2 + kinematic all `CORRECTION_GENERATION_COMPLETED` in ~8 s/run, RTCM byte-identical ×3 (535,684 B), no OOM — but cgroup peak hit the 512 MiB API cap exactly (536,870,912 B). Benchmark also surfaced/fixed (owner-approved `chmod o+r` on 24 BRDC files, 400→404) a deployed-path defect: API UID 65532 could not read nav data. Report: `research/sprint-2026/AUD17_FULL_DAY_BENCHMARK_REPORT.md`. D12 stays PASS* pending owner decision (accept full-day as-is / raise memory limit+redeploy / keep short-run). VM left running; deallocate in portal when idle per owner direction. `OPERATIONAL_APPROVED = FORBIDDEN`.

## DEPLOYED — private staging live + validated (2026-12-25)

Owner authorised ("execute") and deployment executed from the D01 extraction via guarded `deploy.sh` (exit 0; two-identity preflight OK; `sudo -n env` used for Docker socket, no permission changes). All 7 services healthy, NGINX loopback-only `127.0.0.1:8080`, `/health` 200. Post-deployment validation PASS: D09 restart (counts identical 7 files/4 tables), D10 external probe (only TCP/22 open), D13 logs (0 errors ×7 services), D06 live backup→scratch-restore drill (tables=4 match, 6/6 files hash-identical; backup at `~/nlgcp-deploy/d06-backups-20261225/20261225T071706Z/`, scratch PG+env-copy removed, restored scratch data retained). D11 unauthenticated tunnel subset PASS; authenticated checks initially not executed (supervisor password not read), **completed by owner 2026-12-25: authenticated Mission Control dashboard load via tunnel (API 17/17, runtime ATTACHED)** — D11 now full PASS. Gate roll-up now **PASS WITH ACCEPTED LIMITATIONS (private staging only)**; full-day AUD-17 still blocked; operational use FORBIDDEN. Report: `research/sprint-2026/DEPLOYMENT_EXECUTION_AND_VALIDATION_REPORT.md`; deploy log VM `D08-evidence-20261224/deploy-execution.log` (`059c0c3f…`).

## Final Deployment Readiness — READY FOR OWNER AUTHORISATION (2026-12-25)

D08 closed: pinned scanners (trivy 0.77.0/grype 0.124.0/syft 1.58.0/gitleaks 8.30.1) restored checksum-verified (GitHub egress stalls on lab → VM-mediated download, tarballs verified on VM + lab); fresh Trivy/Grype/Syft scans run **on the VM by full image ID** (owner-approved scan-on-VM after egress drift `105.127.16.246`→`105.117.2.230` + ~27KB/s link made image transfer impractical): Web/Ingestor **0 findings** both scanners; API exactly the accepted no-fix R1–R9 set (Trivy 53H/79M/69L/22U, Grype C2 perl-base CVE-2026-151128/129 + 64H/85M/14L/55N, all no-fix) — **no new Critical/High**; SBOMs ×6 (API 2833/119, Web 380/159, Ingestor 101/19). Evidence: `research/sprint-2026/D08-lab-scan-evidence-20261224/` (`D08_LAB_SCAN_CLOSURE_REPORT.md`, `d02-reconciliation.md`, sums verified; blocked-attempt report preserved). Disk: 13G free proved sufficient; nothing deleted. No containers started anywhere. **Final report `NLGCP_FINAL_DEPLOYMENT_READINESS_REPORT.md`: READY FOR OWNER AUTHORISATION** — no pre-deployment blocker remains; D06/D09/D10/D13 are post-deployment validations sequenced in the report, incl. the explicit §N deployment authorisation request (loopback-only, guarded deploy.sh). Deployment NOT executed/authorised by this work; `OPERATIONAL_APPROVED = FORBIDDEN`. Owner decision required.

## Final readiness sprint — BLOCKED at VM access (egress IP drift, 2026-12-25 check)

Progress before block: disk investigation complete (13–14G free is sufficient for the ~2–4G scan workload; no deletions performed or needed; reclaim candidates identified only). Lab GitHub release downloads stall (~79KB then dead), so all 4 pinned scanner tarballs (trivy 0.77.0, grype 0.124.0, syft 1.58.0, gitleaks 8.30.1) were downloaded **on the VM** and publisher-checksum-verified there (`~/nlgcp-sec10-restore/dist/` on `nlgcp-research-vm`). Lab `/tmp` was wiped again between sessions (local partials lost; VM copies authoritative). **Blocker:** SSH to the VM now times out — this host's egress is `105.127.16.246` while the NSG allows only the previously authorised `105.127.17.94/32`. NSG changes are outside authorisation. **Owner action required:** update the NSG SSH source restriction to the current egress (`105.127.16.246/32`) via Azure portal (and confirm VM running), after which the sprint resumes at scanner transfer → image export/transfer → scans/SBOMs. No deployment/containers/extractions performed this sprint segment.

## D08 lab-scan closure — BLOCKED on scanner tooling (2026-12-24)

Lab-host scan task stopped at Phase A: `/tmp/nlgcp-sec10/bin/` no longer exists (tmp cleared since Phase 5) and trivy/grype/syft/gitleaks are absent from PATH, `/usr/local/bin`, `/opt` and the Docker cache; installs prohibited, so **no export, transfer, load, scans, or SBOMs were performed** (none fabricated). Host also differs from task-expected record (kernel 7.0.0-28, Docker 29.4.3, 13G free disk, repo `/home/excellence/NLGCP`). Phase B completed: Azure D08 report/sums hashes verified, full image IDs re-confirmed exact (`aa08c1b3…`/`57667ff4…`/`8c919a57…`, RepoDigests present). Blocked evidence: `research/sprint-2026/D08-lab-scan-evidence-20261224/` (report + identity JSON + scanner check + sums, self-check OK). **D08 remains CONDITIONAL**; closure needs owner authorisation to reinstall pinned scanners into an isolated dir (or designate another scanning host), then export→hash-transfer→load→scan-by-ID→SBOM→reconcile vs R1–R9. No containers started, no Azure changes, no Git mutations. Deployment NOT AUTHORISED; `OPERATIONAL_APPROVED = FORBIDDEN`.

## D08 host image builds executed — CONDITIONAL (2026-12-24, scanners unavailable on VM)

Authorised D08-only execution on `nlgcp-research-vm`: D01 archive re-verified (hash/gzip/1,165 members/structure), extracted to isolated `~/nlgcp-d08-build-20261224/` (manifest 1,164/1,164 PASS), all 3 images built exit 0 with unique tags — API `aa08c1b3…` (387MB), Web `57667ff4…` (345MB), Ingestor `8c919a57…` (32.2MB), RepoDigests present, IDs differ from lab predecessors as expected (time-dependent apk layers recorded). Base-digest verification PASS: registry `imagetools` digest == D01 pin for all 5 unique bases (python `df5f432e…`, node20 `fb4cd12c…`, node22 `83d923b3…`, golang `4d2cf55d…`, alpine `49340b34…`) + build-log resolution. Web final-FS overlay inspection (image never run): npm/corepack/PATH shims absent; only non-PATH `/opt/yarn-v1.22.22` payload (5 files) remains by base design. **trivy/grype/syft/gitleaks all absent on VM** (none installed, prohibited) → no fresh scan/SBOM; D02 reconciliation rests on 2026-12-24 lab evidence. Evidence: `~/nlgcp-deploy/D08-evidence-20261224/` (17 files, `evidence-sha256sums.txt` self-check OK; report `D08_IMAGE_BUILD_AND_DIGEST_REPORT.md`). Safety: only pre-existing exited hello-world container present before/after; no app containers started, no Compose/deploy/extraction elsewhere (staging copy only), no deletions/overwrites, historical archive untouched, `.env.deploy` never read. **D08 remains CONDITIONAL** (fresh scan/SBOM closure path in report §13); deployment NOT AUTHORISED; `OPERATIONAL_APPROVED = FORBIDDEN`.

## Final Deployment Readiness Sprint D02–D14 — checkpoint reached (2026-12-24)

Coordinated reconciliation + safe local verification executed; report `research/sprint-2026/FINAL_DEPLOYMENT_READINESS_SPRINT_REPORT.md`. **No gate status changed** (D01/D03/D04/D05/D07/D11 PASS; D02/D12/D14 PASS WITH ACCEPTED LIMITATIONS; D06/D08/D09/D10/D13 CONDITIONAL). Fresh evidence: static compose/NGINX + preflight suites PASS (39 in combined run); token suite 6/6 detached-env (2 state-detail assertions sensitive to local `.env` attached runtime — auth semantics unaffected, characterised not hidden); dummy-env Compose render PASS (only NGINX `127.0.0.1:8080`, 7× `unless-stopped`); backup/restore scripts inspected (isolated drill PASS stands; live drill procedure prepared to scratch targets); D08 digest reconciliation + prepared host rebuild commands (not executed, approval required); D09–D13 post-deployment procedures prepared. **STOP at deployment authorisation checkpoint:** no deployment, containers, extraction, pulls/builds, port scans, or NSG changes performed. Recommendation: CONDITIONAL — owner review + D08 approval + explicit deployment authorisation required. `OPERATIONAL_APPROVED = FORBIDDEN`.

## D01 PASS — final package transferred and Azure-verified (2026-12-24)

Owner source model applied (HEAD `4c43f7a` baseline, 1,164 tracked files at HEAD contents + exactly 3 approved D05 working-tree overlays; all other working-tree modifications excluded, packaged at HEAD content; untracked excluded untouched). Local package generated and independently verified (A–H all PASS): archive SHA-256 `d0d5e3bc587ff17f712e11d2b1e25f3119e6a8ef976b4e83d41a2ff9604187a1` (27,601,873 bytes), manifest `a31d8537…`, inventory `ed612703…`, report `3d7e6f3f…` under `/tmp/nlgcp-d01-final-package-20261224/`. **Azure transfer completed 2026-12-24T20:07Z** to `~/nlgcp-deploy/*-d01-final*` (archive `NLGCP-private-staging-20261224-d01-final.tar.gz`): SSH PASS, remote SHA-256 exact match all 4 files, `gzip -t` OK, 1,165 members (1,164 + embedded manifest hash-identical to external manifest), historical archive (`df452808…`, 27,658,095 bytes) untouched. First `scp` attempt timed out locally at 21,934,080 bytes; new-file re-send verified complete by SHA-256. **No extraction, no containers, no deployment.** Gate: **D01 PASS — TRANSFERRED AND AZURE-VERIFIED**; overall roll-up CONDITIONAL (D06, D08, D09, D10, D13 outstanding); deployment NOT AUTHORISED; `OPERATIONAL_APPROVED = FORBIDDEN`.

## D01 owner decision — authoritative package source recorded (2026-12-24; generation NOT authorised)

Owner-approved source definition recorded in `FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md` (D01 addendum): package source = repo-root `git ls-files` tracked set at regeneration time, current working-tree contents of approved deployment files incl. Azure-verified D05 changes (`scripts/preflight_data_root.py`, `infrastructure/deployment/scripts/deploy.sh`) and the committed Node 22 line in `apps/web/Dockerfile`; exclusions = all untracked files, non-example `.env*`, keys/credentials/tokens/certs, gitignored/generated artefacts (`node_modules`, `.next`, caches), research-only/unrelated changes. Step 1 inspection confirmed: 3 Dockerfiles tracked/unmodified (web SHA-256 `5fa88b39…`), approved 5E Node 22 change committed at HEAD `4c43f7a` and present, previous Azure archive contents not certifiable from local evidence (1,164-file count matches current tracked count — correlation only). Modified-file inventory produced (11 files flagged): D05 files INCLUDE; 5 documentation/provenance files UNCERTAIN (Q1); 3 unrelated research files DO NOT silently include (Q2); committed-baseline scope (Q3) and test/register inclusion (Q4) open. **No archive/manifest generation, transfer, extraction, or deployment performed or authorised by this decision.** D01 remains CONDITIONAL; overall roll-up CONDITIONAL; deployment NOT AUTHORISED; `OPERATIONAL_APPROVED = FORBIDDEN`. Next: owner answers Q1–Q4 in the gate addendum.

## D05 two-identity data-root preflight — COMPLETE (2026-12-24, Azure preflight verified; gate PASS)

Local implementation completed at HEAD `4c43f7a` (uncommitted, undeployed): `scripts/preflight_data_root.py` gains `--operator-check` (structure/symlink/containment + read-only-dir read checks + preserved `--create`; no operator access check on the 65532/700 writable dirs), `--api-write-check` (writable-only W+X as current identity; rejects `--create` and `--env-file` so UID 65532 never reads `.env.deploy`), and `--two-identity` (operator phase then fixed-argv `sudo -n setpriv` UID/GID 65532 phase with the script fed on stdin; fails closed as `API_IDENTITY_CHECK_UNAVAILABLE`). Legacy single-identity default unchanged (`restore.sh`/lab compatible); `config.py` in-container check unchanged (process is already 65532). `deploy.sh` now calls `--env-file … --create --two-identity` with its confirm/placeholder guards untouched. Local evidence: `test_data_root_preflight.py` 20 passed (8 new D05 tests), +`test_runtime_control.py` 26 passed, Ruff/mypy/`bash -n` clean, scratch-root legacy-`NOT_WRITABLE`×4 reproduction vs operator-check PASS. **Azure verification completed 2026-12-24** (`nlgcp-research-vm`, `/srv/nlgcp-data`): both updated files installed (`preflight_data_root.py` mode 644, `deploy.sh` mode 755); operator-check PASS (`DATA-ROOT PREFLIGHT OK (9 required directories checked)`); standalone UID/GID 65532 `--api-write-check` via `sudo -n setpriv` stdin PASS (`DATA-ROOT PREFLIGHT OK (4 writable directories checked as uid/gid 65532)`); integrated `--two-identity` PASS (`DATA-ROOT PREFLIGHT OK (9 required directories checked; operator structure + API uid 65532 writable check passed)`); `deploy.sh` preflight invocation line verified (script not executed for this gate). Writable directories retained UID/GID 65532 mode 700 — no permission/ownership changes, no containers started, no Git commit, no deployment. Gate register: **D05 CONDITIONAL → PASS** (closed, no longer a blocker; see D05 addendum in `FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md`, which also records the D03 SSH source update to `105.127.17.94/32` with `SSH-CONNECTION-PASS` from the new network — no complete effective-NSG re-audit claimed). D05 completion is a single-gate closure only: overall roll-up remains CONDITIONAL (D01, D06, D08, D09, D10, D13 outstanding), deployment remains NOT AUTHORISED, `OPERATIONAL_APPROVED = FORBIDDEN`. Pre-existing uncommitted Phase 14F/ADR-013/gate changes left untouched.

## Phase 5E Node 22 migration + deployment gate preparation (2026-12-24)

Executed the approved plan at HEAD `870994b` (uncommitted, undeployed): single-line Web runtime base change `node:20-alpine@fb4cd12c…` → `node:22-alpine@83d923b3…` (Node v22.24.0 / Alpine 3.25.1, digest verified by pull+inspect; build stage, Next 16.4.5, lockfile, and all Phase 5D runtime layers preserved). Rebuilt Web image `5936b758…` (345 MB): `node --version` v22.24.0 in-image, npm/corepack/yarn absent, `sharp` loads under Node 22 (native-compat stop condition not triggered). Regression: Vitest 129/129, tsc clean, API targeted 37 passed (API image untouched). Live boundary on rebuilt image: **17/17** (login, 404 deny, authenticated reads, byte-identical downloads, POST state validation). Rescans: Trivy Web **0 findings**, Grype Web **0 matches** (Node CVE cleared both scanners); Gitleaks 2 prose FPs; pip-audit clean (re-run in 5D, lock unchanged); npm audit dev-only residuals unchanged. New Web SBOM `sbom5e-web.json` (SHA-256 `9ae66ef4…`); prior SBOMs preserved. API residual-risk register completed and bannered **PENDING OWNER ACCEPTANCE** (21 no-fix HIGH pkgs + perl-base, per-package reachability/controls — nothing accepted on owner's behalf). Gate register (`FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md`): overall CONDITIONAL (D03 BLOCKED — VM deallocated, portal NSG evidence only; D05/D06/D09 live checks pending VM start). Execution runbook prepared (`AZURE_PRIVATE_DEPLOYMENT_EXECUTION_RUNBOOK.md`, RO/L/R/D classified, nothing executed). Report: `research/sprint-2026/PHASE_5E_NODE22_AND_DEPLOYMENT_READINESS_REPORT.md`. Phase 5/5C packages intact (hashes re-verified). Next: owner decisions (deployment authorisation, API risk acceptance, AUD-17 benchmark vs short-run scope) — deployment itself remains NOT AUTHORISED. `OPERATIONAL_APPROVED = FORBIDDEN`.

## Phase 5D final remediation — npm removal + targeted Alpine upgrades (2026-12-24)

Executed the approved two-Dockerfile scope at HEAD `870994b` (uncommitted, undeployed): Web runtime stage now removes npm/corepack/yarn (+shims) and `apk upgrade`s busybox/busybox-binsh/ssl_client/libcrypto3/libssl3/musl/musl-utils/zlib; Ingestor runtime `apk upgrade`s busybox/busybox-binsh/ssl_client/libcrypto3/libssl3/zlib. API untouched. Rebuilt: Web `5220c084…` (297 MB), Ingestor `72e60cf9…` (32 MB). Regression: Vitest targeted 40 + Go PASS; live boundary **17/17** on rebuilt images (preflight OK, downloads byte-identical). **Rescans:** Trivy Web **0/0/0/0** Critical/High/Med/Low and Ingestor **0 across severities** (was C2/H57 web, H13 ingestor); Grype Ingestor **0 matches** (was 68), Web 46 matches **all** the Node 20.20.2 binary itself (1 Critical CVE-2026-111497, fix = Node 22.23.4+ major bump — documented residual, out of approved scope); API unchanged (Trivy 0C/53H no-fix Debian, Grype perl-base C×2 no-fix). Gitleaks: 2 prose FPs, no secrets (lab literals gone). pip-audit clean. npm audit residuals are dev-only (vitest/tinypool). SBOMs regenerated ×4. Package updated in place stamps: `/tmp/opencode/phase5c-package/` manifest regenerated post-Dockerfile-change (982 files; tarball re-created — hash in Phase 5D report). Verdict: **REMEDIATION PARTIAL — BLOCKERS REMAIN** (Node-major decision + no-fix OS residuals + Azure-day checks). Report: `research/sprint-2026/PHASE_5D_FINAL_SECURITY_CLEARANCE_REPORT.md`. `OPERATIONAL_APPROVED = FORBIDDEN`; deployment remains unauthorised.

## Phase 5C dependency/container security remediation (2026-12-24)

Executed the owner-approved plan at HEAD `870994b` (unchanged; nothing staged/committed/deployed): `next` 16.3.2→**16.4.5** (minimum fixing all 19 advisories; lockfile regenerated, cross-spawn lock→7.1.2, source-map-js→1.3.0 within ranges), Python base digest refreshed ×4 stages (`df5f432e…`), Go builder → `golang:1.26-alpine@4d2cf55d…` (go.mod untouched), four lab-password literals replaced with per-run ephemeral generated credentials in the two research scripts (values never printed; caster/client pairing preserved). Rebuilt images: ingestor `7532dcfa…`, API `be4d5b46…`, Web `c421db7c…`. Regression: API 108 passed, Web 129/129, Go PASS, Ruff/mypy (330) clean, tsc/ESLint clean, host + image production builds PASS, live boundary E2E 17/17 on rebuilt images. **Rescan (Trivy/Grype/Gitleaks/pip-audit/npm/Syft, current DBs):** `next` criticals **eliminated** (FS+image); pip-audit clean (21/21); Gitleaks 2 prose FPs, no genuine secrets; **residuals:** web CRITICAL ×2 are npm's *own bundled* cross-spawn/tar inside `node:20-alpine` base (not Next bundles — root cause corrected by evidence; removing npm from runtime stage or Node-major bump is a follow-up owner decision), Grype-only perl-base Critical ×2 in API base (no fix published), OS-package HIGH debt reduced but present (API 64→53H, Ingestor 40→13H, Web busybox/libcrypto Alpine items with no newer digest available). New package `/tmp/opencode/phase5c-package/` (982 files, tarball SHA-256 `1c8577b3…`); original Phase 5 package untouched. Report: `research/sprint-2026/PHASE_5C_SECURITY_REMEDIATION_REPORT.md`. Verdict: **REMEDIATION PARTIAL — BLOCKERS REMAIN**. Next: owner decision on npm-bundle/base-residual follow-up, then fresh readiness review. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## UI/UX designer brief — Mission Control dashboard (2026-12-24)

External-designer handoff documentation created at `docs/design/NLGCP_MISSION_CONTROL_UI_UX_DESIGNER_BRIEF.md` (703 lines): phased ask (audit → Overview redesign → systematise → handoff), Mission Control vs Customer Portal surface distinction (assumption: primary scope = Mission Control `/dashboard`; Portal in-scope to be confirmed at kickoff), full route/panel inventory (7 workspaces + legacy routes preserved), MC-03 fail-closed doctrine (never HEALTHY overall, liveness≠health, verified-only map, provenance/archived labelling, safety bar always visible), required component states (loading/partial/stale/unavailable/empty/archived), Azure Fluent 2 token baseline from `style.css`, accessibility/responsive and Next.js/CSS implementation constraints, gated-control boundary, approved-honesty language rules, 12 open questions, flows to prototype, screenshot request list, and endpoint appendix. Documentation only — no code, routes, copy, or tokens changed; nothing staged/committed. Owner next: share brief + §16 screenshots with the designer (no secrets/credentials/raw data), confirm Portal scope + §14 decisions. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## Phase 3 deployment-blocker remediation sprint S1–S8 (2026-12-24)

Executed sequentially at HEAD `870994b` (unchanged; nothing staged/committed/deployed). **AUD-23:** root `.dockerignore` gnss-ingestor allowlist exceptions — ingestor + API images build PASS; web image still BLOCKED in-sandbox by npm-registry egress (host build PASS). **AUD-14:** `preflight_data_root` in `config.py` (existence/symlink/containment/access codes, no path leakage) wired into runtime attach (fail ⇒ DEGRADED + `data_root_preflight=FAILED`, catalogue still serves, `/health` liveness unchanged) + stdlib `scripts/preflight_data_root.py` CLI invoked fail-closed by `deploy.sh` with explicit `--create`; 12 new tests incl. CLI never-print-secrets + live attach degrade/recover observed in S5 topology. **AUD-15:** `restart: unless-stopped` on all 7 deploy services (all long-running; documented in compose header); lab unchanged. **AUD-16:** `backup.sh`/`restore.sh` rewritten — explicit deploy compose/env targeting, timestamped backup dir (pg dump + processed/manifests/validation tar + SHA256SUMS verified, metadata without secrets, data-root destination refused, raw archive excluded by design with lab-host retention documented), restore verifies checksums + archive safety + preflight before touching anything; **isolated drill PASS** (disposable pg1→backup→pg2+fresh data root: rows and file hashes identical; drill containers/volumes removed). **AUD-20/SEC-01/02/06:** tunnel-only architecture verified (deploy binds loopback-only, only NGINX publishes; lab `CHANGE_ME` loudly labelled LAB-ONLY in compose comment; runbook prerequisites rewritten) — register findings SEC-01/02/06 remain OPEN by their own criteria for any non-loopback use (no register edits made). **AUD-17:** full-day benchmark BLOCKED (no authentic dataset in sandbox — not fabricated); API-layer workload bound enforced (`max_epochs` int 1..2880, bool/float/str rejected, library-direct use unaffected) + runbook scope declaration (validated = short runs; decoder/full-day pending benchmark procedure in report). **AUD-05:** NGINX overwrites XFF=`$remote_addr`, XFH=`$host`, XFP=`$scheme`/https on every location (both configs); login/logout prefer `Host` over XFH (forged-XFH redirect tests PASS). **Login throttling (AUD-03):** in-memory per-source progressive delay (1s→30s cap after 5 failures) + hard 429 at 10/window (15 min), success resets; live NGINX check showed exact 1/2/4/8/16s delays then immediate 429. **Regression:** API 108 passed (incl. static), Web 129/129, Go vet/test PASS, Ruff clean, project mypy clean (330; one `type: ignore` for PyYAML stubs — no installs), tsc clean, both Compose renders PASS, `nginx -t` PASS ×2, container contract PASS. **Live re-validation:** rebuilt API image + host web build behind repo NGINX config: boundary matrix 17/17, direct-API two-token matrix correct at each layer, preflight DEGRADED→OK on permission fix with managers ATTACHED; all torn down. Report: `research/sprint-2026/PHASE_3_DEPLOYMENT_BLOCKER_REMEDIATION_REPORT.md`. Phase 1/2 reports + `tsconfig.tsbuildinfo` preserved. Next: owner review → Phase 4 deployment verification (networked-host image builds, VM benchmark, NSG confirmation) under separate authorisation. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## AUD-01/AUD-02 implementation sprint — supervisor route protection + authenticated API boundary (2026-12-24)

Owner-authorised implementation of the reviewed specification (S1–S5) on `phase14/multignss-realtime-ntrip-validation` at HEAD `870994b` (unchanged; nothing staged/committed). **S1:** proxy matcher gains exact `/` (root dashboard no longer bypasses supervisor gate); new minimal web `/health` route; both web healthchecks → `/health`. **S2:** FastAPI two-token control auth — router-level read-token dependency preserved method-agnostic (`main.py` untouched); control credential now also accepted via `X-NLGCP-Control-Token` with strict precedence (present incl. empty ⇒ authoritative, never falls back to `Authorization`; absent ⇒ legacy Bearer fallback for lab/direct callers) threaded through all 7 control POSTs (`runtime.py`, `v1_router.py`). **S3:** `/control-api` proxy gains authenticated GET (explicit 24-path allowlist + strict station/run-file patterns mirroring backend, query validation, unbuffered streaming with header allowlist), POST now forwards read token in `Authorization` + control token in `X-NLGCP-Control-Token`, shared credential helper enforces token distinctness (SHA-256 + `timingSafeEqual`, pre-upstream 503, no values logged/returned) whenever both tokens configured; special `/control-api/health` requires session only and forwards neither credential. **S4:** NGINX `/api/supervisor/`→web carve-out + `/api/` deny-404 (both configs, `nginx -t` PASS incl. TLS variant with throwaway cert); deploy compose build arg `/control-api`, plaintext read token web-only, read-token PBKDF2 hash API-only; lab compose tokenless unchanged; `.env.deploy.example` + runbook updated (unauthenticated direct-API curls removed). Discovered+fixed during validation: missing `}` in two new compose `${VAR:?…}` templates; PBKDF2 hash values in `.env.deploy` must escape `$` as `$$` (documented in template). **S5 evidence:** API 73 passed, web Vitest 115/115 (17 files), project mypy clean (328), Ruff/tsc/ESLint clean, static NGINX tests 8 passed, both Compose renders PASS. Container E2E: API image built; **web image BLOCKED in this sandbox** (npm registry unreachable from build containers — SWC musl fetch ETIMEDOUT) and **ingestor image BLOCKED by pre-existing root `.dockerignore` exclusion of `services/gnss-ingestor/` at HEAD** (unrelated to this sprint, not fixed here). Substituted topology (built API container + NGINX container with repo config + host standalone web build) passed **17/17** boundary checks incl. login through NGINX, 404 direct `/api/`, authenticated reads/downloads byte-identical, health exception, and POSTs reaching app-level state validation (409/400); direct-API two-token matrix 6/6 at correct layers; existing container contract 1 passed vs new API image. E2E containers/network/server torn down; scratch under `/tmp/opencode/aud02-e2e`. Report: `research/sprint-2026/AUD_01_AUD_02_IMPLEMENTATION_REPORT.md`. Pre-existing `tsconfig.tsbuildinfo` modification and untracked audit report preserved. `OPERATIONAL_APPROVED = FORBIDDEN` throughout; no deployment, no commit. Next: owner review of the uncommitted sprint diff; separate deployment authorisation required before any Azure use.

## Mission Control Azure/Fluent 2 design implementation (2026-12-23)

Owner-directed: restyle Mission Control (`apps/web/app/style.css`) on the Microsoft Azure portal's Fluent 2 token system. **Token layer only — no component structure, logic, or MC-03 fail-closed behaviour changed.** Fluent 2 globals added (`--color-brand-*` `#0f6cbd`/`#115ea3`/`#0f548c`, neutrals `#242424/#424242/#616161/#ffffff/#fafafa/#f5f5f5`, stroke `#d1d1d1`, status `#107c10/#9d5d00/#c50f1f`) and legacy aliases (`--mc-*`, `--bg/--panel/--text/--border/--accent/--ok/--warn/--err`) remapped onto them, so all 288 existing `var()` consumers inherit the redesign. `--accent` is now brand blue (was neutral black): links, nav-active, focus rings (2px), map markers, selected-filter buttons and Refresh CTAs all turn Fluent blue. Typography: Segoe-first stacks (`Segoe UI Variable Text/Display` → `Segoe UI` → system; proprietary Segoe never bundled, per Fluent fallback design), Cascadia/Consolas mono ahead of IBM Plex Mono; Fluent type-ramp tokens added and base text moved 12px → Body 1 14px/20px; panel/page titles, nav items, buttons (32px, Caption-1 semibold), inputs/selects (32px) and field labels adopted semibold ramp steps. One documented sub-ramp step: `.mc-page-title` 13px semibold (14px truncates in the crowded top bar — verified in preview). Spacing (4px grid), radius (2/4/6/8) and elevation tokens defined; panels stay flat + 1px stroke like portal blades. Customer Portal untouched (own scoped `.cp-root` tokens in `customer-portal.css`; guarded by test). Regression guard: new `apps/web/tests/fluent-design-tokens.test.ts` (5 tests). Verification: Vitest **88/88** (15 files), ESLint clean, `tsc` clean, production build PASS; live preview powered up (API `:8000` + web `:3000`, the CORS-allowlisted origin — `:3199` is browser-blocked by API CORS) and screenshot-verified with 13 stations plotted + Software Rover ledger live (`/tmp/opencode/mc-azure-final.png`, session scratch). Nothing staged/committed; HEAD `28a61d8…` unchanged. `OPERATIONAL_APPROVED = FORBIDDEN` throughout.

## ADR-014 ACCEPTED — container-vs-host parity gate passed exactly (2026-12-23)

Owner accepted ADR-014 after recommendation, then directed the parity gate be run and recorded **before** the status change took effect. **Parity run executed:** Phase 14D Evaluation B Direct arm (2024-01-26 EKAK00NGA→PHRI00NGA, 105.553 km), `long_baseline_est_stec`, static + kinematic, full 2,880-epoch days, identical staged inputs and identical rendered config for host pin (`b4a96cd0…`) vs in-container rebuild (`6609020b…`, image `nlgcp-api:crx2rnx-check`). **Result exceeds the 5-decimal criterion:** container-vs-host epoch diffs RMS 0.0 m / max 0.0 m (E/N/U/H/3D, both modes); solution data lines byte-identical (only `% inp file` header path differs); every metric equals the archived Phase 14D summary at printed precision (static H RMS 0.02590 m / 1,062 guard FIX / 0 escapes; kinematic H RMS 0.08327 m / 888 / 0). ADR Decision point 3 (`engine_id` labelling) implemented alongside: `rtklib_engine_id()` → `rtklib_2.4.2_p13_pinned` / `rtklib_2.4.2_p13_container` / `rtklib_2.4.2_p13_unverified`, recorded in every baseline manifest, unit-tested (3 tests; gnss_processing suite still green; Ruff/mypy 327 clean). ADR-014 status now **Accepted** with acceptance record; equivalence scope = this source pin/build flags/arm — toolchain changes require parity re-run. This supersedes the "ADR still Proposed" flag in the Supervisor-workflow entry below (same day). Record note: an earlier write of this entry was clobbered by a concurrent Azure-design session's `CURRENT_WORK.md` update; re-inserted 2026-12-23 pickup after verifying no concurrent activity. Nothing staged/committed. `OPERATIONAL_APPROVED = FORBIDDEN` unchanged. Next owner decisions remain: commit the accumulated worktree; Phase 14F batch verification → Track A; deployment vs field-validation path.

## Supervisor-workflow close-out: regression, CRX2RNX pin, supervisor login, archived labelling, container E2E (2026-12-23)

Owner-directed todo list executed on `phase14/multignss-realtime-ntrip-validation` (HEAD `28a61d8…` unchanged; nothing staged/committed). **Regression finished first:** `test_gnss_processing` + decoder/B06-B07 with `RTKLIB_SOURCE=/home/excellence/RTKLIB` = 19 passed (4 of them gnss_processing; without the env var 5 decoder tests skip), supervisor/S2/field-scoring suites 34 passed, full Ruff clean, strict mypy clean (326 files). **CRX2RNX landed:** official GSI RNXCMP 4.2.0 source tarball (`RNXCMP_4.2.0_src.tar.gz`, SHA-256 `9a452d29…bace`) built in a new `crx-builder` Dockerfile stage (tarball hash verified at build; licence = GSI terms with Hatanaka-2008 citation); host-built binary output byte-identical to host CRX2RNX 4.2.0 (`450dc590…`) on a real 2024 file; container binary SHA-256 `6060495b…` recorded in `/app/rtklib-binaries.sha256`. Pin recorded as an addendum to ADR-014 — **status still Proposed**: the worktree Dockerfile/code already implement the ADR-014 container-provenance model (sprint S5) ahead of formal acceptance; owner acceptance of ADR-014 remains an explicit open decision, not silently assumed. **Supervisor login implemented (SEC-02 mitigation, finding stays OPEN):** PBKDF2 password hash (`NLGCP_SUPERVISOR_PASSWORD_HASH`, same format as caster/API; generator `scripts/generate_supervisor_password_hash.py`, Python→Node cross-verified), HMAC-signed httpOnly 8h session cookie (`NLGCP_SUPERVISOR_SESSION_SECRET`), Next 16 `proxy.ts` gate over `/dashboard/*` + `/control-api/*` (307 login redirect / 401 JSON, defence-in-depth re-check in the proxy route, logout route); no-op in lab compose when unconfigured, **required** (`:?`) in the staging deploy compose. Labelling redirect-origin bug found in E2E (container-internal `0.0.0.0:3000`) and fixed via forwarded-host derivation before sign-off. **Archived-data labelling:** "Latest Processing Result" and "Persisted Experiment Runs & Downloads" panels now carry always-visible ARCHIVED DATA notices plus a per-row "ARCHIVED DATA — NOT LIVE" provenance column; Software-Rover panel subtitle annotated (banner already present). **Container E2E re-verified with both rebuilt images:** API runtime AVAILABLE + processing ATTACHED in-container (was DEGRADED); 2024 dataset (`2024-01-26_igs20_raw_nignet`, EKAK reference) processing run `CORRECTION_GENERATION_COMPLETED` in-container — `.24D.Z` staged via in-image CRX2RNX to `.24O`, QC ACCEPT, 61 RTCM frames; rover run completed 60 epochs solved / 0 FIX with container RTKLIB provenance recorded (`6609020b…`, commit `71db0ffa…`); unauthenticated control POST 401 (+ structured `api_rejection` audit log). Opt-in container contract test fixed for path-count drift (32→35, supervisor-workflow runs/download endpoints; unknown run file honestly 404) and passes (4 tests incl. unit contract). Web E2E: unauthenticated `/dashboard` 307→login, wrong password 303+error/no cookie, correct 303+httpOnly cookie, forged cookie 307, authenticated dashboard 200, authenticated control POST forwarded (API 409 state error, proving supervisor+token path), logout clears to 307, lab no-op mode 200/503 as designed. **Final regression:** Vitest **15 files / 88 tests**, API pytest **70 passed**, Ruff + strict mypy (326) clean, ESLint/tsc/build clean (29 web routes), base + deploy Compose renders PASS. Security register: SEC-02 mitigation text updated (status OPEN unchanged; counts 4 OPEN / 9 RESOLVED_VERIFIED / 1 VERIFIED_LAB_CONTROL). E2E containers/network torn down; scratch data root under `/tmp/opencode/e2e-data-root`. `OPERATIONAL_APPROVED = FORBIDDEN` throughout; Phase 14F background batches unaffected. Next: owner decisions — ADR-014 acceptance + commit of the accumulated uncommitted worktree.

## Phase 14F execution started — R2 pin recorded; WUM + PRIDE batches running (2026-12-23)

Owner directed carry-on 2026-12-23. **Engine track DONE to pin:** both candidates built isolated (`/home/excellence/rtklib-candidates/`, pinned p13 untouched) — b34 via Ubuntu source package (SHA-256 verified vs signed `.dsc` `81ad284e…`; smoke: GPS static reproduces archived p13 to <0.1 mm, conf `l1+l2→l1+2`); demo5 b34k via jsDelivr complete-transfer fetches at commit `55a0f2c…` (GitHub tarball/clone stalled from this host; truncated first-pass files discarded/refetched; assembled-subset manifest SHA-256 `8f6ccb6e…`; smoke: runs clean, drifts RMS 0.200 m from p13 — tuning difference to quantify). **R2 pin: demo5 b34k** (`engine_id=rtklib_demo5_b34k`, binaries `30d03761/61ed3046/13a9f44a/7552a2c7…`) recorded as amendment in ADR-013; b34 documented fallback. **Data track RUNNING in background:** WUM downloads restarted for missing/corrupt only (76/120 files at snapshot; 5 gzip-corrupt partials removed/refetching); PRIDE batch launched 4 workers by station over all 24 DOYs (self-skips incomplete DOYs; BKFP DOY001 pre-done + ULAG DOY001 DONE rc=0 at snapshot; ~5 min/run under download contention). Multi-day doc deviation recorded 2026-12-23 (station-list transcription corrections pre-execution; DOY picks + 126 total verified unchanged by recomputation). Next: WUM completion → PRIDE rerun fills remaining DOYs → repeatability acceptance → catalogue → Track A evaluation under protocol v1 only after those gates. Nothing evaluation-grade run yet; `OPERATIONAL_APPROVED = FORBIDDEN`.

## MC-03 — Mission Control Overview panel audit + fix pass (2026-12-23)

Owner-directed conceptual review (Mission Control purpose → live-scientific-processing interface definition → "can it be a dashboard" boundary), then a panel-by-panel audit of `/dashboard` against the fail-closed test (*subsystem dies ⇒ red/UNAVAILABLE, or keeps smiling?*). Report: `research/sprint-2026/MC_03_OVERVIEW_PANEL_AUDIT.md` (incl. resolution addendum). **Verdict: doctrine sound (overall assessment never HEALTHY, verified-only map, NOT-LIVE banners); correction needed, no redesign.** P1 defects: (A) endpoint-liveness rendered as subsystem HEALTHY (`PlatformStatusPanel` HTTP-200 rows; unconditional archives row in `CapabilityOverviewPanel`; telemetry strip RTCM/mountpoints HEALTHY on mere caster attach); (B) Overview contradicts newer backend — health matrix reads never-probed health-summary fields + hardcoded Redis NOT MONITORED while `/infrastructure/status` probes live (Architecture workspace already uses it), and the 13-endpoint snapshot excludes `/runtime/status` + `/network/status` + `/stations/health`; safety-bar/correction values defaulted when backend dead; (C) dormant live-state bugs masked only because Stage B is off (inspector LIVE ON=HEALTHY vs LAST OBS NOT AVAILABLE; map live class outranks partial-unverified; default OSGF selection). Plus P2 duplication (4 overlapping status panels — merge into one ledger) and hierarchy (replay/processing above platform truth — reorder). **Fix pass applied 2026-12-23 (owner-approved, frontend-only, no backend change):** snapshot 13→17 endpoints (`/infrastructure/status`, `/runtime/status`, `/network/status`, `/stations/health`); PlatformStatus/Capability/strip rows derived from subsystem fields (transport success never HEALTHY — replay ERROR, zero-frame caster, and evidence-free capability rows now fail closed); health matrix Postgres/NATS/Redis/Ingestor from live probes + Station Monitoring from `/stations/health`; overall assessment probe-sourced; new `RuntimeNetworkPanel` (supervisor attachments, control-gate disabled-by-default with no browser token, WS5 network attached ⇒ DEGRADED research/lab, connected-vs-usable station counts); CorrectionSummary values UNAVAILABLE-not-defaulted (safety bar remains policy-annunciator constants, backend-overridable — deliberate exception preserving SSR invariants); dynamic RTCM MAX; dormant-bug fixes (inspector LIVE = DEGRADED AGE UNVERIFIED, map partial>live marker priority + DEGRADED badge, no implicit OSGF selection, roster footer tracks classification, events uniform FAULT scoped to ring buffer, COMPLETED neutral colour); Overview reordered platform-truth-first. Full 4-panel merge deferred (panels now agree; simplification optional). Verification: tsc clean, ESLint `--max-warnings=0` exit 0, Vitest **13 files / 72 tests PASS** (68 prior + 4 MC-03 regressions; fixtures updated where they encoded the defects), Next.js build PASS, standalone SSR `/dashboard` HTTP 200 with Supervised Runtime panel + FORBIDDEN markers. Nothing staged/committed. Phase 14F Gate 1 state unchanged (below).

## Phase 14F Gate 1 preparation — owner-approved 2026-12-22 (ADR-013 + multi-day plan)

Owner approved both proposed tracks on 2026-12-22: (1) secondary modern RTKLIB parallel benchmark, (2) multi-day evidence plan. Deliverables this session (concurrent December-sprint drafts in the worktree preserved and built upon, not duplicated): ADR-013 (`docs/technical-baseline/v1.0/adr/ADR-013-secondary-modern-rtklib-engine.md`, drafted by sprint; owner-approval record + upstream-verified R2 candidate note appended — b34 commit `180043e…` E01–E36 verified, demo5 synced-to-b34 + PAR enhancements; recommendation: build both isolated, pin one by amendment **before any build/run**) and `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_multiday_preregistration_v1.md` (24 pre-registered 2024 days Jan–Aug: DOY 001/011/021/032/041/051/061/070/082/092/102/112/122/132/142/153/162/171/183/191/199/214/218/221 = 16 DEV + 8 HOLDOUT, 126 station-days; deterministic tercile-per-month rule from on-disk inventory, ≥4 stations + BRDC, August ≥3 exception documented; DOY-list SHA-256 `5f8e5bde…`). Next gates, in order: R2 pin amendment (both candidates built isolated + provenance) → WUM product download for the 24 DOYs → PRIDE truth batch (126 station-days, acceptance = multi-day repeatability + Phase 4 QC, per-day truth, no epoch transfer) → positioning arms only under `phase14f_experimental_protocol_v1.md`. Nothing installed/built/run under ADR-013 yet; Gate 2 (`<50 km`) still NOT MET; `OPERATIONAL_APPROVED = FORBIDDEN`. Worktree also carries the concurrent sprint's uncommitted S2/S3/S5 work — untouched by this change.

## Master Engineering Programme WS1–WS7 — Programme Close (2026-12-14)

Sequential execution complete on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (unchanged; nothing staged/committed/pushed at any point; `git diff --check` exit 0). Reports: `PHASE_00D…` (WS1), `PHASE_02…` (WS2), `PHASE_03…` (WS3), `PHASE_04…` (WS4), `PHASE_05…` (WS5), `PHASE_06…` (WS6), `PHASE_07…` (WS7) in `research/sprint-2026/`, plus `runbooks/PHYSICAL_ROVER_VALIDATION.md`.

- **WS1** Preservation/baseline freeze + base-Compose `depends_on` regression fix. **WS2** Application stabilisation: hatchling build-drift fix, digest pinning, standalone staging compose (auth Redis), web build-arg fix; full reproduction matrix. **WS3** Supervised lifespan runtime (caster/replay attached in-container, processing when RTKLIB present), token-gated control POSTs (disabled by default), `/runtime/status`; container replay E2E 31/31 CRC-clean + host processing run completed. **WS4** Go ingestor session wiring (recorded + live modes, terminal-auth no-retry), Python epoch synchronisation/station monitoring; recorded E2E 31/31 CRC-ok. **WS5** Rover-aware network engine layer (GGA intake, ENU hull decisions, freshness/station-loss gates, archived Fixed-VRS provider wrapping untouched algorithms; fail-closed small-window pass-through verified). **WS6** TLS loopback caster/clients, PBKDF2 hashed credentials + rotation, mountpoint ACLs; register evidence-updated (SEC-03/04/05/07/08/09/12 RESOLVED_VERIFIED; 6 OPEN remain). **WS7** Physical rover: readiness package complete, **field validation BLOCKED** (no hardware/control — honestly unmet).
- **Final regression (2026-12-14):** Python **984 passed / 1 skipped** (opt-in container test then run separately: **1 passed** vs rebuilt final image); Go vet/test PASS; Vitest **68/68**; Ruff clean; strict mypy clean (320 files); base + staging Compose renders PASS; no leftover test containers/ports.
- **Programme position:** success blocks A–E/G met at lab/archived scope; F (physical validation) blocked on hardware/control. NLGCP remains a research platform with an integrated, supervised offline/loopback prototype core — `OPERATIONAL_APPROVED = FORBIDDEN`, live CORS `BLOCKED_EXTERNAL_ACCESS`. Entire programme sits in the **uncommitted** worktree (owner commit decision pending; WS discipline staged nothing).

## Workstream 7 / Phase 07 — Physical Rover Validation: BLOCKED (readiness complete) (2026-12-14)

WS7 executed as readiness preparation only on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (nothing staged/committed). Report: `research/sprint-2026/PHASE_07_PHYSICAL_ROVER_VALIDATION.md`; runbook: `runbooks/PHYSICAL_ROVER_VALIDATION.md`. `OPERATIONAL_APPROVED = FORBIDDEN`.

- **Evidence of absence (verified):** no receiver/rover logs anywhere in repo or data root; all rover evidence is RTKLIB software-rover vs PRIDE truth (Phase 14D/E scope); Phase 16 Not Started; payloads `BLOCKED_HARDWARE_ACCESS`; catalogue station receivers are third-party station kit, not rover stock; no field control occupied, no field-validation directory exists.
- **Delivered readiness package:** hardware inventory tied to WS3–WS6 streams (RTCM MSM/NTRIP/logging/ARP documentation), independent-control procedure (verified catalogues with ARP transfer or new PRIDE PPP-AR occupations; never self-truth), experiment matrix (1–5/10–50/50–150+ km × static/kinematic × repeats incl. post-sunset), evidence layout + hashing, pre-flight checklist (incl. lab decode test + scorer dry-run on 14D/E files), abort criteria.
- **Exit: BLOCKED, criteria NOT MET** (equipment/control/field accuracy all absent — honestly unclaimed). Unblock = procured rover+antenna+survey kit, permitted control, reference-side decision (physical base or labelled replay-via-caster), scorer ready, scheduled window.
- **Programme position after WS1–WS7:** A–E/G met at lab/archived scope (WS2–WS6 reports); F (physical validation) unmet/blocked. NLGCP = research platform with integrated offline/loopback prototype; not operational. `git diff --check` exit 0.

## Workstream 6 / Phase 06 — Distribution and Security (2026-12-14)

Completed WS6 on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (nothing staged/committed). Report: `research/sprint-2026/PHASE_06_DISTRIBUTION_AND_SECURITY.md`. `OPERATIONAL_APPROVED = FORBIDDEN`; no public deployment.

- **TLS NTRIP (loopback lab):** caster TLS termination (≥TLS1.2, cert-pair fail-closed, handshake failures counted/fault-evented, `tls_enabled` in snapshot) + Python client TLS wrap (verified default, CA support, explicit-only insecure diagnostic). ACL: per-user mountpoint allowlists enforced 403 fail-closed.
- **Hashed credentials:** `CredentialStore` now PBKDF2-HMAC-SHA256 (200k, per-user salt, pre-hashed entries accepted, atomic `rotate()`); plaintext never retained (logger redaction fed from operator config). WS6 tests 8 passed: hashing/rotation, ACL allow/deny, concurrent clients 3/3+3/3, TLS 3/3 + plain-rejected, SEC-03 exhaustion 503, SEC-08 401-by-default, SEC-12 malformed recorded. Existing caster/B-08 suites re-pass (42 combined).
- **Register evidence update:** SEC-03/04/05/07/08/09/12 → `RESOLVED_VERIFIED` (code+executed tests+residual risk recorded per finding); SEC-01/02/06/10/11 mitigations updated to current truth, SEC-13 unchanged — now **6 OPEN / 7 RESOLVED / 1 VERIFIED_LAB_CONTROL**. Downstream counts updated (diagnostics {14,6}). Ruff/mypy(320) clean.
- **Interop (loopback scope):** RTKLIB str2str/rtkrcv (WS2 soak) + Python TLS/plain + concurrent delivery proven; WAN unmeasured (no testbed); Go-TLS↔Python-TLS E2E not run (limitation recorded).
- **Exit:** WS6 COMPLETE (lab scope). Deployment still requires ADR + open-SEC closure/risk acceptance. Next = WS7 (expected BLOCKED on hardware). `git diff --check` exit 0.

## Workstream 5 / Phase 05 — Network RTK Engine (2026-12-14)

Completed WS5 on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (nothing staged/committed). Report: `research/sprint-2026/PHASE_05_NETWORK_RTK_ENGINE.md`. `OPERATIONAL_APPROVED = FORBIDDEN`; operational VRS `VRS_GEOMETRY_ONLY`, atmosphere `BEST = ZERO`, FKP/MAC unimplemented.

- **Engine layer (new `network_engine.py`, algorithms untouched):** rover intake (direct + checksum-validated NMEA GGA), usable-station selection via WS4 monitor, shared-ENU convex-hull containment, fail-closed strategy decisions (geometry-only lock default; experimental Fixed-VRS only with explicit opt-in; single-base candidate = decision only), streaming batches with freshness gate + station-loss re-decision, provider protocol. `ArchivedFixedVrsProvider` wraps validated 2011 synthesis (cached IAR field; encodes only on SYNTHESIZED; unsupported windows blocked honestly).
- **Supervised wiring:** runtime attaches engine (13 truth-ready catalogue stations, GEOMETRY_ONLY defaults); `GET /network/status` (31 OpenAPI paths). C++ nrtk-engine remains documented STUB (Python layer chosen deliberately).
- **Validation:** engine tests 8 passed (GGA, interior lock/eligible, exterior blocked, stale generates nothing, station-loss blocks, archived smoke); archived provider on real 2011 quad returns FLOAT_ONLY fail-closed at small windows (frames=0, nothing fabricated) — full-window FIX evidence remains sprint/Phase-14E at original scope. API tests 65 passed; Ruff clean; strict mypy clean (319 files). No new accuracy claims; short-baseline/multi-day/field validation explicitly unresolved.
- **Exit:** WS5 COMPLETE. Next = WS6 distribution & security. `git diff --check` exit 0.

## Workstream 4 / Phase 04 — GNSS Ingestion (2026-12-14)

Completed WS4 on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (nothing staged/committed). Report: `research/sprint-2026/PHASE_04_GNSS_INGESTION.md`. `OPERATIONAL_APPROVED = FORBIDDEN`; live CORS still `BLOCKED_EXTERNAL_ACCESS`.

- **Go session wiring:** new `internal/ntrip/session.go` `SessionRunner` (recorded-file mode + live NTRIP mode with handshake validation, framer metrics, idle-stall detection, bounded reconnect, terminal auth/not-found never reconnects, context-cancel graceful stop). `main.go` now starts the session when a source is configured+valid (was health-only); invalid config → no session, honest DISCONNECTED. Config gains `NLGCP_INGESTOR_RECORDED_FILE`/`PLAYBACK_DELAY_MS` with recorded-mode validation refactor. Health `/status` gains `ingestion` metrics block.
- **Epoch sync/monitoring (Python):** new `epoch_sync.py` — per-station synchroniser (ACCEPTED/DUPLICATE/OUT_OF_ORDER/GAP/CLOCK_DISCONTINUITY with missing-epoch accounting, watermark never moves backward), `common_epochs` intersection, `StationMonitor` connected-vs-usable freshness semantics, constellation UNKNOWN honesty.
- **Verification:** Go vet/test PASS (incl. 3 new session tests: recorded counting, live fake-caster, terminal-auth single-attempt); Python sync tests 3 passed, Ruff/mypy clean; **live binary E2E** on authentic 2024 exp-VRS recording: COMPLETED, 31/31 frames CRC-ok ({1005:1,1074:30}), /ready 200, SIGTERM exit 0. No live source contacted (no authorised credentials exist).
- **Exit:** WS4 COMPLETE (recorded-stream ingestion). Next = WS5 network engine. `git diff --check` exit 0.

## Workstream 3 / Phase 03 — Backend Integration (2026-12-14)

Completed WS3 on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f226…` (nothing staged/committed). Report: `research/sprint-2026/PHASE_03_BACKEND_INTEGRATION.md`. `OPERATIONAL_APPROVED = FORBIDDEN`.

- **Supervised runtime:** new `apps/api/src/nlgcp_api/runtime.py` (`RuntimeSupervisor` attach/detach + single processing worker + control gate); FastAPI lifespan attaches `BoundedEventBus` + loopback caster (ephemeral port/creds) + `HistoricalReplayOrchestrator`, and `GnssProcessingManager` only when `rnx2rtkp` present (else honest DEGRADED). API image extended with correction-service closure (+numpy==2.5.3, found missing in-container) via pyproject/Dockerfile/.dockerignore. Host editable `.pth` repaired (correction_service src) + hatchling pinned in both pyprojects.
- **Gated control (disabled by default):** `NLGCP_CONTROL_ENABLED` + bearer `NLGCP_CONTROL_TOKEN` (constant-time) guard `POST /replay/{start,pause,resume,stop}` and `POST /processing/run`; `GET /runtime/status` added (OpenAPI 30 paths, all else GET-only). Mission Control replay panel now shows live runtime state; execution stays outside the browser (no token) — no fake buttons.
- **Decisions recorded:** PostgreSQL deferred (asset catalogue remains single truth; DB probe-only), NATS JetStream deferred (in-process BoundedEventBus is the actual bus), Redis no consumer (probe-only). Processing-run state = manager history + on-disk manifests under data root.
- **Verification:** API tests 57 passed (new gate/attach tests); container E2E: attached DEGRADED-honest (processing absent in slim image), 401 unauthenticated, token start → COMPLETED 31/31 frames CRC 0, pause/resume/stop cycle OK; host E2E: runtime AVAILABLE, gated processing run → `CORRECTION_GENERATION_COMPLETED` with manifest + 16-frame .rtcm3 bundle. Frontend lint/tsc/Vitest 68 green.
- **Exit:** WS3 COMPLETE (recorded-stream milestone). Next = WS4 ingestion. `git diff --check` exit 0.

## Workstream 2 / Phase 02 — Application Stabilisation (2026-12-12)

Completed Workstream 2 on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f2268bf0567f00115d82ffaade1ef0ba3267` (unchanged; nothing staged/committed/pushed). Report: `research/sprint-2026/PHASE_02_APPLICATION_STABILISATION.md`. `OPERATIONAL_APPROVED = FORBIDDEN` throughout; no WS3+ work started.

- **Root-cause fixes:** (1) API Docker build had broken from unpinned hatchling build backend (`ResolutionImpossible` via trove-classifiers) — pinned `hatchling==1.28.0` + `--no-build-isolation` in `apps/api/Dockerfile`; (2) staging `ports: !override []` proved ineffective on Compose v2.5.0 (all merge variants tested) — rewrote `infrastructure/deployment/compose.deploy.yml` as a standalone stack (only NGINX publishes, loopback-default), updated `deploy.sh` + runbook; (3) staging Redis authenticated healthcheck + API Redis probe now sends `AUTH` when URL has password (`infrastructure.py`, verified CONNECTED vs `NOAUTH` unauthenticated); (4) web Dockerfile now declares `ARG NEXT_PUBLIC_NLGCP_API_URL` so staging same-origin builds bake in; (5) opt-in container test updated 15→24 paths + leak-guard exemption for `/security/findings` body only; (6) `.gitignore` exception for `.env.deploy.example`. All base images digest-pinned (python/node/golang/alpine/postgis/nats/redis/nginx). Scanner unavailable locally (no trivy/grype/scout) — SEC-10 stays OPEN, deferred WS6.
- **Reproduction (all freshly run):** Go vet/test/gofmt clean; API pytest **51 passed**; full Python **959 passed / 1 skipped** (298.6 s, `RTKLIB_SOURCE`); rtkrcv loopback soak **10/10**; Ruff clean, strict mypy clean (313 files); Vitest **13 files / 68 tests**, ESLint + tsc clean; CTest 1/1 (honest STUB status); container contract **1 passed**. Docker builds PASS (api 243 MB, web 295 MB, ingestor 21.4 MB).
- **Runtime matrix:** minimal api+web topology healthy without dependencies, 24/24 GETs 200, unknown station 404; full lab stack probes CONNECTED (postgres `TCP_REACHABLE_DRIVER_UNAVAILABLE` expected — no psycopg in image), ingestor `/ready` 503-when-disabled confirmed live; 17 frontend routes 200 + headless-Chromium dashboard DOM with live stations/safety banner; restart recovers, kill stays exited 137 (`restart: no`), manual up recovers. **Staging standalone stack** (dummy secrets, loopback 18080): all healthy, NGINX `/health`+`/api`+`/dashboard` 200, only NGINX published on host; torn down clean (`down -v` dummy volumes only).
- **Exit:** WS2 COMPLETE. Next = Workstream 3 (backend integration) only, from this frozen baseline. `git diff --check` exit 0 at close.

## Workstream 1 / Phase 00D — Preservation and Baseline Freeze (2026-12-12)

Completed Workstream 1 of the Master Engineering Execution Programme on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f2268bf0567f00115d82ffaade1ef0ba3267` (unchanged; 6 ahead / 0 behind origin; nothing staged/committed/pushed). No Workstream 2+ implementation started. Report: `research/sprint-2026/PHASE_00D_WORKTREE_PRESERVATION_AND_BASELINE_FREEZE.md`.

- **Preservation audit:** 28 tracked modifications + all untracked paths inventoried and preserved (Phase 02A/B + Mission Control 2.0 worktree, same-day Master-session MC-01/02 + deployment-prep artefacts at 17:35–17:57, staging scripts/runbook, `rtkrcv.nav/.trace`, lock files). 13 worktrees intact, 0 stashes, no merge/rebase state, no staged changes. Concurrent session reconciled: its probe/MC/defect-fix/deployment-prep work preserved untouched except the single Compose fix below; no protected research/Phase 14D/E/security/manuscript records altered; `.env` not read.
- **Compose regression (root cause + fix):** worktree base `compose.yml` had gained `api.depends_on: service_healthy` on postgres/nats/redis/gnss-ingestor directly contradicting its own "never requires these services" comment and breaking the Phase 02B-verified api+web-alone topology. Removed the block (probe env URLs retained; probes fail closed honestly). Verified: base + deploy-override `docker compose config --quiet` exit 0 (isolated dummy data root, empty env file); rendered `api.depends_on=None`.
- **Staging flaws formally documented (fix owned by WS2/WS6, concurrent files preserved):** (1) `ports: !override []` in `infrastructure/deployment/compose.deploy.yml` is ineffective on local Compose v2.5.0 — rendered staging config still publishes all base ports loopback, so the "unpublished data services" claim fails here (newer-target unverified); (2) staging Redis `--requirepass` inherits unauthenticated `redis-cli ping` healthcheck → never healthy. Also: `.gitignore .env.*` swallows `.env.deploy.example` template (WS2 hygiene).
- **Baseline freeze:** working = asset-backed API (24 GET paths), MC web (builds; new-theme visual QA still outstanding), Go health boundary (readiness fixed), loopback correction scripts (rtkrcv PTY fix), offline science chain. Broken/disconnected unchanged: deployed-API manager attachment, Go NTRIP client start, Postgres/NATS/Redis app wiring, correction-service packaging, HEAD api image (worktree-fixed). Test baseline [P] Master session: Python 958/1skip/(1 path-contract fail→fixed), Ruff/mypy(313) clean, Vitest 68, Go/CTest pass — WS2 to reproduce. Security: 14 findings, 13 OPEN, SEC-14 lab control; `OPERATIONAL_APPROVED = FORBIDDEN`.
- **Exit:** WS1 COMPLETE. Next: Workstream 2 (application stabilisation) only. `git diff --check` exit 0 at close.

## 2026 Master Engineering Programme + Mission Control 2.0 (2026-12-12)

Completed one continuous 13-phase engineering execution plus the Mission Control 2.0 redevelopment directive on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f2268bf0567f00115d82ffaade1ef0ba3267` (unchanged; nothing staged/committed/pushed; Phase 02A/02B uncommitted work preserved). `OPERATIONAL_APPROVED = FORBIDDEN` throughout; no raw data, Phase 14D/E records, manuscripts, protected refs, or security register modified.

- **Backend/API:** structured logging, X-Request-Id, security headers, generic 500 handler; 9 new GET endpoints (24 OpenAPI paths, all GET-only): `/stations/health`, `/infrastructure/status` (live PostgreSQL/NATS/Redis/ingestor probes — verified CONNECTED against real Compose services, credentials never returned), `/architecture`, `/experiments` (17), `/datasets` (21), `/replay/datasets`, `/processing/datasets`, `/validation/rover/status`, `/security/findings` (register as-recorded: 14 findings, 13 OPEN). Experiment/dataset assets now packaged into the API image.
- **Defect fixes:** Go ingestor `/ready` returns 503 NOT_READY when ingestion disabled; nondeterministic `rtkrcv` loopback test root-caused to missing controlling TTY and fixed with PTY spawn + bounded polling (3/3 passes); caster sourcetable auth-by-default (SEC-08) and `fetch_sourcetable` error accounting (SEC-12); `nrtk-engine --status` reports honest STUB maturity; standalone `services/station-monitor/monitor.py` classifier.
- **Mission Control 2.0 (MC-01–08):** monochrome light token system (Source Sans 3 / IBM Plex Sans / IBM Plex Mono stacks, system fallbacks — no font files bundled), 7-workspace navigation with all legacy routes preserved and mapped to parents, new Infrastructure + Security workspaces, Overview platform-status/capability panels (readiness-ledger sourced), FKP/MAC Coming-Soon panel, replay config/results/logs panels (execution honestly PENDING BACKEND INTEGRATION — read-only API), Phase 14E wired into UI with limitations retained. Reports: `research/sprint-2026/MC_01_MISSION_CONTROL_AUDIT.md`, `MC_02_MISSION_CONTROL_REDEVELOPMENT_REPORT.md`.
- **Deployment preparation (not deployed):** `infrastructure/deployment/` NGINX same-origin proxy (TLS-ready), staging compose override (required secrets, unpublished data services, read-only API), guarded deploy/backup/restore/rollback scripts, `runbooks/CONTABO_DEPLOYMENT.md`. No VPS purchased, no DNS, no public exposure.
- **Verification:** full Python suite 958 passed / 1 skipped / 1 failed (sole failure = intentional 15→24 path-count contract, updated and passing); Ruff clean; strict mypy clean (313 files); Vitest 13 files / 68 tests PASS; ESLint + typecheck clean; Next.js build PASS (25 routes); standalone SSR + live API smokes PASS; Go tests PASS; CTest PASS. Reports: `research/sprint-2026/NLGCP_MASTER_ENGINEERING_EXECUTION_REPORT.md`.


## Phase 02B — Container Runtime Verification (2026-12-11)

Completed the independent Phase 02B Docker Compose runtime verification on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f2268bf0567f00115d82ffaade1ef0ba3267`, without staging, committing, or pushing. No application code, Compose configuration, Dockerfile, scientific asset, raw data, Phase 14E record, protected ref, or operational boundary was changed.

- **Build and runtime:** No-cache Compose builds produced API image `nlgcp-phase02b_api:latest` (`sha256:e465df77…`, `62,847,131 B`) and web image `nlgcp-phase02b_web:latest` (`sha256:04a4328d…`, `71,816,870 B`). With isolated `NLGCP_DATA_ROOT=/tmp/opencode/phase02b-data` and an empty env file, both containers started healthy; host publication was loopback-only (`127.0.0.1:8000`, `127.0.0.1:3000`). PostgreSQL/NATS/Redis/`gnss-ingestor` were not started and were not required.
- **API and frontend:** OpenAPI `path_count=15`; all 15 GET routes returned `200`, unknown station `404`, `/health` `{"status":"ok","service":"nlgcp-api"}`. Frontend 20-route sweep returned `200`; static assets and safety markers passed. API contract remains `13` stations, `14` security findings (`13 OPEN`), `operational_approved=false`, `FORBIDDEN`, `VRS_GEOMETRY_ONLY`, `127.0.0.1_LOOPBACK_ONLY`.
- **Browser integration and failure:** Headless Chromium CDP dashboard test observed `13/13` API responses `200`, zero runtime exceptions, and only `/favicon.ico` `404`. With the API stopped, the web container stayed healthy and `/dashboard` returned `200`; the browser showed explicit `CONTROL PLANE OFFLINE` / `API UNAVAILABLE` states, `26` expected connection-refused retries, and no fabricated telemetry. After manual API restart, a fresh browser load recovered to `API 13/13`.
- **Recovery and limits:** Manual API and web restarts recovered successfully. A forced API kill left it exited (`137`, `restart=no`) until manual start; automatic container restart is not configured. The frontend uses a browser-side `127.0.0.1:8000` fallback (no server-side proxy); the Compose network resolves `api:8000`, but the application does not use a container-to-container frontend API path.
- **Regression and state:** API tests `44 passed in 47.42s`; container smoke `1 passed in 23.48s`; frontend lint and typecheck pass; Vitest `12` files / `66/66` pass. Clean `docker compose down` exit `0`; containers/network removed, volumes retained, host listeners cleared. `945/945` still not reproduced; no image digest pinning/scanner (Phase 02A limitations remain). Report: `research/sprint-2026/PHASE_02B_CONTAINER_RUNTIME_VERIFICATION.md` (`541` lines, SHA-256 `08da19d6…`). Phase 02C not started; stop for approval.

## Phase 02A — FastAPI Container Stabilisation (2026-12-11)

Completed the Phase 02A container repair on `phase14/multignss-realtime-ntrip-validation` at HEAD `8669f2268bf0567f00115d82ffaade1ef0ba3267`, without staging, committing, or pushing. The pre-fix image failed at import with `ModuleNotFoundError: No module named 'nlgcp_rtcm_generation'`; the image now builds a self-contained `nlgcp-api` wheel with the complete RTCM import closure, pinned dependencies, and only the three authoritative read-only API assets.

- **Packaging and assets:** Added `apps/api/pyproject.toml`, `apps/api/requirements.lock` (`20` pinned packages), multi-stage `apps/api/Dockerfile`, `.dockerignore` allowlisting, `apps/api/src/nlgcp_api/assets.py`, and fail-closed `503` handling in `v1_router.py`. Assets remain `13` unique stations, `14` security findings (`13` `OPEN`, `1` `VERIFIED_LAB_CONTROL`), with `NLGCP_API_ASSETS_ROOT=/app/assets` in the image.
- **Verification:** Final image `nlgcp-api-phase02a-local` (`sha256:7c369e79819c…`, `62,847,881 B`, Python `3.12.16`, UID/GID `65532`) passed the read-only loopback container smoke test (`1 passed in 16.58s`): 15 paths, all GETs `200`, station count `13`, security `{total: 14, open: 13}`, unknown `404`, POST `405`, and `operational_approved=false`. API tests `44 passed in 4.61s`; Ruff and strict mypy (`311` files) pass. Missing assets return generic `503` while `/health` remains `200`.
- **CI and limits:** Added the `api-container` workflow job and `tests/container/test_api_container.py`; local YAML and `docker compose config --quiet` pass. The full repository suite was not rerun, `945/945` is still not reproduced, the base image is not digest-pinned, and no image scanner is wired. Report: `research/sprint-2026/PHASE_02A_API_CONTAINER_STABILISATION.md`. Phase 02B runtime verification subsequently completed; see the latest entry.

## Workstream A — Technical Development and Implementation Report (2026-12-07)

Completed the comprehensive **NLGCP Technical Development, System Architecture, Implementation and Validation Report** (reporting date **7 December 2026**) on active branch `phase14/multignss-realtime-ntrip-validation` above verified commit `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`, preserving all historical phase reports, original Phase 14E records (`d1eef15`, `7345899`), protected Git references, and immutable raw GNSS datasets completely untouched.

- **Deliverables Created:**
  - Master 17-chapter Markdown report + Technical References: `docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.md` (`988` lines, `21,776` words, SHA-256 `3876ac8f2c1082d9…`).
  - Self-contained Word DOCX combining master report, 8 embedded 220-DPI diagrams, and all 4 appendices (generated via `pandoc 3.1.3` with TOC): `docs/reports/NLGCP_Technical_Development_and_Implementation_Report_2026.docx` (`3,129,597 B`, SHA-256 `43107cd6c6bb7812…`).
  - Four standalone supporting appendices under `docs/reports/appendices/`: `Appendix_A_Implementation_Status_Matrix.md`, `Appendix_B_Experiment_and_Validation_Register.md`, `Appendix_C_Technical_Evidence_Register.md`, and `Appendix_D_Outstanding_Limitations_Register.md`.
  - Eight custom architecture and workflow diagrams (`docs/reports/diagrams/fig01_overall_architecture.png` through `fig08_experiment_validation_workflow.png`) accurately distinguishing implemented/verified, empirically validated, partial/scaffold, and blocked/planned/forbidden components.
- **Governance & Audit Integrity Preserved:** Reflects Phase 14E `CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS` (including reconciled `184/184` vs `174/174` `standard_brdc_saas` false-fix rejections, `25/56` `--resume-run-dir` `wall_s = 0.0` timing provenance, `0` empirical ROTI/PDOP guard triggers vs synthetic tests, and `phase14e_validation_summary.json` hash prefix `440c40afae9f…` — noting `${NLGCP_DATA_ROOT}` was unmounted during sandbox compilation), Phase 14F `PLANNED / NOT STARTED`, `OPERATIONAL_APPROVED = FORBIDDEN`, `RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `SEC-01`–`SEC-13` formally `OPEN` in `security_findings_register.json` (with B-08 lab mitigations on `SEC-03..05/07/09/11` transparently reconciled), `SEC-14 = VERIFIED_LAB_CONTROL`, `BLOCKED_EXTERNAL_ACCESS`, and `BLOCKED_HARDWARE_ACCESS`.
- **Verification:** Programmatic documentation & DOCX QA PASS (`17/17` chapters, `4/4` appendices, `8/8` diagrams embedded and ZIP/XML verified, zero broken links, zero secret matches); `git diff --check` verified. No unrelated GNSS experiments executed and no scientific datasets modified.

## Workstream B — Dual-Publication Research Evidence & Manuscript Planning Suite (2026-12-08)

Completed a strictly read-only dual-publication evidence and manuscript-planning audit on `phase14/multignss-realtime-ntrip-validation` at audit baseline `a7330a2f3fda82c4bc15002a9380f3b9b89d974f`, preserving source code, scientific results, Phase 14E records, protected Git references, and immutable raw GNSS data untouched. Status: **Planning / evidence preparation — NOT SUBMISSION-READY**. `OPERATIONAL_APPROVED = FORBIDDEN`; Phase 14F remains `PLANNED / NOT STARTED`; live CORS remains `BLOCKED_EXTERNAL_ACCESS`; physical rover hardware remains `BLOCKED_HARDWARE_ACCESS`.

- **Shared evidence and governance foundation (`research/publications/README.md`, `research/publications/shared/`):** README `12,977 B` / `72` lines / `1,377` words plus `9` shared files (`110,800 B`) covering research context, repository/environment inventory, terminology, publication boundaries, verified references, references requiring verification, claim verification, and manuscript quality review. The master `40`-claim register records `18 VERIFIED`, `10 PARTIALLY VERIFIED`, `5 UNSUPPORTED`, `4 REQUIRES AUTHOR CONFIRMATION`, and `3 NOT APPLICABLE/FORBIDDEN`; `23` references are verified and `23` require verification.
- **Publication 1 — Architecture & Development (`research/publications/publication-01-architecture/`):** `22` content files including a `78,313 B` / `410`-line / `9,449`-word manuscript, a `1,681,485 B` DOCX, `4` figures, and `5` CSV tables. Status: **Planning / evidence preparation — NOT SUBMISSION-READY**; author confirmation remains required for `CONF-01`–`CONF-08`, and publication-grade vector figures and systematic literature verification remain outstanding.
- **Publication 2 — Experimental Evaluation (`research/publications/publication-02-experimental/`):** `28` content files including a `66,460 B` / `328`-line / `8,616`-word manuscript, a `1,688,043 B` DOCX, `5` figures, and `5` CSV tables. Status: **Planning / evidence preparation — NOT SUBMISSION-READY**; Phase 14D/14E results remain single-day descriptive evidence, with no inferential multi-day statistics, `<50 km` Nigerian RINEX 3.04 baseline, PAR comparison, live CORS, or physical rover validation.
- **Boundaries:** No source code, scientific result, Phase 14E record, protected reference, raw dataset, or historical evidence was modified. The suite is preserved in controlled documentation commits; no push has been performed.

## Phase 14E — Formal Scientific Closure & Phase 14F Planning (2026-12-04)

**Phase 14E Status:** **CLOSED — ACCEPTED WITH DOCUMENTED LIMITATIONS** (authoritative branch `phase14/multignss-realtime-ntrip-validation`, implementation commit `ba2f3e8`, final Phase 14E commit `d1eef15c6ef72e53a0de532605abb1d30241434d`, run `phase14e-20261204T054439Z-ad9d64`).

- **Independent Scientific Closure Audit & Formal Closure Record:** Completed non-destructive read-only independent audit (`docs/research/phase14e-independent-closure-audit/phase14e_independent_closure_audit.md`, `phase14e_evidence_register.md`, `phase14e_metric_reconciliation.md`, `phase14e_phase14f_readiness.md`, `phase14e_audit_summary.md`) and formalised closure in `docs/research/phase14e-independent-closure-audit/phase14e_formal_closure_record.md` and `phase14e_audit_observations_and_reconciliation.md`. Independently verified `0` positioning discrepancies across all `56` persisted `.pos` files, `24,750` guard-accepted FIX epochs with `0` false-fix escapes, `100.0%` byte-exact loopback NTRIP streams (`5,784` & `8,662` frames, `0` CRC fails), exact 5-decimal Phase 14D regression parity (`2.52 mm` static / `5.31 mm` kinematic), raw archive SHA-256 immutability (`15/15`), and preservation of all six protected historical Git references.
- **Reconciled Audit Observations (Preserving Original `d1eef15` Report & Empirical JSON Unmodified):** (1) Corrected `standard_brdc_saas` raw `Q=1` false-fix rejection total from prose `174/174` to **`184/184` (`100%`)** (`141` in 2011 + `19` in 2024 `ABFC` + `24` in 2024 `PHRI`, `0` escapes); (2) documented `wall_s=0.0` on `25/56` reused `--resume-run-dir` runs as timing-provenance accounting only (positioning accuracy unaffected); (3) clarified ROTI/PDOP `FalseFixGuard` gates are synthetically unit-tested and wired empirically with **`0` empirical trigger events** across the `56` runs.
- **Open Blockers & Next Planned Phase:** All seven Phase 15 security findings (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`) remain **`OPEN`**; live Nigerian CORS remains `BLOCKED_EXTERNAL_ACCESS`; physical rover hardware remains `BLOCKED_HARDWARE_ACCESS`; **`OPERATIONAL_APPROVED = FORBIDDEN`**. **Phase 14F (Rover Integration & Positioning Validation)** is **PLANNED / NOT STARTED** with full planning & gate documentation in `docs/research/phase14f-rover-integration-and-positioning-validation/`; awaiting explicit approval before any Phase 14F implementation or experiments.

## Phase 14E — Multi-GNSS Integration & Real-Time NTRIP Streaming Validation (2026-12-04)

Completed **Phase 14E** on isolated branch `phase14/multignss-realtime-ntrip-validation` originated cleanly from verified Phase 14D Scientific Closure Audit HEAD `phase14d/scientific-closure-audit` (`27fb3b787745efeec75c7d3140edf7da7f72be44`), preserving all protected baselines (`phase14/gnss-processing-integration` `5e2f5c45…`, `phase14/generated-rtcm-positioning-validation` `99508785…`, `phase14d/scientific-closure-audit` `27fb3b78…`, `phase14/historical-replay-runtime`, `integration/main-consolidation-pre-phase14`, `main`), Phase 14C/14D core implementations, and immutable raw GNSS archives completely untouched (zero merges, pushes, rebases, amends, or history rewrites).

- **Multi-GNSS RTCM 3.2 Generation & Independent Reconstruction (`services/correction-service/src/nlgcp_correction_service/multignss_rtcm.py`):** Reused validated Phase 11 / B-06 encoders (`1005`/`1006`, `1020`, `1074`, `1084`, `1094`, optional `1230`) and Phase 9 CRC-24Q framing without duplicating bit-packers. Emits `1006` only when verified antenna height is present (`0.1710 m` exact; falls back to `1005` otherwise), parses authentic GLONASS FCNs (`-7..+6`) from RINEX 2.11 `.11g.Z` / RINEX 3.04 `.rnx.gz` into RTCM `1020`, computes exact GLONASS FDMA wavelengths and historical GPS-UTC leap seconds (`15 s` in 2011, `18 s` in 2024), encodes Galileo E1 (`1C`) + E5a (`5Q`) / E5b (`7Q`), and honestly omits `1230` on RINEX 2.11 archives (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`). Independently decoded & reconstructed `2,880/2,880` RINEX 3.02 epochs (`0` CRC fails) on `2011-12-05 ABUZ` (`5,784` frames, `958,450 B`, PR RMS `5.17 mm`, phase RMS `0.168–0.169 mm`) and `2024-01-26 EKAK00NGA` (`8,662` frames, `1,214,247 B`, PR RMS `5.16–5.18 mm`, phase RMS `0.168–0.173 mm`; documented `R06/R10/R23` L1-only skips and `RTKLIB v2.4.2-p13` `MAXPRNGAL=30` dropping `E31/E33/E34/E36`).
- **Real-Time Loopback NTRIP, `str2str`, & `rtkrcv` (`realtime_streaming.py`):** Verified `100.0%` byte-exact loopback (`127.0.0.1`) controlled historical replay across short (`30 ep`, `95/95`, `p95 = 13.101 ms`), medium (`120 ep`, `366/366`, `p95 = 8.063 ms`), and all three full-24h sessions (`5,784/5,784` `p95 = 4.519 ms`; `8,662/8,662` `p95 = 3.972 ms` and `3.723 ms`; `0` CRC/dup/ooo; WAN explicitly `NOT_MEASURED_LOOPBACK_ONLY`). Verified pinned `RTKLIB str2str` (`fe60cfeed9c5…`) NTRIP client pull (`11,451/11,451 B` exact), server push (`95/95` frames exact), caster outage reconnection (`891 B` recovered), log redaction, and zero orphans. Verified isolated `RTKLIB rtkrcv` (`2b1f2e52a856…`) simultaneous loopback NTRIP base (`95` frames, `rspntrip_c: response ok`) + TCP rover (`6,978 B`, `15` epochs output), `0600` temp credential config cleanup, and zero orphans; documented `RTKLIB v2.4.2-p13` `adjweek()` CPU wall-clock stamping (`rtcm3.c:117`).
- **56 Full-24h Multi-GNSS Positioning Runs, Upstream RTKLIB Forensic Fix, `FalseFixGuard` Denominator & ROTI/DOP (`phase14e_validation.py`, `monitoring_metrics.py`, `network_iar.py`, `rtcm_positioning_validation.py`, `v1_router.py`):**
  - Corrected `audit_rover_fix_stream()` FIX availability denominator to `guard_accepted_FIX_epochs / expected_epochs × 100` (unit-tested on incomplete sessions) and preserved `pos2-slipthres = 0.0500 m`.
  - Uncovered and documented an upstream C struct buffer-overflow bug in unmodified `RTKLIB v2.4.2-p13` (`src/rinex.c:730` + `rtklib.h:486-487`), where RINEX 2.11 Galileo `L6` writes `obs->L[3]` into `obs->P[0]` (`10,595 km` divergence); added derived staged band-6/7/8 stripping + `l1+l2+l5` for Galileo cases without touching raw archives or pinned `rnx2rtkp`.
  - **Empirical Results (`phase14e-20261204T054439Z-ad9d64`):** Exact Phase 14D GPS regression parity on `2024 EKAK00NGA -> PHRI00NGA` (`105.6 km`, `2.52 mm` sta / `5.31 mm` kin diff RMS; `G+R` static RTCM `0.0232 m`, `37.083%` FIX); `2011 ABUZ -> OSGF` (`235.6 km`) `G+R` lifted `est-stec` guard FIX availability `58.056% -> 63.021%` static and `52.465% -> 61.944%` kinematic (cutting kin 3D RMS `-56.5%`, `0.2518 -> 0.1096 m`); `2024 EKAK00NGA -> ABFC00NGA` (`487.6 km`) `est-stec` kinematic RTCM H RMS improved `0.3939 m (G) -> 0.0893 m (G+E, -77.3%) -> 0.0671 m (G+R+E, -83.0%)` (honestly noting lower full-vector LAMBDA FIX availability at `487.6 km` without PAR: `4.06%–6.46%` vs `14.51%–22.19%`). **`0` false-fix escapes across all 56 runs.**
  - Genuine ROTI (`99.83%` epoch coverage, `1.20%–3.30%` disturbed `>0.5 TECU/min`) and DOP (`G+E` cut mean PDOP `-30.5%` to `-32.2%`; `UNAVAILABLE` where Galileo absent). Added strictly read-only, path-free, credential-free `GET /api/v1/validation/phase14e/status`.
- **Verification & Report:** Ruff clean, strict `mypy` clean (`307` files), full `RTKLIB_SOURCE` `pytest` **`945 passed, 0 failed, 0 skipped`** (`284.88 s`), frontend ESLint `0` warnings + Vitest **`12` files / `66/66` PASS**, read-only `nlgcp archive verify --verify-nested` exit `0` (`18/18` datasets, `24/24` artifacts, `0` mismatch). Complete 22-section report: `docs/research/phase14e_multignss_realtime_ntrip_validation.md`; artifact bundle: `/home/excellence/nlgcp-data/processed/phase14e-multignss-realtime/phase14e_validation_summary.json`. All 7 Phase 15 security items (`SEC-01/02/06/08/10/12/13`) remain `OPEN`; live CORS `BLOCKED_EXTERNAL_ACCESS`; hardware `BLOCKED_HARDWARE_ACCESS`; `OPERATIONAL_APPROVED = FORBIDDEN`. Ready for review; do not proceed to Phase 14F without explicit approval.

## Phase 14D Scientific Closure Audit & Results Verification (2026-12-03)

Completed the independent **Phase 14D Scientific Closure Audit** on isolated audit branch `phase14d/scientific-closure-audit` branched from verified Phase 14D HEAD `phase14/generated-rtcm-positioning-validation` (`995087858ef3adec4892e28607987ff10ece8529`, feature commit `3e26499`), preserving the original Phase 14D branch, all protected branches (`phase14/gnss-processing-integration`, `phase14/historical-replay-runtime`, `integration/main-consolidation-pre-phase14`, `main`), Phase 14C/14D core implementations, immutable raw archives, and preserved Phase 14D artifacts completely untouched (zero merges, rebases, amends, or pushes).

- **Part A — 2024 G04 Cycle-Slip Anomaly & MSM4 Quantization Audit:** Added reproducible audit runner `scripts/run_phase14d_scientific_closure_audit.py` (outputs isolated under `/home/excellence/nlgcp-data/processed/phase14d-scientific-closure-audit/phase14d_scientific_closure_audit_summary.json`). Reproduced all 4 affected 2024 `standard_brdc_saas` runs **bit-for-bit (`4/4` exact `.pos` SHA-256 match)**. Bit-level MSM4 decoding (`DF401` LSB = `0.558407 mm`, `spec_decoder` diff `0.000000000 m`) confirmed **zero physical cycle slip** on `G04` at `2024-01-26T01:06:00Z` (`ΔGF_raw = +0.050272 m` -> `+0.049895 m` after MSM4 alone -> `+0.049838 m` after `convbin` RINEX 3.02). Isolated synthetic-diagnostic Config C proved `G04@01:06:00Z` alone caused `0.09209 m` static (`28.5%`) / `0.33154 m` kinematic (`39.9%`) of the divergence, while full-day `-x 2` slip tracing identified **5 additional knife-edge `|ΔGF| ≈ 0.050 m` crossings** (`G07@01:15`, `G04@01:29`, `G03@01:45`, `G09@02:00:30`, `G07@02:41:30`, all shifted `0.244–0.435 mm`) compounding the total to `0.32301 m` static / `0.83017 m` kinematic. Sensitivity sweep (`0.045–0.100 m`) showed raising `pos2-slipthres` collapses Direct-vs-RTCM difference (`0.31–2.70 mm`) but degrades absolute positioning (`0.968 -> 1.881 m` static, `1.307 -> 2.855 m` kinematic), confirming `pos2-slipthres=0.050 m` must be retained and `est-stec` used on long equatorial baselines.
- **Part B & C — Availability, FIX Availability, `FalseFixGuard` & Independent Recalculation:** Independent from-scratch parsing of all 16 preserved Phase 14D `solution.pos` files confirmed **`0` discrepancies** across all E/N/U/H/V/3D metrics and matched-epoch comparisons, exact `2,880/2,880` (`100.0%`) positioning availability (`2,903` lines = `23` header + `2,880` valid rows, `0` malformed/missing/unmatched), verified `19.514%–36.979%` guard-validated FIX availability (`0.000%` under `brdc_saas`; documented `audit_rover_fix_stream` `len(epochs)` denominator caveat for partial sessions), and confirmed `FalseFixGuard` blocked **`49/49` (`100%`)** genuine wrong-integer false fixes (up to `10.16 m` 3D) with `0 / 6,191` accepted FIX escapes (worst-case accepted true error `4.45 cm` H / `15.92 cm` 3D).
- **Verification & Decision:** Added `4` targeted tests in `services/correction-service/tests/test_phase14d_scientific_closure_audit.py`. Ruff clean, strict `mypy` clean (`301` files), `RTKLIB_SOURCE` Phase 14D audit + Phase 14D + Phase 14C suite **`17 passed, 0 skipped`**, read-only `nlgcp archive verify --verify-nested` exit `0`. Formal report: `docs/research/phase14d_scientific_closure_audit.md`. Closure recommendation: **B. ACCEPTED WITH DOCUMENTED LIMITATIONS**. Ready for Phase 14E upon explicit approval; `OPERATIONAL_APPROVED = FORBIDDEN`.

## Phase 14D — End-to-End Generated RTCM Correction & Positioning Validation (2026-12-03)

Completed **Phase 14D** on isolated development branch `phase14/generated-rtcm-positioning-validation` branched from verified Phase 14C HEAD `phase14/gnss-processing-integration` (`5e2f5c45c3993775dca8c42688c061e8ee5c6cd5`), preserving `phase14/gnss-processing-integration`, `phase14/historical-replay-runtime` (`21c1bc9`), `integration/main-consolidation-pre-phase14` (`51ef8e1`), `main` (`5b5217a`), all `refs/backups/pre-phase14/*` refs, immutable raw GNSS archives, and all Phase 14A–14C deliverables untouched (zero merges, rebases, cherry-picks, or pushes performed).

- **End-to-End Validation Engine & CLI (`phase14d-rtcm-positioning-validation-v1.0`):** Added `services/correction-service/src/nlgcp_correction_service/rtcm_positioning_validation.py` and reproducible CLI `scripts/run_phase14d_rtcm_validation.py` (added to `pyproject.toml` mypy targets), reusing Phase 14C raw staging/QC/RTCM `1005`+`1074` generation, `LocalNtripCaster` + `LocalNtripClient` (`127.0.0.1` loopback), Phase 9 + clean-room `spec_decoder` + pinned `RTKLIB v2.4.2-p13` (`convbin` `b575f81e…`, `rnx2rtkp` `b4a96cd0…`), Phase 3 WGS84 ENU transforms, and B-03 blind `FalseFixGuard` without duplicating existing GNSS modules or expanding `apps/web` unnecessarily. Enforces fail-closed checks against `base == rover`, incompatible reference frames, unverified/invalid coordinates, corrupt/incomplete RTCM, missing nav, NTRIP interruptions, and insufficient epoch overlap; Baseline B uses ONLY `convbin`-reconstructed base RINEX from NTRIP-received bytes and the RTCM `1005`-decoded ARP ECEF.
- **Authentic Full-24h Scientific Validation (`16` Full-Day `rnx2rtkp` Runs, `2,880/2,880` Matched Epochs Each):**
  - **Evaluation A (`2011-12-05 IGS08`, `CGGT -> OSGF`, `216.291 km`, B-04 PRIDE PPP-AR 4-day mean `2.44–2.98 mm` 3D rep):** Fresh RTCM `2,881` frames (`541,872 B`, `e15a9bce…`), `100%` byte-exact loopback NTRIP (`327.4 KB/s`, `0` CRC/drops), `spec_decoder` ARP err `0.047 mm`, `convbin` `2,880/2,880` RINEX `3.02` epochs (`31,856` dual-freq GPS sat-obs). Under `long_baseline_est_stec`: Static RTCM `H = 0.03880 m` (`563` guard FIX at `1.07 cm` H / `0.61 cm` V, `0` escapes) vs Direct `0.03873 m` (**`0.57 mm` H / `1.26 mm` 3D matched-epoch diff RMS**, `99.97%` Q agreement); Kinematic RTCM `H = 0.14470 m` (`590` guard FIX at `2.11 cm` H, `0` escapes) vs Direct `0.14433 m` (**`1.52 mm` H / `3.58 mm` 3D diff RMS**, `99.90%` Q agreement). Under `standard_brdc_saas` (FLOAT-only, `0` guard FIX): Static `1.13449 m` vs `1.13451 m` (**`0.16 mm` H diff RMS**); Kinematic `1.40931 m` vs `1.40926 m` (**`2.01 mm` H diff RMS**).
  - **Evaluation B (`2024-01-26 IGS20`, `EKAK00NGA -> PHRI00NGA`, `105.553 km`, raw Hatanaka `*.24D.Z`, Phase 3 PRIDE PPP-AR `< 0.6 mm` formal 1-sigma):** Fresh RTCM `2,881` frames (`530,190 B`, `495c122f…`), `100%` byte-exact loopback NTRIP (`248.6 KB/s`, `0` CRC/drops), `spec_decoder` ARP err `0.062 mm`, `convbin` `2,880/2,880` RINEX `3.02` epochs (`31,046` dual-freq GPS sat-obs). Under `long_baseline_est_stec`: Static RTCM `H = 0.02654 m` (`1,065` guard FIX at `0.96 cm` H / `2.57 cm` V, `0` escapes) vs Direct `0.02590 m` (**`2.52 mm` H / `3.27 mm` 3D diff RMS**, `99.34%` Q agreement); Kinematic RTCM `H = 0.08284 m` (`866` guard FIX at `1.40 cm` H, `0` escapes) vs Direct `0.08327 m` (**`5.31 mm` H / `9.30 mm` 3D diff RMS**, `99.24%` Q agreement). Under `standard_brdc_saas` (FLOAT-only, `0` guard FIX): Static `0.99855 m` vs `0.96770 m` (`0.323 m` diff RMS) and Kinematic `1.52951 m` vs `1.30748 m` (`0.830 m` diff RMS) — forensically traced via `rnx2rtkp -x 3` to `G04` at `01:06:00 UTC` crossing RTKLIB's `0.050 m` GF cycle-slip threshold (`pos2-slipthres`) by `~0.2 mm` MSM4 fine phase quantization (`0.3 mm` parity across the prior `132` epochs).
- **Verification & Report:** Added `9` Phase 14D unit, transport, reconstruction, negative, and authentic reproducibility tests (`services/correction-service/tests/test_rtcm_positioning_validation.py`). Ruff clean, strict `mypy` clean (`299` files), full `RTKLIB_SOURCE` `pytest` **`924 passed, 0 skipped, 0 failed`** (`906 passed, 18 skipped` sandboxed), focused Phase 14B/14C/14D/Day 6/E2E **`48 passed, 0 skipped`**, frontend ESLint `0` warnings + Vitest **`12` files / `66/66` PASS**, read-only `nlgcp archive verify --verify-nested` exit `0` (`18/18` datasets, `24/24` artifacts, `0` mismatch), `git diff --check` PASS. Full 20-section report: `docs/research/phase14d_generated_rtcm_positioning_validation.md`; artifact bundle: `/home/excellence/nlgcp-data/processed/phase14d-rtcm-validation/phase14d_combined_validation_summary.json`. Operational approval remains `FORBIDDEN`; live CORS `BLOCKED_EXTERNAL_ACCESS`; physical rover hardware `BLOCKED_HARDWARE_ACCESS`.

## Phase 14C — GNSS Processing Integration (2026-12-02)

Completed **Phase 14C** on isolated development branch `phase14/gnss-processing-integration` branched from verified Phase 14B HEAD `phase14/historical-replay-runtime` (`21c1bc9f411eebb020b6cff23967e41e3ca334b5`), preserving `phase14/historical-replay-runtime`, `integration/main-consolidation-pre-phase14` (`51ef8e1`), `main` (`5b5217a`), `origin/main`, all `refs/backups/pre-phase14/*` refs, sibling worktrees, tracked `apps/web/tsconfig.tsbuildinfo`, and immutable raw historical GNSS archives untouched (zero merges, rebases, cherry-picks, or pushes performed).

- **Raw Historical Dataset & GNSS Processing Pipeline:** Added `services/correction-service/src/nlgcp_correction_service/gnss_processing.py` (`GnssProcessingManager`, `GnssProcessingConfig`, `ProcessingState`, `GnssProcessingMode`, `DEFAULT_RAW_GNSS_DATASETS`, `encode_single_base_rinex_to_rtcm`, `validate_generated_rtcm_stream`) integrating verified raw Nigerian archives (`2011-12-05_igs08_raw_nignet` RINEX 2.11 + `brdc3390.11n.Z`, and `2024-01-26_igs20_raw_nignet` raw Hatanaka `*.24D.Z` staged read-only via `nlgcp_single_base.conversion.convert_observation` + `BRDC00IGS_R_20240260000_01D_MN.rnx.gz`) without duplicating any existing GNSS engine. Reuses Phase 4 QC (`nlgcp_gnss_qc`), Phase 3 pinned `RTKLIB v2.4.2-p13` (`rnx2rtkp` `b4a96cd0...`), Phase 6 RINEX/ephemeris parsers, Phase 7 experimental VRS + `rtcm_bridge.py`, Phase 9 framing (`parse_stream`/`encode_payload_frame`), and Phase 11 RTCM 3.2 `1005`/`1074` encoders + independent decoders (`spec_decoder.py` + unmodified RTKLIB `convbin` `b575f81e...`). Enforces strict isolation of raw archives, intermediate staged files, and generated corrections, deterministic `config_sha256` + `processing_manifest.json`, and fail-closed rejection of degraded `RUST` (`L2/P2=0%`) and 2024 exterior `PHRI00NGA` VRS (`require_interior_hull=True`). Added loopback CLI `scripts/run_phase14c_gnss_processing.py`.
- **Control-Plane, Read-Only API & Operations Centre Monitoring:** Attached `processing_manager` to `apps/api` `control_plane_state` and added strictly read-only `GET /api/v1/processing/status` (`POST` returns `405`; zero absolute filesystem paths or secrets). Publishes versioned `nlgcp.events.v1` events onto `BoundedEventBus` with explicit separation between `HISTORICAL_REPLAY`, `GNSS_PROCESSING`, and `GENERATED_CORRECTIONS` (`OutputClassification.RESEARCH_VALIDATION`, `operational_approved=False`), plus optional loopback handoff to `LocalNtripCaster` (`NLGCP_VRS_EXP`). Added Operations Centre `GnssProcessingPanel.tsx` on Overview (`/`, `/dashboard`) and Corrections (`/dashboard/corrections`) plus probe/manifest rows in Diagnostics and Administration distinguishing every processing lifecycle state without fabricating metrics or modifying the Customer Portal.
- **Verification:** Ruff clean (`All checks passed!`), strict `mypy` clean (`296` source files), full Python `pytest` **`903 passed, 12 skipped`** (incl. 4 new `test_gnss_processing.py` & new API test), `RTKLIB_SOURCE` Day 6 + Phase 14B replay + E2E suite **`35 passed, 0 skipped`**, loopback CLI `--smoke` PASS on both `2011-12-05_igs08_raw_nignet` (`CGGT -> OSGF`, QC `ACCEPT`, `rnx2rtkp` `rc=0` `15` epochs, `16/16` RTCM frames `2,620 B`, `spec_decoder` ARP err `0.000047 m`, `convbin` `15/15` ep, byte-exact loopback NTRIP) and `2024-01-26_igs20_raw_nignet` (`EKAK00NGA` raw `.24D.Z` -> `CRX2RNX`, QC `ACCEPT`, `16/16` RTCM frames `2,620 B`, `spec_decoder` ARP err `0.000062 m`, `convbin` `15/15` ep, byte-exact loopback NTRIP), ESLint `0` warnings/errors, Vitest **`12` files / `66/66` PASS**, isolated `apps/web` `tsc --noEmit` + `next build --webpack` PASS (`22/22` routes, tracked `tsconfig.tsbuildinfo` unchanged), live loopback API + standalone Next.js SSR PASS (`16` API GET `200`, `POST` `405`, `9` Ops + `11` Customer Portal SSR `200` with all safety labels and portal isolation intact), and read-only `.venv/bin/nlgcp archive verify --verify-nested` exit `0` (`18/18` datasets, `24/24` artifacts, `0` missing/mismatch).
- **Scientific Honesty:** Generating and independently validating RTCM 3.2 frames from raw historical RINEX observations establishes the raw-to-correction processing pathway only; it does NOT claim operational RTK positioning accuracy, live CORS availability, or physical rover validation.

## Phase 14B — Historical Data Replay Runtime & Local Control-Plane Integration (2026-12-02)

Completed **Phase 14B** on isolated development branch `phase14/historical-replay-runtime` branched from verified staging baseline `integration/main-consolidation-pre-phase14` (`51ef8e1ce79b1181b3d5d43b95ff7f5aa9dfb30f`), preserving `integration/main-consolidation-pre-phase14`, `main` (`5b5217a`), `origin/main`, all `refs/backups/pre-phase14/*` refs, sibling worktrees, and immutable historical archives untouched (zero merges, rebases, cherry-picks, or pushes performed).

- **Replay Orchestrator & Loopback Runtime:** Added `services/correction-service/src/nlgcp_correction_service/historical_replay.py` (`HistoricalReplayOrchestrator`, `ReplayState` FSM `IDLE -> LOADING -> RUNNING <-> PAUSED -> STOPPING -> STOPPED / COMPLETED / ERROR`) reusing Phase 9 `nlgcp_rtcm_replay.framing.parse_stream`, `LocalNtripCaster`, and `BoundedEventBus` (`nlgcp.events.v1`, `correction.replay.<STATION>`). Supports verified historical datasets (`2011-12-05_igs08_fixed_vrs` `2,641` frames / `300,508 B`, `2024-01-26_igs20_exp_vrs` `31` frames / `3,914 B`, `2011-12-05_igs08_causal_b05` `2,879` frames / `369,597 B`), `start`/`pause`/`resume`/`stop`, replay speed (`0.1×`–`10000×`), exact historical GPS MSM4 timestamp extraction/preservation, SHA-256 + CRC-24Q fail-closed guards, rejection of `synthetic_data=True` datasets as historical, concurrent-session protection, repeatability, clean worker join, and explicit `HISTORICAL_REPLAY` / `HISTORICAL DATA REPLAY — NOT LIVE CORS` classification. Fixed `MountpointBroker.publish_raw_frame` (`publisher.py`) to forward `allow_research_validation=definition.experimental_vrs_only` so `NLGCP_VRS_EXP` accepts `RESEARCH_VALIDATION` frames while `NLGCP_TEST` continues rejecting non-synthetic frames. Added loopback launcher `scripts/run_phase14_historical_replay.py` (`127.0.0.1` only, `--smoke` verification mode).
- **Read-Only API & 2024 IGS20 Station Catalogue:** Added `docs/research/igs20_2024_station_coordinate_catalogue.csv` from verified PRIDE PPP-AR `derived-coordinates.json` (`f48411df...`) and authentic DOY 026 RINEX headers (`ABFC00NGA`, `EKAK00NGA`, `MGBO00NGA`, `PHRI00NGA`) and wired it into `apps/api/src/nlgcp_api/v1_router.py` alongside the 9 existing 2011 B-04 stations (`13` total verified stations on `/api/v1/stations` and `/api/v1/stations/{station_id}`). Added strictly read-only `GET /api/v1/replay/status` (`POST` returns `405`, zero filesystem paths/secrets exposed).
- **Operations Centre Integration:** Added `apps/web/components/overview/HistoricalReplayPanel.tsx`, wired `/api/v1/replay/status` into `lib/api/{config,types,client}.ts`, rendered replay telemetry on Overview (`ops-dashboard.tsx`), NTRIP Management (`NtripManagementView.tsx`), Diagnostics (`DiagnosticsView.tsx`), Administration (`AdministrationView.tsx`), and added `IGS20` reference-frame filtering on Stations (`StationsView.tsx`). Prominently displays `HISTORICAL DATA REPLAY — NOT LIVE CORS` and preserves all 7 mandatory operational safety labels verbatim (`OPERATIONAL APPROVAL: FORBIDDEN`, `READ-ONLY · NO AUTH (LAB)`, `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, `SYNTHETICALLY_VALIDATED`, `NOT_ASSESSED`, `Observability & Research Control Plane Only`) plus strict Customer Portal route isolation.
- **Verification:** Ruff clean (`All checks passed!`), strict `mypy` clean (`293` source files), full Python `pytest` **`898 passed, 12 skipped`** (incl. 6 new `test_historical_replay.py` tests & new API test), `RTKLIB_SOURCE` integration/E2E suite **`29 passed, 0 skipped`**, loopback CLI `--smoke` PASS for both `2011-12-05_igs08_fixed_vrs` (`2,641/2,641` frames, `300,508 B`, `0` CRC errors) and `2024-01-26_igs20_exp_vrs` (`31/31` frames, `3,914 B`, `0` CRC errors), ESLint `0` warnings/errors, Vitest **`11` files / `63/63` tests PASS**, isolated `apps/web` `tsc --noEmit` + `next build --webpack` PASS (`22/22` routes, tracked `apps/web/tsconfig.tsbuildinfo` untouched), live loopback API + standalone Next.js SSR E2E-14 verification PASS (`17` API GET checks `200`, `POST /api/v1/replay/status` `405`, `9` Ops SSR routes `200`, `11` Customer Portal SSR routes `200` with `noindex` and zero Ops leakage), and read-only `.venv/bin/nlgcp archive verify --verify-nested` exit `0` (`18/18` datasets, `24/24` artifacts, `0` missing/mismatch).
- **Scope & Scientific Honesty:** Replaying pre-generated authentic historical RTCM streams validates local loopback transport, control-plane integration, and Operations Centre observability only; it does NOT validate raw RINEX processing, live CORS availability, or physical rover positioning accuracy. Containerization, Compose/database/NATS auth, public/VPS deployment, Customer Portal backend/hygiene, and security register reconciliation remain deferred to subsequent phases.

## Phase 13 Customer Portal — CP-01 Frontend Foundation (2026-12-01)

Completed the CP-01 customer portal frontend foundation on pre-existing branch `phase13/customer-portal` at baseline `2706354`, committed locally for review with zero pushes/merges/rebases/amends. The Operations Centre Mission Control 2.0 work and frozen research branch are preserved.

- **Delivered:** Separate customer portal with `/portal` plus seven sub-routes (`corrections`, `ntrip`, `devices`, `usage`, `subscriptions`, `support`, `settings`) and authentication prototypes at `/login`, `/register`, and `/forgot-password`. Includes responsive monochrome shell, mobile drawer, notifications/profile menus, local device CRUD, support ticket creation, usage filters, plan comparison, settings validation, copy controls, tabs, empty states, and provenance labels.
- **Architecture:** Customer route group `apps/web/app/(customer)/` plus path-aware `components/shell/AppChrome.tsx`; customer paths avoid `TelemetryProvider`/`MissionControlShell`, while all other routes retain the Operations shell. Customer CSS is scoped under `.cp-root` to prevent token collisions with Operations `app/style.css`. Only shared change is `app/layout.tsx` rendering `AppChrome`; Operations pages, components, API client, tests, and styles were not refactored.
- **Design:** Exact requested monochrome tokens (`#ffffff`, `#f7f7f7`, `#ededed`, `#111111`, `#737373`, `#999999`, `#e5e5e5`, `#d4d4d4`) with a vanilla-orange brand accent (`#e8a13b`; `#c67f1e` for contrast-critical lines), functional status colours only, compact hairline panels, no gradients/glows/oversized cards, breakpoints at `1280/1100/1024/760/480px`, and reduced-motion support. No new dependencies, external fonts, assets, or charts.
- **Data and boundaries:** `lib/portal/*` typed demo fixtures and `PortalDemoProvider` local state only; devices/tickets/preferences reset on reload. No backend, API, auth, session, payment, entitlement, NTRIP provisioning, or raw-data/scientific changes. Placeholder credentials and explicit prototype-only notices on every auth flow. Customer metadata is `noindex`.
- **Verification:** `22/22` new CP-01 tests plus existing Operations tests total `60/60` PASS; ESLint, `tsc --noEmit`, and Next.js production build PASS. Production route smoke QA: all 11 customer/auth routes HTTP `200` with no Operations shell leakage; `/dashboard` retains `OPERATIONAL APPROVAL: FORBIDDEN`, Mission Control navigation, and `Reference Stations`. `git diff --check` PASS.
- **Limitation:** no local Chromium/Playwright/Puppeteer available, so screenshot-based desktop/mobile visual QA and scroll-overflow inspection were not performed and are not claimed.
- **Docs:** `docs/customer-portal/cp01_customer_portal_handover.md` records architecture, routes, design tokens, interactions, evidence, file inventory, reproduction, and limitations.

## Phase 13 Operations Centre — Mission Control 2.0 Dashboard (2026-12-01)

Completed the read-only Operations Centre visual and functional build from `2706354` and committed it locally on `phase13/customer-portal` with zero pushes/merges/rebases/amends; the `phase13/operations-centre-dashboard` ref remains at baseline. The frozen research branch remains untouched.

- **Delivered:** Mission Control 2.0 shell plus all eight routes (`/`, `/dashboard`, `/dashboard/{stations,network,corrections,rtcm,ntrip,diagnostics,administration}`). Overview and seven dedicated monitoring views use only the existing 12 read-only `/api/v1` endpoints.
- **Design system:** centralised tokens (`--bg #16171b`, `--panel #1f2127`, `--border #2c2f36`, `--text #e6e8ec`, `--text-dim #8b909a`, `--accent #2f9bff`, `--info #4c8dff`, `--ok #3fb950`, `--warn #e8833a`, `--err #e5484d`, `--radius 6px`), compact `168px` sidebar, `46px` top bar, `32px` amber safety annunciator, `13px/500` panel titles, `11px` tables, `10px/600` status pills, white-on-solid status cells with contrast-safe darkened fills, and central chart theme tokens. Inter/JetBrains Mono stacks fall back to system fonts; no external font dependency was added.
- **Responsive/accessibility fixes:** removed rules that hid the clock strip, `Last Data Received`, safety gates, and `READ-ONLY · NO AUTH (LAB)`; top bar wraps at `1360px`; safety bar wraps and keeps `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, `SYNTHETICALLY_VALIDATED`, `NOT_ASSESSED`, `OPERATIONAL APPROVAL: FORBIDDEN` visible. No horizontal overflow at `1440/1280/1024/390`.
- **Safety preserved:** `OPERATIONAL_APPROVAL = FORBIDDEN`, Phase 6 `BEST = ZERO`, Phase 7 `VRS_GEOMETRY_ONLY`, Phase 11 `SYNTHETICALLY_VALIDATED`, Redis `UNKNOWN/NOT MONITORED`, Station Monitoring `UNAVAILABLE/NO LIVE DAEMON`, live CORS `BLOCKED_EXTERNAL_ACCESS`, hardware `BLOCKED_HARDWARE_ACCESS`. No fabricated coordinates, coverage, observations, counts, charts, or events; no backend/scientific/raw-data changes.
- **Verification:** Vitest `7 files / 38 tests` PASS; ESLint exit `0`; `tsc --noEmit` exit `0`; Next.js production build PASS (`11/11` static pages); headless Chromium QA at four viewports PASS (zero page errors, zero horizontal overflow, no truncated nav labels/page titles, all clock/auth/safety fields visible); E2E-14 SSR text invariants preserved; `git diff --check` PASS.
- **Docs:** `docs/phase13/phase13_dashboard_handover.md` and `docs/phase13/phase13_dashboard_implementation.md` updated with design tokens, routes, safety controls, verification evidence, file inventory, and known limitations.
- **Customer-portal note:** the pre-existing untracked `apps/web/lib/portal/*` artefacts noted during Operations work are now used and extended by CP-01; the earlier `SERVICE` activity-kind addition remains in the shared type union.

## NLGCP-E2E-01: Full Integrated End-to-End System Validation (2026-11-27)

Completed **NLGCP-E2E-01** on `research/nlgcp-14-day-beta-sprint` above `94c6b55`, preserving all immutable raw archives, prior sprint evidence, and operational safety gates untouched (`OPERATIONAL_APPROVED = FORBIDDEN`, operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`, `127.0.0.1` loopback boundary; zero Git pushes performed).

- **Architecture Audit & Real Cross-Component Defects Fixed:** Mapped all 14 intended NLGCP stages (`CORS -> Ingestion -> QC -> Health -> Network Processing -> Atmosphere -> Decision -> VRS/Single-Base -> RTCM -> NTRIP -> Rover -> Positioning -> Independent Validation -> Operations Centre`) and fixed three real cross-component integration bugs uncovered during live E2E execution:
  1. `apps/api/src/nlgcp_api/v1_router.py:227`: Fixed `defn.rtcm_format` -> `getattr(defn, "format_name", "UNKNOWN")` (+ `format_details`) on `/api/v1/caster/mountpoints` (crashed with `AttributeError` when a real `LocalNtripCaster` was attached).
  2. `services/correction-service/src/nlgcp_correction_service/publisher.py:335`: Accepted `("VRS_EXPERIMENTAL", "VRS_EXPERIMENTAL_FIXED")` on isolated `experimental_vrs_only` mountpoints while preserving strict rejection of operational `"VRS"` and `OPERATIONAL_APPROVED`.
  3. `apps/api/src/nlgcp_api/v1_router.py:99`: Fixed `_open_security_finding_counts()` to read `"security_findings"` from `research/archive/validation/security_findings_register.json` instead of nonexistent key `"findings"`.
- **Read-Only Operations Centre Dashboard & E2E Automation:** Added loopback-only read-only CORS (`apps/api/src/nlgcp_api/main.py`), read-only infrastructure status fields (`database_status`, `nats_status`, `ingestor_status`) + `fixed_vrs_synthesis` readiness gate (`apps/api/src/nlgcp_api/v1_router.py`), wired read-only Operations Centre UI (`apps/web/app/{ops-dashboard.tsx,page.tsx,layout.tsx,style.css}`, zero fabricated numbers, permanent `OPERATIONAL APPROVAL: FORBIDDEN` banner), unified validation runner `scripts/run_e2e_system_validation.py`, and sandbox-safe regression suite `tests/e2e/test_nlgcp_e2e_validation.py`.
- **Level 1 Authentic Archived-Data E2E (`2011-12-05 IGS08` & `2024-01-26 IGS20`):** Passed Stages A–I end to end (`15/15` validation matrix `E2E-01`–`E2E-15` PASS): Phase 4 QC `ACCEPT` on valid sessions + rejection of truncated RINEX & authentic Dec 2011 `RUST` `L2=0` outage; Phase 8 operational routing (`AUTO -> SINGLE_BASE`, `VRS_ONLY -> BLOCKED`); reference-only 2-ZWD Network IAR (`27/36` fixed windows, `51/51` exact zero N1 triangle closures on 2011 quad4; `10/24` on 2024; strict hull block `BLOCKED_INVALID_GEOMETRY` on 2024 exterior `PHRI00NGA`); 3-decoder RTCM validation (`2,641/2,641` Fixed-VRS & `2,879/2,879` Causal B-05, `0` CRC/decode errors across `spec_decoder.py`, unmodified `RTKLIB convbin` + native `input_rtcm3`, and unmodified `ESA gLAB v6.0.0`); live `127.0.0.1` NTRIP v2.0 delivery of full 24h authentic RTCM streams (`Fixed-VRS 2,641/2,641` frames, `300,508 B`, `byte_exact=True`, `856.6 ms`, `342.6 KB/s`; `Causal B-05 2,879/2,879`; `Float 2,881/2,881`); and unmodified `RTKLIB rnx2rtkp` rover positioning from NTRIP client output evaluated against independent PRIDE PPP-AR truth (NTRIP Fixed-VRS static `H=0.3194 m`, `14` FIX at `4.68 cm` H / `1.68 cm` V, `0` escapes; kinematic `H=1.2943 m`, `25` FIX, `0` escapes; NTRIP Causal B-05 static `0.6847 m` with `14/14` false-fix escapes; Single-Base `est-stec` superior full-day: `2024 PHRI` `2.59 cm` sta / `8.33 cm` kin, `2011 OSGF` `3.87 cm` sta / `14.43 cm` kin, `0` escapes).
- **Level 2 & 4 Live Loopback Infrastructure, Failure Injection & Security:** Verified real local `PostgreSQL/PostGIS 17-3.5` (Alembic head `9c4a7e2f1b08`, `16` tables, SQL TX `69.1 ms`, BOTH `OPERATIONAL_APPROVED` `CHECK` constraints verified), `NATS 2.11` JetStream (`10/10` TCP PUB/SUB, median `0.441 ms`), `Redis 8` (`+PONG`, `1.293 ms`), Go `gnss-ingestor` (`127.0.0.1:18081`, HTTP `200` on `/health /live /ready /status`, graceful `SIGTERM` exit `0`), Stage A recorded RTCM ingestion (`31/31` frames -> `BoundedEventBus`), FastAPI (`12/12` routes HTTP `200`, median `2.434 ms`, loopback-only CORS, `POST` `405`, `0` secret leaks), Next.js `apps/web` (`127.0.0.1:13000`, `NEXT_TEST_WASM=1`, HTTP `200`), all 10 failure-injection tests, and all NTRIP/API/bridge/DB security probes, followed by clean shutdown of all containers and ports.
- **Explicitly Blocked Boundaries:** Live external CORS access (`BLOCKED_EXTERNAL_ACCESS`), physical commercial rover hardware (`BLOCKED_HARDWARE_ACCESS`), and 7 open Phase 15 security items (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-08`, `SEC-10`, `SEC-12`, `SEC-13`).
- **Reports & Evidence:** `docs/research/nlgcp_e2e_system_validation.md`, `docs/sprints/e2e-01/nlgcp_e2e_validation_handover.md`, and `/home/excellence/nlgcp-data/processed/e2e-validation/e2e01_system_validation_summary.json`.

## Integer-Preserving Fixed-VRS Synthesis Research Sprint (2026-11-27)

Completed the **Integer-Preserving Fixed-VRS Synthesis** research sprint on `research/nlgcp-14-day-beta-sprint` above `cca758e`, preserving all immutable raw archives, existing operational/experimental VRS modules (`pipeline.py`, `experimental_vrs.py`), prior B-02/B-02 v2/B-03 outputs, and operational safety controls completely untouched (`OPERATIONAL_APPROVED = FORBIDDEN`, operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`; zero Git pushes performed).

- **Forensic Audit & Root-Cause Diagnosis (`COMPLETE`):** Quantified 6 root causes of `ANCHOR_RELATIVE_FLOAT` VRS yielding `0` genuine FIX epochs even under `est-stec`: (1) per-arc median subtraction destroys arc-mean slant ionosphere (`dd_code_iono_rms_m = 1.14–1.19 m`), injecting non-integer phase offsets; (2) unmodified `RTKLIB v2.4.2-p13` (`src/rtkpos.c:507`) scales `est-stec` iono variance by `bl / 1e4` (`2.3 µm` on `0.78 m` VRS vs `216 km` anchor), clamping STEC to zero and making `vrs_ipp_est_stec` and `vrs_ipp_brdc` emit identical trace diagnostics (`Q1=0, max_ratio=1.40, slip_GF=10, large_res=305`); (3) unflagged auxiliary-subset steps (`10` `slip_GF` in 3 h); (4) missing Keplerian relativistic clock & per-station receiver-clock transmit-time separation (`2024 EKAK` `-0.2819 ms` = `14–23 cm` geometric range error); (5) single-`delta_ZWD` collapse across Nigeria's north-south humidity gradient (`CGGT->UNEC 445.9 km`: `0/12` under 1-ZWD vs `11/12` under 2-ZWD); and (6) absent multi-GNSS/GLONASS FDMA separation.
- **Implementation & Synthetic Validation (`IMPLEMENTED` / `UNIT_TESTED` / `SYNTHETIC_VALIDATED`):**
  - Extended `research/vrs_generator/src/nlgcp_vrs/network_iar.py` with `solve_if_narrowlane_two_zwd()`, `validate_wavelength_consistency()`, and extended `FalseFixGuardConfig` / `audit_rover_fix_stream()` gates (`require_network_iar_fixed`, `max_fractional_cycle_offset`, `max_vrs_weight_norm`, `continuity_break`, `bias_valid`).
  - Added independently selectable `research/vrs_generator/src/nlgcp_vrs/fixed_vrs.py` (`nlgcp-fixed-vrs-v1.0`): exact clock-consistent relativistic geometry, reference-only 2-ZWD network IAR with cross-baseline triangle loop closures and continuous integer SD datum, code-free/DCB-free fixed atmospheric decomposition, uniform per-epoch auxiliary subset selection with continuity hysteresis (`planar_lcm`, `idw2`, `ipp_idw2`), anchor-outage handover with explicit `LLI |= 1`, multi-GNSS GPS/Galileo/GLONASS FDMA (explicit FCN + IFPB fail-closed), `verify_integer_preservation()`, and `encode_fixed_vrs_to_rtcm()` reusing Phase 11/B-06 `1005/1006`, `1020`, `1230`, `1074/1084/1094` + Phase 9 CRC-24Q framing.
  - Added `10` synthetic unit, multi-GNSS, fail-closed, 3-decoder, and end-to-end `Fixed-VRS -> RTCM -> RTKLIB` tests in `research/vrs_generator/tests/test_fixed_vrs.py` (`10/10` PASS with `RTKLIB_SOURCE` + `/opt/gLAB`).
- **Authentic Nigerian NIGNET Validation (`scripts/run_fixed_vrs_validation.py` — `AUTHENTIC_DATA_VALIDATED` / `INDEPENDENTLY_VALIDATED`):**
  - **Network IAR Loop Closures:** **`583 / 583` (`100.0%`) exact zero narrow-lane integer triangle closures (`N_AB + N_BC - N_AC == 0`)** across `115/115` checked windows and `22` Nigerian network triangles (`2011-12-05 OSGF` `207/207`, `2011-12-05 CGGT` `170/170`, `2011-03-20 OSGF` `206/206`; `0` cross-window rejects); `2024-01-26 PHRI` network IAR rose from `0/13` to `10/24` fixed windows while `require_interior_hull=True` cleanly failed closed (`BLOCKED_INVALID_GEOMETRY`).
  - **First Genuine Centimetre VRS RTK FIX on Authentic Nigerian Data (`0` Escapes in Primary Configs):**
    - `2011-12-05 OSGF` (`IGS08`, 4-ref enclosing quad `ABUZ–BKFP–CGGT–UNEC`, `planar_lcm`, `ionoopt=off`): Static `H = 0.3194 m` (**`+71.84%`** vs anchor `brdc`, **`+58.82%`** vs offline Float VRS, **`+60.79%`** vs causal B-05 VRS — all 95% block-bootstrap CIs strictly positive!), `59/59` raw `Q=1` genuine (`0` raw false), **`14` guard-validated FIX (`4.68 cm` H / `1.68 cm` V, `0` escapes)**; Kinematic `H = 1.2943 m` (`+39.46%` vs causal B-05, 95% CI `[+0.017, +1.677] m`), **`25` guard-validated FIX (`14.77 cm` H / `18.25 cm` V, `0` escapes)**.
    - `2011-03-20 OSGF` (`IGS05`, `dense8`): `mar_fixed_vrs_planar_kin_est_stec_t5` achieved **`189` guard-validated FIX (`6.56%`, `2.31 cm` H / `11.74 cm` V, `0` escapes)**; `mar_fixed_vrs_idw2_kin_off_t5` (`ionoopt=off`) achieved **`99/99` genuine FIX (`3.44%`, `3.94 cm` H / `22.11 cm` V, `0` escapes)**.
  - **Honest Limits & Escapes:** At current `200–520 km` Nigerian CORS spacing, full-day VRS FIX availability remains low (`0.5%–7.4%`), fail-closed satellite dropping (`-1.5` to `-1.7` sats/ep) degrades kinematic FLOAT RMSE during scintillation (incl. `442 m` `ns=4` PDOP spike on `quad4_idw2_kin`), physical-anchor `est-stec + est-ztd` remains substantially superior full-day (`19.6%–36.2%` FIX, `2.6–3.9 cm` static, `7.7–15.2 cm` kinematic, `0` escapes), and 4 escape clusters were forensically diagnosed (vertical height-ZTD coupling `17` esc / `03:19 UTC` vertical residual `12` esc, plus genuine `59 cm` wrong-integer escapes at `17:31 UTC` when `min_fixed_aux_refs` was stress-weakened to `1`: `5` esc on `anchor_handover`, `3` esc on `sparse_1aux_idw2`).
  - **3-Decoder RTCM Protocol Audit (Exp E):** `100%` pass across clean-room `spec_decoder.py`, unmodified `RTKLIB convbin` + native `input_rtcm3`, and unmodified `ESA gLAB v6.0.0` on `dec2011_quad4_1005` (`2,641/2,641`), `dec2011_quad4_1006_hgt0171` (`2,641/2,641`, `h=0.1710 m` exact), and `mar2011_dense8_1005` (`2,881/2,881`); commercial rover hardware remains `BLOCKED_HARDWARE_ACCESS`.
- **Report:** `docs/research/integer_preserving_fixed_vrs_synthesis.md`. Archive output: `/home/excellence/nlgcp-data/processed/rover-benchmark/fixed-vrs-validation/fixed_vrs_validation_summary.json`.

## Integrated Sprint B-04 → B-05 → B-03 → B-06 → B-07 → B-08 → B-09 (2026-11-26 – 2026-11-27)

Completed Milestones **B-04**, **B-05**, **B-03**, **B-06**, **B-07**, **B-08**, and **B-09** on `research/nlgcp-14-day-beta-sprint` above `1cee6bf` (Milestone B-00), preserving all immutable raw archives, original B-02 outputs, and operational safety gates untouched (`OPERATIONAL_APPROVED = FORBIDDEN`, operational Phase 6 `BEST = ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`, `127.0.0.1` loopback-only boundary; zero Git pushes performed).

- **B-04 Coordinate Verification & B-02 v2 (`1b22779` — `COMPLETE`):** PRIDE PPP-AR `3.2.8` verified `9/9` Mar 2011 stations (`VERIFIED_IGS05_PPP_FLOAT`, 2-day 3D rep `2.64–13.08 mm`) and `8/9` Dec 2011 stations (`VERIFIED_IGS08_PPP_FLOAT`, 4-day 3D rep `1.35–2.98 mm`; `RUST` fail-closed `UNVERIFIED` due to L2/P2 outage). Proven `OSGF` (2011) → `ABFC00NGA` (2024) monument continuity to `6.44 mm` horizontal. Versioned B-02 v2 re-evaluation confirmed interior-hull VRS FLOAT gains (`+56.16%` kin H, `+57.76%` static H; `0.0%` genuine FIX). Report: `docs/research/b04_coordinate_verification_report.md`.
- **B-05 Atmospheric Model Enhancement (`7889e2d` — `COMPLETE`):** Implemented strictly causal `CausalIonoFilter`, `CausalNetworkDiffIonoTracker`, and `CausalTropoZwdFilter` (`6/6` tests). CODE/CAS DCB+IONEX calibration cut station VTEC RMSE vs CODE GIM by `80–89%` (2011) and `62–78%` (2024); causal 1-step ZWD achieved `3.63 mm` RMSE across `54` PRIDE ZTD station-days; causal interior LOOCV matched offline (`+27.5%–30.4%`, `bootstrap_win_prob=1.000`), while `ZERO` remained best on sparse/perimeter geometry (`2024-01-26`). Reports: `docs/research/b05_*.md`.
- **B-03 Network IAR & Controlled Rover Validation (`COMPLETE`):** Implemented MW wide-lane, IF narrow-lane LAMBDA/PAR, triangle loop closure, and fail-closed `FalseFixGuard` (`research/vrs_generator/src/nlgcp_vrs/network_iar.py`, `scripts/run_b03_network_iar_sprint.py`, `7/7` tests).
  - **Part 1 (Network IAR):** `2011-12-05` Harmattan triangle `OSGF-CGGT-ABUZ` (`197–236 km`) achieved `79/79` (`100%`) WL closures and **`6/6` (`100%`) exact zero integer N1 narrow-lane loop closures**; `2011-03-20` achieved `204/204` WL closures (`10/12` NL on `CGGT->ABUZ`); `2024-01-26` stayed fail-closed `FLOAT_ONLY` (`19/19` WL closures).
  - **Part 2 (False-Fix Audit):** Blind `FalseFixGuard` rejected **`7/7` (`100%`)** of B-02 v2's false `Q=1` epochs with `0` escapes.
  - **Part 3 (20 Full-24h RTKLIB Runs):** Long-baseline `est-stec` + `est-ztd` (`arthres=5.0`) on verified physical anchors achieved **first genuine centimetre RTK FIX on authentic Nigerian baselines (`0` escapes)**: `2024 PHRI` (`105.6 km`) **`2.59 cm` static (`1,062` FIX) / `8.33 cm` kinematic (`891` FIX, `-93.63%`)**, `2011 OSGF` (`216.3 km`) **`7.67 cm` kinematic (`1,041` FIX, `-94.74%`)**. Honestly demonstrated that current `ANCHOR_RELATIVE_FLOAT` VRS stays `0` FIX even under `est-stec` because float-leveled `delta_I` disrupts integer carrier-phase preservation; causal B-05 VRS improved `+13.19%` in `brdc` FLOAT and survived a 5-min outage (`+2.0 mm` delta). Report: `docs/research/b03_network_iar_validation.md`.
- **B-06 Multi-GNSS & RTCM Expansion (`COMPLETE`):** Audited authentic 2011 (`GPS+GLONASS`) and 2024 (`GPS+Galileo+GLONASS`, `0` BeiDou, uniform `DELTA H = 0.1710 m`) archives. Implemented synthetic-validated encoders for `1006`, `1007`, `1008`, `1020`, `1033`, `1094` (Galileo MSM4), and `1230` (with BeiDou `1124` honestly `DECLARED` only). **Streaming `1020 + 1084` resolved the Day 3 GLONASS FCN carrier-phase blocker natively in unmodified RTKLIB `convbin` (`±0.28 mm`)**. Report: `docs/research/b06_multignss_rtcm_expansion.md`.
- **B-07 Independent Protocol Validation (`COMPLETE`; HW `BLOCKED_HARDWARE_ACCESS`):** Cross-decoded B-06 streams across 3 independent decoder families (`15/15` native + spec tests PASS): unmodified RTKLIB `v2.4.2-p13` (`convbin` + extended `input_rtcm3`), unmodified ESA/gAGE-UPC `gLAB v6.0.0` (extended `1005`/`1006`/`1008` + CRC-24Q; documented upstream `input.c:864` `readMSG1008` serial offset bug), and clean-room `spec_decoder.py` (`31/31` decoded on both preserved Phase 7 authentic `.rtcm3` streams). `pyrtcm`/BNC noted as `NOT_INSTALLED`; commercial rover hardware remains `BLOCKED_HARDWARE_ACCESS`. Report: `docs/research/b07_independent_protocol_validation.md`.
- **B-08 Backend Runtime Integration (`COMPLETE`):** Added `nlgcp.events.v1` + `BoundedEventBus` + JetStream config (`events.py`), Phase 8→11 fail-closed runtime bridge (`decision_bridge.py`), Alembic migration `9c4a7e2f1b08` chained off `5d50ff0e583d`, all 10 read-only `/api/v1` control-plane endpoints (`apps/api/src/nlgcp_api/v1_router.py`), Go `SEC-05` HTTP server timeouts (`services/gnss-ingestor/cmd/ingestor/main.go`), and caster `SEC-03/04/07/09/11` hardening (`93 passed` API+caster, Go tests PASS). Report: `docs/research/b08_backend_runtime_integration.md`.
- **B-09 Live CORS Integration (`Stage A COMPLETE` / `Stage B BLOCKED_EXTERNAL_ACCESS`):** Catalogued Nigerian CORS providers (`SOGPOS_SACREDION` at `sacredioncors.com`, `NIGNET_OSGOF`, `CORSLOCATE_NG`, `NLGCP_LOCAL_STAGE_A`), wired Stage A recorded & loopback RTCM ingestion to B-08 `BoundedEventBus` (`31/31` preserved `vrs_2024_01_26_phri_exp.rtcm3` frames published to `correction.replay.PHRI00NGA`, `0` quarantined), and enforced fail-closed `BLOCKED_EXTERNAL_ACCESS` without authorized credentials. Report: `docs/research/b09_live_cors_integration_assessment.md`. Handover: `docs/sprints/integrated-b03-b09/final-integrated-sprint-handover.md`.
- **Final Sprint Verification Gate (`PASS`):** Full `make check` + `git diff --check` exited `0` (Ruff clean, Go `gofmt`/`vet`/`test` PASS, ESLint clean, strict `mypy` clean across `285` source files, TypeScript clean, `pytest` **`877 passed, 13 skipped`** in `49.59 s`, CTest `1/1`, Next.js build PASS); native `RTKLIB_SOURCE` + `/opt/gLAB` B-06/B-07 suite **`15/15` PASS**; live `.venv/bin/nlgcp archive verify --verify-nested` exited `0` (`18/18` datasets, `24/24` artifacts + `311` nested B-02 outputs, `5/5` hashed tools, `0` mismatches); Phase 12 lab demo regression (`scripts/run_phase12_lab_demo.py`) exited `0` (`ok=true`, `byte_exact_match=true`).

## B-00 Research Archive, Data Provenance and Reproducibility Foundation (2026-11-26)

Milestone **B-00** implemented and verified on `research/nlgcp-14-day-beta-sprint` above local B-02 commit `5b5217a` (preserving every existing file, report, and immutable raw dataset untouched; no Git commit, push, merge, or B-04 work performed).

- **Archive Framework & Read-Only CLI (`IMPLEMENTED` / `UNIT_TESTED`):** Added `research/research_archive/src/nlgcp_research_archive/{__init__,__main__,models,hash_verifier,validator,provenance,registry,cli}.py`, runner `scripts/run_research_archive.py`, `[project.scripts] nlgcp` CLI entry point (`pyproject.toml`), 6 JSON Schemas (`research/archive/schema/`), and 9 tests in `research/research_archive/tests/test_research_archive.py`. Enforces strictly read-only verification, deterministic exit codes (`0/1/2/3`), authentic-vs-synthetic contamination guards, strict secret allowlist redaction (`sanitize_environment_vars`), and transitive nested B-02 hash verification (`--verify-nested`).
- **Real Historical Archive Population (`research/archive/`):** Registered `21` datasets (`18` SHA-256 verified incl. `5.82 GiB` `NIGNET2011.zip` + `3` explicitly `UNAVAILABLE`), `17` experiments (`16` `COMPLETED`, `1` `SUPERSEDED`; flagship B-02 PHRI + OSGF `provenance_complete=True`; `15` earlier phases with honestly recorded historical gaps), `24` top-level artifacts (`+311` nested B-02 outputs), `8` software records (`5/5` hashed scientific tools SHA-256 verified: `RTKLIB rnx2rtkp`/`convbin`, `PRIDE PPP-AR pdp3`, `ESA gLAB 6.0.0`/`input.c`), secret-free host snapshot `environment_snapshot_2026-11-26.json`, `18` findings (including all 11 mandatory negative/inconclusive findings), `12` limitations, `14` publication claim chains, all `14` Day 7 security findings (`SEC-01`–`SEC-14`), and `6` Level 1–4 reproduction records.
- **Central Documentation (`docs/{architecture,project,research,operations,sprints/b00-research-archive}/`):** Added architecture & data model specs, 5 `docs/project/` docs, 5 `docs/research/` catalogues/registers, 3 `docs/operations/` status docs, initial audit (`00-initial-audit.md`), completeness report (`10-b00-archive-completeness-report.md`), and handover (`final-b00-handover.md`).
- **Verification:** Live `.venv/bin/nlgcp archive verify --verify-nested --out-dir /home/excellence/nlgcp-data/processed/research-archive/b00` exited **`0`** (`VERIFIED_WITH_RECORDED_PROVENANCE_GAPS`: `18/18` available datasets verified, `24/24` artifacts verified, `311/311` nested B-02 outputs verified, `5/5` hashed scientific tools verified, `0` schema/hash errors). Sandboxed CI check cleanly exited `3` (`EXTERNAL_STORAGE_INACCESSIBLE`) with `0` schema errors. Full `make check` passed (**`849 passed, 13 skipped`** in `53.46 s`, strict `mypy` `266` source files, Ruff, ESLint, TypeScript, Go, CTest `1/1`, Next.js build). Operational gates unchanged (`OPERATIONAL_APPROVED = FORBIDDEN`, Phase 6 `BEST = ZERO`, Phase 7 `VRS_GEOMETRY_ONLY`). Stopping without committing or pushing for user review.

## B-02 Offline Rover Positioning Benchmark for Experimental VRS (2026-11-26)

Offline rover positioning benchmark (**B-02**) implemented and executed on
`research/nlgcp-14-day-beta-sprint` above `0cea5ba` (preserving Day 7 audits,
Phase 6/7 sprint work, all prior reports, and immutable raw archives; no Phase 13
UI work, no Git commit or push performed).

- **Implementation (`IMPLEMENTED` / `UNIT_TESTED`):** Added
  `research/rover_benchmark/src/nlgcp_rover_benchmark/{models,rtklib_pipeline,metrics,benchmark}.py`,
  CLI runner `scripts/run_b02_rover_benchmark.py`, and 13 unit/pipeline tests in
  `research/rover_benchmark/tests/test_rover_benchmark.py`. Enforces pinned
  RTKLIB `v2.4.2-p13` binary SHA-256 verification (`rnx2rtkp` `b4a96cd0…`,
  `convbin` `b575f81e…`), fail-closed `RoverTruthRecord` provenance checks,
  programmatic zero-leakage guards (`assert_no_rover_leakage()`), autonomous
  epoch-0 SPP GGA virtual station placement (zero truth-coordinate leakage),
  all 19 required positioning metrics + truth-independent repeatability + 6-hour
  UTC stratification, and 40-epoch moving-block bootstrap 95% CIs.
- **Defects Caught & Fixed with Regression Coverage:**
  1. Decompressed `BRDC00IGS_R_20240260000_01D_MN.rnx.gz` once into derived
     storage to prevent parallel `rnx2rtkp` `uncompress()` races (recording both
     source `.rnx.gz` and plain `.rnx` SHA-256 hashes).
  2. Fixed a real tropospheric ZWD interpolation defect in
     `research/vrs_generator/src/nlgcp_vrs/experimental_vrs.py` (`line 517`)
     where `spatial_model="zero"` + `tropo_mode="network_ztd"` passed
     `model_name="zero"` to ZWD interpolation (zeroing target ZWD against
     anchor `EKAK` `0.229 m` and injecting `+0.54–0.74 m` vertical bias); fixed
     with unit regression test (`test_experimental_vrs_and_integration.py`).
  3. Added explicit `FAILED_EPOCH_MISMATCH` classification when `rnx2rtkp`
     reports `no obs data` with no output `.pos` file.
  4. Verified directly in `/home/excellence/RTKLIB/src/rtkpos.c:883–1110` that
     RTKLIB `v2.4.2-p13` `zdres()` unconditionally applies hydrostatic
     Saastamoinen at rover and base regardless of `tropopt=saas/off` and
     ignores `ionoopt=brdc` in `relpos()`, explaining why `kinematic_brdc_saas`
     and `kinematic_vrs_iono_off` are bit-identical and why `vrs_zero_geom_only`
     degrades relative to a physical anchor until differential troposphere is
     restored.
- **Authentic Full-24-Hour Positioning Results (`52/52` runs, `2,880/2,880` ep, `30.0 s`):**
  - **Dataset B (`2024-01-26`, `PHRI00NGA`, `VERIFIED_IGS20_PPP_AR`, 3-ref
    extrapolation, `105.553 km` anchor `EKAK00NGA`, VRS GGA offset `4.564 m` —
    `EXPERIMENTALLY_VALIDATED` for FLOAT):** Static `physical_anchor_ekak00nga`
    reproduced Phase 3 exact (`0.9677 / 0.5838 / 1.1301 m`). `vrs_idw2_unb3m`
    improved static FLOAT H RMSE by **`+8.23%`** (`0.9677 → 0.8881 m`, 95% CI
    `[+0.0468, +0.1213] m`, win `94.8%`) and 3D by **`+8.14%`** (`1.1301 →
    1.0382 m`); kinematic 3D improved **`+14.14%`** (`2.5449 → 2.1851 m`), V
    **`+17.37%`**, and median H `-29.0%` (`0.4879 → 0.3464 m`), while full-day
    kinematic H gain (`+5.70%`, CI `[-0.0847, +0.2399] m`) was statistically
    inconclusive under 3-ref extrapolation (`-0.53` sats/epoch). In `dgps`,
    `vrs_tropo_pride_ztd_only` (`1.3419 m` 3D) and `vrs_tropo_unb3m_only`
    (`1.3429 m` 3D) beat both anchor (`1.3452 m`) and `vrs_zero_geom_only`
    (`1.3820 m`). **RTK FIX rate = `0.0%` (`0/2,880`, `100%` FLOAT).**
  - **Dataset A (`2011-03-20`, `OSGF`, `PROVISIONAL_OSGOF_LIMITED`, interior
    8-ref hull, `216.320 km` anchor `CGGT`, VRS GGA offset `0.840 m`, `8.01` vs
    `8.02` sats/epoch — `TECHNICALLY_VALIDATED` / exploratory):**
    `vrs_ipp_idw2_unb3m` slashed kinematic FLOAT H RMSE by **`+56.65%`** vs
    anchor (`1.4562 → 0.6313 m`, 95% CI `[+0.5899, +1.0148] m`, win `97.5%`) and
    **`+57.50%`** vs `vrs_zero_geom_only`, slashed static H RMSE by
    **`+57.06%`** (`0.9166 → 0.3935 m`, `100%` win vs geom-only), and slashed
    truth-independent centered scatter by **`-57.2%`** (`1.4521 → 0.6218 m`),
    winning all four 6-hour UTC windows (`48–63%`, including `18–24 UTC`
    scintillation). In `dgps`, `vrs_nighttime_ipp_idw2_unb3m` cut H RMSE by
    **`+45.38%`** (`0.7891 → 0.4310 m`, `>2 m` epochs `52 → 0`). **Genuine RTK
    FIX rate = `0.0%`** (the 7 `Q=1` epochs on non-ionospheric `zero_geom_only`
    and `tropo_unb3m_only` were forensically confirmed wrong-integer false fixes
    at `1.30–2.43 m` H error; `0` false fixes on atmospheric VRS).
  - **Preserved Phase 7 120 s RTCM Probes & Phase H Failure Suite:** Both
    preserved `sprint-phase67/*.rtcm3` files were probed read-only (`30` decoded
    epochs, `59` FLOAT / `58` SINGLE / `29` resets due to `120 s > maxage 30 s`).
    All **`12/12`** Phase H failure scenarios passed fail-closed (`all_passed=True`).
- **Verification & Deliverables:** Machine-readable outputs archived under
  `/home/excellence/nlgcp-data/processed/rover-benchmark/b02/` (`311` hashed
  artifacts); reports written at
  `docs/research/{b02_rover_benchmark_preflight,b02_rover_dataset_selection,b02_offline_rover_positioning_benchmark,b02_rover_benchmark_limitations}.md`.
  Focused `RTKLIB_SOURCE=/home/excellence/RTKLIB` suite passed **`559 passed, 0
  failed, 0 skipped`**; Phase 12 `NLGCP_TEST` demo passed `10/10` stages; full
  `make check` passed (**`840 passed, 13 skipped`**, mypy strict `256` source
  files, Ruff, ESLint, TypeScript, Go `gofmt`/`vet`/`test`, CTest `1/1`, Next.js
  build). Operational gates remain strictly intact (`OPERATIONAL_APPROVED =
  FORBIDDEN`, operational Phase 6 `BEST = ZERO`, operational Phase 7
  `VRS_GEOMETRY_ONLY`). Stopping without committing or pushing for user review.

## Atmospheric Modelling & VRS Generation Sprint - Phases 6 & 7 Engineering, Real-Data Validation & E2E Integration (2026-11-25)

Intensive Phase 6 and Phase 7 research, engineering, integration, and real-data
validation sprint completed on `research/nlgcp-14-day-beta-sprint` at `0cea5ba`
(preserving Day 7's uncommitted backend audit deliverables and all prior Day 1–6
commits `8d10f30` -> `459143e` -> `0cea5ba`; no Phase 13 UI/dashboard work, no
raw-data modification, and no Git commit or push performed).

- **Content-Level Dataset Audit (Experiment 1):** Audited all `3,018` RINEX 2.11
  files in immutable `NIGNET2011.zip` (`8ccb0045…`, 11 stations), all 35
  validated 2011 BKG navigation dates, and verified-IGS20 `2024-01-26` + PRIDE
  PPP-AR 3.2.8 ZTD (`4` stations). Caught silent December 2011 L2/P2 outage at
  `RUST` (`L1=1.00, L2=0.00, P2=0.00`) and GPS `P1=0%` across 2011. Selected 6
  full-day 9-station dual-frequency windows (`2011-03-20..21`, `2011-12-05..08`,
  hull area `607,707–623,401 km²`) with 4 true interior convex-hull stations
  (`ABUZ, CGGT, OSGF, UNEC`; coordinates explicitly tagged
  `PROVISIONAL_OSGOF_2011_01_01`).
- **Phase 6 Atmospheric & Spatial Modelling (Experiments 2–4):** Implemented
  `atmospheric_schema.py`, `dataset_audit.py`, `ionosphere_estimation.py`,
  `troposphere_estimation.py`, `spatial_estimation.py`, ZIP/RINEX2 nav readers,
  and `scripts/run_phase6_atmospheric_sprint.py`.
  - Fixed mismatched-arc median bias (`common_arc_sd_l1_iono`, slashing baseline
    RMSE 4.3×–4.7×) and added nighttime receiver-DCB-aligned STEC
    (`nighttime_leveled_sd_l1_iono`) plus bias-free 30 s Pi et al. ROTI (capturing
    5×–6× post-sunset equatorial plasma-bubble surge `19–23 UTC`: `19.71%` of
    `ULAG` and `15.73%` of `RUST` epochs `> 0.5 TECU/min`, peak `3.07 TECU/min`).
  - Benchmarked UNB3m climatology against 11,520 epochs of independent PRIDE
    PPP-AR 3.2.8 ZTD on 2024 DOY 026: UNB3m ZHD RMSE = `1.85 mm` (`100%` within
    5 cm), while exposing a real `12.6 cm` coastal-moist (`EKAK 0.229 m`) vs.
    dry Harmattan (`MGBO 0.103 m`) ZWD gradient.
  - Stratified LOOCV (`stride=4`) across `2011-03-20`, `2011-03-21`,
    `2011-12-05`, and `2024-01-26` decisively resolved why `zero` won in 2024:
    inside the 9-station convex hull (`19,854–23,113` identical samples/day),
    `idw2` and `ipp_idw2` beat `zero` by **`+26.1%` to `+30.0%`** (up to
    **`+47.66%`** at Abuja `OSGF`), whereas on perimeter extrapolation (`2011`
    edges & all 4 `2024` folds) `zero` generally outperformed or matched
    extrapolators.
- **Phase 7 Experimental VRS + RTCM 1005/1074 + Isolated NTRIP + Non-RTKLIB gLAB
  Cross-Decoder (Experiments 5–8):** Implemented `experimental_vrs.py` (12
  fail-closed quality gates, physically signed `C1/P2/L1/L2` dispersion),
  `rtcm_bridge.py` (reusing Phase 11 `1005/1074` + Phase 9 `encode_payload_frame`
  with exact integer-cycle per-arc alignment), read-only non-RTKLIB C adapter
  `research/rtcm_generation/native/glab_rtcm1005_decode.c` against unmodified
  ESA/gAGE-UPC **gLAB v6.0.0**, isolated Phase 12 research mountpoint
  `NLGCP_VRS_EXP` (`experimental_vrs_only=True`, strictly segregated from
  synthetic `NLGCP_TEST`), and `scripts/run_phase7_vrs_sprint.py`.
  - **Experiment 5A (`2011-03-20` interior `OSGF`, 5,755 obs):** `ipp_idw2_unb3m`
    cut `C1` RMSE `-23.0%` (`0.693 → 0.534 m`) and `P2` `-21.8%` (`1.004 → 0.786 m`);
    `idw2_unb3m` cut `GF` TD `-21.8%` (`4.40 → 3.44 cm`) and `L2` TD-DD `-38.1%`.
  - **Experiment 5B (`2024-01-26` verified `PHRI00NGA`, 5,389 obs):**
    `idw2_pride_ztd` reduced `C1` `-9.4%`, `P2` `-7.9%`, `L1` TD-DD `-7.5%`, and
    `GF` TD `-11.1%` over `zero_geom_only`.
  - **Experiments 6 & 7:** Streamed 31-frame (`1×1005 + 30×1074`) authentic
    experimental VRS bundles byte-exact (`4,045/4,045` B 2011; `3,914/3,914` B
    2024) over `127.0.0.1 /NLGCP_VRS_EXP`; decoded cleanly via RTKLIB `convbin`
    (`30/30` epochs, `0.000000–0.000054 m` ECEF err), RTKLIB native
    `input_rtcm3()` (`31/31` frames, `0` CRC/decode errors), and **non-RTKLIB
    gLAB v6.0.0** (`31/31` CRC-24Q pass, `1005` ECEF `0.000000–0.000054 m`,
    `ref_sta_ind=1`; MSM4 `1074` honestly reported `NOT_SUPPORTED_BY_GLAB_V6`).
  - **Experiment 8:** All `11/11` failure-mode and operational-isolation cases
    passed fail-closed.
- **Verification & Deliverables:** Focused Phase 6/7/9/10/11/12 suite with
  `RTKLIB_SOURCE=/home/excellence/RTKLIB` passed `546 passed, 0 failed, 0 skipped`;
  Phase 12 `NLGCP_TEST` demo passed `10/10` stages (zero regression). Seven
  research reports written under `docs/research/{phase6_7_dataset_audit,phase6_atmospheric_modelling_implementation_report,phase6_spatial_validation_report,phase7_vrs_generation_implementation_report,phase7_vrs_validation_report,phase6_7_end_to_end_integration_report,phase6_7_remaining_blockers_and_next_steps}.md`.
  All operational approval gates remain strictly intact (`OPERATIONAL_APPROVED =
  FORBIDDEN`, operational Phase 6 `ZERO`, operational Phase 7 `VRS_GEOMETRY_ONLY`).
  Stopping without committing or pushing for user review.

## 14-Day Beta Sprint - Day 7: Backend Checkpoint and Scope Review (2026-11-25)

Day 7 backend checkpoint and scope review completed on
`research/nlgcp-14-day-beta-sprint` at Day 6 commit `0cea5ba` (`Complete Day 6
synthetic integration assurance`, parent `459143e`, grandparent `8d10f30`;
`origin` untouched at `8d10f30`, ahead 2). No source-code features, Phase 13
dashboard work, Phase 6/7 scientific changes, commits, or pushes were
performed. Audited the end-to-end backend architecture across Phases 2–12,
completed a detailed Phase 9–12 integration review, catalogued 14 security and
reliability findings (2 CRITICAL, 4 HIGH, 4 MEDIUM, 3 LOW, 1 INFORMATIONAL)
blocking non-loopback deployment, assessed backend readiness for future
atmospheric modelling and VRS generation (8 explicit boundary gaps; modular
architecture can accommodate them without structural rewrite), formally
recorded Phase 13 dashboard deferral alongside 10 future read-only `/api/v1`
API prerequisites, evaluated Local Engineering Integration Beta v0.1 across 14
readiness categories, and built the prioritized 5-track technical debt matrix.
Fresh Day 7 verification passed: focused Phase 9–12 suite
(`RTKLIB_SOURCE=/home/excellence/RTKLIB`) `350 passed, 0 skipped` (55 Phase 12
+ 127 Phase 11 + 74 Phase 9 + 94 Phase 10); Go ingestor tests PASS; CLI demo
`scripts/run_phase12_lab_demo.py` exit `0` (`ok=true`, `byte_exact_match=true`,
all 10 stages PASS, RTKLIB `convbin` + native `input_rtcm3()` PASS); full
`make check` PASS (`817 passed, 13 skipped`, mypy 238 source files, Ruff,
ESLint, TypeScript, Go, CTest, Next.js build); `git diff --check` PASS.
Deliverables: `docs/sprints/14-day-beta-sprint/{12-day7-backend-architecture-audit.md,13-day7-backend-security-review.md,14-day7-beta-readiness-assessment.md}`.
Preserved controls unchanged: Phase 6 `BEST = ZERO`, Phase 7 `VRS_GEOMETRY_ONLY`
/ `VRS_GENERATION = ZERO`, Phase 11 `SYNTHETICALLY_VALIDATED`,
`OPERATIONAL_APPROVED = FORBIDDEN`. Stopping at Day 7 checkpoint for
project-owner review and explicit authorization before committing or choosing
the next milestone.

## 14-Day Beta Sprint - Day 6: End-to-End Synthetic Loopback Integration and Fault Verification (2026-11-25)

Day 6 integration assurance and fault verification completed across Phases 9,
10, 11, and 12 on `research/nlgcp-14-day-beta-sprint` above Day 4–5 commit
`459143e` (`Complete Phase 12 local synthetic NTRIP service`, parent `8d10f30`,
22 approved files verified clean and unpushed). No commit, push, Phase 6/7
modification, or Day 7 / Phase 13 work was performed. Audited all Phase 11/12
interfaces and discovered and fixed six real boundary/fault defects with
regression coverage: (1) required valid `CorrectionStreamArtifact` with full
provenance/fingerprint/mode/status/classification/family validation in
`MountpointBroker.publish_phase11_result()`; (2) fail-closed rejection of
crafted `GenerationMode.VRS` results and non-empty `reason_codes`; (3) Phase 12
`MessageFamilyRegistry` status (`SYNTHETICALLY_VALIDATED` only) and family
message-number validation in `validate_generated_frame()`; (4) atomic
pre-validation for multi-frame batches before publication; (5) lock-atomic
`CasterDiagnostics.try_acquire_client_slot()` capacity check; and (6)
post-handshake `session_err` propagation fix in `LocalNtripClient.receive_frames()`
so read timeouts surface as `FailureClass.TIMEOUT` rather than
`CONNECTION_LOST`. Enhanced `pipeline.py` and `scripts/run_phase12_lab_demo.py`
with 10-stage verification (including source-table mountpoint check and
post-shutdown cleanup) and human + JSON output carrying the explicit
`SYNTHETIC TEST DATA — NOT VALID FOR NAVIGATION OR SCIENTIFIC POSITIONING RESULTS.`
notice. Added 26 Day 6 integration assurance tests in
`services/correction-service/tests/test_day6_integration_assurance.py` (55
Phase 12 tests total). Focused verification (`RTKLIB_SOURCE=/home/excellence/RTKLIB`):
`350 passed, 0 skipped` (55 Phase 12 + 127 Phase 11 + 74 Phase 9 + 94 Phase 10);
CLI demo passed all 10 stages including RTKLIB `convbin` and native
`input_rtcm3()`; full `make check` passed (`817 passed, 13 skipped`, mypy 238
source files, Ruff, ESLint, TypeScript, Go, CTest, Next.js build); `git diff
--check` passed. All 20 acceptance criteria (AC-01–AC-20) PASS. Report:
`docs/sprints/14-day-beta-sprint/11-day6-integration-assurance.md`. Scientific
readiness remains NOT READY / BLOCKED; operational readiness remains NOT
APPROVED. Next action requires explicit authorization before committing Day 6
or starting Day 7.

## 14-Day Beta Sprint - Days 4-5: Phase 12 Local Synthetic NTRIP Service (2026-11-24)

Days 4–5 implemented the loopback-only (`127.0.0.1`) Phase 12 NTRIP correction
distribution service under `services/correction-service/src/nlgcp_correction_service/`
and CLI runner `scripts/run_phase12_lab_demo.py` on
`research/nlgcp-14-day-beta-sprint` above checkpoint `8d10f30`; no commit,
push, public exposure, or operational claim was made. Reuses Phase 9 CRC-24Q/
framing, Phase 10 `StreamingFramer`/handshake/redaction/`ReconnectPolicy`, and
Phase 11 `CorrectionGenerator`/`CorrectionStreamArtifact`/RTKLIB decoders.
Implemented: fail-closed loopback-only config (`127.0.0.1` enforced), constant-
time Basic auth (`hmac.compare_digest`), synthetic mountpoint `NLGCP_TEST`
explicitly labelled `SYNTHETIC TEST DATA — NOT VALID FOR NAVIGATION OR
SCIENTIFIC POSITIONING RESULTS.`, NTRIP v2/v1 caster (`GET /`, `GET /NLGCP_TEST`,
`POST`, `SOURCE`) with `select`/`MSG_PEEK` disconnect cleanup, authenticated
client with bounded exponential backoff, 5-dimension health diagnostics, and 29
Phase 12 unit/integration/negative tests covering AC-01 through AC-18.
End-to-end demo (`Phase 11 1005/1074/1084 -> NLGCP_TEST -> Client -> RTKLIB
convbin & input_rtcm3`) verified byte-exact and semantically within RTCM
quantization limits. Focused suite (`RTKLIB_SOURCE=/home/excellence/RTKLIB`):
`230 passed` (29 Phase 12 + 127 Phase 11 + 74 Phase 9); full `make check`:
`792 passed, 12 skipped` (mypy 237 source files, Ruff, ESLint, TypeScript, Go,
CTest, Next.js build). Report:
`docs/sprints/14-day-beta-sprint/10-phase12-ntrip-implementation.md`.
Operational correction distribution, authentic CORS/RTCM, VRS, commercial
receiver interoperability, and field validation remain BLOCKED. Next action
requires explicit authorization before committing or starting Day 6.

## 14-Day Beta Sprint - Day 3 (2026-11-24)

Day 3 independent RTCM decoder validation is complete on
`research/nlgcp-14-day-beta-sprint` at `d789da0`; no commit, external network
connection, raw-data change, or Phase 12 work was performed. Generated
synthetic RTCM `1005`, `1074` (GPS MSM4), and `1084` (GLONASS MSM4) frames
were independently decoded using unmodified **RTKLIB v2.4.2-p13** via both the
external `convbin` binary (SHA-256 `b575f81e…`) and a read-only native C
`input_rtcm3()` adapter (`research/rtcm_generation/native/rtklib_rtcm_decode.c`
+ `independent_decoder.py` + `tests/test_independent_decoder.py`). All 19 GPS
and 7 GLONASS corrected 1-based MSM signal IDs decoded cleanly (`L1C,L2P` and
`L1C,L2C`), reserved Signal ID `1` was proven unknown (`"(1)"`) to RTKLIB,
1005/1074/1084 coordinates/epochs/pseudoranges/CNRs/half-cycle LLI matched
within RTCM quantization tolerances, standalone 1084 empirically confirmed
zero GLONASS phase cycles without FCN (and sub-mm phase match when synthetic
FCNs are supplied), and all CRC/payload/length/over-64/4095 negative cases
behaved fail-closed. Focused suite with `RTKLIB_SOURCE=/home/excellence/RTKLIB`:
`201 passed`; full `make check`: `764 passed, 11 skipped` (mypy 224 source
files, Ruff, ESLint, TypeScript, Go, CTest, Next.js build). Registry remains
`SYNTHETICALLY_VALIDATED`; no non-RTKLIB second decoder is installed; authentic
RTCM, receiver interoperability, and operational claims remain BLOCKED. Report:
`docs/sprints/14-day-beta-sprint/09-day3-report.md`. Next action requires
explicit authorization to start Day 4.

## 14-Day Beta Sprint - Day 2 (2026-11-24)

Day 2 implemented, RTKLIB-audited, and unit-tested synthetic-fixture bit-level
encoders for RTCM 1005, GPS MSM4 1074, and GLONASS MSM4 1084 in
`research/rtcm_generation` on `research/nlgcp-14-day-beta-sprint` at `d789da0`;
no commit, external connection, raw-data change, or reference-frame change was
performed. Continuation audit against pinned RTKLIB v2.4.2-p13 (`src/rtcm3.c`)
caught and fixed a critical off-by-one MSM signal-ID mapping defect in both
`GPS_MSM_SIGNAL_IDS` and `GLONASS_MSM_SIGNAL_IDS`, hardened direct-construction
validation, regenerated independent 1074/1084 vectors with valid RTCM signal
IDs (`2`/`9` GPS, `2`/`8` GLONASS), and expanded tests to 117 Phase 11 tests
(103 in `test_rtcm_messages.py` + 14 in `test_scaffold.py`). The registry
status for the three families is `SYNTHETICALLY_VALIDATED`; no family is
`REAL_INPUT_VALIDATED` or `OPERATIONALLY_APPROVED`. Semantic validation is
`NOT_PERFORMED_NO_INDEPENDENT_DECODER`; GLONASS FCN is not transported in 1084.
`make check` passed (759 passed, 6 skipped; Ruff, ESLint, mypy 222 source
files, TypeScript, Go vet/tests, CTest, and Next.js production build). Report:
`docs/sprints/14-day-beta-sprint/08-day2-report.md`. Independent decoder
validation, authentic input, verified coordinates, and operational correction
remain blocked. Next action requires explicit authorization to start Day 3.

## 14-Day Beta Sprint - Day 1 (2026-11-23)

Day 1 audit is complete on `research/nlgcp-14-day-beta-sprint` at
`d789da0`; no implementation, external connection, data change, merge, or
push was performed. Seven Day 1 deliverables are in
`docs/sprints/14-day-beta-sprint/`. The defensible beta is an internal,
local, fixture-fed engineering integration beta: operational correction,
real-user, field, accuracy, and live-service claims remain unsupported.
Phase 11 is a synthetic-only scaffold; Phase 12-16 remain not started.
`make check` passed after the audit (656 passed, 6 skipped; Ruff, ESLint,
mypy on 220 source files, TypeScript, Go vet/tests, CTest, and Next.js
production build). Day 2 was subsequently authorized and is recorded above.

## Active Phase

Phase 10 Operational Hardening + Phase 11 Correction-Generation Research Scaffold

## Current Milestone

Phase 10 hardening and Phase 11 synthetic 1005/1074/1084 encoders are
implemented on `research/nlgcp-14-day-beta-sprint`; authentic-input,
independent-decoder, and operational-correction validation remain BLOCKED.

## Status

Southern Nigeria coordinate/navigation recovery is complete on
`research/southern-coordinate-provenance-navigation-recovery`, continuing the
completed read-only audit on `research/southern-nigeria-data-audit`. The
2011 archive remains intact. OSGoF published 2011-01-01 coordinates for all
11 exact station codes, but frame/reference point/uncertainty remain
unresolved (0 verified, 11 provisional). Public BKG/IGS GPS and GLONASS
navigation products were acquired and content-checked for 35 candidate dates.
The reusable recovery utility was then executed on 2026-11-23 for the 33
primary CLBR+RUST+ULAG+UNEC dates: 66/66 BKG GPS+GLONASS products and 33/33
dates validated; CDDIS remained `AUTHENTICATION_REQUIRED` and was not
accessed. Automated evidence:
`/home/excellence/nlgcp-data/validation/southern-nignet/coordinate-navigation-recovery/run-20261123T163056Z/`.
Exact epoch intersections were found on all requested dates. No authoritative
geometry or positioning experiment is admitted; no RTK/VRS run or accuracy
claim was made. Recovery report:
`docs/research/southern-coordinate-provenance-navigation-recovery.md`.
The previous audit report remains at `docs/research/southern-nigeria-data-audit.md`.
Its corrected final run is
`/home/excellence/nlgcp-data/validation/southern-nignet/run-20261030T125136Z/`;
`make check` passed for this recovery: Ruff, ESLint, mypy (220 source files),
TypeScript, pytest (656 passed, 6 skipped), Go vet/tests, CTest, and Next.js
production build. No merge or push was performed.

Sprint boundary (2026-09-11):

- Phase 10: engineering and operational hardening implemented; real-provider
  validation remains BLOCKED because no authorized live CORS/NTRIP source is
  admitted.
- Phase 11: research package READY architecturally; synthetic 1005/1074/1084
  bit-level encoders are tested against hardcoded vectors and the 4095 lab
  frame remains validated for framing/determinism. No independent decoder or
  authentic-input validation exists. Real VRS generation remains BLOCKED by
  the reviewed ZERO / VRS_GEOMETRY_ONLY state; real single-base generation
  remains BLOCKED without authentic input.
- Phase 12: NOT STARTED.

Sprint closure: 1290 canonical station-days on 294 observed days; 220/220
planned BKG/IGS BRDC products validated after nine corrupt HTTP-200 files
were replaced; 266 days have >=2 observed stations, 222 have >=3, and 198
have >=4. Frozen coordinate/QC gates admit only DOY 2024/026, so the
positioning evidence remains one day. Six single-base baselines and the
reviewed four-fold Phase 6 evidence were retained and reported; no
multi-day positioning or interpolation evidence was manufactured.

Reviewed science (authoritative, from `main` @ `cabcfbb`):

- Phase 6 corrected ranking (identical-sample LOOCV, n=15948):
  zero RMSE 3.076 m beats IDW 3.352 / nearest 3.757 / planar
  14.373 m; BEST MODEL = ZERO; no spatial interpolation model
  promoted. All four held-out rotations are EXTRAPOLATION, not
  interpolation. Historical figures (zero 2.984 / IDW 3.546 /
  nearest 4.004 / planar 15.300 m, n=17768) are SUPERSEDED.
- Phase 7 scientific review COMPLETE with verdict
  APPROVED_WITH_PROVISIONAL_LIMITATIONS; authoritative mode
  ZERO / VRS_GEOMETRY_ONLY; promoted spatial model NONE; target
  leakage PASS. Authoritative experiments
  `vrs-2024d026-{phri,abfc,ekak,mgbo}-geometry-v3` (78,060 virtual
  observations, 480/480 epochs, 30 GPS sats/rotation, ZERO retained,
  numerics identical to v2). Old v1/v2 VRS IDs are SUPERSEDED /
  NON-AUTHORITATIVE. Operational corrected VRS remains NOT APPROVED.
- Phase 6/7 validation sprint COMPLETE: 13 Phase 6 geometry/science
  bugs fixed with regression tests; evidence regenerated as
  `*-geometry-v3`; `make check` PASS (355 Python tests on reviewed
  main). Full record: `docs/phase6-7-scientific-validation.md`.

Phase 8 engineering (preserved from `phase8/hybrid-correction-decision-engine`
@ `f28e185`, merged with reviewed `main` @ `cabcfbb` in `1b6132c`):
decision request/response models, VRS / single-base / no-correction
paths, fail-closed gates, reason codes, versioned policy `v1.0`,
provenance/fingerprints, traces, CLI, and Phase 9 handoff implemented
with 59 synthetic-only tests (52 + 7 reviewed-integration) and a
derived-from-evidence reviewed DOY 026 pilot. Pre-review pilot used
Phase 6 `UNAVAILABLE` / Phase 7 `NOT_VALIDATED` defaults and is STALE
(fingerprint-invalidated); reviewed pilot regenerated with reviewed
Phase 6/7 assessments (`phase6-reviewed-geometry-v3-zero-3076-n15948` /
`phase7-reviewed-geometry-v3-phri-24556`): `AUTO` → `SINGLE_BASE`/`OK`
via EKAK00NGA 105.553 km (fallback, `VRS_MODEL_NOT_VALIDATED`); `VRS_ONLY`
→ `NO_CORRECTION`/`BLOCKED`; `SINGLE_BASE_ONLY` → `SINGLE_BASE` via
EKAK00NGA. Automatic corrected VRS stays BLOCKED (fail-closed) under
reviewed evidence; single-base fallback remains the admitted path under
PROVISIONAL policy (FLOAT-only history, no centimetre claim).

## Completed (Phase 10)

- Live-ingestion transport added in Go under
  `services/gnss-ingestor/internal/ntrip/` (config/auth/sourcetable/
  handshake/framing/crc/reconnect/admission/buffer/client/capture/
  subjects) plus Python research bridge `research/ntrip_ingestion`
  (`nlgcp_ntrip_ingest`: models, auth/redaction, source-table,
  handshake, streaming framer reusing Phase 9 CRC-24Q, arrival timing,
  backoff, admission/mapping, client, capture writer, provenance,
  subjects, Phase 9 bridge, test server, reporting) and CLI
  `scripts/run_ntrip_ingest.py`
  (`sourcetable`/`probe`/`capture`/`validate-capture`/`summarize`,
  `--dry-run`).
- NTRIP v2 first with v1 `ICY 200` tolerance; fail-closed handshake
  (401/403/404 terminal, HTML/source-table-instead/empty/malformed
  refused before binary parsing); mountpoint admission
  (ACCEPT/WARN/REJECT/BLOCKED) with explicit mountpoint→registry
  mapping (`STATION_IDENTITY_UNVERIFIED` gates Phase 8 use);
  `NMEA_POSITION_REQUIRED` fail-closed (no fabricated positions);
  TLS validated by default; bounded timeouts/reconnect/buffers/stall
  detection; CRC_FAIL quarantine (captured, never forwarded);
  `LiveFrame` → Phase 9 `CorrectionFrame` lossless bridge with
  `correction.live.*` subjects mirroring `correction.replay.*`;
  immutable capture layout with SHA-256 + arrival index.
- 87 synthetic-only Python tests + 30 Go tests
  (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`);
  `pyproject.toml` registers the new package, tests, and script.
- Real-source audit: no authorized/public NTRIP endpoint exists (no
  env credentials; miranet/nignet checks are web pages, not casters;
  home-dir `cors-*.rtcm3` lack provenance, NOT admitted). No network
  connection opened. REAL LIVE INGESTION = BLOCKED (accepted exit
  state); Phase 8 EKAK availability still BLOCKED; no substitution of
  other stations.
- Synthetic loopback pilot (deterministic local test server, 8
  labelled frames): probe 8/8 CRC-valid; capture COMPLETE 8 valid /
  0 invalid, 0 drops, VALID offline validation; Phase 9 framing parses
  the capture 8/8 (transport compat, no identity claim). Evidence in
  `research/ntrip_ingestion/PILOT_EVIDENCE.md`; outputs under
  `${NLGCP_DATA_ROOT}/working/ntrip-pilot-synthetic/` (outside Git).
- No scientific validity manufactured: no accuracy, ambiguity,
  VRS-improvement, live-service, or real-pilot claims. Transport
  success ≠ positioning success. Phase 6 BEST=ZERO and Phase 7
  geometry-only conclusions unchanged.

## Completed (Phase 9)

- Recorded-RTCM replay package added under `research/rtcm_replay`
  (`nlgcp_rtcm_replay`: models, crc, framing, fixtures, inventory,
  timing, clock, replay, buffer, checkpoint, admission, handoff,
  provenance, metrics, subjects, reporting) consuming the Phase 8
  `CorrectionDecisionPhase9` handoff without recalculating science;
  RTCM 3.x framing (preamble `0xD3`, 10-bit length, CRC-24Q over
  preamble+header+payload), fail-closed admission
  (ACCEPT/WARN/REJECT/BLOCKED + SHA-256), observed-only message
  inventory, honest timing classification
  (EXACT/EPOCH-DERIVED/APPROXIMATE/UNAVAILABLE), deterministic
  timelines, paced playback (1x/accelerated/max-throughput) with
  FakeClock tests, pause/resume/stop, fingerprint-gated checkpoints,
  range/filter/loop replay, bounded buffering with explicit
  BLOCK/BACKPRESSURE/DROP_NEWEST_EXPLICIT backpressure, synthetic-only
  fault injection, `CorrectionFrame` consumer contract with
  `correction.replay.*` subjects (Phase 10 interface, no transport
  attached), strict-JSON provenance/metrics bundles, and CLI
  `scripts/run_rtcm_replay.py`
  (`inspect`/`validate`/`index`/`plan`/`replay`/`resume`/`summarize`,
  `--dry-run`).
- 74 synthetic-only Phase 9 tests
  (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`);
  `pyproject.toml` registers the new package, tests, and script.
- Real-source audit: zero RTCM/NTRIP references in data-root
  manifests; raw tree holds RINEX only; endpoint checks are not
  captures; home-directory `cors-*.rtcm3` files lack capture
  provenance and were NOT admitted. REAL PILOT = BLOCKED (accepted
  exit state); acquisition template recorded for Phase 10 prep; no
  live ingestion started.
- Synthetic framework pilot (deterministic fixtures, valid CRC):
  Scenario A 8/8 no loss; B corrupt frame quarantined (WARN, 7
  emitted); C truncate→resume exact continuation (checkpoint
  `last_emitted_sequence=7`); D capacity-1 bounded buffer 8/8 zero
  silent loss; E real AUTO→BLOCKED (no EKAK recording, no
  substitution) + real NO_CORRECTION→zero frames. Evidence in
  `research/rtcm_replay/PILOT_EVIDENCE.md`; outputs under
  `${NLGCP_DATA_ROOT}/processed/rtcm-replay/` (outside Git).
- No scientific validity manufactured: no accuracy, ambiguity,
  VRS-improvement, live-service, or real-pilot claims. Transport
  success ≠ positioning success recorded on every run.

## Completed (Phase 8)

- Hybrid decision package added under
  `research/hybrid_decision_engine` (`nlgcp_hybrid_decision`:
  models, policy, discovery, network, single_base, vrs, integrity,
  provenance, decision, reporting) consuming Phase 4 QC, verified
  coordinates, and navigation evidence without duplicating Phase 4/5/6
  functionality; stable `SpatialCorrectionAssessment` / Phase 7
  `VRSCapabilityAssessment` contracts isolate Phase 8 from upstream
  science (now populated against reviewed Phase 6/7 evidence, not the
  parallel unreviewed implementation).
- Fail-closed hierarchy validated-VRS → single-base fallback → no
  correction with `AUTO` / `VRS_ONLY` / `SINGLE_BASE_ONLY` routing,
  stable reason codes, transparent `PASS`/`DEGRADED`/`BLOCKED`
  integrity (no numeric scores), watermarked `DIAGNOSTIC_ONLY` mode,
  versioned policy `v1.0` (3-reference floor; PROVISIONAL distance
  bands: preferred ≤150 km, degraded ≤500 km, maximum ≤1100 km),
  full provenance and decision fingerprinting, human-readable traces,
  machine-readable outputs plus `CorrectionDecisionPhase9` handoff,
  and CLI `scripts/run_hybrid_decision.py`
  (`inspect`/`plan`/`decide`/`explain`/`summarize`, `--dry-run`).
- 52 synthetic-only Phase 8 tests
  (`SYNTHETIC TEST DATA — NOT VALID FOR SCIENTIFIC RESULTS`);
  `pyproject.toml` registers the new package, tests, and script.
- Real pilot 2024 DOY 026 at PHRI00NGA (pre-review defaults: Phase 6
  `UNAVAILABLE`, Phase 7 `NOT_VALIDATED`): `AUTO` → `SINGLE_BASE`/`OK`
  via EKAK00NGA (105.553 km, fallback, `SINGLE_BASE_SELECTED`,
  VRS blocked `VRS_UPSTREAM_REVIEW_PENDING`); `VRS_ONLY` →
  `NO_CORRECTION`/`BLOCKED`; `SINGLE_BASE_ONLY` → `SINGLE_BASE` via
  EKAK00NGA. Held-out AUTO probes: ABFC → PHRI 470.870 km `DEGRADED`,
  EKAK → PHRI 105.553 km `OK`, MGBO → ABFC 689.687 km `DEGRADED`.
  Outcomes derived by the engine from observed evidence, not
  hard-coded. Evidence in
  `research/hybrid_decision_engine/PILOT_EVIDENCE.md`; outputs under
  `${NLGCP_DATA_ROOT}/processed/hybrid-decisions/` (outside Git).
  Pre-review decisions are STALE once reviewed fingerprints land
  (fingerprint-invalidated).
- No scientific validity manufactured: no VRS-superiority,
  centimetre-accuracy, validated-network-model, fixed-ambiguity, or
  production-availability claims. Automatic corrected VRS stays BLOCKED
  under reviewed Phase 6/7 evidence (no promoted interpolator;
  geometry-only VRS diagnostic-only).

## Phase 6/7 review record (merged from reviewed `main`)

Validation sprint COMPLETE with verdict APPROVED_WITH_PROVISIONAL_LIMITATIONS:
13 Phase 6 geometry/science bugs found and fixed with regression tests; Phase 6
evidence regenerated as `atm-2024d026-phri-target-geometry-v3` (zero still wins:
3.076 m vs IDW 3.352 / nearest 3.757 / planar 14.373 m, n=15948; all four folds
proven EXTRAPOLATION); all four VRS rotations regenerated as `*-geometry-v3`
(78,060 virtual observations, numerics identical to v2, leakage excluded, ZERO
retained); `make check` PASS (355 Python tests). Merge conditions
(PILOT_EVIDENCE rewrite, old-ID supersede marking, v1/v2 retirement) satisfied
and merged. Full record: `docs/phase6-7-scientific-validation.md`.

Phase 7 engineering + real pilot COMPLETE; scientific review COMPLETE with
verdict APPROVED_WITH_PROVISIONAL_LIMITATIONS. Prior engineering + real pilot
COMPLETE (Phase 4 engineering + 2024 dataset validation COMPLETE with
provisional calibration; Phase 5 engineering + real pilot COMPLETE;
scientific scope representative DOY 026 only).

## Phase 7 handoff (2026-09-08)

- Worktree `/home/excellence/NLGCP-phase7`, branch `phase7/vrs-generator`,
  based on Phase 6 merge `f9e7341`. Main worktree remains untouched.
- Structured geometry-only synthesis, deterministic anchor, strict RINEX 2.11
  adapter, pinned RTKLIB satellite geometry, zero-only promotion gate, CLI,
  provenance, resumability and held-out clock/ambiguity-aware diagnostics added.
- Phase 6 radians and GPST handling defects found during review were corrected
  (13 fixes) and affected evidence regenerated as reviewed geometry-v3; no model
  promotion. See `docs/phase6-7-scientific-validation.md` for the audit record
  and the three merge conditions.
- PHRI generated 24,556 observations at all 480 planned epochs (180-second
  sampling), EKAK anchor 105.553 km; code C1/P2 clock-adjusted residual RMSE
  0.597/0.768 m; L1/L2 180-second time-differenced double-difference RMSE
  2.087/3.202 m. These are diagnostics, not positioning errors.
- Four final rotations generated 78,060 observations total; every target has
  480/480 scheduled epochs and 30 GPS satellites. All use ZERO spatial correction.
  Authoritative experiment IDs end in `-geometry-v3`; `geometry`/v1/v2 outputs
  are SUPERSEDED / NON-AUTHORITATIVE. Full metrics/hashes: `research/vrs_generator/PILOT_EVIDENCE.json`.
- 79 Phase 7 tests pass (including leakage-exclusion tests and six native
  RTKLIB adapter checks with labelled synthetic orbits). `RTKLIB_SOURCE=/home/excellence/RTKLIB make check` PASS:
  Ruff, mypy strict, pytest (355), Go, CMake/CTest, ESLint,
  TypeScript and Next.js production build. PHRI hash-gated resume verified.
- Runtime provenance records base commit `f9e7341`, dirty=true and exact per-file
  source hashes; the committed Phase 7 source reproduces the same fingerprints.
- Optional RINEX export/positioning validation deferred. No Phase 8 work.

## Completed (Phase 6)

- Atmospheric/spatial modelling package added under
  `research/atmospheric_spatial_model` (`nlgcp_atmospheric_model`:
  models, observations, combinations, satellite_geometry, ionosphere,
  troposphere, spatial, interpolation, validation, metrics, provenance,
  pipeline, reporting) reusing Phase 5 admission/geometry and Phase 4 QC
  fingerprints without duplication; documented observation model in
  `docs/phase6-atmospheric-spatial-model.md` (code/carrier equations,
  single/double differences, GPS L1/L2 geometry-free combination with
  IS-GPS-200 frequencies, Saastamoinen/Niell troposphere, symbols, units,
  IGS20 frame, GPST/UTC conventions, limitations, references).
- Fail-closed admission requires the Phase 5 experiment admission
  (ACCEPT-only stations), verified IGS20 coordinates, and present RINEX
  files; RTKLIB `.pos` satellite fields declared unavailable with the
  reason recorded — satellite observables are extracted from RINEX 2.11
  observation files with exact line-consumption parsing (blank lines
  inside satellite blocks are structural; regression-tested).
- Deterministic observable discovery (per-station codes/constellations/
  satellites/epochs, common codes, GPS L1/L2 compatibility) and the
  common-epoch/common-satellite engine with per-epoch statistics (no
  interpolation across missing observations).
- GPS broadcast-geometry layer (RINEX 3 merged BRDC, IS-GPS-200 Kepler,
  recorded nav hash, fail-closed non-GPS/missing records) and the
  standard-atmosphere tropospheric a priori chain (Berg/Saastamoinen/
  Niell, labelled not measured meteorology).
- Arc-detrended geometry-free SD proxies with stride-aware gap handling
  (gaps open new arcs, never rejoin), LLI-change segmentation (static
  PHRI L2 LLI=4 converter annotation documented with full-cycle
  evidence), and 0.5 m GF-jump protection; datum-anchored spatial
  records (datum self-differences identically zero); target-fit
  reference sets exclude the target (no leakage).
- Interpolation candidates zero/nearest/IDW/planar with method minimums
  (no kriging: 3 references cannot support it) and extrapolation flags;
  identical-sample LOOCV over all 4 rotations with bias/MAE/RMSE/std/
  correlation/coverage; pilot RMS-vs-distance decorrelation labelled
  representative-only.
- CLI `scripts/run_atmospheric_model.py` (`inspect`, `plan`, `derive`,
  `fit`, `validate`, `summarize`) with dry-run support and
  machine-readable output; fingerprint-gated resumability; tables
  (baseline matrix, LOOCV summary, decorrelation), figures
  (LOOCV RMSE, decorrelation, common-satellite availability), and
  cross-experiment summary CSVs.
- 76 synthetic-only Phase 6 tests (parsing incl. blank-line alignment,
  common selection, GF reference values, arc rules, geometry, tropo,
  interpolation, LOOCV, provenance, pipeline admission, reporting);
  `pyproject.toml` registers the new package, tests, and script.
- Real pilot `atm-2024d026-phri-target` (stride 6, 180 s): derive
  COMPLETE (480 common epochs; median 16 common sats, 9 GPS L1/L2;
  100% usable; pair-SD RMS 4.18 m over ±25 m; tropo 20848 terms),
  fit COMPLETE (21656 predictions, 21095 fitted), validate COMPLETE
  (17768 identical samples; zero RMSE 2.984 m beats IDW 3.546,
  nearest 4.004, planar 15.300; decorrelation slope 0.59 mm/km,
  corr 0.48, pilot-only). Nearest-reference non-improvement and the
  zero-control win are reported, not hidden. Evidence in
  `research/atmospheric_spatial_model/PILOT_EVIDENCE.md`; outputs under
  `${NLGCP_DATA_ROOT}/processed/atmospheric-model/` (outside Git).
- Six implementation defects found by the real pilot and fixed with
  regression tests (parser alignment, stride-aware arcs, gap/LLI rules,
  fit leakage, datum anchoring, identical-sample ranking); buggy-run
  products deleted and regenerated under new fingerprints.

## Completed (Phase 5)

- Offline network RTK package added under `research/network_rtk`
  (`nlgcp_network_rtk`: models, admission, geometry, overlap, baselines,
  residuals, metrics, runner, summarize, io) reusing Phase 3 RTKLIB/solution
  infrastructure and Phase 4 QC outputs without duplication.
- Fail-closed admission requires Phase 4 `network_rtk` ACCEPT (diagnostic
  runs explicitly labelled); records station, DOY, paths, QC profile/status,
  reject/block reasons, hashes, Phase 4 fingerprints, metadata provenance,
  equipment, sampling interval, and time coverage.
- Network minimum documented and enforced: 3 admitted reference stations
  (triangle/polygon floor for later Phase 6 modelling); geometry adequacy
  assessed separately.
- Deterministic geometry (baseline matrix, centroid, ref-to-rover distances,
  nearest/farthest/mean, extent, triangle area) from verified coordinates only.
- Common-epoch overlap from actual first/last epochs (no whole-day assumption).
- Per-baseline RTKLIB execution (`rnx2rtkp v2.4.2-p13`, recorded SHA) labelled
  as network INPUT/baseline solutions; residual dataset with unavailable
  satellite fields documented as null; aggregate metrics labelled NOT VRS.
- CLI `scripts/run_network_rtk.py` (`discover`, `plan`, `validate`, `run`,
  `summarize`) with dry-run support and machine-readable output.
- Fingerprint-gated resumability; bounded (≤8) parallel workers with
  order-deterministic outputs; unexpected failures isolated from
  REJECT/BLOCKED science states.
- 44 synthetic-only Phase 5 tests (admission, geometry, overlap, metrics,
  runner, determinism, reproducibility); `pyproject.toml` registers the new
  package, tests, and script for Ruff/mypy/pytest.
- Real-data discovery: only DOY 026 admits ≥3 `network_rtk` sessions
  (ABFC/EKAK/MGBO/PHRI); all other 2024 days BLOCKED with reasons.
- Real pilot `net-2024d026-phri-rover` executed: 3/3 baselines COMPLETE,
  100% availability, 8640 epochs (ABFC→PHRI FLOAT-only 1.093/1.664 m
  reproducing Phase 3; EKAK→PHRI FLOAT-only 0.968/1.130 m reproducing the
  control; MGBO→PHRI 1029 km with 2 isolated FIX epochs, effectively
  FLOAT-only 1.802/2.598 m). Nearest single reference outperforms the
  network-input mean: no improvement claimed. Evidence summary in
  `research/network_rtk/PILOT_EVIDENCE.md`; full outputs under
  `${NLGCP_DATA_ROOT}/processed/network-rtk/` (outside Git).

## Completed

- Repository governance, documentation index, data policy, VS Code, CI, security, and handoff foundations established.
- FastAPI, Go, mixed C/C++, and Next.js foundations created and verified.
- PostgreSQL/PostGIS, NATS JetStream, Redis, API, and web services are running and healthy under Docker Compose.
- PostgreSQL/PostGIS health verified from the NLGCP Compose service.
- NATS JetStream health verified.
- Redis health verification corrected to target the NLGCP Compose service rather than the host Redis instance.
- API and frontend runtime health verified.
- Host port defaults aligned to avoid conflicts with existing system PostgreSQL and Redis services:
  - PostgreSQL: 15432
  - Redis: 16379
- `make health` passes for PostgreSQL/PostGIS, NATS/JetStream, Redis, API, Frontend, RTKLIB, and PRIDE PPP-AR.
- `make check` passes Ruff, mypy, pytest, Go formatting/vet/tests, CMake/CTest, ESLint, TypeScript, and Next.js production build.
- RTKLIB provenance resolved to the official RTKLIB repository, tag `v2.4.2-p13`, commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`; installed `rnx2rtkp` matches the source-tree build by SHA-256.
- PRIDE PPP-AR 3.2.8 provenance resolved to the official PrideLab repository at commit `4907bfe5ba1e9d9faf90414fcf7a2bed5ad44695`.
- PRIDE core `src/` contains no tracked modifications.
- Installed PRIDE compiled binaries match the source-tree `bin/` binaries by SHA-256.
- Installed `pdp3` wrapper exactly matches `scripts/pdp3.sh`.
- PRIDE runtime table updates were identified and hashed separately for reproducibility.
- Phase 3 single-base RTK research package added under `research/single_base_rtk`.
- Phase 3 pipeline prepares external experiment directories under `${NLGCP_DATA_ROOT}/processed/single-base/<experiment-id>/`.
- Phase 3 scientific execution gate fails closed until verified Phase 2 inputs are available.
- RTKLIB provenance capture and binary SHA-256 matching are implemented before real execution.
- Synthetic parser/metric/gate tests are labelled and cannot support scientific results.
- `make check` passes after the Phase 3 scaffold additions.
- Phase 3 scientific correctness hardening completed:
  - input file existence/type and checksum verification fail closed;
  - `${NLGCP_DATA_ROOT}` must be configured, existing, and a directory;
  - blocked experiments do not report scientific-looking baselines when coordinate/reference-frame gates are unresolved;
  - RTKLIB base ECEF coordinate is explicit via source-verified `rnx2rtkp -r` and `ant2-postype=xyz`/`ant2-pos*`;
  - `.pos` parser is header-aware, reports malformed rows, maps RTKLIB quality codes, and fixes age/ratio indexing;
  - TTFF, fix-rate, solution-availability, and RMSE metrics now use timestamped solution epochs and expected epoch counts;
  - zero-valid-epoch and structural parser failures do not mark experiments complete;
  - material-input fingerprints prevent accidental experiment-id overwrite with different inputs;
  - NLGCP commit and dirty working-tree status are recorded in experiment manifests.

- Input SHA-256s wired through the pipeline (observation per-station, navigation broadcast) and enforced from the conversion manifest via the scientific execution gate.
- Real Phase 3 scientific benchmark executed for DOY 2024/026 with ABFC (ABFC00NGA) as base on all three ≥400 km baselines using source-verified RTKLIB `rnx2rtkp v2.4.2-p13`:
  - PHRI — 470.870 km, 100% availability, 2880 epochs, 6 sats, FLOAT-only, horiz RMSE 1.093 m / 3D 1.664 m / vert 1.254 m.
  - EKAK — 487.636 km, 100% availability, 2880 epochs, 6 sats, FLOAT-only, horiz RMSE 1.255 m / 3D 2.247 m / vert 1.864 m.
  - MGBO — 689.687 km, 100% availability, 2880 epochs, 6 sats, FLOAT-only, horiz RMSE 1.377 m / 3D 1.646 m / vert 0.901 m.
  - All three baselines were FLOAT-only (fix_rate 0.0); long-baseline ambiguity resolution did not converge, so no fixed-ambiguity accuracy is claimed.
- Experiment manifests record recorded/observed SHA-256 matches for all inputs plus config/material fingerprints, execution status, NLGCP commit, and dirty-tree state.
- Analysis finalised: baseline metrics and per-baseline aggregates written to `processed/single-base/_phase3-summary/`.
- Deliverables generated under `processed/single-base/`: 14 figures, tables (CSV/JSON/Markdown), `validation/reports/phase3-validation-report.md`, and `validation/reports/phase3-thesis-evidence.md`.
- `make check` Python portion green for the implementation: Ruff, mypy (30 source files, strict), pytest (46 passed), and the single-base test suite.

### Follow-on shorter-baseline control sprint (on `phase3/single-base-scaffold`)

- Verified-baseline matrix logic added to `src/nlgcp_single_base/control.py` (pure/testable): eligibility filtering by `scientifically_valid` + verified ECEF, unordered-pair matrix, shortest-available selection, distance ranking, `control_shortest_available`/`milestone_long_baseline` source tagging, faithful comparison-row assembly that never coerces an unattained FIX into a TTFF value.
- Only 4 of 8 stations are scientifically valid with verified IGS20/PRIDE coords (ABFC, EKAK, MGBO, PHRI); BKFP invalid, UNEC/FUTY/ULAG no coordinate entry. Six eligible unordered pairs; shortest available = **EKAK-PHRI 105.553 km**.
- Ran the control experiment EKAK->PHRI (105.553 km) on DOY 2024/026 with the identical RTKLIB `rnx2rtkp v2.4.2-p13` configuration: `execution_status=complete`, gates open, rc=0 (29.6 s), 2880/2880 epochs, 100% availability, **FLOAT-only (fix_rate 0.0, TTFF not achieved)**, horiz RMSE 0.968 m, vert RMSE 0.584 m, 3D RMSE 1.130 m.
- Control shows materially better accuracy than the 470-690 km baselines (horiz 0.968 vs 1.09-1.38 m; vert 0.584 vs 0.90-1.86 m) while confirming FLOAT-only persists even at the shortest verified baseline: the FLOAT-only outcome is a property of the single-base broadcast-ephemeris configuration across the verified range, not an artefact of the very-long baselines.
- Multi-day extension is a **hard limitation**: only DOY 026 has converted sessions + broadcast nav in the real-data enclave; no other day was converted (documented, not substituted).
- Comparative deliverables regenerated from stored manifests under `processed/single-base/`: `tables/{baseline-matrix,baseline-comparison,rmse-comparison,fix-float-comparison,blocked-experiments}.*`, `_phase3-summary/followon-comparison.json`, and figures `fig{3,4,5,6,7,8}*` plus `sb-2024d026-ekak-phri-static-{status-timeline,enu-residuals}.png`.
- `validation/reports/phase3-validation-report.md` extended with **Addendum A — Shorter-Baseline Control Experiment**; original milestone sections 1-25 unchanged.
- Added `tests/test_control.py` (10 tests) covering matrix/eligibility/ranking/tagging/FLOAT-preservation; `make check` Python portion green: Ruff (all checks passed), mypy (32 source files, strict), pytest (50 passed).

## In Progress

- Final branch hygiene complete; full `make check` passed. Do not begin
  Phase 11 (live RTCM correction generation, MSM encoding, or rover service).

## Phase 5 Integration Record (2026-09-07)

- Merged latest `main` (Phase 4 closure `345646d`) into
  `phase5/offline-network-rtk` (merge `9c47203`; Phase 5 commit `8976de3`
  retained unamended): Phase 4 closure code, README, and closure evidence
  preserved; Phase 5 implementation, pilot definition, and pilot evidence
  preserved; status docs reconciled.
- Merged `phase5/offline-network-rtk` into `main` with `git merge --no-ff`
  (merge `9a2d870`); post-merge `make check` green on `main`.
- Final authoritative state: Phase 4 engineering COMPLETE, Phase 4 2024
  validation COMPLETE, Phase 4 scientific thresholds PROVISIONAL;
  Phase 5 engineering COMPLETE, Phase 5 real-data pilot COMPLETE,
  Phase 5 scientific scope representative DOY 026 only (no general NRTK
  improvement proven or claimed).

## Phase 4 Validation Closure (2026-09-07)

- Full 2024 canonical QC run executed against `${NLGCP_DATA_ROOT}` (`/home/excellence/nlgcp-data`): 1290 canonical observation sessions, 8 stations, 3 profiles, 3870 profile results, 0 unexpected processing failures.
- Archive: ACCEPT 694, WARN 596, REJECT 0, BLOCKED 0. Single-base RTK: ACCEPT 4, WARN 0, REJECT 341, BLOCKED 945. Network RTK: ACCEPT 4, WARN 0, REJECT 341, BLOCKED 945.
- Navigation coverage: 7 navigation-covered sessions; 1283 navigation-blocked RTK sessions. RTK BLOCKED denotes missing required external evidence/dependency (strongly associated with limited navigation/product coverage), not software failure. RTK REJECT denotes observed-data QC failure, not missing navigation.
- RTK-profile dataset: 371 partial/severely truncated sessions, 263 major-gap sessions, 1 excluded exact duplicate (EKAK DOY 200), 4 explicit aliases resolved (BIKE->BKFP, YLAD->FUTY, LGLA->ULAG, ENEN->UNEC).
- Only DOY 026 provides a four-station ACCEPT-only network overlap (ABFC00NGA, EKAK00NGA, MGBO00NGA, PHRI00NGA).
- External product inventory: `external-products/brdc/2024/BRDC00IGS_R_20240260000_01D_MN.rnx.gz` (IGS merged broadcast navigation via BKG archive) with recorded acquisition provenance and SHA-256 `a64183872be90e6052bd2d8e6aed43b59b897abd81a5636a36911c24c1aa7b2b`.
- Fixed the validation-report Known Limitations inconsistency: the report generator (`research/gnss_qc/src/nlgcp_gnss_qc/aggregate.py`) now derives the provenance sentence deterministically from the catalogued product inventory instead of hard-coding that provenance is unrecorded. Added 5 aggregation tests (provenance present/missing, no fabrication, empty inventory, determinism); QC suite passes (43 tests).
- Regenerated all three profile summaries; canonical report at `/home/excellence/nlgcp-data/validation/reports/phase4-gnss-qc-validation-report.md` with per-profile tables (9 CSVs) and figures (4 SVGs) under `/home/excellence/nlgcp-data/processed/qc/profiles/<profile>/{tables,figures}`.
- Phase 4 engineering milestone: COMPLETE. Phase 4 real 2024 QC run: COMPLETE. Phase 4 profile calibration status: PROVISIONAL (thresholds version 1.0; calibration against reviewed Nigerian field evidence is a documented follow-on validation requirement, not claimed here).

## Phase 5 Integration Record (2026-09-07)

- Merged latest `main` (Phase 4 closure `345646d`) into
  `phase5/offline-network-rtk`: Phase 4 closure code (`aggregate.py`
  provenance fix, 5 aggregation tests), README, and closure evidence rows
  preserved; Phase 5 implementation, pilot definition, and pilot evidence
  preserved; status docs reconciled to carry both lines.

## Not Started

- Fixed-ambiguity single-base processing (requires a shorter baseline rover or denser station geometry; the 105 km control remains FLOAT-only, confirming the reference-geometry constraint on this dataset).
- Phase 9 and later phases; live RTCM/NTRIP delivery remains out of scope. Phase 8 engineering is COMPLETE; integration-validation is active.

## Blocked

None for the current Phase 3 baseline. Deriving a fixed-ambiguity (RTK-fixed) result on these ≥400 km baselines is limited by network geometry and not attempted here; that is a documented follow-on, not a defect in this baseline. Multi-day extension is a hard limitation: only DOY 026 has converted sessions + broadcast nav in the real-data enclave.

## Known Issues

- Native Next.js SWC terminates with `Bus error` on this host; the verified production build currently uses the Next.js WASM compiler workaround.
- ESLint 9 is required by the current Next.js lint plugin chain but npm reports that major as unsupported; npm audit previously reported zero known vulnerabilities.
- PRIDE runtime tables may update independently of the pinned application source and therefore must be recorded with experiment provenance.
- `tools/rtklib/README.md` had stale unresolved-provenance wording after Phase 1 closure; it has been updated to match recorded evidence.
- `make setup` initially hit an npm registry timeout fetching `ajv`; retrying `npm --prefix apps/web install` succeeded with zero vulnerabilities.
- `apps/web/tsconfig.tsbuildinfo` is generated by TypeScript/Next verification and was restored after checks.

## Decisions Made

- Bootstrap remains in the existing `NLGCP` directory.
- GNSS tools remain external to the repository but must have pinned provenance recorded.
- Raw scientific GNSS data will remain outside Git and immutable.
- Phase completion remains evidence-based; compilation alone is not scientific validation.
- Phase 3 may create dry-run artefacts with unavailable data, but may not run or claim metrics from real experiments until the Phase 2 gate is open.

## Next Action

Obtain authorized precise-product access and derive observation-epoch
verified coordinates for additional station-days; then rerun the frozen
single-base, network, and Phase 6 pipelines. Keep Phase 7/8 policy
unchanged and do not begin Phase 11 in this sprint.

## Consolidation Record (2026-09-07)

- Aborted a stale in-progress merge of historical `phase3/single-base-scaffold` (`4ab8d26`) into `main`; verified byte-identical Phase 3 preservation in the Phase 4 line (`git diff 4ab8d26 26c7d25` empty for `research/single_base_rtk/`, `scripts/run_single_base_rtk.py`, `validation/`, `pyproject.toml`; only Phase 2 additions + doc headers differ).
- Merged only `phase4/gnss-qc-station-health` into `main` with `git merge --no-ff` (zero conflicts): `main` now contains Phase 1 + Phase 2 + Phase 3 + Phase 4 code on one authoritative line.
- Historical `phase3/single-base-scaffold` retained as reference; `phase4/gnss-qc-station-health` retained as merge source. Old worktrees `~/NLGCP-phase3`, `~/NLGCP-phase4` pending removal approval.
- Phase 4 milestone commits on the merged line: `fdf7ab6` (QC + station-health engine) and `b18b814` (parallel/resumable dataset QC).
- `main` `.venv` synced via declared deps only (`.venv/bin/python -m pip install -e '.[dev]'`); `pyproject.toml` already declared `numpy`/`matplotlib`, no new packages added to silence errors.

## Last Verified State

Scientific expansion closure: navigation inventory 220/220 ACCEPTED with
SHA-256 and RINEX-level validation; coverage/catalog regenerated; six
DOY-026 single-base runs complete (17,280 solution epochs, 2 isolated FIX
epochs); one DOY-026 network experiment with four EXTRAPOLATION folds; Phase
6 ZERO remains the aggregate winner (3.076 m vs IDW 3.352 m, nearest 3.757 m,
planar 14.373 m on 15,948 identical samples). Final report is under
`${NLGCP_DATA_ROOT}/validation/scientific-expansion-2024/reports/`.
Phase 7–10 conclusions remain unchanged. Phase 11 NOT STARTED.

## Last Updated

2026-12-01 (CP-01 customer portal frontend foundation; Operations and scientific state unchanged from the 2026-09-10 scientific expansion closure)
