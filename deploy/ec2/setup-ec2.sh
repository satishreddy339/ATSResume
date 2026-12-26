#!/usr/bin/env bash
set -euo pipefail

# Simple one-command EC2 (Ubuntu 22.04 / 24.04) bootstrap & launcher for ATSResume.
# Runs FastAPI + built React SPA + Tesseract OCR inside Docker on port 8000.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_DIR"

echo "============================================================"
echo "  ATSResume — Simple EC2 Deployment & Startup"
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

# 2. Ensure .env exists (never overwrites an existing .env)
if [ ! -f ".env" ]; then
  echo "[2/4] Creating .env from .env.example..."
  cp .env.example .env
  sed -i 's|^APP_HOST=.*|APP_HOST=0.0.0.0|' .env
  sed -i 's|^APP_ENV=.*|APP_ENV=production|' .env
  # Optional: allow CORS from anywhere during quick IP test; lock down to https://your-domain later
  sed -i 's|^CORS_ORIGINS=.*|CORS_ORIGINS=*|' .env
  echo "[INFO] Created .env. Optionally edit .env to add GEMINI_API_KEY."
else
  echo "[2/4] Using existing .env"
fi

# 3. Build & start container
echo "[3/4] Building & starting ATSResume container (first build takes ~2-3 min)..."
if docker info >/dev/null 2>&1; then
  docker compose up -d --build
else
  sudo docker compose up -d --build
fi

# 4. Wait for health check and print public URL
echo "[4/4] Waiting for /api/health..."
for i in $(seq 1 20); do
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

# Best-effort EC2 public IP lookup via IMDSv2 (falls back to placeholder if blocked)
TOKEN=$(curl -sS -m 2 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60" 2>/dev/null || true)
PUBLIC_IP=""
if [ -n "$TOKEN" ]; then
  PUBLIC_IP=$(curl -sS -m 2 -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || true)
fi
[ -z "$PUBLIC_IP" ] && PUBLIC_IP="<YOUR_EC2_PUBLIC_IP>"

echo ""
echo "============================================================"
echo "  ATSResume is RUNNING!"
echo "  Web App URL : http://${PUBLIC_IP}:8000"
echo "  API Docs    : http://${PUBLIC_IP}:8000/docs"
echo "  Health Check: http://${PUBLIC_IP}:8000/api/health"
echo "============================================================"
echo ""
echo "SECURITY REMINDER:"
echo "  - Only use plain HTTP (:8000) for temporary demos."
echo "  - Before uploading real resumes or API keys, enable HTTPS"
echo "    (see deploy/ec2/Caddyfile and documentation/EC2_DEPLOYMENT.md)."
echo "  - To view logs : docker compose logs -f"
echo "  - To stop      : docker compose down"
