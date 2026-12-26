#!/usr/bin/env bash
set -euo pipefail

# Simple one-command EC2 (Ubuntu 22.04 / 24.04) bootstrap & launcher for ATSResume.
# Exposes FastAPI + built React SPA + Tesseract OCR directly via your EC2 Public IP (no domain required).
#
# Usage:
#   bash deploy/ec2/setup-ec2.sh          # exposes http://<EC2_PUBLIC_IP> (port 80)
#   HOST_PORT=8000 bash deploy/ec2/setup-ec2.sh

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

HOST_PORT="${HOST_PORT:-80}"

echo "============================================================"
echo "  ATSResume — EC2 Public IP Deployment & Startup"
echo "============================================================"

# 1. Install Docker & Compose plugin if missing
if ! command -v docker >/dev/null 2>&1; then
  echo "[1/4] Installing Docker..."
  sudo apt-get update -qq
  sudo apt-get install -y -qq ca-certificates curl gnupg
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "[INFO] Installing Docker Compose plugin..."
  sudo apt-get update -qq
  sudo apt-get install -y -qq docker-compose-plugin
fi

# Detect EC2 Public IP via IMDSv2 (fallback to checkip.amazonaws.com)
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

# 2. Ensure .env exists (never overwrites an existing .env)
if [ ! -f ".env" ]; then
  echo "[2/4] Creating .env from .env.example..."
  cp .env.example .env
  sed -i 's|^APP_HOST=.*|APP_HOST=0.0.0.0|' .env
  sed -i 's|^APP_ENV=.*|APP_ENV=production|' .env
  if [ -n "$PUBLIC_IP" ]; then
    sed -i "s|^CORS_ORIGINS=.*|CORS_ORIGINS=${APP_URL}|" .env
  else
    sed -i 's|^CORS_ORIGINS=.*|CORS_ORIGINS=*|' .env
  fi
  echo "HOST_BIND=0.0.0.0" >> .env
  echo "HOST_PORT=${HOST_PORT}" >> .env
  echo "[INFO] Created .env configured for ${APP_URL}"
else
  echo "[2/4] Using existing .env"
fi

# 0. Pull latest changes if re-running inside a clean git clone
if [ -d ".git" ] && git diff --quiet && git diff --cached --quiet; then
  echo "[0/4] Updating repository from origin..."
  git pull --ff-only || true
fi
COMMIT_SHA="$(git rev-parse --short HEAD 2>/dev/null || echo 'unknown')"

# 3. Build & start container
echo "[3/4] Building & starting ATSResume container (commit: ${COMMIT_SHA}, port: ${HOST_PORT})..."
if docker info >/dev/null 2>&1; then
  HOST_PORT="$HOST_PORT" docker compose up -d --build --force-recreate
else
  sudo HOST_PORT="$HOST_PORT" docker compose up -d --build --force-recreate
fi

# 4. Wait for health check and print public IP URL
echo "[4/4] Waiting for /api/health..."
for i in $(seq 1 25); do
  if curl -fsS "http://127.0.0.1:${HOST_PORT}/api/health" >/dev/null 2>&1; then
    echo "[OK] Backend health check passed!"
    break
  fi
  sleep 2
done

echo ""
echo "============================================================"
echo "  ATSResume is LIVE on your EC2 Public IP!"
echo "  Web App URL : ${APP_URL}"
echo "  API Docs    : ${APP_URL}/docs"
echo "  Health Check: ${APP_URL}/api/health"
echo "============================================================"
echo ""
echo "SECURITY REMINDERS:"
echo "  - In AWS EC2 Security Group, allow Inbound TCP ${HOST_PORT} (prefer 'My IP' over 0.0.0.0/0)."
echo "  - Plain HTTP over Public IP is unencrypted (no TLS). Avoid uploading sensitive resumes"
echo "    or entering real Gemini API keys on a public HTTP URL without HTTPS/VPN/IP restriction."
echo "  - Logs : docker compose logs -f"
echo "  - Stop : docker compose down"
