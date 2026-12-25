# Final Deployment Readiness Sprint Report — D02–D14 (2026-12-24)

**Stop state:** deployment authorisation checkpoint reached. No deployment,
no containers started, no archive extracted, no infrastructure changes.
`OPERATIONAL_APPROVED = FORBIDDEN`; application deployment **NOT AUTHORISED**.

Classification key (sprint): PASS · PASS WITH ACCEPTED LIMITATIONS ·
CONDITIONAL · BLOCKED · NOT YET EXECUTABLE. Register PASS* maps to
PASS WITH ACCEPTED LIMITATIONS.

## 1. Executive summary

All currently executable pre-deployment verification was performed locally
(static configuration tests, dummy-env Compose render, preflight/token test
suites, script inspection, packaged-artefact reconciliation). No gate status
changed: every previously PASS gate remains PASS (with its documented
limitations), and the five CONDITIONAL gates (D06, D08, D09, D10, D13) each
have a precise, evidence-based reason and a prepared execution procedure.
Deployment readiness **cannot yet be recommended as authorised** — the
remaining CONDITIONAL items are deployment-host/post-deployment checks that
require separate explicit deployment approval by design.

## 2. Starting gate position (reconciled, HEAD `4c43f7a`)

| Gate | Start | Sprint result | Basis |
|---|---|---|---|
| D01 | PASS — TRANSFERRED AND AZURE-VERIFIED | unchanged | Archive transferred + verified 2026-12-24 (see gate addendum) |
| D02 | PASS* | PASS WITH ACCEPTED LIMITATIONS | Phase 5E/5C scan evidence + owner acceptance (Phase 6 record) |
| D03 | PASS | PASS | SSH verified from current source IP 2026-12-24; prior NSG review (no complete re-audit claimed) |
| D04 | PASS | PASS | Fresh render + static tests this sprint |
| D05 | PASS | PASS | Azure three-mode evidence 2026-12-24; regression 20 passed this sprint |
| D06 | CONDITIONAL | CONDITIONAL (NOT YET EXECUTABLE live drill) | Isolated drill PASS (Phase 3); deployed-stack drill needs running stack |
| D07 | PASS | PASS | Token-separation suites pass (env note below); secrets never printed |
| D08 | CONDITIONAL | CONDITIONAL (NOT YET EXECUTABLE) | Host rebuild/digest reconciliation needs deployment-host network + approval |
| D09 | CONDITIONAL | CONDITIONAL (NOT YET EXECUTABLE) | Restart/persistence needs deployed stack |
| D10 | CONDITIONAL | CONDITIONAL (NOT YET EXECUTABLE) | External port check + effective-NSG audit are post-deployment checks |
| D11 | PASS | PASS (rerun prepared) | 17/17 live on final images (Phase 5E); tunnel rerun post-deployment |
| D12 | PASS* | PASS WITH ACCEPTED LIMITATIONS | 1..2880 bound enforced; short-run scope only; full-day benchmark outstanding |
| D13 | CONDITIONAL | CONDITIONAL (NOT YET EXECUTABLE) | Log review needs deployed services (AUD-07 accepted residual) |
| D14 | PASS* | PASS WITH ACCEPTED LIMITATIONS | Owner acceptance, private-staging scope only |

## 3. D02–D14 results

### D02 — PASS WITH ACCEPTED LIMITATIONS
Evidence reconciled: Phase 5E rescans (Trivy Web **0** / Ingestor **0** / API 0C;
Grype Web **0** / Ingestor **0** / API perl-base Critical×2 no-fix; pip-audit
clean; Gitleaks 2 prose FPs, no secrets). API residuals R1–R9 (21 no-fix HIGH
pkgs + perl-base) **accepted by the project owner 2026-12-24** for the
tunnel-only private deployment (`PHASE_6_RISK_ACCEPTANCE_AND_SCOPE_RECORD.md`),
accept-and-monitor at next base refresh, no representation of fixes.
Limitations: scan evidence is image/time-bound (2026-12-24 DBs); D08 host
rebuild must record fresh digests. Scope: private staging only.

### D03 — PASS
SSH verified repeatedly from the authorised source, most recently during the
D01 transfer (2026-12-24T20:07Z, `nlgcp-research-vm`). Current approved source
`105.127.17.94/32` (owner-approved NSG source update after network change;
`SSH-CONNECTION-PASS` recorded). Prior NSG review confirmed SSH TCP/22-only
with no other inbound Allow rules reported. **Not claimed:** a complete
effective-NSG re-audit for the new source — that remains part of D10
post-deployment verification. No NSG changes made this sprint.

### D04 — PASS (fresh verification this sprint)
- Static suites PASS: `tests/container/test_deployment_compose.py` +
  `test_deploy_nginx_routes.py` (part of 39-pass run below).
- Dummy-env render PASS: `docker compose -f infrastructure/deployment/compose.deploy.yml --env-file <dummy> config --quiet`; rendered JSON shows **only NGINX publishes**, bound **`127.0.0.1:8080`** (`${BIND_ADDRESS:-127.0.0.1}:${NGINX_PORT:-8080}`); api/web/postgres/redis/nats/ingestor unpublished; all 7 services `restart: unless-stopped`.
- NGINX binary absent on this host, so no fresh `nginx -t` this sprint;
  prior `nginx -t` PASS (plain + TLS variant, Phase 3/AUD-01 sprint) and the
  static route tests stand as evidence. Dummy env values were render-only
  (/tmp, deleted after use); no real `.env` read.

### D05 — PASS (unchanged)
Three modes + deploy integration + UID/GID 65532 writable verification all
Azure-evidenced 2026-12-24 (gate addendum). Regression this sprint:
`test_data_root_preflight.py` 20 passed. Packaged copies in the D01 staging
tree carry the same modes (verified during D01 generation). No contradictory
evidence; PASS preserved.

### D06 — CONDITIONAL (live drill NOT YET EXECUTABLE)
Scripts inspected line-by-line this sprint:
- `backup.sh`: pg_dump (logical) + `processed/ manifests/ validation/` tar;
  timestamped dir; `SHA256SUMS` generated **and verified** after writing;
  destination inside data root **refused**; `.env.deploy` never backed up
  (metadata records `secrets_included=false`); immutable raw archive excluded
  by design (authoritative copy on lab host).
- `restore.sh`: gated by `NLGCP_RESTORE_CONFIRM=RESTORE`; verifies checksums →
  archive safety (rejects absolute/`..` members) → data-root preflight →
  pg restore → data extract. Never touches raw archive.
- Evidence: isolated drill PASS in Phase 3 (disposable pg1→backup→pg2+fresh
  root, rows + hashes identical). Outstanding: deployed-stack drill.
- Prepared procedure (post-deployment, scratch only): `backup.sh <scratch-backup-root> .env.deploy` → `sha256sum -c` → restore with
  `NLGCP_RESTORE_PG_CONTAINER=<disposable>` + scratch `NLGCP_DATA_ROOT` →
  compare row counts + file SHA-256. Never against live root/DB.
- `bash -n` syntax PASS for backup/restore/deploy/rollback this sprint.
  No drill executed (would require a running stack); nothing overwritten.

### D07 — PASS
Boundaries re-verified: web receives plaintext read token only; API receives
PBKDF2 hash only; control token via `X-NLGCP-Control-Token` with strict
no-fallback precedence; proxy distinctness enforcement pre-upstream
(Phase 5E/AUD-01/02 evidence). This sprint: `test_sprint_s2_tokens.py`
**6 passed** with detached data root. Environment note: with the local repo
`.env` configuring a real data root, 2 state-detail assertions observe the
attached runtime (400/409 app-layer responses instead of detached-state
409 details) — authentication outcomes (401s, gate precedence, both-token
acceptance reaching app validation) are unaffected in both environments.
This is a local-test-environment sensitivity, not a credential-boundary
failure; no code changed. No secret values printed in any sprint output.

### D08 — CONDITIONAL (NOT YET EXECUTABLE this sprint)
Reconciled inputs: packaged Dockerfiles are exactly HEAD (`apps/web` runtime
Node 22 `83d923b3…`, build Node 20 `fb4cd12c…`; API python `df5f432e…` ×4
stages; ingestor `golang:1.26-alpine@4d2cf55d…` + `alpine:3.22@49340b34…`).
Prior host builds/images: API `be4d5b46…`, Web `5936b758…`, Ingestor
`72e60cf9…` (Phase 5C/5D/5E reports; SBOM artefacts were under `/tmp` and are
hash-recorded in those reports, not re-issued here).
Outstanding exactly: on the deployment host network, rebuild/pull the three
images from the D01 package, record image IDs + RepoDigests, confirm base
digests match pins, re-scan or reconcile SBOMs, and confirm the
`apps/web/Dockerfile` apk-upgrade layer contents (time-dependent versions
recorded at rebuild). **Prepared commands (not executed — need owner approval):**
`docker build -f apps/api/Dockerfile -t nlgcp-api:d01 .` /
`-f apps/web/Dockerfile -t nlgcp-web:d01 .` /
`-f services/gnss-ingestor/Dockerfile -t nlgcp-ingestor:d01 .`, then
`docker images --digests` + `docker history` capture per image. No pull/build
performed this sprint; no containers started.

### D09 — CONDITIONAL (NOT YET EXECUTABLE)
Config evidence: `restart: unless-stopped` ×7 (fresh render this sprint);
persistence by bind mounts + named volumes by design. Prepared procedure
(post-deployment): record DB row counts + data-root file hashes → approved
`docker compose restart web api` → verify health, `/runtime/status`
preflight OK + managers ATTACHED, counts/hashes unchanged → optional VM
reboot only with separate approval.

### D10 — CONDITIONAL (NOT YET EXECUTABLE)
Config evidence (fresh render): only NGINX loopback publishes. Outstanding
by design: live effective-NSG review + external port check from an
unauthorised-source host (expect: TCP/22 from authorised source only;
8080/8000/3000/5432/6379/4222 unreachable externally). Prepared procedure
(post-deployment, read-only): portal/`az` effective-rules listing +
operator-host port probe; **no rule changes** without separate approval.
SSH success from the authorised IP is evidence for D03, not a substitute
for this audit.

### D11 — PASS (tunnel rerun prepared)
Existing evidence: live boundary matrix **17/17 on final images**
(Phase 5E: login, 307/401 denies, authenticated reads, byte-identical
downloads, POST state-validation 409/400). Prepared procedure
(post-deployment): establish SSH tunnel `ssh -L 8080:127.0.0.1:8080` →
rerun the same 17-check matrix → record any delta. No test executed against
a deployed stack this sprint (none is running).

### D12 — PASS WITH ACCEPTED LIMITATIONS
Owner decision 2026-12-24: restricted supervised short-run scope APPROVED;
API enforces `max_epochs` 1..2880 (bool/float/str rejected); validated scope
= short runs (60-epoch E2E shape). Full-day (2,880-epoch) benchmark remains
outstanding and is **not** claimed. Prepared procedure: execute the Phase 3
§8 benchmark on the VM data root under the 512 MB cap, record runtime/RSS/
epoch results, separate approval required before any limit increase.

### D13 — CONDITIONAL (NOT YET EXECUTABLE)
Existing evidence: structured API logging with `api_rejection` audit events
(observed this sprint in test logs); NGINX/web/db/ingestor logs exist by
design; AUD-07 (no login audit trail) is an accepted private-staging
residual (D14). Prepared procedure (post-deployment): collect per-service
logs for the first hour + restart window, scan for ERROR/Traceback/restart
loops and credential-shaped strings (values never printed), record findings
without secrets.

### D14 — PASS WITH ACCEPTED LIMITATIONS
Owner acceptance reconciled from two records: gate-register D14 decision
(SEC-06, AUD-04, AUD-06, AUD-07 — private staging only, findings stay open)
and Phase 6 record (API R1–R9, AUD-17 scope, SEC-01/02 tunnel-only). Scope
unchanged: controlled private research staging via SSH tunnel only. Not
production/operational approval; reassess before any exposure expansion.

## 4. Evidence reconciliation

Consistent across gate register, `CURRENT_WORK.md`, `PROJECT_STATUS.md`,
`EVIDENCE_INDEX.md` and source reports (Phase 3, 5C, 5D, 5E, Phase 6).
Historical evidence was not altered; the only new evidence generated this
sprint is the fresh local verification in §6. One environmental test
sensitivity was found and characterised (D07 note) — it does not change any
gate status. `/tmp` scan/SBOM artefacts from earlier phases no longer exist
on this host (tmp cleared); their hashes/results survive in the phase
reports and were reconciled from those records, not re-fabricated.

## 5. Work completed this sprint

- Full D02–D14 evidence reconciliation against repository records
- D06 backup/restore script inspection; scratch-target drill procedure prepared
- D08 digest/provenance reconciliation + prepared host rebuild commands
- D09/D10/D11/D12/D13 post-deployment procedures prepared with acceptance criteria
- Fresh local verification (§6)
- Documentation: this report + gate/CURRENT_WORK/PROJECT_STATUS/EVIDENCE updates

## 6. Tests and commands executed (local, authorised, no containers)

| Command | Result |
|---|---|
| `git rev-parse --short HEAD` / `git status --short` | `4c43f7a`; 11 modified + 1 untracked (unchanged throughout) |
| `bash -n` on backup/restore/deploy/rollback scripts | PASS |
| `pytest tests/container/test_deployment_compose.py tests/container/test_deploy_nginx_routes.py apps/api/tests/test_data_root_preflight.py apps/api/tests/test_sprint_s2_tokens.py -q` | 39 passed, 2 failed (see D07 note — local `.env` attached-state artefact) |
| `NLGCP_DATA_ROOT=/tmp/nlgcp-sprint-no-data-root pytest apps/api/tests/test_sprint_s2_tokens.py -q` | **6 passed** (confirms artefact cause) |
| `docker compose -f infrastructure/deployment/compose.deploy.yml --env-file <dummy-in-/tmp> config --quiet` + JSON port inspection | PASS — only `127.0.0.1:8080` published; 7× `unless-stopped` |
| Packaged-artefact reads (D01 `src/` Dockerfiles/preflight) | Node 22 runtime + pins confirmed |
| NOT executed | deploy.sh, extraction, docker build/pull/up, port scans, Azure changes, secret reads |

## 7. Remaining blockers

1. **D06** — deployed-stack backup/restore drill (post-deployment).
2. **D08** — deployment-host image rebuild + digest reconciliation (needs approval).
3. **D09** — restart/persistence spot-check (post-deployment).
4. **D10** — external port check + effective-NSG audit (post-deployment).
5. **D13** — deployed-service log review (post-deployment; AUD-07 accepted residual).
6. **D12 (scope limit)** — full-day benchmark outstanding; short-run restriction remains.

## 8. Deployment prerequisites (exact, in order)

1. Owner sign-off of this sprint report + explicit deployment authorisation
   (separate instruction; "continue" is not sufficient).
2. D08 host-side image rebuild/digest recording (approved commands §3-D08).
3. Preflight on VM (already PASS at D05; re-run `deploy.sh` path will
   re-execute `--two-identity` fail-closed before startup).
4. Controlled startup via `deploy.sh` (loopback NGINX only), then:
   D11 tunnel matrix → D09 restart check → D10 port/NSG audit → D13 log
   review → D06 live backup/drill (scratch targets) → D12 benchmark if scoped.

## 9. Post-deployment execution plan

Execute §8 steps 3–4 in order, recording per-gate evidence in the register;
any failure stops the sequence (no repair-through-change without approval).
Rollback path: runbook §15 (`down` without `-v`, data preserved).

## 10. Final recommendation

**CONDITIONAL — NOT YET READY TO AUTHORISE DEPLOYMENT.** All pre-deployment
work that can be executed without deployment authorisation is complete and
evidenced; no new blockers were discovered. The five remaining CONDITIONAL
gates are inherently deployment-dependent. Recommend: owner reviews this
report (and the D01 package evidence), completes D08 host rebuild approval,
then issues explicit deployment authorisation if satisfied. This sprint
itself authorises nothing further.

**Checkpoint reached — STOP.** Deployment NOT AUTHORISED.
`OPERATIONAL_APPROVED = FORBIDDEN`.

---

## Addendum (2026-12-25): D08 closure + final readiness decision

D08 host rebuild was subsequently executed and **fresh scans closed the gate**:
pinned scanners restored checksum-verified; Trivy/Grype/Syft run by full image
ID on the VM (owner-approved scan-on-VM) — Web/Ingestor 0 findings, API exactly
the accepted no-fix R1–R9 set, no new Critical/High, SBOMs ×6. **D08 → PASS.**
Final consolidated decision in
`research/sprint-2026/NLGCP_FINAL_DEPLOYMENT_READINESS_REPORT.md`:
**READY FOR OWNER AUTHORISATION** (no pre-deployment blocker remains;
D06/D09/D10/D13 are post-deployment validations sequenced there, incl. the
explicit deployment authorisation request). Deployment still NOT AUTHORISED
until the owner explicitly approves it.
