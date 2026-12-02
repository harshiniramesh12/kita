<#
.SYNOPSIS
  Stops and removes the BicaraKita Windows services. Logs and configs are kept.
#>
$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Start-Process powershell -Verb RunAs -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`""
    exit
}

# Frontend first: it depends on the backend.
foreach ($id in "kita-frontend", "kita-backend") {
    $name = $id -replace '^kita-', ''
    $exe = Join-Path $PSScriptRoot "$name\$id.exe"
    if (-not (Get-Service -Name $id -ErrorAction SilentlyContinue)) {
        Write-Host "$id is not installed."
        continue
    }
    Write-Host "==> Removing $id" -ForegroundColor Cyan
    if (Test-Path $exe) {
        & $exe stop | Out-Null
        & $exe uninstall
    } else {
        Stop-Service -Name $id -Force -ErrorAction SilentlyContinue
        sc.exe delete $id | Out-Null
    }
}
Write-Host "Done."
