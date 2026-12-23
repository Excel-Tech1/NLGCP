#!/usr/bin/env bash
# Private-staging deploy helper. Refuses to run without explicit confirmation
# and a secrets file; performs no public exposure by itself.
set -euo pipefail
if [[ "${NLGCP_DEPLOY_CONFIRM:-}" != "PRIVATE_STAGING" ]]; then
  echo "Refusing: set NLGCP_DEPLOY_CONFIRM=PRIVATE_STAGING after reviewing docs/CONTABO_DEPLOYMENT.md" >&2
  exit 2
fi
ENV_FILE="${1:-.env.deploy}"
test -f "$ENV_FILE" || { echo "Missing $ENV_FILE (copy .env.deploy.example)" >&2; exit 2; }
grep -q "CHANGE_ME" "$ENV_FILE" && { echo "Refusing: CHANGE_ME placeholders remain in $ENV_FILE" >&2; exit 2; }
# WS2: staging file is standalone (no base merge) — see header in compose.deploy.yml.
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" config --quiet
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" up -d --build
docker compose -f infrastructure/deployment/compose.deploy.yml --env-file "$ENV_FILE" ps
