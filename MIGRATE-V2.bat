@echo off
cd /d "%~dp0"
if not exist "..\google-seo-intelligence-v2-backup\public\data\updates.json" (
 echo No v2 backup found beside this folder. See START-HERE.txt.
 pause
 exit /b 1
)
call SETUP-PYTHON.bat
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\python.exe" scripts\migrate_v2.py "..\google-seo-intelligence-v2-backup\public\data\updates.json"
pause
