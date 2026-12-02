<#
.SYNOPSIS
  Installs and starts the BicaraKita backend and frontend as Windows services (WinSW).
.DESCRIPTION
  - Re-launches itself as Administrator if needed.
  - Downloads the WinSW wrapper (pinned version) next to each service XML if missing.
  - Builds the frontend for production.
  - Installs and starts kita-backend (depends on MongoDB) and kita-frontend.
  Re-running is safe: existing services are stopped and reinstalled.
#>
param(
    [string]$WinSWVersion = "v2.12.0",
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Services = @(
    @{ Id = "kita-backend";  Dir = Join-Path $PSScriptRoot "backend" },
    @{ Id = "kita-frontend"; Dir = Join-Path $PSScriptRoot "frontend" }
)

# --- Elevate -------------------------------------------------------------------
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    $argsList = @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$PSCommandPath`"", "-WinSWVersion", $WinSWVersion)
    if ($SkipBuild) { $argsList += "-SkipBuild" }
    Start-Process powershell -Verb RunAs -ArgumentList $argsList
    exit
}

function Write-Step($message) { Write-Host "==> $message" -ForegroundColor Cyan }

function Get-BackendPort {
    $envFile = Join-Path $Root "backend\.env"
    $line = if (Test-Path $envFile) { Get-Content $envFile | Where-Object { $_ -match '^\s*SERVER_PORT\s*=' } | Select-Object -First 1 }
    if ($line) { return [int](($line -split '=', 2)[1].Trim()) }
    return 8000
}

function Get-FrontendPort {
    $xml = [xml](Get-Content (Join-Path $PSScriptRoot "frontend\kita-frontend.xml") -Raw)
    if ($xml.service.arguments -match '-p\s+(\d+)') { return [int]$Matches[1] }
    return 3000
}

function Assert-PortFree([int]$port, [string]$serviceId) {
    $existing = Get-Service -Name $serviceId -ErrorAction SilentlyContinue
    if ($existing -and $existing.Status -eq "Running") { return }  # our own service; it is restarted below
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        $proc = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
        throw "Port $port is in use by $($proc.ProcessName) (PID $($listener.OwningProcess)). Stop your dev server first."
    }
}

try {
    # --- Pre-checks ----------------------------------------------------------------
    Write-Step "Checking prerequisites"
    if (-not (Test-Path (Join-Path $Root "backend\.venv\Scripts\python.exe"))) { throw "backend\.venv not found. Create it and install requirements first." }
    if (-not (Test-Path (Join-Path $Root "backend\.env"))) { throw "backend\.env not found." }
    if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) { throw "frontend\node_modules not found. Run npm install first." }
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "node is not on PATH." }
    Assert-PortFree (Get-BackendPort) "kita-backend"
    Assert-PortFree (Get-FrontendPort) "kita-frontend"

    # --- WinSW ---------------------------------------------------------------------
    $url = "https://github.com/winsw/winsw/releases/download/$WinSWVersion/WinSW-x64.exe"
    foreach ($service in $Services) {
        $exe = Join-Path $service.Dir "$($service.Id).exe"
        if (-not (Test-Path $exe)) {
            Write-Step "Downloading WinSW $WinSWVersion for $($service.Id)"
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            Invoke-WebRequest -Uri $url -OutFile $exe -UseBasicParsing
        }
    }

    # --- Stop/uninstall existing (frontend first: it depends on backend) -----------
    foreach ($service in ($Services | Sort-Object { $_.Id -eq "kita-backend" })) {
        if (Get-Service -Name $service.Id -ErrorAction SilentlyContinue) {
            Write-Step "Removing existing $($service.Id)"
            $exe = Join-Path $service.Dir "$($service.Id).exe"
            & $exe stop | Out-Null
            & $exe uninstall | Out-Null
        }
    }

    # --- Build frontend ------------------------------------------------------------
    if (-not $SkipBuild) {
        Write-Step "Building frontend (npm run build)"
        Push-Location (Join-Path $Root "frontend")
        try {
            cmd /c "npm run build"
            if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
        } finally { Pop-Location }
    }

    # --- Install + start -----------------------------------------------------------
    New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot "logs") | Out-Null
    foreach ($service in $Services) {
        $exe = Join-Path $service.Dir "$($service.Id).exe"
        Write-Step "Installing and starting $($service.Id)"
        & $exe install
        if ($LASTEXITCODE -ne 0) { throw "Installing $($service.Id) failed." }
        & $exe start
        if ($LASTEXITCODE -ne 0) { throw "Starting $($service.Id) failed. See services\logs." }
    }

    Write-Step "Done"
    Get-Service kita-backend, kita-frontend | Format-Table Name, Status, StartType -AutoSize
    Write-Host "Backend:  http://localhost:$(Get-BackendPort)/health"
    Write-Host "Frontend: http://localhost:$(Get-FrontendPort)"
    Write-Host "Logs:     $(Join-Path $PSScriptRoot 'logs')"
}
catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
