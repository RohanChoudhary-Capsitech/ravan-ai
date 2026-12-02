# Platform Automation Matrix
Research date: 2 December 2026. Labels: **C-T** confirmed by my own test today · **C-D** confirmed in the platform's docs · **R** reported by third parties · **A** assumption/untested.

| Platform / source | Official access route | Auth | Free tier & limits | Commercial use for lead-gen | Automated discovery permitted? | Feasibility | Cost | Frequency | Priority |
|---|---|---|---|---|---|---|---|---|---|
| Bluesky search | `api.bsky.app/xrpc/app.bsky.feed.searchPosts` | None for search today (C-T); app password for authenticated search | Free; limits not documented to me; ~3,000 req/5 min/IP (R) | Not reviewed (A) | Public API exists (C-T); terms check pending | High | $0 | 6–12 h | P1 |
| Bluesky author feeds (job aggregators) | `app.bsky.feed.getAuthorFeed` | None (R) | Free | Not reviewed (A) | Likely yes (A) | High | $0 | Daily | P1 |
| Unity Discussions | Discourse `/c/46.json`, `/tag/…json`, `.rss` | None for read (C-T) | Not stated | Forum terms not reviewed (A) | Public JSON/RSS served (C-T) | High | $0 | Daily | P2 |
| Defold forum | Discourse JSON | None (C-T) | Not stated | Not reviewed (A) | Public JSON (C-T) | High, low volume | $0 | Weekly | P3 |
| Godot forum | — | — | — | — | No jobs category (C-T) | n/a | — | — | P4 |
| Hacker News | Algolia HN API | None (C-T) | Free | Public API (C-D by common use; A for terms) | Yes (A) | High, ~0 yield for games (C-T) | $0 | Monthly | P3 |
| Mastodon (gamedev.place) | `/api/v1/timelines/tag/<tag>` | None (C-T) | Per-instance limits (A) | Instance rules vary (A) | Public API (C-T) | Medium | $0 | Weekly | P3 |
| itch.io community boards | Board RSS (`…/board/<id>/<slug>.rss`) | None (C-T) | — | No official API (R); robots.txt disallows `/search` (R) | RSS publicly offered (C-T); stale ordering observed | Medium | $0 | Weekly | P3 |
| Work With Indies | `/careers/rss.xml` + newsletter | None | — | Not reviewed (A) | RSS publicly offered (C-T: linked on site) | High | $0 | Daily | P1 |
| Reddit (r/gameDevClassifieds, r/forhire) | Reddit Data API (OAuth) | OAuth + approval | 100 QPM per client (R) | **Needs written approval + contract** (R) | **Not on free tier for commercial use** (R) | Low without contract | Contract (unpublished price) (R) | Manual 3×/wk | P3 |
| Reddit via F5Bot | Email/RSS alerts | Account | Free tier (R); one source says personal use only (R) | Check F5Bot terms (A) | Third-party service | Medium | $0–$9.99/mo (R) | Real-time email | P2 |
| X / Twitter | X API v2 | Paid credits | Free = write-only (R) | Paid | Paid only | Low | ~$0.005/post read (R) | Manual | P4 |
| LinkedIn | No third-party post-search API (R) | — | — | — | **Prohibited**: bots/automated access violate the User Agreement (C-D) | Manual only | $0 | Manual weekly | P3 |
| Discord | Bot API, only in servers that invite the bot | Bot token + admin consent | Free | Developer policy bans scraping/mining (C-D) | **Self-bots prohibited** (C-D); invited bot only | Low | $0 | Manual | P3 |
| TED (EU tenders) | `api.ted.europa.eu/v3/notices/search` + RSS | **None** for search (C-D) | Pagination up to 15,000 notices (C-D) | Public reuse intended (C-D) | Yes (C-D) | High | $0 | Daily | P1 |
| UK Find a Tender / Contracts Finder | OCDS APIs | None (A) | — | Public data (A) | Yes (A) | High | $0 | Daily | P1 |
| UNGM | Email alerts after registration | Account | Free (A) | — | Alerts (A) | Medium | $0 | Daily email | P2 |
| SAM.gov | Opportunities API | Free key (A) | Rate-limited (A) | Public data (A) | Yes (A) | Medium | $0 | Daily | P2 |
| Freelancer.com | Official API (A) | OAuth (A) | — | Check terms (A) | Via API only (A) | Medium | $0 (A) | Daily | P3 |
| GameDev.net / TIGSource / Unreal forums | Unknown | — | — | — | Not verified (fetch failed / truncated) | Unknown | — | Manual weekly | P3 |

## Rules the agent must follow (derived from the above)
1. Use only official APIs, RSS feeds, alert emails or public JSON that the site itself serves. Never automate a logged-in human account (LinkedIn, Discord, Reddit).
2. Respect robots.txt and rate limits; send a descriptive User-Agent; cache results; poll no more than the recommended frequency.
3. Store only the post URL, date, title, a short paraphrased summary and a public business contact channel. Do not bulk-store personal profiles.
4. The agent never contacts anyone. It drafts outreach for a human to review and send.
5. Reddit stays manual (or alert-only) unless Reddit grants a commercial agreement.
