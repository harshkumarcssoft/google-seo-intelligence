@echo off
title Google SEO Intelligence - Import v1 backup
cd /d "%~dp0"
echo This optionally imports records from D:\google-seo-intelligence-v1-backup.
echo The new v2 snapshot takes precedence. Both files are retained.
echo Close the application and any collector windows before importing.
if not exist "..\google-seo-intelligence-v1-backup\public\data\updates.json" (
  echo Backup snapshot not found in the sibling folder google-seo-intelligence-v1-backup.
  echo Follow START-HERE.txt. Nothing was changed.
  pause
  exit /b 1
)
call SETUP-PYTHON.bat
if errorlevel 1 (
  pause
  exit /b 1
)
".venv\Scripts\python.exe" scripts\migrate.py "..\google-seo-intelligence-v1-backup\public\data\updates.json"
set result=%errorlevel%
pause
exit /b %result%
