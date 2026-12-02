# Source policy
Based on `docs/research/PLATFORM_AUTOMATION_MATRIX.md` and `SOURCE_REGISTRY.json` (research date 2026-12-02). Those files were validated before use: their evidence labels (C-T, C-D, R, A) were kept, and nothing labelled R or A is treated as confirmed here.

## Rules (enforced in `prompts/_common.md` and by code design)
1. Agents use public web search and public pages only. No logins, no CAPTCHA or paywall bypass.
2. **LinkedIn, Discord, X, Reddit**: never automate a logged-in account. Only public search results, or posts and URLs the owner pastes in (manual import). LinkedIn prohibits automated access (C-D). Discord prohibits self-bots and scraping (C-D). Reddit's free API excludes commercial use (R). X reads are paid (R).
3. Record every unreachable source in `access_limitations`. **A blocked source is not "no opportunities"**, and the UI shows the limitations next to every run.
4. Store only what a lead needs: the URL, dates, a short evidence quote, and public business contact channels. No bulk profiles of individuals.
5. RAVAN never contacts anyone. Outreach is a human action.
6. A public endpoint responding is not permission. Optional collectors (backlog B-10: TED, UK Find a Tender, Bluesky searchPosts, Discourse JSON) are enabled only after their terms are reviewed and noted here.

## Source status
| Source | Agent research | Direct collector | Terms reviewed |
|---|---|---|---|
| TED (EU) | allowed | candidate (anonymous API, public reuse C-D) | partially (C-D) |
| UK Find a Tender | allowed | candidate | no (A) |
| Bluesky search | allowed | candidate | no — developer guidelines unread |
| Unity Discussions / Defold (Discourse JSON) | allowed | candidate | no |
| itch.io boards | allowed | RSS only; robots.txt disallows `/search` (R) | no |
| Reddit | public search results only | **no** | commercial API needs a contract (R) |
| LinkedIn, Discord | public search results / manual paste only | **prohibited** | C-D |
| X | public search results only | no (paid) | R |

Observed in Phase 0 (Claude run): reddit.com is unreachable by WebFetch, tendersontime.com returned 403, and some RFP PDFs could not be text-extracted.
