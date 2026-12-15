# Start Sanad API (port 8000) and Vite UI (port 4317). Run from repo root:
#   .\scripts\dev.ps1
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Error "Missing $Python — create .venv and run: pip install -r requirements.txt && pip install -e ."
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    Write-Host "Port 8000 is already in use (PID $($listener.OwningProcess)). Skipping API start; ensure it is sanad_rag serve."
} else {
    Write-Host "Starting API on http://127.0.0.1:8000 ..."
    Start-Process -FilePath $Python -ArgumentList @("-m", "sanad_rag", "serve") -WorkingDirectory $Root
    Start-Sleep -Seconds 2
}

$frontend = Join-Path $Root "frontend"
if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
    Write-Host "Installing frontend dependencies..."
    Push-Location $frontend
    npm install
    Pop-Location
}

Write-Host "Starting UI on http://127.0.0.1:4317 (Ctrl+C stops Vite only; close the API window separately)."
Push-Location $frontend
try {
    npm run dev
} finally {
    Pop-Location
}