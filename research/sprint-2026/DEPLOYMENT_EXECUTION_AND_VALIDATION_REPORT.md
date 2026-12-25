# Deployment Execution and Post-Deployment Validation Report (2026-12-25)

**Result: private staging DEPLOYED and validated.** Operational use remains
**FORBIDDEN**; this authorises nothing beyond the deployed private-staging scope.

## Execution
- Authorisation: owner instruction "execute" after the final readiness report.
- Mechanism: `sudo -n env NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING bash
  infrastructure/deployment/scripts/deploy.sh /home/nlgcpadmin/nlgcp-deploy/.env.deploy`
  from the D01 extraction `~/nlgcp-d08-build-20261224/` (sudo required for the
  Docker socket; no group/permission changes). Exit **0**.
- Preflight: `DATA-ROOT PREFLIGHT OK (9 required directories checked;
  operator structure + API uid 65532 writable check passed)`.
- Images built (cached layers from D08) as `nlgcp-staging-{api,web,gnss-ingestor}` +
  pinned pulls (redis/nginx/postgis/nats by digest). 7 services created;
  NGINX published **127.0.0.1:8080 only**. Log:
  VM `~/nlgcp-deploy/D08-evidence-20261224/deploy-execution.log`
  SHA-256 `059c0c3fda207fb58603bb846dba0319721c670021ac944b43ee420c024d727a`.

## Startup health
All services healthy within ~1 minute (api/web/postgres/redis/nats/ingestor
healthy; nginx up). `curl 127.0.0.1:8080/health` → 200
`{"status":"ok","service":"nlgcp-api"}`. Host listeners: only
`127.0.0.1:8080` (docker-proxy) + sshd :22.

## D11 boundary checks (SSH tunnel, unauthenticated subset — no secrets read)
`/health` 200 · `/` 307→login · `/dashboard` 307→login · `/supervisor-login`
200 · `/api/v1/stations` 404 (NGINX deny) · `/control-api/health` 401 ·
wrong-password POST 303. Matches the Phase 5E 17/17 design. **Limitation:**
authenticated checks (correct-password login, authed reads/downloads) were
**not executed** — they require the supervisor password, which was not read
from `.env.deploy`. Owner can complete them via the tunnel with their
credential; D11 recorded PASS* accordingly.

## D09 restart/persistence — PASS
Pre-restart: data files (processed/manifests/validation/working) = 7,
DB public tables = 4. `docker compose restart web api` → both healthy again,
`/health` 200, counts **identical** post-restart (7 / 4).

## D10 external exposure — PASS (with noted limit)
From lab host: TCP/22 OPEN (authorised source only); 80/443/3000/4222/5432/
6379/8000/8080/8081 all filtered. VM `ss` confirms loopback-only publish.
Limitation: effective-NSG rule listing via Azure portal/CLI was not performed
(no Azure credentials in this environment) — prior portal review + today's
probe stand as evidence. No rules changed.

## D13 logging — PASS
Tail-300 error-pattern counts (error/traceback/panic/fatal): **0 for all 7
services**, pre- and post-restart. API logs show normal health loop and
structured request lines; no credential-shaped material in reviewed lines.

## D06 live backup/restore drill — PASS (scratch targets only)
Backup `~/nlgcp-deploy/d06-backups-20261225/20261225T071706Z/`
(`postgres.sql.gz` `0e94b81b…`, `data-processed.tar.gz` `48f5331c…`,
`SHA256SUMS` verified before and after). Restore into disposable PostgreSQL
container + fresh scratch data root `~/nlgcp-d06-restore-data/`:
exit 0, scratch tables = 4 (matches live), **6/6 restored files hash-identical**
to backup tar. Live root/DB untouched. Scratch PG container and scratch
env-file copy removed after verification; backup + scratch data retained.

## Gate roll-up after deployment
D01 PASS · D02 PASS* · D03 PASS · D04 PASS · D05 PASS · D06 PASS ·
D07 PASS · D08 PASS · D09 PASS · D10 PASS (limitation above) · D11 PASS*
(authenticated subset pending owner) · D12 PASS* · D13 PASS · D14 PASS*.
**Roll-up: PASS WITH ACCEPTED LIMITATIONS — private staging only.**
Full-day processing (AUD-17) remains unvalidated; operational Network RTK
remains unapproved (`OPERATIONAL_APPROVED = FORBIDDEN`).

## Safety
No public exposure (loopback publish + filtered external ports verified);
no DNS/NSG/firewall/permission changes; no secrets read/disclosed;
historical + D01 archives untouched; no data deleted; rollback path
unchanged (`down` without `-v` preserves volumes/data).
