# Starts RAVAN AI on http://127.0.0.1:8765 (loopback only). Safe to run on a brand-new computer and after every
# "git pull": it installs or updates what changed, then starts the server.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\start.ps1 [-Rebuild] [-Open] [-Port 8765] [-SetupOnly]
param([switch]$Rebuild, [switch]$Open, [int]$Port = 8765, [switch]$SetupOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Stop-Missing($what, $install) {
  Write-Host "`n$what is not installed. Install it, close this window, open a new one and run this again:`n  $install`n" -ForegroundColor Red
  exit 1
}
# the 'python' in WindowsApps on a fresh Windows only opens the Microsoft Store, so it doesn't count
$real = { param($n) Get-Command $n -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1 }
$py = if (& $real py) { 'py' } elseif (& $real python) { 'python' } else { $null }
if (-not $py) { Stop-Missing 'Python 3.12 or newer' 'winget install Python.Python.3.13' }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { Stop-Missing 'Node.js' 'winget install OpenJS.NodeJS.LTS' }

# Python packages: (re)install when requirements.txt changed since the last install
$venvPy = "$root\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
  Write-Host 'Creating the Python environment (first run only)...'
  & $py -m venv "$root\.venv"
  if (-not (Test-Path $venvPy)) { Stop-Missing 'A working Python 3.12+' 'winget install Python.Python.3.13' }
}
& $venvPy -c "import sys; sys.exit(sys.version_info < (3, 12))"
if ($LASTEXITCODE) { Remove-Item -Recurse -Force "$root\.venv"; Stop-Missing 'Python 3.12 or newer (an older one was found)' 'winget install Python.Python.3.13' }
$reqHash = (Get-FileHash "$root\backend\requirements.txt").Hash
$reqMark = "$root\.venv\requirements.sha256"
if (-not (Test-Path $reqMark) -or (Get-Content $reqMark) -ne $reqHash) {
  Write-Host 'Installing Python packages...'
  & $venvPy -m pip install -q -r "$root\backend\requirements.txt"
  if ($LASTEXITCODE) { throw 'pip install failed' }
  Set-Content $reqMark $reqHash
}

# Web page: npm install when package-lock.json changed, rebuild when any frontend source is newer than the build
$fe = "$root\frontend"
$lockHash = (Get-FileHash "$fe\package-lock.json").Hash
$lockMark = "$fe\node_modules\.lock.sha256"
if (-not (Test-Path $lockMark) -or (Get-Content $lockMark) -ne $lockHash) {
  Write-Host 'Installing web packages...'
  Push-Location $fe; npm ci --no-audit --no-fund; $code = $LASTEXITCODE; Pop-Location
  if ($code) { throw 'npm ci failed' }
  Set-Content $lockMark $lockHash
  $Rebuild = $true
}
$built = "$fe\dist\index.html"
$newest = Get-ChildItem "$fe\src", "$fe\index.html", "$fe\vite.config.ts" -Recurse -File | Sort-Object LastWriteTime | Select-Object -Last 1
if ($Rebuild -or -not (Test-Path $built) -or $newest.LastWriteTime -gt (Get-Item $built).LastWriteTime) {
  Write-Host 'Building the web page...'
  Push-Location $fe; npm run build; $code = $LASTEXITCODE; Pop-Location
  if ($code) { throw 'frontend build failed' }
}

if ($SetupOnly) { Write-Host 'RAVAN AI is installed and up to date.' -ForegroundColor Green; exit 0 }
if ($Open) {  # open the browser once the server answers
  Start-Job { for ($i = 0; $i -lt 60; $i++) { try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:$using:Port/api/health | Out-Null; Start-Process http://127.0.0.1:$using:Port; break } catch { Start-Sleep 1 } } } | Out-Null
}
Write-Host "`nRAVAN AI is running at http://127.0.0.1:$Port  (close this window to stop it)`n" -ForegroundColor Green
Set-Location "$root\backend"
& $venvPy -m uvicorn app.main:app --host 127.0.0.1 --port $Port
