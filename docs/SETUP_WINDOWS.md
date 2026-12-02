# Setup on Windows

## Requirements
- Python 3.12+ (tested on 3.14.10), Node.js 20+ (tested on 26.13), npm.
- At least one agent CLI, signed in once interactively:
  - Claude Code: `claude` (here: `%USERPROFILE%\.local\bin\claude.exe`). Check with `claude auth status`.
  - Codex: the CLI bundled with the Codex app (`%USERPROFILE%\.codex\.sandbox-bin\codex.exe`) or a standalone install. Check with `codex login status`.
  - Antigravity: `agy` (`%USERPROFILE%\.gemini\bin\agy.exe`). Sign in by running `agy` once interactively.
  - To use a different path, set `RAVAN_CLAUDE_EXE`, `RAVAN_CODEX_EXE` or `RAVAN_AGY_EXE`.

## First run
```powershell
cd "D:\RAVAN AI"
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```
The script creates `.venv`, installs `backend/requirements.txt`, builds the frontend if `frontend/dist` is missing, and serves everything at http://127.0.0.1:8765. Add `-Rebuild` after frontend changes.

## Frontend development
```powershell
cd frontend; npm run dev
```
This opens http://127.0.0.1:5173, which proxies `/api` to the backend on port 8765.

## Data locations
- `data/ravan.db`: everything you curate. Back it up; it is git-ignored.
- `workspace/runs/<task>/`: raw prompts and agent output per task.
