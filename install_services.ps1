# Install Vinterholm services as Task Scheduler tasks (boot autostart, SYSTEM, restart-on-failure)
# Run elevated. Logs to install_services.log next to this file.
$ErrorActionPreference = 'Continue'
$dir = 'C:\Users\tolja\Documents\kvallsegling-site'
$log = Join-Path $dir 'install_services.log'
"=== install $(Get-Date -Format o) ===" | Out-File $log -Append

function New-SvcSettings {
    New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -StartWhenAvailable -RestartInterval (New-TimeSpan -Minutes 1) -RestartCount 999 `
        -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
}

# --- Task 1: sailing site (Flask/waitress :5000) ---
$a1 = New-ScheduledTaskAction -Execute 'C:\WINDOWS\System32\cmd.exe' -Argument '/c C:\Users\tolja\Documents\kvallsegling-site\run_site.cmd'
$t1 = New-ScheduledTaskTrigger -AtStartup
$p1 = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName 'KvallseglingSite' -Action $a1 -Trigger $t1 -Principal $p1 -Settings (New-SvcSettings) -Description 'Privat seglingsanteckning - Flask site on :5000 (Vinterholm)' -Force | Out-Null
Start-ScheduledTask -TaskName 'KvallseglingSite'
"site task KvallseglingSite registered+started" | Out-File $log -Append

# --- Task 2: shop server (guest_preview :8767) ---
$a2 = New-ScheduledTaskAction -Execute 'C:\WINDOWS\System32\cmd.exe' -Argument '/c C:\Users\tolja\Documents\kvallsegling-site\run_shop.cmd'
$t2 = New-ScheduledTaskTrigger -AtStartup
$p2 = New-ScheduledTaskPrincipal -UserId 'SYSTEM' -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName 'VinterholmShop' -Action $a2 -Trigger $t2 -Principal $p2 -Settings (New-SvcSettings) -Description 'Vinterholm Swedish Jul shop server on :8767' -Force | Out-Null
Start-ScheduledTask -TaskName 'VinterholmShop'
"shop task VinterholmShop registered+started" | Out-File $log -Append

"=== done ===" | Out-File $log -Append