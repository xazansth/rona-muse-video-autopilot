# Installs (or updates) the Windows scheduled task "Rona Video Relay": rona_relay.py every 15 minutes, hidden,
# while you are signed in to Windows. Run it again any time; -Remove takes the task away.
#   powershell -ExecutionPolicy Bypass -File install_task.ps1
#   powershell -ExecutionPolicy Bypass -File install_task.ps1 -Remove
param([switch]$Remove)
$name = 'Rona Video Relay'
if ($Remove) {
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    "removed: $name"
    return
}
$py = (Get-Command pythonw -ErrorAction SilentlyContinue).Source
if (-not $py) { $py = (Get-Command python -ErrorAction Stop).Source }
$script = Join-Path $PSScriptRoot 'rona_relay.py'
$action = New-ScheduledTaskAction -Execute $py -Argument "`"$script`"" -WorkingDirectory $PSScriptRoot
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 15)
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 4) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force `
    -Description 'Joins the pieces Rona Muse Video Autopilot uploads to Google Drive into the full video (pc_relay).' | Out-Null
"installed: $name (every 15 minutes) -> $py $script"
