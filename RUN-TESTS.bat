@echo off
cd /d "%~dp0"
call SETUP-PYTHON.bat
if errorlevel 1 exit /b 1
".venv\Scripts\python.exe" -m unittest discover -s tests -p "test_*.py"
if errorlevel 1 (pause & exit /b 1)
call npm test
if errorlevel 1 (pause & exit /b 1)
call npm run build
pause
