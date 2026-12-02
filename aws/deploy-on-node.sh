#!/usr/bin/env bash
set -euo pipefail
cd /opt/qr-attendance-cloud || pwd
PUBLIC_IP=$(curl -s http://checkip.amazonaws.com || echo "localhost")
if [ ! -f .env ] && [ -f .env.example ]; then cp .env.example .env; fi
sed -i "s|^PUBLIC_BASE_URL=.*|PUBLIC_BASE_URL=http://${PUBLIC_IP}|g" .env
docker compose up --build -d
docker compose ps
