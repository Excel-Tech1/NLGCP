# D02 Reconciliation — D08 Fresh Scans (2026-12-25, scan-on-VM by full image ID)

Baseline: Phase 5C/5D/5E lab scans (2026-12-24 DBs) + owner acceptance R1–R9
(`PHASE_6_RISK_ACCEPTANCE_AND_SCOPE_RECORD.md`). Databases this run: Trivy DB
UpdatedAt 2026-12-25T01:16:22Z (downloaded 06:58:44Z); Grype DB v6.1.11 built
2026-12-24T06:22:58Z, valid. Scanner tools pinned (see closure report).

| Image | Scanner | Critical | High | Medium | Low | New findings | Accepted residuals |
|---|---|---:|---:|---:|---:|---|---|
| API | Trivy | 0 | 53 | 79 | 69 (+22 Unknown) | None — all 53 Highs no-fix, R1–R9 package set | R1–R9 (owner-accepted) |
| API | Grype | 2 | 64 | 85 | 14 (+55 Negligible) | None — Criticals = perl-base CVE-2026-151128/151129 not-fixed; all Highs no fix versions | R1–R9 (owner-accepted) |
| Web | Trivy | 0 | 0 | 0 | 0 | None | — |
| Web | Grype | 0 | 0 | 0 | 0 | None | — |
| Ingestor | Trivy | 0 | 0 | 0 | 0 | None | — |
| Ingestor | Grype | 0 | 0 | 0 | 0 | None | — |

Classification:
1. **Persistent accepted:** every API Critical/High — identical counts to the
   Phase 5C/5E baseline (Trivy 53H/79M/69L; Grype 2C/64H/85M/14L/55N) and to the
   accepted R1–R9 package sets; no fix versions exist for any of them.
2. **New findings:** none in any image/scanner.
3. **Resolved:** none claimed (Web/Ingestor were already 0 on 2026-12-24 lab
   scans of predecessor images; Node 22 runtime remains Grype/Trivy-clean).
4. **Package-version change:** rebuilt images carry build-time apk upgrades
   (recorded in D08 build report); scanner outcomes unchanged in counts.
5. **Severity change:** none observed.
6. **Scanner discrepancy:** retained as documented — Grype rates perl-base
   Critical×2 where Trivy rates the same packages High; Grype matches more
   Debian packages (64 vs 53 Highs). Neither suppressed nor downgraded.
7. **Unable to compare:** nothing material; DBs are current (see closure report).

No new Critical or High requires owner review beyond the existing R1–R9
acceptance, which is **not** expanded by this reconciliation.
