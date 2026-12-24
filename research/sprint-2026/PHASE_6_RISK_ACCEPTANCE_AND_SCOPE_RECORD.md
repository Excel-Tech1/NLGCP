# Phase 6 Stage 1 — Owner Risk Acceptance & Workload Scope Record

**Status: OWNER-AUTHORISED (2026-12-24).** The project owner explicitly instructed on 2026-12-24: "Stage 1: go ahead. I have started the VM." That instruction is recorded here as the approval evidence for the three decisions below. No handwritten or digital signature was provided or is claimed. Source register: `API_RESIDUAL_RISK_ACCEPTANCE_REGISTER.md` (Phase 5E, bannered PENDING OWNER ACCEPTANCE — this record is the owner's disposition of that register).

## Owner decisions recorded 2026-12-24

1. **API residual risks R1–R9 (21 no-fix HIGH packages + perl-base Criticals): ACCEPTED** for the controlled private research deployment, subject to the register's reachability/exposure assessments and mitigations, monitoring and reassessment at the next base-image refresh, no representation that the vulnerabilities are fixed, and no extension to newly discovered findings.
2. **AUD-17 workload scope: RESTRICTED SUPERVISED RESEARCH PROCESSING ONLY, APPROVED.** Epoch bound retained; only supervised short-duration runs within the validated scope permitted; full-day processing remains unvalidated and excluded; no limit increases without a representative benchmark and separate approval.
3. **SEC-01/SEC-02 network exposure: tunnel-only mitigation ACCEPTED** for the initial private research deployment — no public application/database/Redis/NATS/NTRIP exposure; access only via the approved private tunnel and authorised SSH source; reassess before expanding collaborator access or changing the network architecture. Bounded initial acceptance, **not** permanent closure of SEC-01/SEC-02.

## 1. API residual risks presented for acceptance

| # | Package(s) | Scanner evidence | Fix available? | Runtime reachability (verified) | Compensating controls | Proposed disposition |
|---|---|---|---|---|---|---|
| R1 | `perl-base` 5.40.1-6+deb13u1 | Grype CRITICAL CVE-2026-151128/151129; Trivy HIGH CVE-2026-9538 | **No** | Interpreter present in image; no app execution path invokes perl; no attacker-controlled exec surface | Unpublished port, read/control token gates, uid 65532, read-only rootfs, tunnel-only | Accept-and-monitor at each base refresh |
| R2 | util-linux family (bsdutils, libblkid1, libmount1, libsmartcols1, libuuid1, liblastlog2-2, login, mount, util-linux) 2.41.5 | Trivy HIGH ×4 CVEs each | **No** | Libraries present; `mount`/`lsblk` binaries absent from slim image (verified) | As R1 | Accept-and-monitor (group) |
| R3 | `libc6`/`libc-bin` 2.41-12+deb13u6 | HIGH CVE-2026-146838 | No (prior CVE already fixed by 5C refresh) | Ubiquitous libc | As R1; most-patched component class | Accept-and-monitor |
| R4 | `dpkg` 1.22.22 | HIGH CVE-2026-91094 | No | Binary present; never invoked at runtime | As R1 | Accept-and-monitor |
| R5 | `libsqlite3-0` 3.46.1-7+deb13u2 | HIGH ×6 CVEs | No | **Not applicable to shipped config**: zero `sqlite3` imports in API source (verified); module present unused | As R1 + unused evidence | Accept-and-monitor (N/A) |
| R6 | `libsystemd0`/`libudev1` | HIGH CVE-2026-16742 | No | Base libs; no systemd interaction | As R1 | Accept-and-monitor |
| R7 | ncurses family (libncursesw6, libtinfo6, ncurses-base/bin) | HIGH CVE-2025-69720 | No | Terminal libs; no TTY interaction in service | As R1 | Accept-and-monitor |
| R8 | `libacl1` | HIGH CVE-2026-54369/54370 | No | ACL libs for coreutils only | As R1 | Accept-and-monitor |
| R9 | Medium/Low tail (79M/69L Trivy) | Various | Mixed | Same base-image class | As R1 | Accept as one residual entry |

Scanner disagreement (Grype Critical vs Trivy High on perl-base; differing CVE sets) is retained in the register and not suppressed. **No finding above has a published fix as of the 2026-12-24 databases** — acceptance is time-boxed by the review triggers in the register (next base refresh, any new Critical in these packages, or 90 days).

## 2. AUD-17 workload-scope decision presented

Recommended (Phase 5E position, unchanged): **RESTRICTED SUPERVISED RESEARCH PROCESSING ONLY** — retain the enforced API bound (`max_epochs` int 1..2880, `v1_router.py:1435`), validated scope = short supervised runs (60-epoch E2E shape), full-day processing under the 512 MB cap **not claimed** pending the benchmark procedure in the Phase 3 report §8. No silent limit increases.

## 3. Owner decisions (recorded 2026-12-24 from the owner's explicit instruction)

- [x] **R1–R9 accepted** for the controlled private research deployment within the tunnel-only model, with re-review at next API base refresh. (No representation that the vulnerabilities are fixed; no extension to newly discovered findings.)
- [ ] **R1–R9 rejected** — deployment halted until upstream fixes land / base refresh clears them. *(not selected)*
- [x] **AUD-17: Restricted scope confirmed** — RESTRICTED SUPERVISED RESEARCH PROCESSING ONLY; epoch bound retained; short supervised runs only; full-day processing unvalidated and excluded; no limit increases without benchmark + separate approval.
- [ ] **AUD-17: Benchmark required first** — no deployment until full-day evidence exists. *(not selected)*
- [x] **SEC-01/SEC-02 tunnel-scope risk acceptance: ACCEPTED** for the initial private research deployment — no public application/database/Redis/NATS/NTRIP exposure; access only via approved private tunnel + authorised SSH source; reassess before expanding collaborator access or changing network architecture. Bounded initial acceptance, not permanent closure of SEC-01/SEC-02.

**Evidence of authorisation:** owner's instruction dated 2026-12-24 ("Stage 1: go ahead. I have started the VM.") plus the accompanying continuation brief specifying the three decisions above. No handwritten or digital signature exists or is claimed. Phase 6 may proceed to Stage 2 host verification under these decisions; Stages 6+ (transfer/deployment) still require their own gates per the runbook.
