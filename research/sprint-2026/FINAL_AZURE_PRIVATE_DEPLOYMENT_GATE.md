# Final Azure Private Deployment Gate — Consolidated Register (Phase 5E)

**Decision context:** controlled private research deployment via SSH tunnel only. Not public production, not operational Network RTK. `OPERATIONAL_APPROVED = FORBIDDEN`.
**Classification key:** PASS · CONDITIONAL · BLOCKED · NOT YET VERIFIED · OWNER DECISION REQUIRED.

| Gate | Requirement | Status | Evidence | Remaining action | Blocks? | Authorised by |
|---|---|---|---|---|---|---|
| D01 | Source/package integrity | CONDITIONAL | Phase 5C package tarball `1c8577b3…` intact; tree since changed by one approved Dockerfile line — package must be regenerated from final tree at deployment prep (procedure in runbook) | Regenerate + manifest-verify package at deployment | Yes (until regenerated) | Owner (deployment approval) |
| D02 | Vulnerability scanning + residual-risk decisions | CONDITIONAL | Full rescans complete: Trivy Web **0** / Ingestor **0** / API 0C; Grype Web **0** / Ingestor **0** / API perl-base C×2 (no fix); pip-audit clean; Gitleaks 2 prose FPs | Owner accepts API no-fix residuals (register) — Node Critical now cleared both scanners | Yes (decision) | Owner |
| D03 | Azure host verification (SSH/NSG) | BLOCKED | Portal-supplied NSG shape correct; VM deallocated; SSH unverifiable from here | Owner starts VM; verify effective rules + SSH from approved source | **Yes** | Owner |
| D04 | Compose + NGINX configuration | PASS | Renders + `nginx -t` + static tests (Phase 4/5C/5E) | — | No | — |
| D05 | Actual host preflight | NOT YET VERIFIED | Mechanism proven locally (Phase 3 + live DEGRADED→OK) | Run `deploy.sh` preflight on VM data root | **Yes** | Deployment operator (post-approval) |
| D06 | Backup/restore on deployment env | CONDITIONAL | Isolated drill PASS (Phase 3); scripts verified | Drill against deployed stack at deployment | Yes (until drilled) | Operator |
| D07 | Credential separation | PASS | Distinctness enforced proxy-side pre-upstream; hash-only API read token; tests green | Generate deployment secrets at deployment (procedure ready) | No | — |
| D08 | Image provenance/reproducibility | CONDITIONAL | 3 images build; IDs recorded (API `be4d5b46…`, Web `5936b758…`, Ingestor `72e60cf9…`); pinned digests; apk-upgrade layers time-dependent (versions recorded in SBOMs) | Rebuild/verify digests on deployment host network | Yes (verify at deploy) | Operator |
| D09 | Runtime restart & persistence | CONDITIONAL | `unless-stopped` ×7 verified in config; bind-mount persistence by design | Host restart spot-check at deployment | Yes (until checked) | Operator |
| D10 | Private network exposure | CONDITIONAL | Config: only NGINX loopback publishes; live NSG unverified (VM deallocated) | External port check + NSG effective-rules review at deployment | **Yes** | Owner/operator |
| D11 | Authentication/security boundaries | PASS | 17/17 live on final images (Phase 5E re-run) | Re-run matrix through tunnel at deployment | No | — |
| D12 | Processing workload restriction | CONDITIONAL | Epoch bound 1..2880 enforced; short-run scope documented; AUD-17 benchmark outstanding | Benchmark or maintain restriction (owner choice) | Yes for full-day reliance | Owner |
| D13 | Monitoring/logging | CONDITIONAL | API/NGINX logs exist; login audit absent (AUD-07); log review at deployment | Log review step in runbook; AUD-07 remains accepted-residual candidate | No (documented) | Owner (acceptance) |
| D14 | Owner acceptance of residual risks | OWNER DECISION REQUIRED | API register pending; SEC-01/02/06 tunnel-scope; AUD-04/06/07 | Recorded sign-off required before deployment | **Yes** | Project owner |

**Gate roll-up: CONDITIONAL** — no item is silently passed; BLOCKED items (D03) and OWNER DECISION items (D02-residuals, D13, D12-benchmark) must clear before or during the separately authorised deployment operation. Azure deployment itself remains **NOT AUTHORISED** by this register.
