# Azure Private Deployment Execution Runbook (Phase 5E — prepare only, do not execute without separate authorisation)

**Model:** `Researcher → SSH tunnel → VM loopback (127.0.0.1:8080 NGINX) → web/api`. No public application ports. Not operational Network RTK. `OPERATIONAL_APPROVED = FORBIDDEN`.
**Action classes:** RO = read-only verification · L = local state-changing · R = remote state-changing (requires the deployment authorisation) · D = potentially destructive (extra care/confirm).

## 1. Owner-started VM (R — owner action)
Start `nlgcp-research-vm` (South Africa North) from the portal; confirm browse cost/credit in Cost Management and set a budget alert before proceeding. Do not resize or change disks/networking.

## 2. Host verification (RO)
SSH as `nlgcpadmin` from the approved source IP only: `hostname`, `lsb_release -ds`, `nproc`, `free -h`, `df -h`, `docker --version`, `docker compose version`, `ss -ltn` (expect only loopback/NONE for app services pre-deploy), `sudo ufw/nft` list if permitted. Record outputs (no secrets).

## 3. Effective NSG review (RO)
Portal → `nlgcp-research-nsg`: confirm priority 100 TCP/22 from `98.97.77.183/32` (or current approved source) Allow, DenyAllInBound last, **no** inbound rules for 8080/3000/8000/5432/6379/4222/2101. Effective-rules view from the VM NIC as cross-check. Any deviation = STOP.

## 4. SSH verification (RO)
From the approved workstation: key-based login succeeds; password auth not required; tunnel test: `ssh -L 18080:127.0.0.1:8080 …` (pre-deploy: connection to tunnel endpoint refused/closed is expected until NGINX runs).

## 5. Docker/Compose verification (RO)
Versions present (Compose v2 plugin). `docker ps` empty/known state. No sudo-less docker group surprises (operator must be able to run docker).

## 6. Host disk & data-root preflight (R, then RO check)
Inspect `/srv/nlgcp-data` (or chosen root): capacity ≥ curated inventory + headroom (measure with `du`); preserve any existing contents. Create only via the approved path: `deploy.sh` runs `scripts/preflight_data_root.py --create` (creates root + 9 required dirs, never deletes). `chown 65532` the RW subdirs (`manifests working processed validation`) to the API container uid; raw side stays read-only. Re-run preflight without `--create` must pass. **D-check:** never point the root at an existing unrelated tree without inventory review.

## 7. Secure package transfer (R)
Regenerate the deployment package from the final tree (git ls-files method; manifest with per-file SHA-256) on the workstation; `scp` the tarball only (never keys/`.env`) to the VM workspace (e.g. `~/nlgcp-deploy/`). Verify `sha256sum` against the manifest/announced hash on the VM before extraction. **D-check:** refuse if hash mismatches.

## 8. Package checksum verification (RO)
`sha256sum -c` against `PACKAGE-MANIFEST.json` entries on the VM; confirm file count and no sensitive filenames (`.env*` beyond `*.example`, keys).

## 9. Credential setup (R — secrets, never printed)
On the VM only: create `.env.deploy` (mode `0600`) from the template with independently generated values — supervisor password hash (generator script), session secret (≥32 chars), read token + its PBKDF2 hash (**escape `$` as `$$`** in the env file), distinct control token, Postgres/Redis/NATS passwords. Verify distinctness indirectly: stack startup + login + one proxy read (proxy 503 `TOKEN_CONFIGURATION_INVALID` = misconfiguration — stop and regenerate). Never copy secrets to the workstation, chat, or logs.

## 10. Compose startup (R)
`NGCP_DEPLOY_CONFIRM=PRIVATE_STAGING bash infrastructure/deployment/scripts/deploy.sh .env.deploy` (preflight → config render → `up -d --build`). Record image IDs/digests vs the manifest. No `--env-file` mistakes: deploy file only.

## 11. NGINX + application health (RO)
Host: `curl 127.0.0.1:8080/health` → 200 minimal. `docker compose ps` all healthy (web `/health` route, api `/health`). Logs: no startup errors, `data_root_preflight=OK`, managers ATTACHED in `/runtime/status` (via authenticated proxy).

## 12. Authentication tests (RO via tunnel)
Through `ssh -L`: unauth `/` → 307 login; wrong password → 303 error, no cookie; correct login → dashboard loads; direct `/api/v1/stations` → 404; `/control-api/health` unauth → 401, auth → 200; stations/telemetry 200; throttle spot-check optional.

## 13. Backup & restore drill (R/D — scratch targets only)
`backup.sh backups .env.deploy` → verify `SHA256SUMS`. Restore drill with `NLGCP_RESTORE_PG_CONTAINER` to a disposable Postgres + scratch data root (never over the live DB/root). Verify row counts + file hashes. Record archive hash.

## 14. Persistence & restart checks (R — controlled)
`docker compose restart web api` (config-level restart); verify health recovery, supervisor state honest (`/runtime/status`), data root contents + seeded outputs intact, no duplicate processing runs. VM reboot test only with explicit approval.

## 15. Monitoring & log checks (RO)
`docker compose logs` skim for errors/secrets (none expected); `docker stats` baseline; disk-watch on data root growth; note login events are **not** audited (AUD-07 residual — operator vigilance).

## 16. Shutdown procedure (R)
End of session: `docker compose down` (never `-v`, never delete data root/backups), verify containers gone, deallocate VM in portal, confirm "Stopped (deallocated)" and check Cost Management. Disks/inputs retained for next session.

## 17. Rollback procedure (R/D-careful)
Stop stack (`down`, no `-v`); keep data root + backups byte-identical; revert to previous image tags from the manifest (`rollback.sh` lists local images) and re-run `deploy.sh`; if rollback fails, leave services stopped and data preserved — never delete volumes/datasets to "fix" startup. Confirm no public exposure was introduced at any point (loopback binds only throughout).

**Authorisation boundary:** Steps marked R/D require the separate explicit deployment authorisation. This runbook itself authorises nothing.
