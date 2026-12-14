#!/usr/bin/env bash
# Roll back to previously built local images (immutable local tags).
set -euo pipefail
echo "Previous local images:"
docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}' | grep -E '^nlgcp' || true
echo "Re-tag a known-good image and redeploy with scripts/deploy.sh; see runbooks/CONTABO_DEPLOYMENT.md"
