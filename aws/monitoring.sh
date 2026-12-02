#!/usr/bin/env bash
set -euo pipefail
docker compose ps
docker stats --no-stream
curl -sf http://localhost/health || true
echo ""
