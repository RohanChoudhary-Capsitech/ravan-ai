# LeadForge — Agent Feasibility Report
Research date: 2 December 2026 · Nothing was implemented, scheduled, purchased or sent.
Labels: **CONFIRMED** (tested or documented) · **REPORTED** (third party) · **PROPOSED** (untested design).

## 1. Verdict
A continuous discovery agent is **feasible and cheap ($0 software spend)** if it is limited to official APIs, RSS feeds, public JSON and procurement feeds. It is **not feasible to automate LinkedIn, Discord, X or Reddit** within their rules and the no-spend constraint. The expected yield of agency-sized leads from social and community sources is low. In this snapshot I found 3 qualifying community leads, none HOT. Procurement feeds should carry most of the value; community sources are a secondary stream for staff-augmentation and co-development leads.

## 2. Options compared

| Option | What it is good at | Limits (with evidence) | Cost | Reliability for daily discovery | Verdict |
|---|---|---|---|---|---|
| **Claude scheduled tasks** (this account) | Runs a full research prompt on a schedule in a fresh cloud session with web search/fetch; can write files and use the GitHub connector | CONFIRMED in this environment: scheduling tools exist; normal minimum interval is hourly; each run uses plan usage. CONFIRMED in this session: the cloud shell has **no outbound network** (package installs and curl are blocked), so collection must use the web fetch tool, not Python HTTP | $0 extra (plan usage) | Good for qualification and summaries; less deterministic for raw collection | **Use for qualification + digest** |
| **ChatGPT scheduled tasks** | Simple recurring prompts with notifications | CONFIRMED (OpenAI help centre): active-task caps by plan (3 Free/Go, 5 Plus, 10 Business/Edu, 15 Pro/Enterprise); tasks can't run more than once an hour; no webhook support | $0 extra | Fine for 1–3 low-volume searches; no structured storage | **Backup / second opinion** |
| **Antigravity 2.0** (Google) | Agent IDE with browser subagent and scheduled tasks | CONFIRMED (Antigravity docs/blog): scheduled tasks exist and are fixed to a Flash-tier model; browser subagent. Runs where the app runs (laptop must be on — ASSUMPTION). Browser automation of logged-in LinkedIn/Discord would breach their terms | $0 extra | Medium; tied to a desktop | **Use for building/maintaining the collector code, not for social browsing** |
| **n8n (self-hosted Community Edition)** | Visual workflows, RSS/HTTP nodes, schedules | CONFIRMED (n8n docs/FAQ): free when workflows are created and used only by your organisation; you host it. Needs a server (REPORTED ~4 GB RAM for small production) | $0 licence + hosting (a laptop/VPS) | High if hosted 24/7 | **Good alternative if someone will run a server** |
| **Custom Python agent** (stdlib + feeds) | Deterministic collection, dedupe and rules | You maintain it; needs somewhere to run on a schedule | $0 | High | **Core of the recommended design** |
| **GitHub Actions cron** (to run the Python collector) | Free scheduler + storage in a repo | ASSUMPTION (verify current GitHub plan quotas): free minutes on private repos; known behaviour that scheduled workflows in public repos are disabled after 60 days without activity | $0 within quota | High | **Recommended runner** |
| **Existing AI research agents** (deep-research tools, Perplexity-style) | One-off market scans | Non-deterministic, can't guarantee dedupe or source rules | $0–paid | Low for continuous monitoring | Ad hoc only |
| **Keyword alert services** (F5Bot, Syften) | Permitted Reddit/HN monitoring without your own API client | REPORTED: F5Bot free tier (email); one source says personal use only. Syften free = 1 keyword; paid from ~$19–30/month | $0 (F5Bot) | High for alerts | **Use F5Bot for Reddit, after checking its terms** |
| **Official platform APIs** | Bluesky search, Discourse JSON, HN Algolia, Mastodon tags | CONFIRMED (tested today): all returned data without keys | $0 | High | **Primary social inputs** |
| **Procurement feeds** | TED, UK FTS, UNGM, SAM.gov | CONFIRMED (TED docs): search is anonymous; others ASSUMED | $0 | High | **Primary value source** |
| **X API** | — | REPORTED: free tier is write-only; reads are pay-per-use | Paid | — | Excluded (spend) |
| **LinkedIn / Discord automation** | — | CONFIRMED (platform docs): bots/automated access prohibited (LinkedIn); self-bots and scraping prohibited (Discord) | — | — | Excluded (terms) |

## 3. Recommended architecture — simplest reliable version (PROPOSED)

```
            ┌──────────── deterministic, free ────────────┐        ┌──── LLM, existing subscriptions ────┐
 Sources →  │ Python collector (stdlib only)               │  JSON  │ Claude scheduled task (daily)        │ → Digest + drafts
 (official) │ runs on GitHub Actions cron (or n8n)         │ ─────► │ reads new_items.json via GitHub      │   for HUMAN review
            │  • TED API (CPV 72212911/72212190 + terms)   │  repo  │ connector; scores with the Global    │   (no auto-sending)
            │  • UK FTS OCDS, SAM.gov, UNGM alert e-mails  │        │ Lead Report Standard v1.0; writes    │
            │  • Bluesky searchPosts + aggregator feeds    │        │ leads.json + a short daily report    │
            │  • Unity/Defold Discourse JSON               │        └──────────────────────────────────────┘
            │  • Work With Indies RSS, HN Algolia monthly  │
            │  • Mastodon tag timelines (weekly)           │        Manual lane (human, 30–45 min/week):
            │  → normalise → dedupe (url hash) → rules     │        LinkedIn saved searches, Reddit
            │    (negative/positive term filters)          │        r/gameDevClassifieds, Discord #jobs,
            └──────────────────────────────────────────────┘        F5Bot alert e-mails → paste URLs into
                                                                    the same leads.json
```

Why this split:
- **Collection is code, judgement is LLM.** Feeds and APIs are deterministic and free; the LLM is used only for the noisy step (is this a paid, agency-suitable buyer?). That keeps LLM usage to one run a day.
- **The Claude cloud shell cannot make network calls** (confirmed this session), so it should not be the collector. It reads what GitHub Actions has already collected.
- **ChatGPT and Antigravity** stay as fallbacks: ChatGPT for a weekly cross-check prompt (within its task caps), Antigravity for writing and maintaining the collector code.

### Minimum viable rules (PROPOSED)
1. Keep a post only if it contains a positive-intent term AND no negative term (see SEARCH_QUERY_LIBRARY.json).
2. Drop items older than 30 days (90 days for tenders still open).
3. LLM scoring must quote the evidence sentence and mark anything unverified as "Not verified".
4. Human approval is required before any outreach. The agent only drafts.

### Expected operating cost (PROPOSED estimate, not measured)
- Software: $0. Hosting: $0 on GitHub Actions within free quota (verify), or a machine you already own for n8n.
- Human time: about 15 min/day reviewing the digest plus 30–45 min/week in the manual lane.

## 4. Risks and open questions
- **Yield risk (high):** community sources produced 0 HOT and 3 weak leads in this snapshot. Run a 2-week pilot and measure before investing more.
- **Policy drift:** Bluesky search access has reportedly changed during 2026 (host and pagination). Pin the tested endpoint and alert on failures.
- **Terms not fully reviewed:** Unity Discussions, Bluesky developer guidelines, itch.io, F5Bot, Work With Indies RSS reuse. Read these before going live.
- **Reddit:** stays manual unless Reddit grants commercial access (REPORTED: free tier is non-commercial; new requests may be closed).
- **Privacy:** store business contact channels only; avoid profiling individuals.

## 5. Suggested pilot (PROPOSED, 2 weeks, nothing built yet)
1. Week 1: run the TED + Bluesky + Unity Discourse queries manually once a day from the query library and log hits in COMMUNITY_LEADS.json format. This measures yield before writing code.
2. Week 2: if there are 3 or more WARM+ leads a week, build the Python collector (with Antigravity's help) and the Claude daily scoring task. Otherwise drop the social lane and keep procurement only.
