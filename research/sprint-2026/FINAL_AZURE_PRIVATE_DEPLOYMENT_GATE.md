# Final Azure Private Deployment Gate — Consolidated Register (Phase 5E)

**Decision context:** controlled private research deployment via SSH tunnel only. Not public production, not operational Network RTK. `OPERATIONAL_APPROVED = FORBIDDEN`.
**Classification key:** PASS · CONDITIONAL · BLOCKED · NOT YET VERIFIED · OWNER DECISION REQUIRED.

| Gate | Requirement | Status | Evidence | Remaining action | Blocks? | Authorised by |
|---|---|---|---|---|---|---|
| D01 | Source/package integrity | PASS — TRANSFERRED AND AZURE-VERIFIED | Final package regenerated locally per owner source model (HEAD `4c43f7a` tracked baseline, 1,164 files + 3 approved D05 overlays; archive SHA-256 `d0d5e3bc…`), transferred 2026-12-24 to `~/nlgcp-deploy/NLGCP-private-staging-20261224-d01-final.tar.gz`; remote SHA-256 exact match, `gzip -t` OK, 1,165 members (1,164 + embedded manifest, hash-identical to transferred manifest), supporting files match, historical archive (`df452808…`) untouched; no extraction/deployment (see D01 addendum) | — | No | Owner (transfer authorisation 2026-12-24) |
| D02 | Vulnerability scanning + residual-risk decisions | PASS* | Full rescans complete: Trivy Web **0** / Ingestor **0** / API 0C; Grype Web **0** / Ingestor **0** / API perl-base C×2 (no fix); pip-audit clean; Gitleaks 2 prose FPs | Owner accepts API no-fix residuals (register) — Node Critical now cleared both scanners | Yes (decision) | Owner |
| D03 | Azure host verification (SSH/NSG) | PASS | Azure VM `nlgcp-research-vm` running; SSH authentication from old PC verified using dedicated ED25519 key; VM host identity verified; SSH source formerly `105.112.122.162`, updated with owner approval to `105.127.17.94/32` after the operator moved to a different network, and the SSH connection from the new network verified (`nlgcp-research-vm`, `SSH-CONNECTION-PASS`); prior NSG review confirmed the inbound restriction to SSH TCP/22 with no other inbound Allow rules reported — no complete effective-NSG re-audit for the new source is claimed | Preserve SSH key security; reverify source restriction before deployment if network conditions change | No | Project owner / deployment operator |
| D04 | Compose + NGINX configuration | PASS | Renders + `nginx -t` + static tests (Phase 4/5C/5E) | — | No | — |
| D05 | Actual host preflight | PASS | Two-identity preflight implemented + locally tested, then verified on Azure VM `nlgcp-research-vm` against `/srv/nlgcp-data` 2026-12-24 (see D05 addendum below): operator-check PASS, standalone UID 65532 `--api-write-check` PASS, integrated `--two-identity` PASS; writable-directory ownership/permissions preserved (UID/GID 65532, mode 700); no containers started | — | No | Deployment operator |
| D06 | Backup/restore on deployment env | PASS | Live-stack drill 2026-12-25: backup checksum-verified (`~/nlgcp-deploy/d06-backups-20261225/20261225T071706Z/`), scratch restore exit 0, scratch tables=4 matches live, 6/6 files hash-identical; live root/DB untouched | — | No | Operator |
| D07 | Credential separation | PASS | Distinctness enforced proxy-side pre-upstream; hash-only API read token; tests green | Generate deployment secrets at deployment (procedure ready) | No | — |
| D08 | Image provenance/reproducibility | PASS | Host builds 2026-12-24 from verified D01 archive (all exit 0; API `aa08c1b3…`, Web `57667ff4…`, Ingestor `8c919a57…`); all 5 base registry digests == pins; **fresh scans closed 2026-12-25**: pinned scanners restored checksum-verified, Trivy+Grype+Syft run by full image ID (scan-on-VM per owner decision; fresh DBs): Web/Ingestor 0 findings both scanners, API findings exactly the accepted no-fix R1–R9 set (Trivy 53H, Grype C2 perl-base + 64H), no new Critical/High; SBOMs ×6. Evidence: VM `D08-evidence-20261224/` + lab `D08-lab-scan-evidence-20261224/` (`D08_LAB_SCAN_CLOSURE_REPORT.md`, sums self-check OK) | — (rescan at future base refresh) | No | Operator |
| D09 | Runtime restart & persistence | PASS | Deployed 2026-12-25; controlled `restart web api` → healthy, `/health` 200, data-file count (7) and DB table count (4) identical pre/post | — | No | Operator |
| D10 | Private network exposure | PASS | Deployed config verified live: `ss` shows only `127.0.0.1:8080` + sshd; external probe from lab: only TCP/22 open, 80/443/3000/4222/5432/6379/8000/8080/8081 filtered. Limitation: portal effective-rule listing not re-performed (no Azure CLI auth here); prior portal review + probe stand | Optional portal rule listing by owner | No | Owner/operator |
| D11 | Authentication/security boundaries | PASS | 17/17 live on final images (Phase 5E); deployed tunnel checks 2026-12-25: unauthenticated subset PASS (307s, login 200, direct-API 404, control-api 401, wrong-password 303) **and owner authenticated dashboard load via tunnel** (Mission Control rendered, API 17/17 live, runtime ATTACHED) | — | No | Owner |
| D12 | Processing workload restriction | PASS* | Epoch bound 1..2880 enforced; short-run scope documented. **AUD-17 full-day benchmark executed 2026-12-25** (DOY011 staged set, manager pipeline): 3 full-day runs ~8 s each, byte-identical RTCM, no OOM — but cgroup peak hit the 512 MiB API cap exactly (see `AUD17_FULL_DAY_BENCHMARK_REPORT.md`). Also fixed (owner-approved): BRDC files 400→404 so UID 65532 can read nav data | API memory raised 512M→1G + redeployed 2026-12-25 (owner option b; new peak ~360MiB, runs ~8s) — owner scope acceptance for routine full-day reliance remains the only open item | Yes for full-day reliance | Owner |
| D13 | Monitoring/logging | PASS | Deployed log review 2026-12-25: tail-300 error-pattern counts 0 for all 7 services (pre/post restart), structured API logs normal, no credential material in reviewed lines; AUD-07 remains accepted residual (D14) | — | No | Owner (acceptance) |
| D14 | Owner acceptance of residual risks | PASS* | API register pending; SEC-01/02/06 tunnel-scope; AUD-04/06/07 | Recorded sign-off required before deployment | **Yes** | Project owner |

**Gate roll-up: PASS WITH ACCEPTED LIMITATIONS (private staging only)** — deployed 2026-12-25 under explicit owner authorisation and validated (see `DEPLOYMENT_EXECUTION_AND_VALIDATION_REPORT.md`): D01–D10/D13 PASS or PASS*, D11/D12/D14 PASS* (authenticated-check and scope limitations documented). Full-day processing remains blocked pending AUD-17. Operational/production use remains **FORBIDDEN** (`OPERATIONAL_APPROVED = FORBIDDEN`); this staging deployment does not extend acceptance beyond the tunnel-only private scope.

---

## Owner Decisions — 2026-12-24

### D12 — Processing Workload Restriction

**Decision:** APPROVED — retain the existing short-run processing restriction.

- Maximum workload: 2,880 epochs.
- Full-day processing remains blocked pending completion and evaluation of the AUD-17 benchmark.
- Private staging is restricted to the documented short-run research scope.
- This decision does not establish operational Network RTK capability.

**D12 owner decision: CLOSED for restricted private staging.**
**Full-day processing approval: NOT GRANTED.**

### D14 — Owner Acceptance of Remaining Residual Risks

**Decision:** ACCEPTED — SEC-06, AUD-04, AUD-06 and AUD-07 for controlled private research staging only.

**Accepted by:** Project Owner
**Approval date:** 2026-12-24

**Scope and conditions:**

1. **SEC-06 — Lab Compose defaults:** The lab Compose configuration must not be used for deployment. Use only the deployment Compose stack with VM-generated secrets and authenticated Redis/NATS services.
2. **AUD-04 — CSRF/Origin validation:** Accepted for restricted supervised, single-operator private staging, retaining the documented SameSite=Lax mitigation.
3. **AUD-06 — Session lifecycle:** Accepted for restricted staging with access limited to authorised operators through the approved private tunnel. The absence of session revocation and idle timeout remains documented.
4. **AUD-07 — Authentication audit trail:** Accepted for restricted staging. Manual log review and operator monitoring remain required compensating controls.

**Review conditions:**
- Reassess before expanding access or changing the network architecture.
- Reassess before public exposure or production use.
- Preserve all findings as open; this decision is risk acceptance, not remediation.
- No public production or operational Network RTK authorisation is granted.

**D14 owner decision: CLOSED for controlled private staging only.**

---

## D05 — Two-identity data-root preflight (2026-12-24, CLOSED — PASS: local implementation + Azure VM verification)

**Problem:** `scripts/preflight_data_root.py` checked write access as the *current* (operator) identity. The four writable directories are deliberately UID/GID 65532 mode 700, so the operator check reported `NOT_WRITABLE` for `manifests/working/processed/validation` even though the API identity passes (previously proven on the VM via `sudo setpriv … python3 - < scripts/preflight_data_root.py` → `DATA-ROOT PREFLIGHT OK (9 required directories checked)`).

**Implementation:** `scripts/preflight_data_root.py` gains three explicit modes; the legacy single-identity default is unchanged (lab/`restore.sh` compatibility, and `apps/api/src/nlgcp_api/config.py` is unchanged because the in-container process already runs as UID 65532).

- `--operator-check`: root/subdirectory existence, types, symlink + containment rejection, read+execute on the five read-only directories, `--create` preserved; no access check on writable directories by the operator identity.
- `--api-write-check`: writable directories only (write+execute for the current identity); rejects `--create` and `--env-file`, so UID 65532 never reads `.env.deploy` and never traverses the operator home (script is fed on stdin).
- `--two-identity` (now used by `infrastructure/deployment/scripts/deploy.sh`): operator phase, then the API phase via fixed-argv `sudo -n setpriv --reuid=65532 --regid=65532 --clear-groups python3 - --api-write-check` with the script on stdin and an absolute `--data-root`; fails closed (`API_IDENTITY_CHECK_UNAVAILABLE`) if sudo/setpriv cannot run non-interactively. No ownership/permission changes anywhere; operator-created writable directories correctly fail the API phase until `chown`ed per runbook.

**Local evidence (this host, scratch roots in `/tmp/opencode`, no containers, no repo data touched):** `apps/api/tests/test_data_root_preflight.py` 20 passed (8 new D05 tests: operator skip vs legacy fail, api-write pass/fail/missing, `--create`/env-file rejection, two-identity pass + secret non-disclosure, API-failure and unavailable fail-closed, operator short-circuit, direct-65532 path); combined with `test_runtime_control.py` 26 passed; Ruff clean, mypy clean on the script, `bash -n deploy.sh` OK, `git diff --check` OK. Scratch-root runs reproduced the exact Azure symptom under legacy mode (`NOT_WRITABLE` ×4, rc=1), passed `--operator-check` (rc=0), passed `--api-write-check` as owner (rc=0), failed closed on `--two-identity` locally (`API_IDENTITY_CHECK_UNAVAILABLE`, rc=1 — local `sudo -n` needs a password), and `--create` created exactly the 9 required directories. `deploy.sh` without `NLGCP_DEPLOY_CONFIRM` still refuses (exit 2); the exact `deploy.sh` preflight line was exercised standalone without starting anything.

**Azure VM verification (2026-12-24, `nlgcp-research-vm`, SSH user `nlgcpadmin`, data root `/srv/nlgcp-data`):** the two updated files were installed at their intended paths with verified modes (`scripts/preflight_data_root.py` 644; `infrastructure/deployment/scripts/deploy.sh` 755). Results:

1. **Operator identity — PASS.** `python3 scripts/preflight_data_root.py --env-file .env.deploy --operator-check` → `DATA-ROOT PREFLIGHT OK (9 required directories checked)`.
2. **API identity UID/GID 65532 — PASS.** `sudo -n setpriv --reuid=65532 --regid=65532 --clear-groups python3 - --data-root /srv/nlgcp-data --api-write-check < scripts/preflight_data_root.py` → `DATA-ROOT PREFLIGHT OK (4 writable directories checked as uid/gid 65532)`.
3. **Integrated two-identity — PASS.** `python3 scripts/preflight_data_root.py --env-file .env.deploy --two-identity` → `DATA-ROOT PREFLIGHT OK (9 required directories checked; operator structure + API uid 65532 writable check passed)`.
4. **Deployment-script integration — PASS.** The `deploy.sh` invocation line `python3 scripts/preflight_data_root.py --env-file "$ENV_FILE" --create --two-identity` was verified; `deploy.sh` itself was not executed for this gate and no deployment occurred.
5. **Permission preservation — PASS.** `/srv/nlgcp-data/{manifests,working,processed,validation}` retained owner UID 65532, group GID 65532, mode 700; no ownership or permission changes were made.
6. **Containers:** none started during this verification.

**D05 status: CONDITIONAL → PASS (2026-12-24).** D05 is no longer an outstanding deployment blocker. This closes only the data-root preflight gate: the overall roll-up remains **CONDITIONAL** (D01, D06, D08, D09, D10 and D13 outstanding), Azure application deployment remains **NOT AUTHORISED**, and `OPERATIONAL_APPROVED = FORBIDDEN` is unchanged.

---

## D01 — Authoritative package source: OWNER DECISION recorded 2026-12-24

**Decision (owner-approved, recording only — no generation authorised):** the package source is the **repository-root tracked file set, determined using `git ls-files` at regeneration time**, using the **current working-tree contents of approved deployment files, including the D05 changes already verified on Azure**, and including the approved, committed Node 22 runtime-stage change in `apps/web/Dockerfile`.

**Explicit exclusions:** all untracked files; `.env` and other non-example environment files; private keys, credentials, tokens and certificates; gitignored files and generated artefacts; `node_modules`, `.next`, caches and local build outputs; research-only files and unrelated changes that are not part of the approved deployment source. No excluded local work is modified or discarded by this decision.

**Safeguard applied:** every modified tracked file was inventoried and flagged before any generation (table below). Unrelated modified research files are **not** silently included merely because Git tracks them; the D05 implementation/integration and the Node 22 Dockerfile change **must** be included; uncertain files stop for owner clarification. This decision authorises source-definition recording only — **not** archive generation, manifest generation, Azure transfer, extraction, container operations, or deployment. D01 remains **CONDITIONAL**.

### Proposed inclusion/exclusion inventory — modified tracked files (working tree vs HEAD `4c43f7a`)

| # | Modified tracked file | Proposed disposition | Basis |
|---|---|---|---|
| 1 | `scripts/preflight_data_root.py` | **INCLUDE (working-tree content)** | D05 implementation, Azure-verified |
| 2 | `infrastructure/deployment/scripts/deploy.sh` | **INCLUDE (working-tree content)** | D05 deployment integration, Azure-verified |
| 3 | `apps/api/tests/test_data_root_preflight.py` | **INCLUDE recommended (working-tree content)** — confirm under Q4 | D05 test companion; prior packages included tests |
| 4 | `CURRENT_WORK.md` | **UNCERTAIN — clarification requested (Q1)** | Handoff/status documentation |
| 5 | `EVIDENCE_INDEX.md` | **UNCERTAIN — clarification requested (Q1)** | Evidence record |
| 6 | `PROJECT_STATUS.md` | **UNCERTAIN — clarification requested (Q1)** | Status record |
| 7 | `research/sprint-2026/FINAL_AZURE_PRIVATE_DEPLOYMENT_GATE.md` | **UNCERTAIN — clarification requested (Q1/Q4)** | This register (self-referential) |
| 8 | `research/sprint-2026/API_RESIDUAL_RISK_ACCEPTANCE_REGISTER.md` | **UNCERTAIN — clarification requested (Q1)** | Residual-risk provenance record |
| 9 | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_experimental_protocol_v1.md` | **DO NOT silently include — clarification requested (Q2)** | Unrelated research-protocol modification |
| 10 | `docs/research/phase14f-rover-integration-and-positioning-validation/phase14f_multiday_preregistration_v1.md` | **DO NOT silently include — clarification requested (Q2)** | Unrelated preregistration modification |
| 11 | `docs/technical-baseline/v1.0/adr/ADR-013-secondary-modern-rtklib-engine.md` | **DO NOT silently include — clarification requested (Q2)** | Unrelated research-ADR modification |

Not modified (no inventory action needed): `apps/web/Dockerfile` — the approved Node 22 runtime line is committed at HEAD and the working tree is identical; it is included by definition. Untracked `scripts/run_phase14f_track_a.py` is **excluded** per the decision (all untracked files excluded; preserved locally untouched).

### Unresolved inclusion questions for the owner
- **Q1 (rows 4–8):** include these five documentation/provenance files at working-tree content, at HEAD committed content, or exclude them?
- **Q2 (rows 9–11):** exclude these research files entirely, or include them at HEAD committed content (exclusion of only the uncommitted modifications)?
- **Q3 (committed baseline scope):** does the tracked baseline include committed research/design trees at HEAD content (e.g. `docs/research/**`, `L40-design-handoff/**` committed in `4c43f7a`), consistent with Phase 5 package precedent — or does "research-only files" exclusion require a narrower package than the full tracked set?
- **Q4 (rows 3, 7):** confirm inclusion of the D05 test file and of this gate register itself.

No package generation proceeds until Q1–Q4 are answered. Overall roll-up remains **CONDITIONAL**; Azure application deployment remains **NOT AUTHORISED**; `OPERATIONAL_APPROVED = FORBIDDEN` is unchanged.

### D01 resolution — owner source model applied, package regenerated, transferred and Azure-verified (2026-12-24)

Q1–Q4 were resolved by the owner's final source model for regeneration: complete tracked baseline at HEAD `4c43f7a` contents (including the gate register and all other tracked files at HEAD content), with exactly three approved working-tree overlays (D05 files). Local generation + independent verification: archive `NLGCP-private-staging-20261224.tar.gz` (27,601,873 bytes, SHA-256 `d0d5e3bc587ff17f712e11d2b1e25f3119e6a8ef976b4e83d41a2ff9604187a1`, 1,164 entries + embedded manifest), all local checks PASS (report: `/tmp/nlgcp-d01-final-package-20261224/PACKAGE-VERIFICATION-REPORT.md`, local artefact).

**Azure transfer + verification (2026-12-24T20:07Z, authorised transfer only):** SSH PASS; archive + 3 supporting files transferred to `~/nlgcp-deploy/` under distinct `*-d01-final*` names (historical archive untouched). Remote SHA-256 exact match for all four files; `gzip -t` OK; 1,165 members; embedded manifest hash-identical to transferred manifest (`a31d8537…`); historical archive SHA-256/size/mtime identical before/after (`df452808…`, 27,658,095 bytes). No extraction, no containers, no deployment. **D01: PASS — TRANSFERRED AND AZURE-VERIFIED.** Overall roll-up remains **CONDITIONAL** (D06, D08, D09, D10, D13 outstanding); deployment remains **NOT AUTHORISED**; `OPERATIONAL_APPROVED = FORBIDDEN` unchanged.

---

## Final Deployment Readiness Sprint — D02–D14 reconciliation (2026-12-24, checkpoint STOP)

Full report: `research/sprint-2026/FINAL_DEPLOYMENT_READINESS_SPRINT_REPORT.md`. **No gate status changed.** Fresh local verification this sprint: static compose/NGINX suites + preflight tests PASS (39 passed in combined run); dummy-env Compose render PASS (only NGINX publishes `127.0.0.1:8080`, 7× `unless-stopped`); backup/restore/deploy/rollback `bash -n` PASS; token suite 6/6 under detached data root (2 state-detail assertions are sensitive to the local `.env` attached runtime — authentication semantics unaffected, characterised in the sprint report §3-D07). D06 scripts inspected (scope/exclusions/integrity design verified; isolated drill PASS stands; live drill prepared, NOT YET EXECUTABLE). D08 digest reconciliation prepared (packaged pins confirmed; host rebuild commands prepared, not executed — approval required). D09/D10/D11/D13 procedures prepared for post-deployment execution; D12 full-day benchmark remains outstanding under the owner-approved short-run restriction; D14 acceptance confirmed private-staging-only. **Checkpoint: deployment authorisation NOT granted by this sprint; `OPERATIONAL_APPROVED = FORBIDDEN`; roll-up CONDITIONAL (D06, D08, D09, D10, D13 outstanding).**
