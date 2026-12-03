# One-command install of RAVAN AI on a new Windows computer. In PowerShell:
#   irm https://raw.githubusercontent.com/RohanChoudhary-Capsitech/ravan-ai/main/scripts/install.ps1 | iex
# It installs Git if missing (asks first), downloads RAVAN, then runs `ravan init` (which installs Python and
# Node.js if missing, also after asking) and starts RAVAN.
# Optional: $env:RAVAN_DIR = 'E:\Apps\RAVAN AI' (where to put it), $env:RAVAN_PORT = '8780' (another port).
$ErrorActionPreference = 'Stop'
$repo = 'https://github.com/RohanChoudhary-Capsitech/ravan-ai.git'
$dir = if ($env:RAVAN_DIR) { $env:RAVAN_DIR } elseif (Test-Path 'D:\') { 'D:\RAVAN AI' } else { "$HOME\RAVAN AI" }

function Update-PathFromRegistry {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

Write-Host "`nInstalling RAVAN AI into $dir`n" -ForegroundColor Cyan
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Write-Host 'winget is missing. Install "App Installer" from the Microsoft Store, then run this again.' -ForegroundColor Red
    return
  }
  $answer = Read-Host 'Git is not installed. Install it now with winget? [Y/n]'
  if ($answer -match '^(n|no)$') { Write-Host 'Git is needed to download RAVAN.' -ForegroundColor Red; return }
  Write-Host 'Downloading and installing Git (winget shows the progress)...'
  winget install --id Git.Git -e   # winget shows its own licence prompt; you answer it
  Update-PathFromRegistry
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host 'Git was installed but this window cannot see it yet. Open a new PowerShell and run this again.' -ForegroundColor Red
    return
  }
}

if (Test-Path "$dir\.git") {
  Write-Host 'RAVAN is already here; getting the latest version.'
  git -C $dir pull --ff-only
} elseif ((Test-Path $dir) -and (Get-ChildItem $dir -Force | Select-Object -First 1)) {
  Write-Host "$dir already exists and is not RAVAN. Set `$env:RAVAN_DIR to another folder and run this again." -ForegroundColor Red
  return
} else {
  Write-Host 'Downloading RAVAN from GitHub...'
  git clone --progress $repo $dir
}
if ($LASTEXITCODE) { Write-Host 'Downloading RAVAN failed (see above).' -ForegroundColor Red; return }

$portArgs = if ($env:RAVAN_PORT) { @('-Port', $env:RAVAN_PORT) } else { @() }
& "$dir\ravan.cmd" init @portArgs
