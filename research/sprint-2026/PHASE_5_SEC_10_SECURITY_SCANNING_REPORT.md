# Phase 5 SEC-10 — Deployment Package Security Scanning Assessment

**Date:** 2026-12-24 · **Task:** resolve Phase 5 gate item D02 (SEC-10 scanner evidence) against the exact prepared deployment package. **No fixes, installs, rebuilds, transfers, or deployments were performed.**

## 1. Executive Summary

**SEC-10 verdict: BLOCKED — required security scanning could not be completed.** None of the required scanners (Trivy, Gitleaks, Grype, pip-audit) is installed in this environment, installing tools is prohibited by this sprint's rules, `gh` is absent so CI evidence cannot be retrieved, and the npm audit endpoint is unreachable from here. Per the tasking rules, a missing scan is **not** a clean result, and no PASS is claimed. Supplementary manual evidence was gathered (package integrity verified 976/976; redacted manual secret-pattern scan with full triage; image file-content checks; lockfile inspection) — it found **no genuine deployment secrets** and one LOW-severity hardcoded-lab-credential observation in non-deployed research scripts, but it does not substitute for the required scanners. **D02 remains BLOCKED and the Phase 5 deployment remains STOPPED** pending an approved networked scanning environment.

## 2. Scope

Exact package at `/tmp/opencode/phase5-package/` (`nlgcp-phase5-package.tar.gz` + `src/` + `PACKAGE-MANIFEST.json`), i.e. the uncommitted Phase 1+3 working tree — not merely Git HEAD `870994b`. Images scanned-by-inventory: the exact locally built `nlgcp-api-aud02-check` (`d773b8f7…`), `nlgcp-web-aud02-check` (`9f99e215…`), `nlgcp-ingestor-aud02-check` (`4b4ed103…`) recorded in the Phase 5 gate report; all three verified present locally with matching IDs. Package SHA-256 verified equal to the expected `7e11528cef80ab009a3d5a1a52ec490002235a6c9280f259e49123b1d0de8d03`.

## 3. Tool Inventory

| Tool | Purpose | Version | Available | Scan status |
|---|---|---|---|---|
| Trivy | FS/config/image vulnerabilities | — | **No** (not installed; no local scanner image) | **BLOCKED — not run** |
| Gitleaks | Secret scanning | — | **No** | **BLOCKED — not run** (manual pattern scan instead, §4.4, explicitly not a substitute) |
| Grype | Independent vuln cross-check | — | **No** | **BLOCKED — not run** |
| pip-audit | Python dependency audit | — | **No** (`No module named pip_audit`) | **BLOCKED — not run** |
| npm audit (bundled) | Node dependency audit | npm bundled | binary present, endpoint unreachable | **BLOCKED — request failed** (§4.5) |
| Docker Scout | Image scanning | — | **No** (`unknown command`) | BLOCKED |
| GitHub CLI / CodeQL | CI evidence | — | **No `gh`**; CI push trigger is `main`-only and pushes are prohibited here | **BLOCKED** (no retrievable run for this uncommitted tree) |

No tools were installed (prohibited). An approved networked Linux environment (or CI run on a committed deployment revision) is required for Trivy/Gitleaks/pip-audit/Grype.

## 4. Scan Results

### 4.1 Package integrity (Stage A) — PASS
Tarball SHA-256 matches expected exactly. Manifest verification: **976/976 files present, 0 missing, 0 hash mismatches, 0 unexpected files**; manifest branch/HEAD fields match (`phase14/multignss-realtime-ntrip-validation` @ `870994b`). Sensitive-filename inventory: **no** `.pem`/key files, **no** non-example `.env` files; only three tracked `*.example` templates (placeholders). No discrepancy to investigate; package was not rebuilt or regenerated.

### 4.2 Trivy filesystem scan (C1) — BLOCKED
Not executed (tool unavailable). No CVE counts can be reported; none are claimed.

### 4.3 Trivy misconfiguration scan (C2) — BLOCKED as a tool scan
Manual configuration review from Phases 2–4 stands (no privileged containers, no host mounts beyond the data root, loopback-only publishing, digest-pinned bases, healthchecks present) but this is **not** a Trivy misconfiguration result and is not reported as one.

### 4.4 Secret scanning (Stage D) — Gitleaks BLOCKED; manual pattern scan performed
Manual regex scan (private-key blocks, AWS key IDs, hard-coded password/token assignments, credential-bearing URLs) over the package `src/` (lockfiles excluded), values never printed (hit list: file/line/category only, retained at `/tmp/nlgcp-sec10/manual-pattern-hits.txt`): **42 hits total** — 29 in test/example paths (including one private-key-pattern string in `research/research_archive/tests/test_research_archive.py:559`, a redaction-test fixture) and 13 on production paths, **all triaged as false positives** on redacted inspection: Compose `${VAR}` URL template (`compose.yml:61`), f-string URL builders interpolating runtime credentials (`realtime_streaming.py:489,663`), documentation placeholders (`realtime_streaming.py:431`, Phase 14E report doc), a Go test file misclassified by path (`ntrip_framing_test.go:157`), and a Go env-var-name constant (`config.go:16`, verified ALL-CAPS identifier, 20 chars). Four **genuine literal lab passwords** exist in non-deployed research scripts (`scripts/run_phase7_vrs_sprint.py:310,614`; `scripts/run_e2e_system_validation.py:1227,1245`; literal lengths 23/11/10/10) — see SEC10-F1. **No genuine deployment secret was detected by manual patterns.** This manual pass is explicitly *not* Gitleaks and cannot discharge Stage D.

### 4.5 Python / Node dependency audit (Stage E) — BLOCKED
`pip-audit` unavailable (module absent; installs prohibited) ⇒ Python audit **not run**. Lockfile inspection: `apps/api/requirements.lock` pins 21 packages with `==` (versions reproducible; no per-package hashes). Node: `package-lock.json` lockfileVersion 3 (571 packages); `npm audit --json` attempted against the package copy — **endpoint unreachable** (`audit request … failed`, exit 1) ⇒ Node audit **not run**; no counts claimed. Go: module is stdlib-only (no `requires`, no `go.sum` needed); `go vet`/`go test` pass (Phase 4 §14, code unchanged) — not a vulnerability scan.

### 4.6 Container images (C3) — BLOCKED (inventory checks only)
All three exact images present locally (IDs/sizes §2). No scanner available ⇒ no OS/app CVE data. Supplementary content check: `find` for `*.pem`/`.env*` inside each image returned **nothing** — no secret files are baked into any image (filenames only; no values involved).

### 4.7 Independent cross-check (Stage F) — BLOCKED
Grype unavailable; no overlap analysis possible.

## 5. Findings Register

| ID | Severity | Scanner/source | Affected | Evidence | Impact | Fix available | Remediation | Blocks deployment |
|---|---|---|---|---|---|---|---|---|
| SEC10-F1 | **LOW** | Manual pattern scan (Gitleaks unavailable) | `scripts/run_phase7_vrs_sprint.py:310,614`, `scripts/run_e2e_system_validation.py:1227,1245` | Literal lab passwords (lengths 23/11/10/10) in research scripts; scripts are copied into **no** deployment image (verified vs all three Dockerfiles) | A reused lab credential could authenticate to a loopback lab caster if ever pointed at a real one; no production secret involved | Yes (replace with env-generated ephemeral creds at next touch) | Replace literals with generated/ephemeral credentials; treat values as compromised lab-only secrets (never reuse in deployment) | **No** |
| SEC10-F2 | **CRITICAL (evidence)** | Tool inventory | Entire package/images | Trivy/Gitleaks/Grype/pip-audit absent; `gh` absent; npm audit endpoint unreachable; installs prohibited | D02 cannot be satisfied; vulnerability status of package+images is unknown | Yes (approved networked environment) | Run Trivy (fs+config+image), Gitleaks (package+history), pip-audit, Grype in CI/networked host; attach reports | **Yes (D02)** |
| SEC10-F3 | INFORMATIONAL | Manual pattern scan | 42 hits triaged (§4.4) | All production-path hits are templates/f-strings/placeholders/env-name constants; test/example hits are fixtures | None demonstrated | N/A | None; re-run under Gitleaks for completeness | No |
| SEC10-F4 | INFORMATIONAL | Image content check | All 3 images | No `.pem`/`.env*` files inside any image | None | N/A | None | No |
| SEC10-F5 | LOW | Lockfile inspection | `apps/api/requirements.lock` | 21 versions pinned, 0 hash pins | Supply-chain reproducibility slightly weaker than hash-pinned lock | Yes (`pip-compile --generate-hashes` at next lock refresh, separate approval) | Consider hash-pinned lock at next dependency change | No |

**Confirmed vulnerabilities (CVE-based): none established** — because no vulnerability scanner ran. **Scanner counts: CRITICAL 0 reported / HIGH 0 / MEDIUM 0 / LOW 0 confirmed-by-scanner** (all "not executed", not "clean"). Potential/unverified: everything a scanner would have covered (OS packages in 3 images, Python/Node transitive deps, IaC misconfigurations beyond manual review).

## 6. Deployment Impact

No finding impacts the supervisor session, token separation, API/NGINX boundaries, loopback bindings, or backup design (those were verified in Phases 1–4 and are untouched here). SEC10-F1 does not reach the deployed system (scripts are not in any image). The deployment impact is entirely evidentiary: **D02 remains BLOCKED**, so under the Phase 5 gate rules the deployment remains STOPPED until credible scanner evidence for this exact package exists and is reviewed. SEC-01/SEC-02 and other open findings are unaffected by this assessment (not re-litigated, not closed).

## 7. Unresolved Limitations

Trivy (fs = package, config, image ×3) — tool unavailable. Gitleaks (package contents + history) — tool unavailable; manual pattern scan is partial coverage only (regex classes enumerated in §4.4; entropy/allowlist/AI rules of a real scanner not replicated). pip-audit — unavailable; no offline DB provenance established. Grype — unavailable. npm audit — endpoint unreachable from this sandbox. GitHub Actions evidence — no `gh`, push prohibited, trigger is `main`-only, and the tree is uncommitted (CI would scan yesterday's HEAD, not this package). Docker Scout — absent. Net: **no CVE-grade evidence was obtained for the exact package or images.**

## 8. SEC-10 Verdict

**BLOCKED — Required security scanning could not be completed.**

## 9. Updated Phase 5 Gate Assessment (D02 only)

| ID | Previous | Updated | Basis |
|---|---|---|---|
| D02 | BLOCKED (Phase 5 gate report) | **BLOCKED (unchanged)** | This assessment: package integrity PASS and manual secret triage clean, but Trivy/Gitleaks/pip-audit/Grype all unavailable and npm audit unreachable — required scans did not run. D02 is therefore **not resolved**. |

All other D-items unchanged from the Phase 5 gate report (D01 PASS-local, D03–D06/D09/D13 NOT VERIFIED on Azure, D07/D08/D10/D11/D12 VERIFIED LOCALLY, D14 PARTIAL).

## 10. Recommended Next Actions

1. Execute the scans in an approved networked environment against this exact tarball/images: Trivy fs+config on the package, Trivy image scans on the three recorded image IDs (or rebuilds from the manifest), Gitleaks on package contents + history, pip-audit against `requirements.lock`, Grype cross-check; attach raw reports.
2. Triage any CRITICAL/HIGH findings before deployment authorisation; re-scan after any remediation.
3. Replace the four lab-password literals in research scripts with ephemeral generated credentials (next authorised touch; SEC10-F1).
4. Only then re-present the Phase 5 gate (D02) for authorisation. No deployment is authorised by this report.
