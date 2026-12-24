@echo off
cd /d "%~dp0"
call SETUP-PYTHON.bat
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\python.exe" scripts\archive_audit.py --limit 100 --workers 4
echo Archive checkpoint saved. Check Sources and monitoring for remaining URLs.
pause
