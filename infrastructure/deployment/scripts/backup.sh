#!/usr/bin/env bash
# NLGCP private-deployment backup (AUD-16).
#
# Writes a timestamped backup directory containing:
#   postgres.sql.gz          logical dump of the deployment PostgreSQL
#   data-processed.tar.gz    processed/ + manifests/ + validation/ trees
#                            from NLGCP_DATA_ROOT (research outputs and
#                            evidence; the immutable raw archive itself is
#                            NOT copied — its authoritative copy stays on
#                            the lab host, see runbook)
#   BACKUP-METADATA.txt      scope/timestamp record (no secret values)
#   SHA256SUMS               integrity manifest, verified after writing
#
# The .env.deploy secrets file is NEVER backed up; restore them
# independently (password manager / re-issue) per the runbook.
#
# Usage: backup.sh [backup_root] [env_file]
#   backup_root  destination parent (default: $NLGCP_BACKUP_DIR or ./backups
#                on the operator host — never inside the data root)
#   env_file     deployment env file (default: .env.deploy)
# Overrides for drills: NLGCP_BACKUP_PG_CONTAINER makes pg_dump run via
# `docker exec` against that container instead of the compose service.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$REPO_ROOT"

COMPOSE_FILE="${NLGCP_COMPOSE_FILE:-infrastructure/deployment/compose.deploy.yml}"
ENV_FILE="${2:-${NLGCP_ENV_FILE:-.env.deploy}}"
BACKUP_ROOT="${1:-${NLGCP_BACKUP_DIR:-backups}}"

test -f "$ENV_FILE" || { echo "Missing env file: $ENV_FILE" >&2; exit 2; }
test -f "$COMPOSE_FILE" || { echo "Missing compose file: $COMPOSE_FILE" >&2; exit 2; }

# Read only the two non-secret routing values needed here. Nothing else
# from the env file is printed or copied into the backup.
DATA_ROOT="$(grep -E '^NLGCP_DATA_ROOT=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
test -n "${DATA_ROOT:-}" || { echo "NLGCP_DATA_ROOT not set in $ENV_FILE" >&2; exit 2; }
test -d "$DATA_ROOT" || { echo "Data root does not exist: $DATA_ROOT" >&2; exit 2; }
case "$BACKUP_ROOT" in
  "$DATA_ROOT"|"$DATA_ROOT"/*)
    echo "Refusing backup destination inside the data root: $BACKUP_ROOT" >&2
    exit 2 ;;
esac

POSTGRES_USER="$(grep -E '^POSTGRES_USER=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
POSTGRES_USER="${POSTGRES_USER:-nlgcp}"
POSTGRES_DB="$(grep -E '^POSTGRES_DB=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
POSTGRES_DB="${POSTGRES_DB:-nlgcp}"

docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" config --quiet

TS="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$BACKUP_ROOT/$TS"
mkdir -p "$DEST"

if [[ -n "${NLGCP_BACKUP_PG_CONTAINER:-}" ]]; then
  docker exec "$NLGCP_BACKUP_PG_CONTAINER" pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" \
    | gzip > "$DEST/postgres.sql.gz.tmp"
else
  docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec -T postgres \
    pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$DEST/postgres.sql.gz.tmp"
fi
mv "$DEST/postgres.sql.gz.tmp" "$DEST/postgres.sql.gz"

tar -czf "$DEST/data-processed.tar.gz.tmp" -C "$DATA_ROOT" processed manifests validation
mv "$DEST/data-processed.tar.gz.tmp" "$DEST/data-processed.tar.gz"

{
  echo "created_utc=$TS"
  echo "compose_file=$COMPOSE_FILE"
  echo "contents=postgres.sql.gz,data-processed.tar.gz"
  echo "data_scope=NLGCP_DATA_ROOT processed/ manifests/ validation/ (raw archive excluded by design)"
  echo "secrets_included=false"
  echo "retention=keep at least 3 generations / 30 days; prune manually (see runbook)"
} > "$DEST/BACKUP-METADATA.txt"

(cd "$DEST" && sha256sum postgres.sql.gz data-processed.tar.gz BACKUP-METADATA.txt > SHA256SUMS)
(cd "$DEST" && sha256sum -c SHA256SUMS >/dev/null)

echo "backup complete: $DEST"
