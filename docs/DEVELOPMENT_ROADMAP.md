# Development roadmap and backlog

## Phases
| Phase | Scope | Status |
|---|---|---|
| 0 Research & validation | Research files reviewed, three agent CLIs validated, benchmark, ADRs, reuse assessment | **Done** (Codex benchmark blocked by quota; see AGENT_CONNECTIVITY_REPORT.md) |
| 1 Vertical slice | Profiles -> objective -> agent -> real run -> validated JSON -> SQLite -> UI review with evidence | **Done** |
| 2 Core discovery | The three engines exist as prompt templates sharing one pipeline. Still to do: campaigns, watchlist re-checks, independent verification | Partly done |
| 3 Interface & workflow | Command Center, Leads + drawer, Agents, Tasks, Settings done. Still to do: Pipeline board, Outreach Studio, Knowledge Base | Partly done |
| 4 Reliability | Scheduling, backups, usage tracking, UI tests | Not started |
| 5 Pilot | 2-week measured pilot (genuine leads, false positives, duplicates, review time) | Not started |

## Prioritised backlog
| ID | Item | Why now | Size |
|---|---|---|---|
| ~~B-01~~ | ~~Codex re-run~~ **Done** (Codex working). Antigravity still open | | |
| ~~B-02~~ | ~~Pipeline board~~ **Done** (Sales Progress, 0.2.0) | | |
| ~~B-03~~ | **Done** (second opinion, `backend/app/verify.py`, `prompts/verification.md`). Deliberate change: agreement does NOT set VERIFIED; the verdict (confirmed / disputed / inconclusive) is shown beside the owner's own check. Original note: Independent verification mode: "Re-verify" on a lead starts a task on a *different* agent with a verification prompt; agreement -> VERIFIED, contradiction -> flag | Lets VERIFIED come from a second agent, not only the owner | M |
| ~~B-03a~~ | **Done** (quote checker, `backend/app/quotecheck.py`). PDF text extraction added with pypdf; connections pinned to the checked IP (DNS-rebinding guard). Original note: Deterministic evidence check: fetch the source URL and confirm the quote appears (done by hand in Phase 0: 5/6 radar quotes matched exactly). Needs an SSRF guard (public hosts only, no redirects to private IPs), a size limit and a timeout. Also: percent-encode non-ASCII URLs, extract text from PDFs, and report 403s as 'cannot check', not as failures (seen in the 2026-12-02 team search: 8/11 matched, 3 could not be checked) | Cheap, agent-free verification signal; catches fabricated quotes | S |
| B-04 | Benchmark mode: the same objective on N agents, results compared side by side | Agent choice should be based on data | M |
| ~~B-05~~ | **Done** (saved/repeating searches, `backend/app/campaigns.py`). Original note: Campaigns: saved objective + engine + agent + sources + freshness, run on demand | Removes retyping; prerequisite for B-08 | S |
| B-06 | Outreach Studio: draft (via agent) -> edit -> approve -> copy; manual "contacted" tracking. Never sends | High owner value; uses existing profile facts | M |
| ~~B-07~~ | **Done** (`backend/app/merge.py`). Original note: Duplicate merge that re-parents evidence and notes (today "merge" only records the decision) | Data hygiene | S |
| ~~B-08~~ | **Done differently**: an in-app scheduler thread (runs while RAVAN is open; one catch-up run after a missed slot). Still open: optional Windows autostart at login so searches run without opening RAVAN. Original note: Scheduled discovery via Windows Task Scheduler calling `POST /api/campaigns/{id}/run` | Scheduled mode; needs B-05 | S |
| ~~B-09~~ | **Done** (`backend/app/backup.py`, Business Profile > Backups). Not done: copying backups to another drive. Original note: Backup/restore: `sqlite3.backup()` snapshot + manifest, keep the last N (ClipCrop pattern) | Protect curated data | S |
| B-10 | Optional free collectors (TED, UK FTS, Bluesky, Discourse JSON) after terms review, feeding the same ingest | Procurement carries agency-sized budgets | M |
| ~~B-11~~ | **Done** with Playwright only (12 tests; plain functions are tested in Playwright too, so no Vitest). Original note: Vitest + Playwright smoke tests for the UI | Regression safety | M |
| B-12 | Watchlist re-check schedule per lead (interval + escalation when intent strengthens) | Opportunity Radar follow-through | M |
| B-13 | Knowledge Base (portfolio, case studies, pricing) as structured profile extensions | Better fit judgements and outreach | S |
| B-14 | Stream Claude progress (`--output-format stream-json`) to show searches live | Today Claude reports only at the end | S |
| ~~B-15~~ | **Done** (AI Usage page, `backend/app/usage.py`): per researcher searches, finished / stopped by usage limit / other problems, time, steps, API-equivalent price, tokens, daily chart, "probably at its limit now". It cannot see the plan's remaining quota | | |
