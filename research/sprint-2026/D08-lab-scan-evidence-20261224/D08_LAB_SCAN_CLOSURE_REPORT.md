# D08 Lab Security Scan Closure Report (2026-12-25)

Supersedes the blocked attempt recorded in `D08_LAB_SECURITY_SCAN_AND_SBOM_REPORT.md`
(preserved in this directory as historical evidence). Owner approved
scan-on-VM execution after lab↔VM transfer proved impractical
(egress drift + ~27 KB/s link); the same pinned, checksum-verified scanner
binaries scanned the exact Azure image IDs on the VM, and outputs were
hash-transferred to this lab evidence directory. No image was rebuilt,
retagged, exported, or started at any point in this closure.

## Scanner restoration (pinned, checksum-verified)
Downloaded on VM from official GitHub releases; SHA-256 verified against
publisher `checksums.txt` on the VM **and** (trivy) re-verified on lab;
extracted to `~/nlgcp-sec10-restore/bin` (VM) — lab GitHub-asset egress
stalls after ~79 KB, hence VM-mediated download. Lab copy of trivy 0.77.0
also restored/verified at `/tmp/nlgcp-sec10/bin/trivy` (session-local).

| Tool | Version | Binary SHA-256 |
|---|---|---|
| Trivy | 0.77.0 | `ced1c210b96d6c27142c6d08b2abcd5a818cc3248c9d98deb23e8f93ed39ac37` |
| Grype | 0.124.0 | `57c793f2f08a564bee4d7f89744a799e94018e66eb1d9c4d140b39419ddddcc0` |
| Syft | 1.58.0 | `13015b73402eaea5fb8eb3d681b8f7e687a1eb430d9a29e98cdb53c5d47affbc` |
| Gitleaks | 8.30.1 | `88f91962aa2f93ac6ab281d553b9e125f5197bbbce38f9f2437f7299c32e5509` |

Databases (fresh, recorded not assumed): Trivy DB UpdatedAt
2026-12-25T01:16:22Z / DownloadedAt 2026-12-25T06:58:44Z; Grype DB schema
v6.1.11 built 2026-12-24T06:22:58Z, status valid (auto-update checked).
Scan timestamps (UTC): Trivy 06:58–06:59Z, Grype 07:00–07:01Z, Syft 07:02–07:03Z (2026-12-25).

## Identity chain
Azure IDs re-verified exact (`image-identity-verification.json`):
API `aa08c1b3…`, Web `57667ff4…`, Ingestor `8c919a57…`. Scans ran **by full
image ID** (`trivy image sha256:…`, `grype sha256:…`, `syft sha256:…`) on the VM
against those local image objects — no tags-only ambiguity, no rebuild.
Outputs transferred by scp into this directory (sizes/hashes in
`evidence-sha256sums.txt`). Deviation from the prescribed lab-host scan
location was owner-approved (scan-on-VM); tools, images, and outputs are
identical in kind to the prescribed procedure except execution host.

## Results (see `d02-reconciliation.md` for classification)
- Web: Trivy 0 all severities · Grype 0 matches
- Ingestor: Trivy 0 · Grype 0
- API Trivy: 0 Critical / 53 High / 79 Medium / 69 Low / 22 Unknown — all 53 Highs have **no FixedVersion**, packages exactly the accepted R1–R9 set
- API Grype: 2 Critical / 64 High / 85 Medium / 14 Low / 55 Negligible — Criticals are perl-base CVE-2026-151128/151129 (`not-fixed`); all Highs have no fix versions
- SBOMs (Syft): API 2,833 CycloneDX components / 119 SPDX packages; Web 380 / 159; Ingestor 101 / 19

## D08 recommendation
**PASS** — exact-image identity, fresh Trivy+Grype+Syft evidence, DB/version
provenance, and complete D02 reconciliation are all present; the only
findings are the previously owner-accepted API residuals (no new Critical/High).
Safety: no containers started on VM or lab, no rebuilds/retags, no installs
beyond the authorised isolated pinned-tool restore, no deletions, no Git mutations.
