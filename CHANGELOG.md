# Changelog

## Unreleased
### Added
- Optional Agent-Reach fallback for the quote check: pages RAVAN can't read (JavaScript job boards) are re-read with Agent-Reach's web reader when it is installed. It can only upgrade "could not check" to match/partial. Its logged-in channels are not used.
- Mobile Gaming Clients campaign (docs/CAMPAIGNS.md): five one-click searches on Find Clients and the Dashboard (clients now, studios, publishing partnerships, porting projects, future opportunities), driven by a mobile-gaming playbook with the target services and customers, query library, sources, qualification rules and exclusions. Results open by type; "Download report" gives the standard research report (coverage, rejected candidates, duplicates, limitations, recommended actions).
- Game facts on every result: platform (Android / iOS / both), genre, engine and project size, as stated by the source; shown on cards, used in outreach drafts, and filterable under Clients > More filters, together with country, service and "budget stated".
- Setting "Also show revenue-share projects" (off by default).
- Clients > "Add from a link": paste a post you found yourself (for example a LinkedIn post behind the login wall) and its words; it is scored, de-duplicated and shown as found by you.
- Find Clients > "Only search these websites": limit a search (or a repeating search) to websites such as itch.io or reddit.com/r/gameDevClassifieds. Results from other websites are rejected, not saved.
- Business Profile > "AI researchers RAVAN may use": pause Claude, Codex or Antigravity; a paused researcher never starts.
- "Add from a link" picks up email addresses in the pasted post as contact details.
- Finding the AI tools on a new computer: tools installed while RAVAN is running are found without a restart, and the Codex app is found again after an update moves it.
- Antigravity works as a researcher (agy 1.5.23) and joins team searches. A finished report printed just before the time limit is kept instead of thrown away, agy's own limit is set below RAVAN's, and Google redirect links are resolved to the real page.
- Sign in through RAVAN: `ravan login`, a sign-in step in `ravan init`, and a Sign in button under Business Profile > AI researchers. Each starts the tool's own sign-in (`codex login`, `claude auth login`); RAVAN never sees passwords or tokens.
- AI Usage page (sidebar): per AI researcher, how many searches finished or stopped at the usage limit, time spent, API-equivalent price, a daily chart, and whether it is probably at its limit right now.
- `ravan uninstall` (asks first, can keep a copy of your data); `ravan update` lists what is new. `ravan stop` only stops its own install, never another RAVAN copy on the same port.
- `ravan stop`; setup shows numbered steps and download progress; `ravan` while RAVAN is already running just opens it.
- One-line install: `irm …/scripts/install.ps1 | iex` installs Git if missing, downloads RAVAN and runs `ravan init`.
- `ravan` command: `ravan init` sets up a new computer (installs Python and Node.js if missing, after asking), adds `ravan` to your PATH and starts RAVAN; `ravan update` pulls the latest version; `ravan agents` lists the AI researchers found.
- Search History page in the sidebar: every search so far, grouped by day.
- `Start RAVAN.cmd`: double-click to start. The start script now checks for Python and Node.js, installs new packages after a `git pull`, rebuilds the page when it changed, and can open the browser (`-Open`) or use another port (`-Port`). docs/SETUP_WINDOWS.md explains setting up another computer and moving your data with a backup.
- Every search now looks for public LinkedIn posts through web search (site:linkedin.com/posts …). Login-walled posts are never opened; their links are listed under sources that could not be read.
### Changed
- Antigravity now double-checks clients instead of searching (a search takes it about 10 minutes). It is picked first for second checks and only searches when no other researcher is ready.
- Antigravity's sign-in is now checked (with `agy usage`): Business Profile shows "Signed in" and the quota left instead of "RAVAN can't check its sign-in".
- Antigravity: RAVAN now reads agy 1.5.x print output (the answer is in "response"). LinkedIn's HTTP 999 block counts as "the site blocks automatic reading".
- Saving settings only changes the settings that were sent.
### Fixed
- Mobile Gaming Clients searches excluded Upwork because the general "Find Clients Now" instructions do; the campaign now allows Upwork explicitly (never as the only source), as the brief asked.
- A search could fail with "database is locked" when another search finished at the same time: the quote checker held the database open while downloading slow source pages. It now downloads first and saves all results in one quick write (regression test added).
- Clients > More filters opened as a floating panel that ran off the screen and covered the search box and client cards; it now opens below the filter row.
### Security
- Quote checker: closed the DNS-rebinding gap. Downloads now connect to exactly the IP address that passed the public-address check, a host that resolves to any private address is refused, and system proxies are not used by the checker. HTTPS certificate checking is unchanged. All 25 real quotes re-checked with identical results. 2 new tests (78 total); the pinning test fails against the old code.
### Added
- The quote checker now reads PDFs (tenders, company filings) with pypdf (free, BSD-3): up to 15 MB and 80 pages. Scanned-image, password-protected and broken PDFs are reported as "could not check". Detected by content type or the `%PDF-` header, so PDFs without `.pdf` in the URL work too. The real NSE India filing that could not be checked before now shows "Quote found on the page". 5 new tests (76 total).
### Added
- UI tests (B-11): 12 Playwright tests (`npm run test:ui`) covering the main Business View flows against a throwaway database and a test-only fixture agent (`RAVAN_FIXTURE_AGENT=1`), using the installed Edge. Any JavaScript error fails a test.
### Fixed
- Two backend tests failed on a fresh clone because they read real prospect data that is not in git; they now skip with a clear reason.
### Changed
- New look: clean white-and-blue design by default (blue accents, white cards with soft shadows, rounded buttons, a glowing dashboard header, blue logo). Dark mode is still one click away (moon icon, bottom-left) and is now navy-blue. People who had the old purple dark theme saved start on the new light design.
### Added
- Duplicate merge (B-07): a client panel shows "Possibly the same client" with "Same client: combine into this one" and "Not the same". Merging moves the other entry's quotes, notes, search links, history and second-AI check, fills missing details (deadline, budget, contacts...), keeps the further sales stage and your own check, and removes the other entry. Its link is remembered, so later searches that find it update the kept client. A full copy of the removed entry stays in the history. `POST /api/duplicates/{id}/merged?keep=<lead id>`. 3 new tests (71 total).
- Second opinion (B-03): "Ask another AI to double-check" on a client panel starts a verification run on a researcher that did NOT find the client (`POST /api/leads/{id}/reverify`). It opens the source itself and reports confirmed (with its own quote; notes a different deadline), disputed (with the reason) or could-not-decide. Shown in a "Second opinion" section and on client cards. It never sets "Checked by you", never changes "Found by", and is never listed as a search. Refused when every ready researcher already found the client. 6 new tests (68 total).
- Repeating searches (B-05, B-08): on Find Clients choose "Repeat every day / every week" next to Start. The search runs now and then again on schedule; a "Repeating searches" list offers Run now, Pause/Resume and Delete. An in-app scheduler checks every 5 minutes while RAVAN is open; a run missed while RAVAN was closed happens once, a minute after it opens; a saved search never starts while its previous run is still going. Searches started by one are labelled with its name. `GET/POST /api/campaigns`, `PATCH/DELETE /api/campaigns/{id}`, `POST /api/campaigns/{id}/run`. 5 new tests (63 total).
- Backups (B-09): a full copy of the database is saved once a day at startup, on demand ("Back up now" on Business Profile), and before every restore, so a restore can be undone. Newest 10 kept in `data/backups/` with a manifest (clients, notes, size). Restore checks the file's integrity first and is refused while a search is running. `GET/POST /api/backups`, `POST /api/backups/{name}/restore`.
- Quote checker (B-03a): after every search RAVAN opens each source page itself (no AI) and checks the agent's quote is really there: found / similar words / NOT found / could not check. Shown on the client panel (with a re-check button) and as a warning on client cards when a quote is not found. Public http(s) hosts only (private, loopback and link-local addresses refused, every redirect re-checked), 15 s timeout, 3 MB limit, non-ASCII URLs encoded; 403/401/429, PDFs, login/JavaScript-only pages and legacy summary imports are reported as "could not check", never as failures. `POST /api/leads/{id}/check-quotes`, `POST /api/evidence/check`. First run on the 25 stored quotes: 17 found word for word, 0 not found, 8 could not be checked.
- "Found by" label on every client card and detail panel (Claude / Codex / Antigravity / Imported; several labels when more than one agent found the lead) and a "Found by" filter on Clients.

## 0.2.0 — 2026-12-02 — Business View
### Added
- Business View (default) for non-technical users: a Dashboard with 8 clickable business metrics and today's recommended actions; Find Clients (3 searches, 5 topic presets, one-click team search); Clients (cards + plain-language detail panel); Sales Progress board; Business Report with CSV export and print/PDF; Business Profile. Advanced view keeps every technical page under "Agent operations".
- First-run setup: services, client types, work mode (personal/agency/both), then start. Can be skipped or rerun.
- Team search (`POST /api/searches`): every agent with confirmed web research runs the same search in parallel.
- Real research stages per task (`searching`, `checking`, `organising`, `done`) shown as plain-language progress; live Codex web-search count.
- Priority (high/medium/low/closed) derived from the deterministic score and gates; budget parsing that sums only explicitly stated, currency-tagged budgets.
- Recommended actions: deadlines within 21 days, clients worth contacting, follow-ups due, re-found leads, prospects worth researching.
- Outreach drafts from Business Profile facts only (`[placeholders]` for unknowns), follow-up dates, "mark as contacted".
- Additive DB migrations (`tasks.stage`, `tasks.batch_id`, `leads.follow_up_on`, `leads.outreach_draft`, `settings`, `lead_tasks`).
- 16 new backend tests (38 total).
### Fixed
- Concurrent dashboard requests could corrupt reads (500 / JSONDecodeError) because API threads shared one SQLite connection. Now one connection per thread; regression test added.
- "Clients found by this search" missed leads that were already known; now tracked in `lead_tasks` (backfilled).
- Removed the placeholder display names I had put into the profiles in 0.1.0; they appeared in outreach drafts as if real.

## 0.1.0 — 2026-12-02 — Phase 0 + Phase 1 vertical slice
### Added
- Phase 0 validation of the Claude Code, Codex and Antigravity CLIs, plus a controlled benchmark (`docs/AGENT_CONNECTIVITY_REPORT.md`, `workspace/benchmark/`).
- Provider layer for the three CLIs in documented non-interactive modes, with restricted tools and a per-task workspace.
- Task runner: real subprocesses, timeout, cancellation (process-tree kill), heartbeat events, SSE stream, restart recovery (`interrupted`), retry.
- `ravan.report.v1` agent contract (JSON Schema + Pydantic) and the legacy Global Lead Report Standard v1.0 importer.
- Ingest: canonical-URL dedup, idempotent imports, cross-agent merge that keeps evidence and attribution, cross-source duplicate candidates, deterministic type-specific scoring, hard gates, no auto-VERIFIED.
- Engines A/B/C as prompt templates (`prompts/`).
- UI: Command Center, Client Hunter, Lead Generator, Opportunity Radar, Tasks & Runs, Leads (filters + detail drawer with evidence, review actions, notes, score override, history), Agents (live checks), Settings (profiles, import). Dark and light themes.
- 21 backend tests; documentation set and ADRs 0001–0005.
- Research files from 2026-12-02 preserved in `docs/research/`.
