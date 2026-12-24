@echo off
cd /d "%~dp0"
call SETUP-PYTHON.bat
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\python.exe" scripts\monitor.py --once
echo Collection finished. Review Sources and monitoring for actual result.
pause
