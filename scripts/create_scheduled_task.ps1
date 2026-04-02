$ErrorActionPreference = "Stop"
$scriptPath = "C:\Users\dante\.openclaw\workspace\scripts\generate_ai_daily_report.ps1"
$taskName = "CornAI_DailyReport"

Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue

$trigger = New-ScheduledTaskTrigger -Daily -At "10:00"

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ("-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$scriptPath`"")

$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

$currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $currentUser -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $taskName -Trigger $trigger -Action $action -Settings $settings -Principal $principal -Description "CornAI daily report at 10AM"

Write-Output "[OK] Task created: CornAI_DailyReport"
Write-Output "[OK] Time: Daily 10:00 AM"
Write-Output "[OK] Script: $scriptPath"
Write-Output "[OK] Output: C:\Users\dante\.openclaw\workspace\daily_reports\"

Get-ScheduledTask -TaskName $taskName | Select-Object TaskName, State | Format-Table -AutoSize
