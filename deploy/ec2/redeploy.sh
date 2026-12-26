#!/usr/bin/env bash
set -euo pipefail

# One-command EC2 redeploy script for ATSResume.
# Pulls latest code from git, rebuilds the Docker image (preserving .env and SQLite data volume),
# restarts the container, and verifies /api/health.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

echo "============================================================"
echo "  ATSResume — EC2 Redeploy (Preserves .env & Data Volume)"
echo "============================================================"

if [ -d ".git" ]; then
  if git diff --quiet && git diff --cached --quiet; then
    echo "[1/3] Pulling latest changes from git..."
    git pull --ff-only
  else
    echo "[1/3] Local uncommitted edits detected — skipping git pull and rebuilding current working tree."
  fi
fi

COMMIT_SHA="$(git rev-parse --short HEAD 2>/dev/null || echo 'unknown')"
HOST_PORT="$(grep -E '^HOST_PORT=' .env 2>/dev/null | cut -d= -f2 || echo '80')"
HOST_PORT="${HOST_PORT:-80}"

echo "[2/3] Rebuilding & restarting container (commit: ${COMMIT_SHA}, port: ${HOST_PORT})..."
if docker info >/dev/null 2>&1; then
  DOCKER_CMD="docker"
else
  DOCKER_CMD="sudo docker"
fi

$DOCKER_CMD compose up -d --build --force-recreate

echo "[3/3] Checking /api/health..."
HEALTH=""
for i in $(seq 1 25); do
  if HEALTH=$(curl -fsS "http://127.0.0.1:${HOST_PORT}/api/health" 2>/dev/null); then
    break
  fi
  sleep 2
done

TOKEN=$(curl -sS -m 2 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60" 2>/dev/null || true)
PUBLIC_IP=""
if [ -n "$TOKEN" ]; then
  PUBLIC_IP=$(curl -sS -m 2 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || true)
fi
if [ -z "$PUBLIC_IP" ]; then
  PUBLIC_IP=$(curl -sS -m 3 https://checkip.amazonaws.com 2>/dev/null | tr -d '[:space:]' || true)
fi

if [ "$HOST_PORT" = "80" ]; then
  APP_URL="http://${PUBLIC_IP:-<YOUR_EC2_PUBLIC_IP>}"
else
  APP_URL="http://${PUBLIC_IP:-<YOUR_EC2_PUBLIC_IP>}:${HOST_PORT}"
fi

echo ""
echo "============================================================"
echo "  Redeploy complete! (commit ${COMMIT_SHA})"
echo "  Web App URL : ${APP_URL}"
echo "  Health      : ${HEALTH:-PENDING}"
echo "============================================================"
echo "TIP: Hard-refresh your browser (Ctrl+Shift+R / Cmd+Shift+R) if an older tab is open."
