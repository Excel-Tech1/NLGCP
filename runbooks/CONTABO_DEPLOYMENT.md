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
| `infrastructure/deployment/compose.deploy.yml` | **Standalone** staging stack (WS2: `!override` ports proved ineffective on Compose v2.5.0): required secrets, genuinely unpublished data services, NGINX front, `api` read-only + 1G limit (raised from 512M after AUD-17 benchmark hit the cap, 2026-12-25), digest-pinned DB images, authenticated Redis healthcheck |
| `infrastructure/deployment/nginx.conf` | Same-origin proxy (`/api`, `/health` → API; `/` → web), security headers, TLS block commented until certificates exist |
| `infrastructure/deployment/.env.deploy.example` | Template only — copy to `.env.deploy` on host (git-ignored), generate real secrets |
| `infrastructure/deployment/scripts/deploy.sh` | Guarded deploy (confirmation + placeholder refusal) |
| `infrastructure/deployment/scripts/backup.sh` / `restore.sh` | Timestamped backup (PostgreSQL dump + processed-data archive + checksums) / verified confirmed restore (AUD-16) |
| `infrastructure/deployment/scripts/rollback.sh` | Lists local images for re-tag rollback |

## Prerequisites before any deployment

1. Security register items blocking non-loopback deployment (SEC-01/02/06…)
   remediated or formally risk-accepted; the loopback-only boundary lifted by
   an explicit ADR. **Not done by this preparation.** AUD-20/SEC-01 as
   deployed here: `BIND_ADDRESS` must remain `127.0.0.1` and access must be
   via SSH tunnel only (SEC-01/02 remain OPEN in the register for any
   non-loopback use; widening the bind without TLS + Gate 3 closure is
   prohibited).
2. Firewall: host firewall allowing only SSH from operator addresses and,
   only if/when TLS is configured, 443. Database/NATS/Redis/ingestor/API/web
   ports must never be published to the host network in staging (the deploy
   stack unpublishes them; NGINX binds `127.0.0.1:8080` by default).
3. TLS certificates placed under `infrastructure/deployment/certs/` and the
   NGINX TLS block enabled. Until then staging is reachable only via SSH
   tunnel / loopback on the host.
4. `${NLGCP_DATA_ROOT}` is mounted read-only for the API with only
   `manifests/`, `working/`, `processed/`, and `validation/` re-mounted
   read-write (deploy compose); `deploy.sh` runs the AUD-14 preflight
   (`scripts/preflight_data_root.py --create`) before starting anything.
   Raw archives stay outside git and outside the container image.
5. Workload scope (AUD-17): the validated supervised workload is short
   runs (UI default 60 epochs; the API enforces 1..2880 epochs, the
   single-day dataset maximum). Full-day benchmark executed 2026-12-25
   (`AUD17_FULL_DAY_BENCHMARK_REPORT.md`): 2,880-epoch manager-pipeline
   runs completed in ~8 s with byte-identical RTCM, but cgroup peak hit
   the former 512 MB cap exactly; the API limit was therefore raised to
   1G. Full-day reliance beyond the benchmarked DOY011 pipeline shape
   remains supervised-research scope, not operational validation.

## Deploy (staging host, after prerequisites)

```bash
cp infrastructure/deployment/.env.deploy.example .env.deploy   # fill real secrets
NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING bash infrastructure/deployment/scripts/deploy.sh .env.deploy
bash infrastructure/deployment/scripts/backup.sh backups .env.deploy
```

Rollback: re-tag a previous local image (`scripts/rollback.sh` lists them)
and re-run `deploy.sh`.

## Backup and restore (AUD-16)

`backup.sh [backup_root] [env_file]` writes `<backup_root>/<UTC timestamp>/`
containing `postgres.sql.gz` (logical dump from the **deployment** Compose
project), `data-processed.tar.gz` (`processed/`, `manifests/`,
`validation/` from `NLGCP_DATA_ROOT`), `BACKUP-METADATA.txt`, and
`SHA256SUMS` (verified after writing; any failure exits non-zero). The
immutable raw archive is deliberately **not** copied — its authoritative
copy remains on the lab host; retain it there. Secrets (`.env.deploy`)
are **never** backed up: after a restore, re-issue/re-enter them
independently. The backup destination must stay outside the data root
(the script refuses otherwise). Retention: manually keep at least 3
generations / 30 days and prune old timestamp directories deliberately —
the script never deletes backups.

Restore: first prepare the target data root (the deployment preflight in
`deploy.sh` creates it; for a fresh target run
`python3 scripts/preflight_data_root.py --env-file .env.deploy --create`),
then `NLGCP_RESTORE_CONFIRM=RESTORE bash
infrastructure/deployment/scripts/restore.sh backups/<timestamp> .env.deploy`.
Restore verifies checksums and archive member safety, re-runs the data-root
preflight, restores the database, then extracts the data archive. It is
destructive to the target database/data — never point it at a live system
whose contents you have not already backed up.

## Verification on host

AUD-01/AUD-02 boundary: the API is **not** reachable directly through
NGINX — `/api/` returns 404, and browser reads/downloads go through the
authenticated Next.js `/control-api` proxy (supervisor session + server-side
read token; POSTs additionally require the distinct control token).
Validating via unauthenticated direct API curls is therefore obsolete;
verify the boundary instead:

```bash
curl -s http://127.0.0.1:8080/health                                  # 200 {"status":"ok",...} (minimal)
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/api/v1/stations   # 404 (NGINX deny)
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' http://127.0.0.1:8080/  # 307 -> /supervisor-login
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/control-api/api/v1/stations  # 401 (no session)
```

Then confirm in a browser (via the SSH tunnel): supervisor login succeeds
at `/supervisor-login`, the dashboard loads stations/telemetry (proving the
proxy + read-token path end to end), and a replay/processing control action
behaves as expected (proving read + control tokens). If protected requests
return 503, check token configuration first: read and control tokens must
both be set in `.env.deploy` and must be **independently generated,
distinct** values — identical values are rejected fail-closed by the proxy
before forwarding (`TOKEN_CONFIGURATION_INVALID`).

## Explicit non-goals / remains blocked

- Public correction (NTRIP caster) service — not authorised, not deployed.
- Live CORS ingestion — `BLOCKED_EXTERNAL_ACCESS` (no authorised credentials).
- Operational VRS/NRTK — `VRS_GEOMETRY_ONLY`, `BEST = ZERO` unchanged.
- Customer Portal backend/auth/payments — prototype only; not in staging scope.
