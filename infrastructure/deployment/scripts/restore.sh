#!/usr/bin/env bash
# Restore a pg_dump backup. Requires explicit confirmation; destructive.
set -euo pipefail
if [[ "${NLGCP_RESTORE_CONFIRM:-}" != "RESTORE" ]]; then
  echo "Refusing: set NLGCP_RESTORE_CONFIRM=RESTORE to restore $1" >&2; exit 2
fi
test -f "$1" || { echo "backup not found: $1" >&2; exit 2; }
gzip -dc "$1" | docker compose exec -T postgres psql -U "${POSTGRES_USER:-nlgcp}" "${POSTGRES_DB:-nlgcp}"
echo "restore complete from $1"
