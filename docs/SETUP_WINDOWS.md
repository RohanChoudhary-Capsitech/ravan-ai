# Setup on Windows (new computer)

**Shortest version:** open PowerShell and paste this one line. It installs Git, Python and Node.js if they are
missing (it asks before each), downloads RAVAN to `D:\RAVAN AI` (or `%USERPROFILE%\RAVAN AI` when there is no D:
drive) and starts it:
```powershell
irm https://raw.githubusercontent.com/RohanChoudhary-Capsitech/ravan-ai/main/scripts/install.ps1 | iex
```
To choose the folder, first run `$env:RAVAN_DIR = 'E:\Apps\RAVAN AI'`.

**Short version:** if Git is already installed:
```powershell
git clone https://github.com/RohanChoudhary-Capsitech/ravan-ai.git "D:\RAVAN AI"
cd "D:\RAVAN AI"
.\ravan init
```
`ravan init` installs Python and Node.js if they are missing (it asks first), installs RAVAN's packages, builds the
page, adds the `ravan` command, shows which AI researchers it found, and starts RAVAN in your browser.
After that, in any new terminal:

| Command | What it does |
|---|---|
| `ravan` | start RAVAN and open it in the browser |
| `ravan update` | get the latest version from GitHub, then start |
| `ravan agents` | show which AI researchers are installed and signed in |
| `ravan login` | sign in to any AI researcher that is signed out (opens its own sign-in page) |
| `ravan stop` | stop RAVAN (or press Ctrl+C in its window, or close that window) |
| `ravan uninstall` | remove RAVAN (asks first; offers to keep a copy of your data) |
| `ravan help` | list the commands |

The steps below explain the same thing in detail, and how to bring your data from the old computer.

Everything runs on your own computer. The code comes from GitHub; your clients, notes and settings are in one
database file that you copy over yourself (it is never on GitHub).

## 1. Install the tools (once)
`ravan init` does this for you (except Git). To do it yourself, open **PowerShell** and run:
```powershell
winget install Git.Git
winget install Python.Python.3.13
winget install OpenJS.NodeJS.LTS
```
Close PowerShell and open a new one so the new programs are found.

## 2. Install and sign in to your AI researchers
RAVAN uses the AI tools you already pay for. Install at least one and sign in once:

| Researcher | Install | Sign in / check |
|---|---|---|
| Codex | the Codex desktop app, or `npm install -g @openai/codex` | `codex login`, then `codex login status` |
| Claude Code | `irm https://claude.ai/install.ps1 \| iex` | run `claude` once and sign in; check with `claude auth status` |
| Antigravity | the Antigravity installer (`agy`) | run `agy` once and sign in (searches take about 10 minutes, see AGENT_CONNECTIVITY_REPORT.md) |

How RAVAN finds them, in this order:
1. `RAVAN_CLAUDE_EXE`, `RAVAN_CODEX_EXE` or `RAVAN_AGY_EXE`, if you set one to the full path of the `.exe`.
2. Codex only: the path the Codex desktop app saves in `%USERPROFILE%\.codex\config.toml`; if that is missing or
   out of date after an app update, Windows is asked where the Codex app is installed now.
3. Your PATH, including tools installed while RAVAN was already running (npm and winget installs land here).
4. The usual install folders: `%USERPROFILE%\.local\bin\claude.exe` (Claude's own installer) and
   `%USERPROFILE%\.gemini\bin\agy.exe` (Antigravity).

Run `ravan agents` to see what was found and where. Signing in is separate: RAVAN uses each tool's own login, so a
tool that is found but not signed in fails its searches until you sign in (step 2's check commands show this).

### Optional: Agent-Reach (reads JavaScript job pages for the quote check)
RAVAN checks every quote against the source page. Pages built with JavaScript (Ashby, Freelancer) come back empty
and show "could not check". If [Agent-Reach](https://github.com/Panniantong/Agent-Reach) is installed, RAVAN asks
its web reader for those pages, which can turn "could not check" into "match". Install it with
`uv tool install https://github.com/Panniantong/Agent-Reach/archive/refs/tags/v1.6.0.zip` (or set
`RAVAN_AGENT_REACH_EXE` to its `agent-reach.exe`). You don't need `agent-reach setup`.
- Privacy: the page link (never your data) is sent to Jina's free reader service (r.jina.ai).
- RAVAN only uses its public web reader. It never uses Agent-Reach's logged-in channels (Reddit, LinkedIn, X,
  Facebook, Instagram), which drive a stealth browser signed in as you; that is against RAVAN's source policy.

## 3. Get RAVAN
```powershell
cd D:\
git clone https://github.com/RohanChoudhary-Capsitech/ravan-ai.git "RAVAN AI"
```

## 4. Start it
In the RAVAN AI folder run `.\ravan init` the first time, and `ravan` after that. Or double-click **`Start RAVAN.cmd`** in the RAVAN AI folder. The first start takes a few minutes (it installs Python
and web packages and builds the page); later starts take seconds. Your browser opens http://127.0.0.1:8765.
Keep the black window open while you use RAVAN; closing it stops RAVAN.

The same from PowerShell: `powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Open`

Then open **AI Research Team** (Advanced view) to see that your researchers are found and signed in.

## 5. Bring your data from the old computer
On the **old** computer:
1. Open RAVAN → **Business Profile** → **Backups** → **Back up now**.
2. Copy the newest `ravan-YYYYMMDD-HHMMSS.db` file (and the `.json` next to it) from `RAVAN AI\data\backups\` to a
   USB stick or your private cloud drive. It contains your clients and business details, so don't share it.

On the **new** computer:
1. Start RAVAN once (step 4) so the `data\backups` folder exists, then copy the file into `RAVAN AI\data\backups\`.
2. Refresh **Business Profile** → **Backups**, find that backup and press **Restore**. RAVAN saves a safety backup of
   the new computer's data first.

This brings clients, notes, sales progress, your business profiles and settings (including paused researchers).
Not included: the research logs in `workspace\runs\` (copy that folder too if you want them) and your AI tools'
sign-ins (step 2).

## Updating later
`ravan update` (it runs `git pull`, installs new packages and rebuilds the page when something changed).

## Problems
- **"Python … is not installed" / "Node.js is not installed"**: the start window prints the `winget` command to run.
- **"ravan is not recognized"**: open a new terminal after `ravan init`, or run `.\ravan` inside the RAVAN AI folder.
- **Port 8765 already in use**: RAVAN is probably already running in another window. Or start it on another port:
  `powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Port 8780 -Open`
- **A researcher shows "not installed"**: see step 2, or set its `RAVAN_..._EXE` variable.

## For development
- `cd frontend; npm run dev` opens http://127.0.0.1:5173, which proxies `/api` to the backend on port 8765.
- Tests: see [TESTING.md](TESTING.md).
- `data/ravan.db` holds everything you curate and is git-ignored; `workspace/runs/<task>/` keeps raw prompts and agent output per task.
