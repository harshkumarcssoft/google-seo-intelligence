@echo off
echo This removes only the optional Windows monitor task, not your data.
choice /C YN /M "Disable scheduled collection?"
if errorlevel 2 exit /b 0
schtasks /Delete /TN "Google SEO Intelligence Monitor" /F
pause
