@echo off
cd /d "%~dp0"
echo This checks every currently pending Search Central Blog article.
echo It may take a long time. The collector checkpoints every 20 results.
echo Make sure no other collection or archive audit is running.
choice /C YN /M "Continue?"
if errorlevel 2 exit /b 0
call SETUP-PYTHON.bat
if errorlevel 1 (pause & exit /b 1)
".venv\Scripts\python.exe" scripts\archive_audit.py --limit 100000 --workers 4
echo Archive checkpoint saved. Review verification errors and pending counts.
pause
