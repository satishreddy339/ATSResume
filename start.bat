@echo off
setlocal enabledelayedexpansion
title ATSResume - Local-First AI Resume Analyzer & ATS Builder

echo ============================================================
echo   ATSResume - Local-First AI Resume Analyzer ^& ATS Builder
echo ============================================================

cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python 3.11+ is required. Install from https://www.python.org/
    pause
    exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js 20+ is required. Install from https://nodejs.org/
    pause
    exit /b 1
)

if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [INFO] Created .env from .env.example. Add GEMINI_API_KEY in .env or via the UI.
)

if not exist "web\backend\.venv\Scripts\python.exe" (
    echo [INFO] Creating Python virtual environment...
    python -m venv "web\backend\.venv"
)

echo [INFO] Installing/updating backend dependencies...
"web\backend\.venv\Scripts\python.exe" -m pip install --upgrade pip -q
"web\backend\.venv\Scripts\pip.exe" install -r "web\backend\requirements.txt" -q

if not exist "web\frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "web\frontend"
    call npm install
    popd
)

echo [INFO] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "ATSResume Backend" cmd /k "cd /d "%~dp0web\backend" && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo [INFO] Starting React frontend on http://127.0.0.1:5173 ...
start "ATSResume Frontend" cmd /k "cd /d "%~dp0web\frontend" && npm run dev -- --host 127.0.0.1 --port 5173"

timeout /t 4 /nobreak >nul
echo [INFO] Opening browser at http://127.0.0.1:5173 ...
start http://127.0.0.1:5173

echo [OK] ATSResume is running! Close the Backend and Frontend terminal windows to stop.
endlocal
