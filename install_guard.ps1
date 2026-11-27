# Installs a zero-bloat Windows Startup guard (no admin required, no console window, <100ms at login).
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pyScript = Join-Path $scriptDir "harden_brave.py"
$pythonExe = (Get-Command python -ErrorAction Stop).Source
$startupDir = [Environment]::GetFolderPath("Startup")
$vbsPath = Join-Path $startupDir "BraveShieldHardenerGuard.vbs"

$vbsContent = @"
Set WshShell = CreateObject("WScript.Shell")
rc = WshShell.Run("`"$pythonExe`" `"$pyScript`" --verify", 0, True)
If rc <> 0 Then
    WshShell.Run "`"$pythonExe`" `"$pyScript`" --apply", 0, False
End If
"@

Set-Content -Path $vbsPath -Value $vbsContent -Encoding ASCII
Write-Host "Installed zero-bloat logon guard: $vbsPath"
