# Contabo Deployment Preparation (Private Staging Only)

Status: **PREPARED, NOT DEPLOYED.** No VPS has been purchased or provisioned by
this work, no DNS has been configured, and nothing has been exposed publicly.
`OPERATIONAL_APPROVED = FORBIDDEN` remains in force; this runbook prepares a
*private staging* deployment of the read-only control plane only.

## Target specification (planning assumption)

- Contabo VPS, Ubuntu 24.04, 2 vCPU / 8 GB RAM / 160 GB storage.
- Docker Engine + Compose v2, NGINX reverse proxy, TLS-ready.
- Heavy PRIDE PPP-AR / historical processing must **not** run concurrently
  with the application stack on this size of host; schedule offline jobs
  separately (the correction-service research runners are not in Compose).

## Layout

| File | Purpose |
|---|---|
| `compose.yml` | Development/lab stack (all ports loopback) |
| `infrastructure/deployment/compose.deploy.yml` | **Standalone** staging stack (WS2: `!override` ports proved ineffective on Compose v2.5.0): required secrets, genuinely unpublished data services, NGINX front, `api` read-only + 512M limit, digest-pinned DB images, authenticated Redis healthcheck |
| `infrastructure/deployment/nginx.conf` | Same-origin proxy (`/api`, `/health` → API; `/` → web), security headers, TLS block commented until certificates exist |
| `infrastructure/deployment/.env.deploy.example` | Template only — copy to `.env.deploy` on host (git-ignored), generate real secrets |
| `infrastructure/deployment/scripts/deploy.sh` | Guarded deploy (confirmation + placeholder refusal) |
| `infrastructure/deployment/scripts/backup.sh` / `restore.sh` | `pg_dump` backup / confirmed restore |
| `infrastructure/deployment/scripts/rollback.sh` | Lists local images for re-tag rollback |

## Prerequisites before any deployment

1. Security register items blocking non-loopback deployment (SEC-01/02/06…)
   remediated or formally risk-accepted; the loopback-only boundary lifted by
   an explicit ADR. **Not done by this preparation.**
2. Firewall: host firewall allowing only SSH from operator addresses and,
   only if/when TLS is configured, 443. Database/NATS/Redis/ingestor/API/web
   ports must never be published to the host network in staging (the deploy
   override unpublishes them; NGINX binds `127.0.0.1:8080` by default).
3. TLS certificates placed under `infrastructure/deployment/certs/` and the
   NGINX TLS block enabled. Until then staging is reachable only via SSH
   tunnel / loopback on the host.
4. `${NLGCP_DATA_ROOT}` mounted read-only for the API (existing base-compose
   behaviour); raw archives stay outside git and outside the container image.

## Deploy (staging host, after prerequisites)

```bash
cp infrastructure/deployment/.env.deploy.example .env.deploy   # fill real secrets
NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING bash infrastructure/deployment/scripts/deploy.sh .env.deploy
bash infrastructure/deployment/scripts/backup.sh backups/pre-deploy.sql.gz
```

Rollback: re-tag a previous local image (`scripts/rollback.sh` lists them)
and re-run `deploy.sh`. Restore: `NLGCP_RESTORE_CONFIRM=RESTORE bash
infrastructure/deployment/scripts/restore.sh backups/<file>.sql.gz`.

## Verification on host

```bash
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/api/v1/infrastructure/status   # honest probes
curl -s http://127.0.0.1:8080/api/v1/stations | head -c 200
```

## Explicit non-goals / remains blocked

- Public correction (NTRIP caster) service — not authorised, not deployed.
- Live CORS ingestion — `BLOCKED_EXTERNAL_ACCESS` (no authorised credentials).
- Operational VRS/NRTK — `VRS_GEOMETRY_ONLY`, `BEST = ZERO` unchanged.
- Customer Portal backend/auth/payments — prototype only; not in staging scope.
