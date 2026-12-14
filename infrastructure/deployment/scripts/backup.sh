#!/usr/bin/env bash
# PostgreSQL logical backup (pg_dump) to a timestamped file outside git.
set -euo pipefail
OUT="${1:-backups/postgres-$(date -u +%Y%m%dT%H%M%SZ).sql.gz}"
mkdir -p "$(dirname "$OUT")"
docker compose exec -T postgres pg_dump -U "${POSTGRES_USER:-nlgcp}" "${POSTGRES_DB:-nlgcp}" | gzip > "$OUT"
sha256sum "$OUT"
echo "backup written: $OUT"
