# The `ravan` command (ravan.cmd in the repo root calls this).
#   ravan init      first-time setup on this computer, then start RAVAN
#   ravan           start RAVAN and open it in the browser (same as: ravan start)
#   ravan update    download the latest version from GitHub, then start
#   ravan agents    show which AI researchers are installed and signed in
#   ravan login     start the tool's own sign-in for any researcher that is signed out
#   ravan stop     stop RAVAN (the window it runs in closes)
#   ravan uninstall remove RAVAN from this computer (asks first; can keep a copy of your data)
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
  Write-Host "  Downloading and installing $label (winget shows the progress; this can take a few minutes)..."
  winget install --id $wingetId -e   # winget shows its own licence prompt; you answer it
  Update-PathFromRegistry
  if (-not ($commands | Where-Object { Test-Tool $_ })) {
    throw "$label was installed but this window can't see it yet. Open a new terminal and run 'ravan init' again."
  }
}
function Stop-Ravan([switch]$Quiet) {
  $port = 8765
  $i = if ($Rest) { [array]::IndexOf([string[]]$Rest, '-Port') } else { -1 }; if ($i -ge 0 -and $i + 1 -lt $Rest.Count) { $port = [int]$Rest[$i + 1] }
  $health = try { Invoke-RestMethod -TimeoutSec 2 "http://127.0.0.1:$port/api/health" } catch { $null }
  if (-not $health.ok) { if (-not $Quiet) { Write-Host "RAVAN AI is not running on port $port." }; return }
  # only THIS install: another RAVAN copy on the same port (its data lives elsewhere) is left alone
  if (-not ([string]$health.db).StartsWith("$root\", [StringComparison]::OrdinalIgnoreCase)) {
    Write-Host "The RAVAN running on port $port is a different copy ($($health.db)); not stopped." -ForegroundColor Yellow
    return
  }
  $owner = (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue).OwningProcess | Select-Object -First 1
  Stop-Process -Id $owner -Force
  Write-Host "RAVAN AI stopped (port $port)." -ForegroundColor Green
}
function Uninstall-Ravan {
  # sanity check: only ever delete a folder that really is RAVAN
  if (-not ((Test-Path "$root\ravan.cmd") -and (Test-Path "$root\backend\app\main.py"))) { throw "$root does not look like RAVAN; nothing removed." }
  $dataDir = "$root\data"
  $hasData = Test-Path "$dataDir\ravan.db"
  Write-Host "`nThis removes RAVAN AI from this computer:" -ForegroundColor Yellow
  Write-Host "  - stops RAVAN, removes the 'ravan' command from your PATH"
  Write-Host "  - deletes the folder $root (program, Python environment, web packages)"
  Write-Host "  - Python, Node.js, Git and your AI tools stay installed"
  $keep = $true
  if ($hasData) {
    $a = Read-Host "`nKeep a copy of your data (clients, notes, business profile, backups)? [Y/n]"
    $keep = $a -notmatch '^(n|no)$'
  }
  $copy = Join-Path $HOME ("RAVAN AI data " + (Get-Date -Format 'yyyy-MM-dd HHmm'))
  if ($hasData) { Write-Host $(if ($keep) { "  Your data will be copied to: $copy" } else { '  Your data will be DELETED too. This cannot be undone.' }) -ForegroundColor Yellow }
  if ((Read-Host "`nType UNINSTALL to continue") -cne 'UNINSTALL') { Write-Host 'Cancelled. Nothing was changed.'; return }

  Stop-Ravan -Quiet
  if ($hasData -and $keep) {
    Copy-Item -Recurse $dataDir $copy
    Write-Host "Data copied to $copy" -ForegroundColor Green
    Write-Host "  To use it again later: install RAVAN, copy a file from that folder's 'backups' into the new RAVAN's data\backups, then Business Profile > Backups > Restore."
  }
  $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
  [Environment]::SetEnvironmentVariable('Path', (($userPath -split ';') | Where-Object { $_ -and $_ -ne $root }) -join ';', 'User')
  Write-Host "Removed 'ravan' from your PATH."
  # this script and ravan.cmd are running from inside the folder, so delete it a few seconds after they exit
  Set-Location $HOME
  Start-Process cmd -ArgumentList '/c', "timeout /t 3 /nobreak >nul & rmdir /s /q `"$root`"" -WindowStyle Hidden
  Write-Host "RAVAN AI is being removed from $root. Goodbye!" -ForegroundColor Green
}
function Show-Agents([switch]$Login) {
  $py = "$root\.venv\Scripts\python.exe"
  if ($Login) { & $py "$PSScriptRoot\check_agents.py" --login } else { & $py "$PSScriptRoot\check_agents.py" }
}

switch ($Command.ToLower()) {
  { $_ -in 'init', 'initiate', 'install', 'setup' } {
    Write-Host "`nSetting up RAVAN AI in $root`n" -ForegroundColor Cyan
    Write-Host '[1/4] Tools (Python, Node.js)' -ForegroundColor Cyan
    Install-Missing 'Python 3.12+' 'Python.Python.3.13' @('py', 'python')
    Install-Missing 'Node.js' 'OpenJS.NodeJS.LTS' @('npm')
    Write-Host "`n[2/4] Packages and web page" -ForegroundColor Cyan
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -SetupOnly
    if ($LASTEXITCODE) { throw 'setup failed (see the messages above)' }
    Write-Host "`n[3/4] The 'ravan' command" -ForegroundColor Cyan
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if (($userPath -split ';') -notcontains $root) {
      [Environment]::SetEnvironmentVariable('Path', (($userPath.TrimEnd(';'), $root) -join ';').TrimStart(';'), 'User')
      Write-Host "  Added $root to your PATH. In a NEW terminal you can type 'ravan' from any folder."
      Write-Host "  This window can't see it yet: here, type .\ravan (for example .\ravan stop)." -ForegroundColor Yellow
    } else { Write-Host "  [ok] 'ravan' works from any folder (in a new terminal)" }
    Write-Host "`n[4/4] AI researchers (installed and signed in?)" -ForegroundColor Cyan
    Show-Agents -Login
    Write-Host "`nSetup finished. Moving from another computer? See docs\SETUP_WINDOWS.md, 'Bring your data'.`n" -ForegroundColor Green
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest
  }
  'start' { & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest }
  'update' {
    Write-Host 'Checking GitHub for a newer version...' -ForegroundColor Cyan
    $before = git -C $root rev-parse HEAD
    git -C $root pull --ff-only
    if ($LASTEXITCODE) { throw 'git pull failed: you may have changed files in the RAVAN folder' }
    $changes = git -C $root log --format='  - %s' "$before..HEAD"
    if ($changes) { Write-Host "`nWhat's new:" -ForegroundColor Green; $changes | Write-Host } else { Write-Host 'You already have the latest version.' -ForegroundColor Green }
    Stop-Ravan -Quiet  # the running copy still has the old code
    & powershell -NoProfile -ExecutionPolicy Bypass -File $start -Open @Rest
  }
  'agents' { Show-Agents }
  { $_ -in 'login', 'signin' } { Show-Agents -Login }
  'stop' { Stop-Ravan }
  { $_ -in 'uninstall', 'remove' } { Uninstall-Ravan }
  default {
    Write-Host @'
ravan init      first-time setup on this computer, then start RAVAN
ravan           start RAVAN and open it in your browser
ravan update    get the latest version from GitHub, then start
ravan agents    show which AI researchers are installed and signed in
ravan login     sign in to an AI researcher that is signed out (opens its own sign-in page)
ravan stop     stop RAVAN (or press Ctrl+C in its window, or close that window)
ravan uninstall remove RAVAN from this computer (asks first; can keep a copy of your data)
Options for start/init/update/stop: -Port 8780 (another port), -Rebuild (rebuild the page)
'@
  }
}
