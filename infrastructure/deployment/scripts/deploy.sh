#!/usr/bin/env bash
# Private-staging deploy helper. Refuses to run without explicit confirmation
# and a secrets file; performs no public exposure by itself.
set -euo pipefail
if [[ "${NLGCP_DEPLOY_CONFIRM:-}" != "PRIVATE_STAGING" ]]; then
  echo "Refusing: set NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING after reviewing runbooks/CONTABO_DEPLOYMENT.md" >&2
  exit 2
fi
ENV_FILE="${1:-.env.deploy}"
test -f "$ENV_FILE" || { echo "Missing $ENV_FILE (copy .env.deploy.example)" >&2; exit 2; }
grep -q "CHANGE_ME" "$ENV_FILE" && { echo "Refusing: CHANGE_ME placeholders remain in $ENV_FILE" >&2; exit 2; }
# AUD-14/D05: two-identity data-root preflight (fail closed before
# anything starts). --create is the explicit permission to create the
# data root and any missing required subdirectories; existing data is
# never touched. --two-identity runs the operator structural/read check
# and then an API-identity (uid/gid 65532) write check on the writable
# subdirectories (manifests/working/processed/validation) via
# `sudo -n setpriv`, feeding the preflight script on stdin so uid 65532
# never reads the env file or the operator's home. The preflight never
# chowns/chmods: writable subdirectories must already be owned by
# 65532 on the host (operator-created ones fail this check until
# chowned per the runbook). The API container additionally re-validates
# as uid 65532 at attach time (runtime_status.data_root_preflight).
python3 scripts/preflight_data_root.py --env-file "$ENV_FILE" --create --two-identity
# WS2: staging file is standalone (no base merge) — see header in compose.deploy.yml.
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" config --quiet
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" up -d --build
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" ps
