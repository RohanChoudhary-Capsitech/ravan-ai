# Starts RAVAN AI on http://127.0.0.1:8765 (loopback only).
# Usage: powershell -ExecutionPolicy Bypass -File scripts\start.ps1 [-Rebuild]
param([switch]$Rebuild)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$root\.venv\Scripts\python.exe")) {
  py -3.12 -m venv "$root\.venv" 2>$null; if (-not $?) { python -m venv "$root\.venv" }
  & "$root\.venv\Scripts\python.exe" -m pip install -q -r "$root\backend\requirements.txt"
}
if ($Rebuild -or -not (Test-Path "$root\frontend\dist\index.html")) {
  Push-Location "$root\frontend"; npm install; npm run build; Pop-Location
}
Set-Location "$root\backend"
& "$root\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
