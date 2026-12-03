# RAVAN AI
**Research-driven Autonomous Venture Analysis Network**
*Beyond leads. Ahead of demand.*

A local-first personal business-development OS. It sends research tasks to the AI agents you already use (Claude Code, OpenAI Codex, Google Antigravity), validates what they return against a strict evidence contract, deduplicates and scores it, and gives you one place to review, shortlist and track opportunities. It never contacts anyone on your behalf.

## Install (Windows 10 or 11)

### Before you start
- **winget** must work: run `winget --version` in PowerShell. If it fails, install "App Installer" from the Microsoft Store.
- Use **PowerShell**, not Command Prompt.
- An internet connection. Some office networks, proxies or antivirus tools block winget, npm or pip; if a download fails, try another network.
- A few hundred MB of free disk space (Python and web packages).

### One-line install
Open PowerShell and paste:
```powershell
irm https://raw.githubusercontent.com/RohanChoudhary-Capsitech/ravan-ai/main/scripts/install.ps1 | iex
```
It installs **Git, Python and Node.js** if they are missing (it asks before each one; answer winget's licence prompt
yourself), downloads RAVAN to `D:\RAVAN AI` (or `%USERPROFILE%\RAVAN AI` if there is no D: drive), sets it up, adds
the `ravan` command and opens RAVAN in your browser. To pick another folder, run
`$env:RAVAN_DIR = 'E:\Apps\RAVAN AI'` first.

While it works it shows each step (`[1/4]` … `[4/4]`, `>> Downloading and installing …`, `[done] …`) with the
download progress. The first install takes a few minutes, depending on your internet.

If it says *"open a new PowerShell and run this again"* after installing a tool, do exactly that. This is normal.

### Or, if Git is already installed
```powershell
git clone https://github.com/RohanChoudhary-Capsitech/ravan-ai.git "D:\RAVAN AI"
cd "D:\RAVAN AI"
.\ravan init
```

### Sign in to an AI researcher
RAVAN uses the AI tools you already have. You need at least one, signed in once:

| Researcher | Install | Sign in |
|---|---|---|
| Codex | Codex desktop app, or `npm install -g @openai/codex` | `codex login` |
| Claude Code | `irm https://claude.ai/install.ps1 \| iex` | run `claude` once |
| Antigravity | Antigravity installer | run `agy` once. It double-checks clients the others found ("Ask another AI to double-check"); it only searches when no other researcher is ready, because a search takes it about 10 minutes |

Then run `ravan agents` to see which ones RAVAN found and whether they are signed in.

**Signing in through RAVAN:** `ravan init` and `ravan login` offer to start each signed-out tool's own sign-in
(`codex login`, `claude auth login`), which opens the provider's sign-in page in your browser. In the app, use
**Business Profile → AI researchers RAVAN may use → Sign in**. You type your password only on the provider's own
page; RAVAN never sees it or stores any token.

### Everyday commands
| Command | What it does |
|---|---|
| `ravan` | start RAVAN and open it in the browser (or double-click **`Start RAVAN.cmd`**) |
| `ravan update` | get the latest version from GitHub, show what's new, then start |
| `ravan agents` | show which AI researchers are installed and signed in |
| `ravan login` | sign in to any AI researcher that is signed out (its own sign-in page) |
| `ravan stop` | stop RAVAN |
| `ravan uninstall` | remove RAVAN from this computer (asks first, offers to keep a copy of your data) |
| `ravan help` | list the commands |

**Uninstalling:** `ravan uninstall` explains what it will remove, asks whether to keep your data (it copies it to
`%USERPROFILE%\RAVAN AI data <date>`), and only continues when you type `UNINSTALL`. It stops RAVAN, removes the
`ravan` command and deletes the RAVAN folder. Python, Node.js, Git and your AI tools stay installed.

**Stopping RAVAN:** press **Ctrl+C** in the RAVAN window, close that window, or type `ravan stop` in any other
terminal. Repeating searches only run while RAVAN is running. Typing `ravan` while it is already running just opens
it in the browser again. Need a second copy on another port? `ravan -Port 8780` (stop it with `ravan stop -Port 8780`).

### Moving your data from another computer
Your clients, notes and business profile are **not** on GitHub; they stay on your computer.
1. Old computer: **Business Profile → Backups → Back up now**, then copy the newest `ravan-….db` and its `.json` from
   `RAVAN AI\data\backups\`.
2. New computer: put both files in `RAVAN AI\data\backups\`, then **Business Profile → Backups → Restore**.

Good to know:
- The two computers do **not** sync after that; each keeps its own data.
- Both use the same AI accounts, so they share the same usage limits.
- The backup holds your client data: delete the copy from the USB stick or cloud drive afterwards.
- Don't edit files inside the RAVAN folder, or `ravan update` can't update it.

Full guide and troubleshooting: [docs/SETUP_WINDOWS.md](docs/SETUP_WINDOWS.md).

## First steps
1. **Business Profile**: fill in your personal and agency details. Leave anything you're unsure of empty; it is treated as unknown, never guessed.
2. **Find Clients**: pick what to find and a topic, optionally limit it to certain websites, and press **Start**. Or use the one-click Mobile Gaming Clients searches.
3. **Clients**: open a client to read the evidence and the source, prepare a message and track your progress. Found something yourself, such as a LinkedIn post? Use **Add from a link**.
4. **Search History** lists every search; **Reports** summarises results. RAVAN never contacts anyone for you.

## What works today
See [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) and [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Docs
[Architecture](docs/ARCHITECTURE.md) · [Agent connectivity](docs/AGENT_CONNECTIVITY_REPORT.md) · [Data schema](docs/DATA_SCHEMA.md) · [Source policy](docs/SOURCE_POLICY.md) · [Security & privacy](docs/SECURITY_AND_PRIVACY.md) · [Roadmap & backlog](docs/DEVELOPMENT_ROADMAP.md) · [Testing](docs/TESTING.md) · [Tech stack](docs/TECH_STACK.md) · [Open-source reuse](docs/OPEN_SOURCE_REUSE.md) · [Requirements](docs/PRODUCT_REQUIREMENTS.md) · [ADRs](docs/adr/) · [Changelog](CHANGELOG.md)

Original source research (2 Dec 2026) is in `docs/research/`.
