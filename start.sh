#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "============================================================"
echo "  ATSResume - Local-First AI Resume Analyzer & ATS Builder"
echo "============================================================"

command -v python3 >/dev/null 2>&1 || { echo "[ERROR] python3 (3.11+) is required."; exit 1; }
command -v node >/dev/null 2>&1 || { echo "[ERROR] Node.js (20+) is required."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "[ERROR] npm is required."; exit 1; }

if [ ! -f ".env" ]; then
  cp ".env.example" ".env"
  echo "[INFO] Created .env from .env.example (optional: add GEMINI_API_KEY)."
fi

if [ ! -d "web/backend/.venv" ]; then
  echo "[INFO] Creating Python virtual environment..."
  python3 -m venv web/backend/.venv
fi

echo "[INFO] Installing/updating backend dependencies..."
web/backend/.venv/bin/pip install --upgrade pip -q
web/backend/.venv/bin/pip install -r web/backend/requirements.txt -q

if [ ! -d "web/frontend/node_modules" ]; then
  echo "[INFO] Installing frontend dependencies..."
  (cd web/frontend && npm install)
fi

cleanup() {
  echo ""
  echo "[INFO] Shutting down ATSResume services..."
  kill "${BACK_PID:-}" "${FRONT_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "[INFO] Starting FastAPI backend on http://127.0.0.1:8000 ..."
(cd web/backend && .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "[INFO] Starting React frontend on http://127.0.0.1:5173 ..."
(cd web/frontend && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONT_PID=$!

sleep 3
echo "[OK] Backend:  http://127.0.0.1:8000  (API docs: http://127.0.0.1:8000/docs)"
echo "[OK] Frontend: http://127.0.0.1:5173"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "http://127.0.0.1:5173" >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then
  open "http://127.0.0.1:5173" >/dev/null 2>&1 || true
fi

wait "$BACK_PID" "$FRONT_PID"
