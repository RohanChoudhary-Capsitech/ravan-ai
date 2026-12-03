# RAVAN AI
**Research, Anticipation, Verification, Acquisition & Networking**
*Beyond leads. Ahead of demand.*

A local-first personal business-development OS. It sends research tasks to the AI agents you already use (Claude Code, OpenAI Codex, Google Antigravity), validates what they return against a strict evidence contract, deduplicates and scores it, and gives you one place to review, shortlist and track opportunities. It never contacts anyone on your behalf.

## Quick start (Windows)
In PowerShell (installs Git, Python and Node.js if missing, after asking; downloads RAVAN; starts it):
```powershell
irm https://raw.githubusercontent.com/RohanChoudhary-Capsitech/ravan-ai/main/scripts/install.ps1 | iex
```
Or, with Git already installed:
```powershell
git clone https://github.com/RohanChoudhary-Capsitech/ravan-ai.git "D:\RAVAN AI"
cd "D:\RAVAN AI"
.\ravan init
```
After that, type `ravan` in any terminal to start it. Or double-click **`Start RAVAN.cmd`**. It installs what is missing, builds the page and opens http://127.0.0.1:8765.
Setting up another computer, or moving your data to it: [docs/SETUP_WINDOWS.md](docs/SETUP_WINDOWS.md).

1. **Settings**: fill in your personal and agency profiles. Leave anything you have not decided blank; agents treat it as unknown.
2. **Client Hunter / Lead Generator / Opportunity Radar**: write an objective, pick an agent, then **Run research**. The live log shows the real process.
3. **Leads**: filter, open a lead, read the evidence quote and source, then shortlist, watch, verify, reject or add notes.
4. **Settings → Import** accepts reports from agents' own scheduled tasks or older reports (Global Lead Report Standard v1.0).

## What works today
See [docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) and [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Docs
[Architecture](docs/ARCHITECTURE.md) · [Agent connectivity](docs/AGENT_CONNECTIVITY_REPORT.md) · [Data schema](docs/DATA_SCHEMA.md) · [Source policy](docs/SOURCE_POLICY.md) · [Security & privacy](docs/SECURITY_AND_PRIVACY.md) · [Roadmap & backlog](docs/DEVELOPMENT_ROADMAP.md) · [Testing](docs/TESTING.md) · [Tech stack](docs/TECH_STACK.md) · [Open-source reuse](docs/OPEN_SOURCE_REUSE.md) · [Requirements](docs/PRODUCT_REQUIREMENTS.md) · [ADRs](docs/adr/) · [Changelog](CHANGELOG.md)

Original source research (2 Dec 2026) is in `docs/research/`.
