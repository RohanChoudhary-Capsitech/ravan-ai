# Known limitations (2026-12-02)

## Agents
- **Usage quotas are the binding constraint.** Every run spends the owner's plan quota. Claude reported about USD 3.20 API-equivalent for one benchmark run (26 turns); on a Pro plan that is quota, not a bill. Codex hit its 5-hour ChatGPT limit during Phase 0.
- **Codex** must use the desktop app's CLI (found through `CODEX_CLI_PATH`). The `~/.codex/.sandbox-bin` copy cannot start its web tool. The owner's `config.toml` model (`gpt-5.4-mini`) is rejected for ChatGPT sign-in, so RAVAN runs Codex with `--ignore-user-config`. Runs take about 9 minutes.
- Leads with an unknown publication date can still score high (freshness is only 20 of 100 points). Calibration is pending.
- **Antigravity**: works for searches since agy 1.5.23 (see AGENT_CONNECTIVITY_REPORT.md), but a search takes about 10 minutes, and tool approvals it can't get are still soft-denied (exit 0), so an "empty but successful" run must not be read as "no opportunities".
- Agents only *say* which sources they searched. Source restrictions are prompt-level, not enforced.
- Claude reports progress only at the end (stream-json is B-14). Codex progress is streamed.

## Business View
- The usability acceptance test has not been done with a real non-technical user yet (see UX_BUSINESS_VIEW.md).
- "Find Clients" runs every ready agent (currently Claude and Codex). Each search spends both plans' quota (~USD 3–4 Claude API-equivalent; Codex runs about 9 minutes).
- Claude shows only stage-level progress (no live search count) until stream-json is wired in (B-14).
- Outreach drafts are templates, not AI-written. An "improve with AI" option is backlog.
- "Why contact them" for existing leads is the agents' original wording; plain-language wording applies to new searches (prompt updated).
- Card dragging on the Sales Progress board was not exercised in the browser (it would have changed real records); the move API is tested.

## Product
- Not built yet: Pipeline board, Outreach Studio, Knowledge Base, watchlist re-checks, benchmark mode (backlog B-02 to B-13).
- Duplicate "merge" records the decision but does not re-parent evidence (B-07).
- Running tasks die if the server stops. They are marked `interrupted` and can be retried, but not resumed mid-run (the CLIs' own session resume is not wired in).
- Scoring weights are a first guess. They need calibration from the Phase 5 pilot.
- No frontend automated tests yet (B-11).

## Sources
- Reddit is unreachable by Claude's WebFetch; tendersontime.com returned 403; some RFP PDFs cannot be extracted. These show up per run as access limitations. (RAVAN's own quote checker reads text PDFs; scanned-image and password-protected PDFs are reported as "could not check".)
- LinkedIn, Discord and X are manual or public-search only, by policy.

- Repeating searches run only while RAVAN is open. A search that came due while it was closed runs once, about a minute after RAVAN starts. Each run uses the agents' subscription quota like a manual search.
- The quote checker does not use a system or corporate proxy (for the address check to hold). On a network that only allows web access through a proxy, quotes show "could not check"; the AI researchers are not affected.
