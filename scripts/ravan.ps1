# The `ravan` command (ravan.cmd in the repo root calls this).
#   ravan init      first-time setup on this computer, then start RAVAN
#   ravan           start RAVAN and open it in the browser (same as: ravan start)
#   ravan update    download the latest version from GitHub, then start
#   ravan agents    show which AI researchers are installed
#   ravan help
param([string]$Command = 'start', [Parameter(ValueFromRemainingArguments)][string[]]$Rest)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$start = "$PSScriptRoot\start.ps1"

function Update-PathFromRegistry {  # see programs winget just installed without opening a new window
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Test-Tool($name) {
  Get-Command $name -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1
}
function Install-Missing($label, $wingetId, [string[]]$commands) {
  if ($commands | Where-Object { Test-Tool $_ }) { Write-Host "  [ok] $label"; return }
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "$label is missing. Install it from the web, open a new terminal and run 'ravan init' again."
  }
  $answer = Read-Host "  $label is not installed. Install it now with winget? [Y/n]"
  if ($answer -match '^(n|no)$') { throw "$label is needed. Install it, open a new terminal and run 'ravan init' again." }
  winget install --id $wingetId -e   # winget shows its own licence prompt; you answer it
  Update-PathFromRegistry
  if (-not ($commands | Where-Object { Test-Tool $_ })) {
    throw "$label was installed but this window can't see it yet. Open a new terminal and run 'ravan init' again."
  }
}
function Show-Agents { & "$root\.venv\Scripts\python.exe" "$PSScriptRoot\check_agents.py" }

switch ($Command.ToLower()) {
  { $_ -in 'init', 'initiate', 'install', 'setup' } {
    Write-Host "`nSetting up RAVAN AI in $root`n" -ForegroundColor Cyan
    Write-Host '1. Tools'
    Install-Missing 'Python 3.12+' 'Python.Python.3.13' @('py', 'python')
    Install-Missing 'Node.js' 'OpenJS.NodeJS.LTS' @('npm')
    Write-Host "`n2. Packages and web page"
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -SetupOnly
    if ($LASTEXITCODE) { throw 'setup failed (see the messages above)' }
    Write-Host "`n3. The 'ravan' command"
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if (($userPath -split ';') -notcontains $root) {
      [Environment]::SetEnvironmentVariable('Path', (($userPath.TrimEnd(';'), $root) -join ';').TrimStart(';'), 'User')
      Write-Host "  Added $root to your PATH. In a NEW terminal you can type 'ravan' from any folder."
    } else { Write-Host "  [ok] 'ravan' works from any folder (in a new terminal)" }
    Write-Host "`n4. AI researchers"
    Show-Agents
    Write-Host "`nSetup finished. Moving from another computer? See docs\SETUP_WINDOWS.md, 'Bring your data'.`n" -ForegroundColor Green
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest
  }
  'start' { & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest }
  'update' {
    git -C $root pull --ff-only
    if ($LASTEXITCODE) { throw 'git pull failed: you may have changed files in the RAVAN folder' }
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest
  }
  'agents' { Show-Agents }
  default {
    Write-Host @'
ravan init      first-time setup on this computer, then start RAVAN
ravan           start RAVAN and open it in your browser
ravan update    get the latest version from GitHub, then start
ravan agents    show which AI researchers are installed
Options for start/init/update: -Port 8780 (another port), -Rebuild (rebuild the page)
'@
  }
}
