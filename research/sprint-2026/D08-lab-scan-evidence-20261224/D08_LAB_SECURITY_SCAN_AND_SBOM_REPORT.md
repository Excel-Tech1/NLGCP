# D08 Lab Security Scan and SBOM Evidence — BLOCKED (scanner tooling unavailable)

**Date:** 2026-12-24 · **Host:** `elora` (`/home/excellence/NLGCP`, HEAD `4c43f7a` working tree preserved)
**Recommendation: BLOCKED for scan execution; D08 gate remains CONDITIONAL.**
No scans were run, no images exported, nothing installed, no containers started.

## 1. Purpose and scope
Close the D08 condition (fresh Trivy/Grype/Syft evidence for the exact Azure-built
images) by exporting the Azure D08 images to the lab host and scanning them there.
Deployment is not authorised and was not performed.

## 2. Lab host identity (actual vs task-expected)
| Item | Task-expected | Actual (verified) |
|---|---|---|
| OS/kernel | Ubuntu 26.04.1 / 7.0.0-48 | Linux 7.0.0-28-generic x86_64 (Ubuntu 24.04-series kernel) |
| Docker | client/server 29.1.3 | 29.4.3 / 29.4.3 |
| Free disk | 116 GB recorded previously | **13 GB available (300G, 96% used)** |
| Repo | `/home/excel/Projects/NLGCP` | `/home/excellence/NLGCP` |
| Scanners | `/tmp/nlgcp-sec10/bin/` present | **absent — directory does not exist** |

## 3. Scanner availability — the blocker
`trivy`, `grype`, `syft`, `gitleaks`: absent from `/tmp/nlgcp-sec10/bin/`
(directory gone, `/tmp` cleared since the Phase 5 installs), absent from PATH,
`/usr/local/bin` and `/opt`, and no scanner Docker images in the local cache.
Per task §5/§4 (do not install/upgrade/replace scanners) and §15, all scan
phases stopped. Detail: `scanner-versions.txt`.

## 4. Azure source image identities (Phase B — verified)
D08 report SHA-256 `d4bf79ba…` and evidence-sums `4860c837…` verified on the VM
(`sha256sum -c` OK). Full IDs match the D08 report exactly:
API `aa08c1b3…` (387,008,980 B), Web `57667ff4…` (344,629,156 B),
Ingestor `8c919a57…` (32,245,260 B), all linux/amd64 with RepoDigests present.
Detail: `image-identity-verification.json`. No env values were inspected.

## 5–7. Export / transfer / load — NOT EXECUTED
No `docker save`, transfer, or `docker load` was performed: with no scanners
available, exporting ~770 MB of image archives (on a host with 13 GB free)
would produce unscannable artefacts and add disk pressure for no evidence gain.
Azure images and evidence remain untouched; this must be recorded plainly
rather than presented as completed transfer.

## 8–10. Trivy / Grype / Syft — NOT EXECUTED
No JSON/TXT scan outputs and no SBOMs exist from this task; none are claimed.
D02 reconciliation therefore cannot be refreshed from these image IDs here.
Standing D02 baseline remains the 2026-12-24 lab evidence (Trivy Web 0 /
Ingestor 0 / API 0C; Grype Web 0 / Ingestor 0 / API perl-base Critical×2
no-fix; pip-audit clean) with API residuals R1–R9 owner-accepted for
restricted private staging. New/resolved/changed classification against the
Azure-built IDs is **unable to compare** until scans run.

## 11. Reconciliation table (actual)

| Image | Scanner | Critical | High | Medium | Low | New findings | Accepted residuals |
|---|---|---:|---:|---:|---:|---|---|
| API | Trivy | — | — | — | — | NOT RUN | R1–R9 (prior evidence) |
| API | Grype | — | — | — | — | NOT RUN | R1–R9 (prior evidence) |
| Web | Trivy | — | — | — | — | NOT RUN | prior 0/0 |
| Web | Grype | — | — | — | — | NOT RUN | prior 0/0 |
| Ingestor | Trivy | — | — | — | — | NOT RUN | prior 0/0 |
| Ingestor | Grype | — | — | — | — | NOT RUN | prior 0/0 |

"—" = not executed (scanner unavailable). No counts invented.

## 12. Limitations and closure path
1. Owner authorises reinstalling the pinned scanner binaries
   (trivy 0.77.0 / grype 0.124.0 / syft 1.58.0) into an isolated directory
   (e.g. `/tmp/nlgcp-sec10/bin/`, as in Phase 5), **or** designates another
   authorised scanning host — installs were prohibited here.
2. Then: export (3 × `docker save`), hash-verified transfer, `docker load`,
   confirm full IDs `aa08c1b3…/57667ff4…/8c919a57…`, scan by ID, SBOMs,
   reconcile vs R1–R9. Disk: ensure ≥5 GB headroom first (currently 13 GB free).
3. Until then D08 stays **CONDITIONAL**; deployment remains NOT AUTHORISED.

## 13. Evidence checksums
`evidence-sha256sums.txt` in this directory (self-check run at generation;
its own SHA-256 is in the task final report).

## 14. Safety confirmation
No application/scanner containers started on Azure or lab host; no Compose
or deploy commands; no Azure changes; no secrets read; no source/Dockerfile
edits; no images deleted; no existing evidence overwritten (new directory);
no Git staging/commits (documentation edits only, per §16).
`OPERATIONAL_APPROVED = FORBIDDEN` unchanged.
