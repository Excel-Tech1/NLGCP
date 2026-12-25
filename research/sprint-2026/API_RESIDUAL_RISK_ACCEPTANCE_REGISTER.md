# API Residual-Risk Acceptance Register (Phase 5E Stage 2 — proposal for owner decision)

> **Status: PENDING OWNER ACCEPTANCE.** Nothing in this register has been
> accepted by the owner. Recommendations below are proposals only; the
> API remains unchanged and these residuals remain open until the owner
> explicitly signs this register (Phase 5E Stage 8 confirmation, 2026-12-24).

**Scope:** API image `be4d5b467afd` (unchanged by Phase 5D; Python 3.12-slim Debian 13.8 base, digest refreshed in Phase 5C). Evidence: Trivy `trivy5c-api.json` (0 Critical / 53 High / 79 Medium / 69 Low / 19 Unknown) and Grype `grype5c-api.json` (2 Critical / 64 High / 85 Medium / 14 Low / 55 Negligible), databases current 2026-12-24. **This register proposes acceptance; it does not enact it.** Acceptance owner: project owner. Review trigger: next API base refresh, any new Critical in these packages, or 90 days — whichever first.

**Common compensating controls (all findings):** API container publishes no host port (reachable only via NGINX→web proxy or container network); every v1 route requires read token (GET+POST) and control POSTs additionally require the distinct control token behind the supervisor session; runtime user uid 65532; read-only rootfs in deploy compose; no shell/exec/upload endpoints exist (processing inputs are server-side dataset allowlists; subprocesses are fixed-argv RTKLIB/CRX2RNX/`uncompress` invocations with server-constructed paths); tunnel-only network exposure. Reachability below distinguishes *library/binary presence* (verified in-image) from *application reachability* (verified by code inspection). Presence is never claimed harmless merely for lacking an HTTP route.

| # | Package (version) | CVE(s) | Scanner sev | Fix? | In image? | Runtime reachability | Compensating controls | Recommended decision |
|---|---|---|---|---|---|---|---|---|
| 1 | `perl-base` 5.40.1-6+deb13u1 | CVE-2026-151128, CVE-2026-151129 (Grype Critical); CVE-2026-9538 (Trivy High) | Grype CRITICAL / Trivy HIGH | **None published** | Yes — `/usr/bin/perl` present (verified) | Interpreter is executable by container user **if** code execution is obtained by other means; no app code path invokes perl; no attacker-controlled execution surface identified | No exec endpoints; fixed-argv subprocesses only; non-root; unpublished port; token gates | **Accept residual** pending Debian fix; recheck at each base refresh |
| 2 | `bsdutils`, `libblkid1`, `liblastlog2-2`, `libmount1`, `libsmartcols1`, `libuuid1`, `login`, `mount`, `util-linux` (all 2.41.5-0+deb13u1 family) | CVE-2026-76642, -78408, -78409, -78410 (each) | HIGH | **None published** | Libraries present; `mount`/`lsblk` binaries **absent** from slim image (verified `command -v`); `dpkg` present (see #4) | Shared libs linked by base utilities the runtime does not invoke for request handling; no app linkage identified | As common controls; slim base (most util-linux binaries stripped by Debian slim) | **Accept residual** (group) |
| 3 | `libc6` / `libc-bin` 2.41-12+deb13u6 | CVE-2026-146838 | HIGH | **None published** (earlier CVE-2026-136270 already fixed by 5C digest bump ✔) | Yes — core libc, linked by everything | Ubiquitous; exploit would presuppose another primitive | Common controls; glibc is the most-patched component class (digest refresh cadence) | **Accept residual** |
| 4 | `dpkg` 1.22.22 | CVE-2026-91094 | HIGH | None published | Yes — `/usr/bin/dpkg` present | Package manager; not invoked at runtime (no apt/dpkg calls in app code — grep-verified pattern class) | Common controls; no exec surface | **Accept residual** |
| 5 | `libsqlite3-0` 3.46.1-7+deb13u2 | CVE-2026-119373/374/379/586 (+2) | HIGH | None published | Yes — lib present; Python `sqlite3` module functional (verified 3.46.1) | **Not applicable to shipped config**: zero `sqlite3` imports in `apps/api/src` (grep-verified); catalogue is asset-backed, persistence is PostgreSQL/files | Common controls + unused-component evidence | **Accept residual** (N/A to config) |
| 6 | `libsystemd0`, `libudev1` 257.13-1~deb13u1 | CVE-2026-16742 | HIGH | None published | Yes (base libs) | No systemd/udev interaction in app runtime | Common controls | **Accept residual** |
| 7 | `libncursesw6`, `libtinfo6`, `ncurses-base`, `ncurses-bin` 6.5+20250216-2 | CVE-2025-69720 | HIGH | None published | Yes (base libs/binaries) | Interactive-terminal libraries; no TTY interaction in service runtime | Common controls | **Accept residual** |
| 8 | `libacl1` 2.3.2-2+b1 | CVE-2026-54369 (Trivy) / +54370 (Grype) | HIGH | None published | Yes | ACL syscalls via coreutils only; no app use | Common controls | **Accept residual** |
| 9 | Medium/Low tail (79M/69L Trivy; 85M/14L/55N Grype) | Various | MEDIUM/LOW | Mixed | Yes | Same base-image class as above | Same controls | **Accept tail** as one residual entry; revisit at base refresh |

**Scanner disagreement retained:** Grype rates perl-base Critical + wider HIGH set; Trivy rates perl-base High (different CVE set: CVE-2026-9538). Both current-DB results are recorded; neither is suppressed. **Bottom line for owner:** every API Critical/High is currently *unfixable upstream* — the decision is accept-and-monitor at each base refresh, or delay deployment until Debian publishes fixes. No API change is proposed in Phase 5E.

---

## Owner Decision and Formal Acceptance

**Decision:** ACCEPTED — all nine documented residual-risk entries.

**Accepted by:** Project Owner  
**Approval date:** 2026-12-24  
**Scope:** API image `be4d5b467afd`, including all Critical, High, Medium and Low residual findings documented above.

**Conditions of acceptance:**
1. Maintain private SSH-tunnel-only deployment exposure.
2. Preserve the documented compensating security controls.
3. Reassess findings at every API base-image refresh.
4. Reassess immediately if new Critical findings appear.
5. Review this acceptance within 90 days.
6. Reopen affected findings when upstream fixes become available.

This acceptance does not constitute approval for public production or operational Network RTK.

**D02 owner acceptance: CLOSED.**
