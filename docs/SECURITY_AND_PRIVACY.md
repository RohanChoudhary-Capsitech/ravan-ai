# Security and privacy

## Implemented
| Control | Where |
|---|---|
| Loopback-only server (`--host 127.0.0.1`) | `scripts/start.ps1` |
| Host-header allow-list (DNS-rebinding protection) | `main.py` `TrustedHostMiddleware`, tested |
| CORS limited to the local Vite dev origin | `main.py` |
| Subprocesses get argv lists, never a shell string; prompts go via stdin or argv, not interpolated into commands | `providers.py`, `runner.py` |
| No arbitrary terminal for the AI: Claude runs with `--tools WebSearch,WebFetch` only; Codex with `--sandbox read-only` and `--ignore-user-config` (the owner's personal plugins and MCP servers are not loaded); Antigravity without `--dangerously-skip-permissions`, so tool approvals are soft-denied | `providers.py` |
| Each task runs in its own folder, `workspace/runs/<task_id>` | `runner.py` |
| Prompt-injection defence: the prompt tells agents that page text is untrusted data, and agent output is accepted only as schema-validated JSON. Nothing in it is ever executed or followed by RAVAN | `prompts/_common.md`, `schemas.py` |
| Input validation on every API body (Pydantic, length limits, enums) | `schemas.py` |
| External links open with `rel="noreferrer noopener"`, and lead text is rendered as text (React escapes it) | frontend |
| Audit history of lead and profile changes | `audit` table |
| No automated outreach | no sending code exists |
| Secrets are never read: provider auth checks call the CLIs' own `auth status` / `login status` commands, and credential files are not opened | `providers.py` |
| `.gitignore` excludes `data/`, `workspace/runs/`, `.venv`, `.env*` | repo root |

## Data shared with cloud agents
A research task sends **the objective, the selected profile facts, and the source list** to the chosen agent's vendor (Anthropic, OpenAI or Google) under the owner's account. The lead database is never sent. Exception: "Ask another AI to double-check" sends that one lead's public details (title, company, source URL, dates, budget, claimed quote) to the second agent; never notes, sales stage or other leads. The task form says this before each run.

## Backups
`data/backups/` holds up to 10 snapshots (`sqlite3` online backup API) with a JSON manifest each: once a day at startup, on demand, and automatically before every restore so a restore can be undone. Backups stay on this computer and are git-ignored (`data/`). Restore accepts only RAVAN's own file names (no paths), checks `PRAGMA integrity_check` first, and is refused while a search is running. Backups are not encrypted, the same as the live database.

## Not yet implemented
- Redacting secrets from stored stdout/stderr. Today the CLIs do not print tokens; revisit if a provider starts to.
- Per-source allow-lists enforced in code. Today they are enforced in the prompt only, and an agent could ignore them. The run's `sources_searched` makes this visible.

## Quote checker (outbound requests)
RAVAN itself (not only the agents) now makes HTTP requests: after a search it fetches each lead's source URL once to confirm the quote. It sends only a GET with a generic RAVAN user agent, no cookies and no profile data. Only public http(s) hosts are fetched; loopback, private, link-local and other non-global addresses are refused, and every redirect is re-validated. Limits: 15 s timeout, 3 MB per page (15 MB and the first 80 pages for a PDF), 5 redirects. PDFs are untrusted input: they are parsed in memory by pypdf (text only, nothing is executed) and any parser error becomes "could not check". Every address the hostname resolves to must be public, and the download then connects to exactly that checked IP (`quotecheck._Pinned*`), so a second DNS answer pointing at a private address (DNS rebinding) is never used. The hostname is still sent for the Host header, TLS SNI and certificate verification. System proxies are deliberately not used by the quote checker, because a proxy would resolve the hostname itself and bypass the check.
