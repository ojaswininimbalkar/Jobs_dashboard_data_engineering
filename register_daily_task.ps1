# Registers a Windows scheduled task that fetches new jobs every day at 09:00,
# even when the web app isn't open. Run once:  powershell -ExecutionPolicy Bypass -File register_daily_task.ps1
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $dir ".venv\Scripts\pythonw.exe"
$action = New-ScheduledTaskAction -Execute $python -Argument "jobs.py --fetch" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -Daily -At 9:00am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable
Register-ScheduledTask -TaskName "JobsApply daily fetch" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Scheduled 'JobsApply daily fetch' for 09:00 every day (runs late if the PC was off)."
