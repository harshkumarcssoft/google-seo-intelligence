@echo off
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
  echo Python is missing from PATH. Install Python 3.10 or newer, including Add Python to PATH.
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 exit /b 1
)
".venv\Scripts\python.exe" -c "import bs4" >nul 2>&1
if errorlevel 1 (
  echo Installing the free HTML parser in the project's local environment...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 exit /b 1
)
exit /b 0
