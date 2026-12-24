# Phase 5D — Final Remediation Plan (Stages 1–3)

**Status: STOPPED at the Stage 3 approval gate. No files modified, no images rebuilt, nothing rescanned in this stage beyond read-only inspection of Phase 5C evidence and one disposable container probe (removed).** `OPERATIONAL_APPROVED = FORBIDDEN` unchanged.

## Stage 1 — npm removal investigation (Web runtime)

Current Web runtime stage (`apps/web/Dockerfile:13-20`): `node:20-alpine` base, `COPY --from=build /app/.next/standalone ./`, `CMD ["node", "server.js"]`. Findings:

1. **npm is not required at runtime.** The entrypoint is `node server.js` directly; nothing in `server.js` or Next's compiled output invokes npm (grep: no `npm <cmd>` usage). The standalone output traces only production dependencies.
2. **Corepack is likewise unused** (no yarn/pnpm/corepack invocation in server output; corepack exists as a Node 20 base-image shim at `/usr/local/lib/node_modules/corepack` + `/usr/local/bin/{corepack,yarn,yarnpkg}`).
3. **Empirical proof (disposable container, removed after):** started the current web image with `/usr/local/lib/node_modules/{npm,corepack}` moved aside and `/usr/local/bin/{npm,npx,corepack,yarn,yarnpkg}` deleted, cold-starting `node server.js` — server came up clean (`Ready`), `/health` → 200 `{"status":"ok"}`, `/` → 307 (supervisor gate), `/dashboard` → 307, `/supervisor-login` → 200. No errors logged.
4. **Vulnerable bundles located:** Trivy PkgPaths for cross-spawn/tar/brace-expansion/glob/minimatch/pacote/sigstore/promzard/ip-address/http-cache-semantics are all under `usr/local/lib/node_modules/npm/node_modules/…` — **npm CLI's own dependencies in the base image**, not Next bundles and not application code. Removing npm (+corepack/yarn shims) from the runtime stage eliminates every one of them, including the 2 CRITICALs and the no-fix `promzard` HIGH.
5. **Smallest safe modification (proposed, §Stage 4):** one `RUN rm -rf` line in the runtime stage (executed as root during build, before `USER node`):
   `RUN rm -rf /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/corepack /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/yarn /usr/local/bin/yarnpkg`
   No other runtime change. Build stage (which needs npm) is untouched.

## Stage 2 — Remaining OS vulnerabilities reconciled (from Phase 5C Trivy/Grype JSONs)

**API image (Debian 13.8, python:3.12-slim refreshed digest): Trivy HIGH 53 / Grype Critical 2.** All 21 unique HIGH packages (bsdutils, dpkg, libacl1, libblkid1, libc6/libc-bin, liblastlog2, libmount1, libncursesw6/libtinfo6/ncurses-*, libsmartcols1, libsqlite3-0, libsystemd0/libudev1, libuuid1, login, mount, perl-base, util-linux) have **no fixed version published** in current DBs — an `apt-get upgrade` layer today would be a no-op (digest already current). Grype-only `perl-base` Criticals (CVE-2026-151128/151129) likewise unfixed. **Classification: unfixable-now residuals** — documented, rechecked at each base refresh; no Dockerfile change proposed for API.

**Web image (Alpine 3.23.4 via node:20-alpine):** after npm removal (§Stage 1), remaining fixable HIGHs are Alpine OS packages only: busybox/busybox-binsh/ssl_client (→r34), libcrypto3/libssl3 (→3.5.10-r0), musl/musl-utils (→r24), zlib (→r1, Grype Critical). All are `apk`-upgradeable at build time. Grype's Node-runtime Critical (CVE-2026-111497, fixed in 22.23.4+) requires a Node **major** bump — explicitly out of smallest-safe scope; documented residual for owner decision.

**Ingestor image (Alpine 3.22.8):** all 5 HIGH packages fixable via Alpine updates (busybox/binsh/ssl_client →r24, libcrypto3/libssl3 →3.5.10-r0) + Grype zlib Critical (→1.4-r0). Go stdlib Critical already cleared by the 1.26 builder in Phase 5C. Runtime digest is already the current `alpine:3.22` — the updates exist in Alpine's package repos but not yet in a pushed base image, so an `apk upgrade` layer is the mechanism (see below).

**Proposed Stage 4 OS remediation (smallest):** in the Web and Ingestor **runtime stages only**, add one build-time layer upgrading the named packages from the Alpine repos, e.g. Web: `RUN apk upgrade --no-cache busybox busybox-binsh ssl_client libcrypto3 libssl3 musl musl-utils zlib` and Ingestor: `RUN apk upgrade --no-cache busybox busybox-binsh ssl_client libcrypto3 libssl3 zlib`. Trade-off (explicit): builds become time-dependent for these packages (mitigated by recording resulting versions via rescan/SBOM; base digests remain pinned). Alternative (newer Alpine minor, e.g. 3.23 runtime for ingestor) is a larger change and not proposed. API: no layer (no-op today).

## Stage 3 — Proposed implementation (awaiting approval)

| # | File | Change |
|---|---|---|
| 1 | `apps/web/Dockerfile` (runtime stage) | Remove npm+corepack+yarn shims/dirs; `apk upgrade` named Alpine pkgs (above) |
| 2 | `services/gnss-ingestor/Dockerfile` (runtime stage) | `apk upgrade --no-cache busybox busybox-binsh ssl_client libcrypto3 libssl3 zlib` |
| 3 | — | No other files. API Dockerfile unchanged. No lockfile changes (source-map-js already fixed in 5C). |

Then: rebuild Web + Ingestor only (API unchanged — reuse `be4d5b46…`), regression (Vitest + boundary spot-checks on rebuilt web), rescan (Trivy+Grype on new IDs, Gitleaks, npm/pip-audit unchanged scopes, Syft SBOMs), new package **only if** you want a Phase 5D package (otherwise record image IDs in the final report), final gate report `PHASE_5D_FINAL_SECURITY_CLEARANCE_REPORT.md`.

**Expected outcome if approved:** Web CRITICAL 2→0 and npm-bundle HIGHs eliminated; Ingestor HIGH 13→0 / Grype Critical zlib cleared; API residuals unchanged (documented no-fix). Remaining after that: perl-base (unfixable), Node-20 runtime CVE (needs major bump — owner decision), misc no-fix Debian HIGHs.

**STOPPED at the Stage 3 gate. Awaiting explicit approval of the two Dockerfile runtime-stage changes above.**
