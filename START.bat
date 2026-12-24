@echo off
title Google SEO Intelligence v2.1
cd /d "%~dp0"
set ASTRO_TELEMETRY_DISABLED=1
where node >nul 2>&1
if errorlevel 1 (
 echo Install Node.js 20.19 or later, then reopen START.bat.
 pause
 exit /b 1
)
if not exist "node_modules\.bin\astro.cmd" (
 call npm ci --no-audit --no-fund
 if errorlevel 1 (
  echo npm install failed. Check your connection and retry.
  pause
  exit /b 1
 )
)
call SETUP-PYTHON.bat
if errorlevel 1 (
 echo Python setup failed. Install Python 3.10 or later with Add Python to PATH.
 pause
 exit /b 1
)
call npm run build
if errorlevel 1 (
 echo Build failed.
 pause
 exit /b 1
)
echo.
echo Open http://localhost:4321/ in your browser.
echo Local scheduler starts automatically; keep this window open.
echo Settings contains email and browser alert opt-ins.
".venv\Scripts\python.exe" scripts\serve.py
pause
