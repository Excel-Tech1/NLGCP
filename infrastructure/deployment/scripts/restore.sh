#!/usr/bin/env bash
# NLGCP private-deployment restore (AUD-16). Destructive: requires
# NLGCP_RESTORE_CONFIRM=RESTORE. Restores, in order: checksum verification,
# PostgreSQL dump, then the processed-data archive into NLGCP_DATA_ROOT
# (from the env file). Secrets are never restored from the backup —
# re-issue them independently per the runbook.
#
# Usage: restore.sh <backup_dir> [env_file]
# Overrides for drills: NLGCP_RESTORE_PG_CONTAINER makes psql run via
# `docker exec` against that container instead of the compose service.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$REPO_ROOT"

if [[ "${NLGCP_RESTORE_CONFIRM:-}" != "RESTORE" ]]; then
  echo "Refusing: set NLGCP_RESTORE_CONFIRM=RESTORE to restore ${1:-<backup_dir>}" >&2
  exit 2
fi
BACKUP_DIR="${1:-}"
test -n "$BACKUP_DIR" || { echo "Usage: restore.sh <backup_dir> [env_file]" >&2; exit 2; }
test -d "$BACKUP_DIR" || { echo "backup dir not found: $BACKUP_DIR" >&2; exit 2; }
ENV_FILE="${2:-${NLGCP_ENV_FILE:-.env.deploy}}"
COMPOSE_FILE="${NLGCP_COMPOSE_FILE:-infrastructure/deployment/compose.deploy.yml}"
test -f "$ENV_FILE" || { echo "Missing env file: $ENV_FILE" >&2; exit 2; }

DATA_ROOT="$(grep -E '^NLGCP_DATA_ROOT=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
test -n "${DATA_ROOT:-}" || { echo "NLGCP_DATA_ROOT not set in $ENV_FILE" >&2; exit 2; }
POSTGRES_USER="$(grep -E '^POSTGRES_USER=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
POSTGRES_USER="${POSTGRES_USER:-nlgcp}"
POSTGRES_DB="$(grep -E '^POSTGRES_DB=' "$ENV_FILE" | tail -n 1 | cut -d= -f2- | tr -d "\"'")" || true
POSTGRES_DB="${POSTGRES_DB:-nlgcp}"

for f in postgres.sql.gz data-processed.tar.gz SHA256SUMS; do
  test -f "$BACKUP_DIR/$f" || { echo "backup incomplete, missing: $f" >&2; exit 2; }
done

# 1. Integrity before anything is touched.
(cd "$BACKUP_DIR" && sha256sum -c SHA256SUMS >/dev/null)
echo "checksum verification OK"

# 2. Archive safety: refuse absolute paths or parent traversal members.
if tar -tzf "$BACKUP_DIR/data-processed.tar.gz" | grep -Eq '^/|(^|/)\.\.(/|$)'; then
  echo "Refusing archive with unsafe member paths" >&2
  exit 2
fi

# 3. Target data root must pass the same preflight the deployment uses.
python3 scripts/preflight_data_root.py --data-root "$DATA_ROOT"

# 4. Database restore.
if [[ -n "${NLGCP_RESTORE_PG_CONTAINER:-}" ]]; then
  gzip -dc "$BACKUP_DIR/postgres.sql.gz" \
    | docker exec -i "$NLGCP_RESTORE_PG_CONTAINER" psql -U "$POSTGRES_USER" "$POSTGRES_DB"
else
  gzip -dc "$BACKUP_DIR/postgres.sql.gz" \
    | docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" exec -T postgres \
        psql -U "$POSTGRES_USER" "$POSTGRES_DB"
fi
echo "database restore complete"

# 5. Research-data restore (processed outputs, manifests, validation).
tar -xzf "$BACKUP_DIR/data-processed.tar.gz" -C "$DATA_ROOT"
echo "data restore complete into $DATA_ROOT"
