# Restart the KvallseglingSite scheduled task (run elevated). Logs to restart_site.log.
$log = 'C:\Users\tolja\Documents\kvallsegling-site\restart_site.log'
"=== restart $(Get-Date -Format o) ===" | Out-File $log -Append
try {
    Stop-ScheduledTask -TaskName 'KvallseglingSite' -ErrorAction Stop
    "stopped ok" | Out-File $log -Append
} catch { "stop err: $($_.Exception.Message)" | Out-File $log -Append }
Start-Sleep -Seconds 2
try {
    Start-ScheduledTask -TaskName 'KvallseglingSite' -ErrorAction Stop
    "started ok" | Out-File $log -Append
} catch { "start err: $($_.Exception.Message)" | Out-File $log -Append }
"=== done ===" | Out-File $log -Append