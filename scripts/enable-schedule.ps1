$ErrorActionPreference='Stop'
$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root '.venv\Scripts\python.exe'
$script = Join-Path $root 'scripts\monitor.py'
if (-not (Test-Path $python)) { throw 'Run START.bat first to install the local Python environment.' }
$action = New-ScheduledTaskAction -Execute $python -Argument ('"' + $script + '" --due') -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15) -RepetitionDuration (New-TimeSpan -Days 3650)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName 'Google SEO Intelligence Monitor' -Action $action -Trigger $trigger -Settings $settings -User "$env:USERDOMAIN\$env:USERNAME" -RunLevel Limited -Force | Out-Null
Start-ScheduledTask -TaskName 'Google SEO Intelligence Monitor'
Write-Host 'Task registered and first wake requested. Review Sources & monitoring after a few minutes for the actual run result (collection runs only when due). The PC must be awake and user logged in.'
