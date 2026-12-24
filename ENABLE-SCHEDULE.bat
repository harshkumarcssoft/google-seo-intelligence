@echo off
cd /d "%~dp0"
echo This creates an optional Windows task under your current user.
echo It will collect public updates every six hours while the PC is awake and you are logged in.
echo Launch START.bat once first to install dependencies.
choice /C YN /M "Enable this recurring task and run a first check now?"
if errorlevel 2 exit /b 0
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\enable-schedule.ps1"
pause
