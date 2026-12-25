# NLGCP Final Deployment Readiness Report (2026-12-25)

**Recommendation: READY FOR OWNER AUTHORISATION** — this report is a
readiness decision package only. It does **not** authorise deployment.
`OPERATIONAL_APPROVED = FORBIDDEN` remains unchanged.

## Decision answers (Phase M)

1. **D01 package authoritative/verified?** Yes — HEAD `4c43f7a` baseline +
   3 D05 overlays; archive `d0d5e3bc…` generated, independently verified
   locally (A–H PASS) and on Azure (hash/gzip/1,165 members/embedded manifest).
2. **Three Azure images verified?** Yes — built on VM from the D01 extraction
   (exit 0 ×3): API `aa08c1b3…`, Web `57667ff4…`, Ingestor `8c919a57…`.
3. **Base digests verified?** Yes — registry imagetools digest == D01 pin for
   all 5 unique bases + build-log resolution.
4. **Fresh security scans?** Yes — Trivy/Grype run 2026-12-25 by full image ID
   (fresh DBs recorded in closure report).
5. **Fresh SBOMs?** Yes — Syft CycloneDX+SPDX ×3 (API 2833/119, Web 380/159,
   Ingestor 101/19 components/packages).
6. **New Critical/High?** None. API findings are exactly the owner-accepted
   R1–R9 set (all no-fix); Web/Ingestor zero in both scanners.
7. **Risks explicitly accepted?** Yes — D02 residuals + D14 acceptance,
   private-staging scope only, findings remain open.
8. **Deployment configuration verified?** Yes — fresh dummy-env render:
   only NGINX publishes `127.0.0.1:8080`; 7× `unless-stopped`; static
   compose/NGINX suites PASS.
9. **Data-root preflight ready?** Yes — D05 PASS on Azure (operator +
   UID 65532 + integrated two-identity; `deploy.sh` wired `--two-identity`).
10. **Private network boundary established?** Config yes; live effective-NSG
    audit + external port check are post-deployment D10 validations
    (SSH-only restriction + loopback publish are the design; no widening).
11. **Backup/rollback prepared?** Yes — AUD-16 scripts inspected this sprint
    (checksum-verified backups, scratch-only restore design, raw excluded);
    isolated drill PASS; deployed-stack drill is D06 post-deployment.
12. **Post-deployment tests ready?** Yes — D09/D10/D11/D13 procedures prepared
    in the sprint report with acceptance criteria; D11 matrix is 17/17-proven.
13. **Unresolved pre-deployment blocker?** **None identified.** Remaining
    CONDITIONAL gates (D06/D09/D10/D13) require a running stack by definition
    and are legitimate post-deployment validations under the guarded deploy.
14. **Exact remaining work before deployment?** Owner review of this report,
    then (only on explicit approval) the §N command sequence. Note: lab↔VM
    egress IPs have drifted twice in 24h — confirm current SSH source
    (`105.117.2.230/32` at last verification) immediately before deployment.

## Final gate matrix

| Gate | Status | Pre-deployment blocker? | Post-deployment validation? |
|---|---|---|---|
| D01 Package | PASS — TRANSFERRED AND AZURE-VERIFIED | No | — |
| D02 Security | PASS WITH ACCEPTED LIMITATIONS | No | Rescan at base refresh |
| D03 SSH/NSG | PASS | No (IP drift noted) | D10 audit completes picture |
| D04 Compose/NGINX | PASS | No | — |
| D05 Preflight | PASS | No | Re-executes fail-closed in deploy.sh |
| D06 Backup/restore | CONDITIONAL | **No** | Live-stack drill to scratch targets |
| D07 Credentials | PASS | No | Tunnel matrix spot-check in D11 |
| D08 Images/scans/SBOM | PASS | No | — |
| D09 Restart | CONDITIONAL | **No** | Restart + persistence spot-check |
| D10 Ports/NSG | CONDITIONAL | **No** | External port check + effective rules |
| D11 Auth tests | PASS | No | 17-check rerun via tunnel |
| D12 Workload | PASS WITH ACCEPTED LIMITATIONS | No (short-run scope) | Full-day benchmark separate |
| D13 Logging | CONDITIONAL | **No** | First-hour log review (AUD-07 accepted) |
| D14 Risk acceptance | PASS WITH ACCEPTED LIMITATIONS | No | Reassess on scope change |

## Pre-deployment blocker register
**None.** Every pre-deployment requirement that can be satisfied without
starting the application is satisfied and evidenced (D01–D05, D07, D08,
D11-prep, D12-scope, D14). CONDITIONAL items are post-deployment validations
whose execution *requires* the deployment they would otherwise block —
waiving them pre-deployment would be meaningless; they are sequenced
immediately after startup in §N with stop-on-failure.

## Post-deployment validation checklist (execute in order after §N approval)
1. Startup health: compose ps healthy, NGINX `/health`, API `/health`, runtime preflight OK/ATTACHED.
2. D11: 17-check tunnel matrix.
3. D09: controlled `restart web api`, persistence hash/count comparison.
4. D10: external port probe (expect only SSH from authorised source) + effective-NSG review.
5. D13: first-hour log review per service (no secret values in reports).
6. D06: live backup → checksum verify → scratch restore → row/file-hash compare.
Any failure: stop, preserve state, report — no repair-by-change without approval.

## N. Explicit deployment authorisation request (for owner approval — NOT executed)

**Target:** `nlgcp-research-vm` · **Environment:** private staging only ·
**Boundary:** NGINX loopback-only `127.0.0.1:8080`, SSH-tunnel access only,
no DNS/NSG/firewall changes, no public exposure, no operational/production use.

**Mechanism (only if you approve):**
```bash
NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING \
bash infrastructure/deployment/scripts/deploy.sh .env.deploy
```
Effects: fail-closed two-identity preflight → compose config validation →
build/start the 7 private-staging services (only NGINX published, loopback)
→ `ps` listing. Permitted follow-ups under that approval: the health/
connectivity checks and D11/D09/D10/D13/D06 validations above, preserving
data root/DB, stopping and reporting on unexpected behaviour.
Rollback: runbook §15 (`docker compose down` without `-v`; data preserved).
**Separate approvals still required:** VM reboot, NSG/firewall/DNS changes,
public exposure, destructive data operations, full-day benchmark/limit
changes, operational/production use.

## Execution notes (this sprint)
- Scanners restored pinned (trivy 0.77.0/grype 0.124.0/syft 1.58.0/gitleaks
  8.30.1), publisher-checksum-verified; lab GitHub egress stalls, so downloads
  ran on the VM and binaries scanned on the VM (owner-approved deviation);
  outputs hash-transferred to `D08-lab-scan-evidence-20261224/`.
- Disk: 13G free was sufficient; **nothing deleted** (Docker reclaimable
  18.8G + build cache 8.8G identified only, left intact).
- D07 note: token suite is environment-sensitive to the local `.env`
  attached runtime (2 state-detail assertions); 6/6 detached-env PASS;
  authentication semantics verified in both — recorded, not hidden.

## Safety verification
No application containers started (Azure or lab; VM `ps` unchanged — only
pre-existing exited hello-world); no Compose/deploy/rollback executed; no
extraction beyond the authorised isolated D08 staging dir; no Azure/NSG/DNS/
permission changes; no secrets read or disclosed; no images/archives/evidence
deleted; no Git staging/commits/destructive ops. Git working tree contains
only the pre-existing modifications plus authorised documentation/evidence
updates from this sprint series.
