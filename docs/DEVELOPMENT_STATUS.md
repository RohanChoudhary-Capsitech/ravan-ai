# Development status — 2026-12-02

## Milestone 2: Business View — done (see UX_BUSINESS_VIEW.md, CHANGELOG 0.2.0)
Dashboard, Find Clients (team search), Clients, Sales Progress, Reports, Business Profile and first-run setup are built; Advanced view keeps the technical pages. 38/38 backend tests pass. The frontend builds with 0 type errors and 1 lint warning. Walked through by the developer in the in-app browser; a real non-technical user test is still outstanding.

**Live team search from the UI** (S20261202-160700-6ea8, Find Potential Customers, Gamification): Claude and Codex ran in parallel, Codex for 113 s and Claude for 166 s. They found **11 potential customers** (Codex 5, Claude 6), 14 exclusions, 26 sources searched and 5 inaccessible. All 11 are typed as potential customers with buying intent unknown or none. NIIT Learning Systems was found by both agents at different URLs and flagged as a duplicate candidate. Quote check: 8/11 verbatim on the live page; 3 could not be checked (two sites returned 403, one PDF); 0 mismatches. The "checking" and "organising" stages last only milliseconds, so users mostly see "searching" and then the result.


## Milestone: Phase 0 + Phase 1 vertical slice — done
| Area | State | Evidence |
|---|---|---|
| Research files reviewed and preserved | Done | `docs/research/` (6 files); used for the source policy and the legacy import |
| Agent validation | Claude **working**; Codex **integrated, blocked by quota**; Antigravity **integrated, timed out** | `docs/AGENT_CONNECTIVITY_REPORT.md` |
| Profiles (personal/agency) | Implemented, tested | Settings page; services from the brief, everything else blank (unknown) |
| Research task -> real agent -> structured output -> validation -> storage -> UI | **Implemented and run for real** | Tasks below |
| Legacy import (Global Lead Report Standard v1.0) | Implemented, tested, idempotent | 3 leads imported; re-import = 0 new |
| Dedup, gates, scoring, no auto-verify | Implemented, tested | 21/21 pytest |
| Lead review (shortlist, watch, verify, reject, archive, notes, override) | Implemented | Lead drawer; API tested |
| Frontend build | Passes `tsc -b` + Vite build; oxlint: 0 errors, 8 warnings | |

## Real runs through the app (Claude)
| Task | Engine | Duration | Result |
|---|---|---|---|
| T20261202-151558-6c4abe | Client Hunter, 6 named sources | 247 s, 42 turns | 0 qualifying, 13 reasoned rejections, 6 access limitations |
| T20261202-152156-dae537 | Opportunity Radar, agency profile | 130 s, 18 turns | **6 emerging signals** (e.g. NJD Games $1.1M seed 2026-11-25; Runes Studio €2M 2026-12-01; Lambda Studios $1.3M, Roblox -> Steam 2026-11-12), 8 rejections, 3 limitations |

| T20261202-153845-5b9733 | Client Hunter, **Codex** | 524 s | **5 active requirements** (2 open government tenders with deadline 2026-12-17, a Good Game Studios freelance Unity-port lead, a Twine fixed-price prototype, a Reddit MYR 5,600 contract), 10 rejections |

Codex quote check: 4/5 confirmed verbatim on the live pages; Reddit could not be fetched.

Spot check of the 6 signals: for 5 of them, the live source page contains the evidence quote verbatim. The sixth (thesaasnews.com) could not be fetched because of a local Python TLS certificate error, so it is unconfirmed, not disproved.

## What the data says so far
- Public **active requirements** are scarce on forums: two Claude runs found none there that passed the rules. **Codex found 4 confirmed ones**, mainly on national procurement portals (Sweden, Ireland) and studio career pages. Running agents in parallel beats picking one.
- **Emerging signals** (funding, launches, platform moves) are plentiful and verifiable. They are not buyers: the agent itself flagged in-house hiring and cumulative funding as alternative explanations.
- Bluesky cannot be searched through the web (JS/login), and UNGM search is POST-only. These are exactly the sources where small API collectors (B-10) would add coverage at no cost.

## Blockers
- Codex: resolved (the app CLI is used; the quota reset). Runs take about 9 minutes.
- Scoring: leads with an unknown publication date can still score 84. Freshness counts only 20 points, so unknown dates need a stronger penalty (calibration item).
- Antigravity headless: no documented web tool; 15-minute timeout with no output. Fallback: native scheduled task -> JSON -> Import.

## Next milestone (Phase 2/3 core)
B-01 Codex retest -> B-02 Pipeline board -> B-03/B-03a verification (agent + deterministic quote check) -> B-05 Campaigns -> B-06 Outreach Studio -> B-09 Backups. See `DEVELOPMENT_ROADMAP.md`.
