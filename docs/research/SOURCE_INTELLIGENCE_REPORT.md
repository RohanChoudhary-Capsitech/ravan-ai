# LeadForge — Source Intelligence Report
Research date: 2 December 2026 · Scope: social media and community lead sources (Upwork excluded)
Companion files: SOURCE_REGISTRY.json · SEARCH_QUERY_LIBRARY.json · PLATFORM_AUTOMATION_MATRIX.md · COMMUNITY_LEADS.json · AGENT_FEASIBILITY_REPORT.md

Evidence labels used throughout:
- **CONFIRMED (tested)**: I called the endpoint or opened the page myself today and got a result.
- **CONFIRMED (documented)**: stated in the platform's own docs or help pages.
- **REPORTED**: from third-party articles; not verified against the platform.
- **ASSUMPTION / UNTESTED**: my inference or a proposal; needs checking.

---

## 1. Executive summary

1. **Social and community channels are mostly a freelancer market, not an agency market.** I inspected about 150 recent posts across Unity Discussions, Bluesky, Mastodon, itch.io, the Defold forum and Hacker News. They were dominated by self-promotion ("for hire"), unpaid or rev-share projects, and single-role contracts (one programmer, one artist). Requests to hire a whole *studio or team* were rare. I found one in 12 months of Bluesky results, and it was a year old.
2. **The proof of concept found 3 qualifying community leads, not 10, and none is HOT.** I am not padding the list (see COMMUNITY_LEADS.json).
3. **Bluesky is the best automatable social source today.** Its public search endpoint answered unauthenticated keyword queries in my tests, and job-aggregator accounts (Work With Indies, Remote Game Jobs) repost contract roles there.
4. **Reddit has the most relevant community (r/gameDevClassifieds), but it is the hardest to automate legitimately.** Free API access is limited to approved non-commercial use; a lead-generation tool is commercial use and needs a contract. My research tools were also blocked from reddit.com.
5. **LinkedIn, Discord and X are effectively manual-only** for this use case, because of terms (LinkedIn, Discord) or cost (X has no free read access).
6. **Agency-level budgets live in procurement feeds, not social media.** TED's search API is anonymous and free, and the previous lead report showed several 2026 game/gamification tenders worth €120k–€500k. The recommended architecture therefore weights procurement feeds plus Bluesky and Discourse forums, with Reddit and LinkedIn as human-in-the-loop channels.

---

## 2. Source evaluations (29 sources)

Priority scale: **P1** automate now · **P2** automate after a test · **P3** manual or weekly · **P4** skip.
"Opportunity frequency" is reported only where I measured it today.

### 2.1 Unity Discussions — Collaboration category (Commercial Job Offering tag) — P2
- **URL:** https://discussions.unity.com/c/collaboration/46 · tag feed https://discussions.unity.com/tag/commercial-job-offering
- **Audience:** Unity developers and small studios.
- **Typical buyer requirements:** single-role contracts (Unity programmer, tech artist, shader work, optimisation, bug fixing), occasional prototype or full-game requests.
- **Evidence of demand (CONFIRMED, tested):** the commercial-job-offering tag lists paid requests such as a contract optimisation job for a large strategy game (Jul 2026, marked closed), a remote Unity developer contract (Jun 2026), and a senior mobile game developer contract (Oct 2026).
- **Recent examples:** topic 1724062 (Boop, Unity contract, still open, last reply Sep 2026); topic 1739373 (Lastnight Studios, senior mobile contract, closed to new applicants 19 Oct 2026).
- **Measured frequency:** in the 30 most recent tag topics, about 9 looked like paid development work by title. They spanned May 2025 to Oct 2026, roughly 0.5 per month. The general Collaboration feed (30 topics, 22 Nov – 1 Dec 2026) had 0 qualifying paid buyer posts; most were self-ads or unpaid.
- **Agency suitability:** Medium-low (individual-contract framing).
- **Search method:** Discourse JSON (`/c/46.json`, `/tag/commercial-job-offering.json`, `/t/{id}.json`). CONFIRMED (tested): returned data without login.
- **API/feed:** Discourse `.json` and `.rss` endpoints (RSS ASSUMED from standard Discourse; JSON tested).
- **Limits / commercial use:** UNTESTED. I did not review Unity's forum terms for automated reading.
- **Access restrictions:** reading is public; replying needs an account. A moderator safety notice asks users to use proper channels.
- **Recommended frequency:** daily.
- **Limitations:** tags are applied inconsistently; many paid requests are not tagged.

### 2.2 Bluesky — public post search — P1
- **URL:** https://bsky.app · endpoint `https://api.bsky.app/xrpc/app.bsky.feed.searchPosts`
- **Audience:** indie developers, studios and game-industry job aggregators (many moved here from X).
- **Typical requirements:** contract programmers (Unity/Godot), lead programmers, porting engineers; occasionally "need a studio".
- **Evidence (CONFIRMED, tested):** an indie studio seeking a paid Unity lead programmer for a 2.5D mystery/horror puzzle game (15 Oct 2026); contract-role reposts from workwithindies.com and remotegamejobs.com through Nov 2026.
- **Measured frequency:** "looking for a game developer" returned 17 matches across all time, 2 of them relevant buyers in Sep–Oct 2026. "#gamedevjobs contract" returned 6 contract or mixed posts from 10 Oct to 17 Nov 2026, mostly art roles.
- **Agency suitability:** Medium-low (mostly individual roles); good for porting and co-development signals.
- **Search method / API:** `searchPosts?q=…&sort=latest&since=…`. CONFIRMED (tested): worked unauthenticated on `api.bsky.app` today. REPORTED: some 2026 articles say the old `public.api.bsky.app` host returns 403 for search and that unauthenticated search no longer supports cursor pagination. A free app password makes authenticated search available.
- **Free tier / limits:** free. Exact limits are not documented in what I read. REPORTED: about 3,000 requests per 5 minutes per IP.
- **Commercial use:** UNTESTED. Bluesky's developer guidelines were not reviewed in this session; check them before production.
- **Recommended frequency:** every 6–12 hours.
- **Limitations:** results contain many jokes and self-promotion, so an LLM or rule filter is needed.

### 2.3 Bluesky job-aggregator accounts (workwithindies.com, remotegamejobs.com, gamesjobsdirect) — P1
- **Method:** `app.bsky.feed.getAuthorFeed?actor=<handle>`, which is public. The pattern is CONFIRMED via search results that surfaced these accounts. The getAuthorFeed call for these handles was UNTESTED.
- **Value:** the accounts pre-curate contract roles, for example Remote Game Jobs reposting a 4-month Unreal contract on 17 Nov 2026 and a freelance outsourcing PM role on 9 Nov 2026.
- **Agency suitability:** Low-medium (staff augmentation).

### 2.4 Reddit — r/gameDevClassifieds — P3 (manual) / P2 if API approval is obtained
- **URL:** https://www.reddit.com/r/gameDevClassifieds/
- **Audience:** indie founders and small teams hiring; freelancers advertising. Uses PAID / FOR HIRE flairs.
- **Evidence (REPORTED, via a third-party newsletter citing post URLs):** paid composer posts from 27–28 Nov 2026 (for example about $100 per track, and about $1,000 for 3 songs). That proves activity and pricing levels, but those posts are for audio, not development.
- **Measured frequency:** not measured. Reddit blocked my tools.
- **Agency suitability:** Medium for small contracts; low for full agency projects.
- **API:** Reddit Data API, OAuth required. REPORTED (several sources): free access is 100 queries per minute per OAuth client and only for approved non-commercial use. Commercial use needs Reddit's written approval and a contract. Some sources report new free-access requests stopped on 31 Oct 2026 (unverified).
- **Commercial use:** a lead-generation tool for a paying agency is commercial use, so it is **not permitted on the free tier**.
- **Permitted alternative:** F5Bot keyword email alerts (free tier). REPORTED: one source says the free plan is for personal use only; check the terms first.
- **Recommended:** manual review 3× per week plus F5Bot alerts for 5–10 phrases.

### 2.5 Reddit — r/forhire ([Hiring] posts) — P3
Same API constraints as 2.4. REPORTED (a jobs blog): searching [Hiring] posts for Unity, Unreal, Godot or "gameplay" surfaces game work. Not measured.

### 2.6 Reddit — r/INAT — P4
A collaboration subreddit; mostly unpaid or rev-share by design (ASSUMPTION based on the subreddit's purpose, not measured). Skip.

### 2.7 Reddit — r/gamedev, r/Unity3D, r/godot, r/unrealengine — P4
Help and discussion communities; self-promotion rules restrict outreach (ASSUMPTION). Use only as a demand-research signal.

### 2.8 Hacker News — monthly "Freelancer? Seeking freelancer?" thread — P3
- **URL:** https://news.ycombinator.com/item?id=50716611 (December 2026)
- **API:** Algolia HN Search API, free and no key. CONFIRMED (tested).
- **Measured frequency:** a "game" keyword search inside the November and December 2026 threads found **0 buyer (SEEKING FREELANCER) posts**. All 4 hits were sellers.
- **Agency suitability:** low for games. Keep one monthly automated check, because it costs nothing.

### 2.9 itch.io — "Help Wanted or Offered" community board — P3
- **URL:** https://itch.io/board/10020/help-wanted-or-offered · RSS `…/help-wanted-or-offered.rss`
- **Evidence (CONFIRMED, tested):** a paid request on another itch.io board ("[Paid] Looking for Pixel Art Game Dev to Build a Game on Orbem Studio", about mid-Nov 2026).
- **Measured:** the board RSS returned 50 entries, all dated Jan–May 2024, so the feed may not reflect the newest posts. Of those 50, 1 was a clear paid request; most were unpaid, rev-share or for-hire.
- **Agency suitability:** Low.
- **ToS:** itch.io has no official public API for this (REPORTED). Its robots.txt disallows some routes such as `/search` (REPORTED). The RSS is offered publicly.
- **Recommended:** weekly RSS poll plus a check of the HTML "latest" listing.

### 2.10 itch.io Jobs board — P4
- Curated, paid full-time or contractor roles (REPORTED). No RSS; users have asked for one on the forum. Mostly employment, so skip.

### 2.11 Defold Forum — Work for hire — P3
- **URL:** https://forum.defold.com/c/work-for-hire (Discourse JSON CONFIRMED, tested)
- **Measured:** 30 topics spanning 2017–Sep 2026. About 10 were buyer requests, and the newest buyer request was from Apr 2025. Very low volume.
- **Agency suitability:** Low-medium (engine-specific HTML5/mobile work).

### 2.12 Godot Forum — P4 (no jobs channel)
- CONFIRMED (tested): the category list has no jobs, hiring or collaboration category. Not a lead source.

### 2.13 Unreal Engine Forums — P3 (unverified)
- The `categories.json` response was truncated. No jobs category appeared in the visible part. Needs a manual check of the "Community" section.

### 2.14 GameDev.net Classifieds — P3 (unverified)
- https://gamedev.net/classifieds/. The fetch failed (site error). Historically a classifieds board (ASSUMPTION). Check manually.

### 2.15 TIGSource Forums — Jobs/Collaborations — P3 (unverified)
- The fetch failed (site error). Check manually.

### 2.16 Work With Indies — P1
- **URL:** https://www.workwithindies.com · RSS `https://www.workwithindies.com/careers/rss.xml` (CONFIRMED: linked on the site) · weekly newsletter.
- **Content:** curated indie-studio roles, some of them contract.
- **Agency suitability:** Low-medium. Studios hiring contractors are candidates for co-development pitches.

### 2.17 Remote Game Jobs — P2
- Seen via its Bluesky account. Contract roles (Unreal capture artist, outsourcing PM, VFX, game designer) in Oct–Nov 2026. The site's own feed is UNTESTED.

### 2.18 Hitmarker — P4
- Mostly employment (REPORTED by a jobs blog). Skip for agency leads.

### 2.19 Mastodon — gamedev.place #gamedevjobs — P3
- Public tag timeline API, no key. CONFIRMED (tested).
- **Measured:** the 20 most recent posts (Mar 2025 – Nov 2026) contained 1 freelance project hire (a 2D artist, Mar 2026). The rest were studio staff announcements, full-time ads or job seekers.

### 2.20 X (Twitter) — P4 (automation) / P3 (manual)
- REPORTED: the free tier is write-only; reads are paid. Since Feb 2026, pay-per-use is the default for new developers, at about $0.005 per post read. Any automated read costs money, which conflicts with the no-spend rule.

### 2.21 LinkedIn — P3 (manual only)
- CONFIRMED (documented): LinkedIn's help centre lists using bots or unauthorized automated methods to access the services as a User Agreement violation. The public API does not offer post search for third parties (REPORTED).
- **Use:** a human runs saved searches ("looking for game development agency", "game dev partner", "gamification agency", "porting partner") weekly. No browser agents on a logged-in LinkedIn account.

### 2.22 Discord servers (e.g., Godot, Unity, indie dev servers with #jobs channels) — P3 (manual only)
- CONFIRMED (documented): Discord prohibits automating user accounts ("self-bots"). Its developer policy bans mining or scraping data. A bot can only read servers that invite it, with the admin's consent.
- **Use:** staff join servers and read #hiring channels manually. Optionally ask a server admin's permission to add a read-only alert bot.

### 2.23 TED — EU public procurement (CPV 72212911, serious games, gamification) — P1
- CONFIRMED (documented): searching and retrieving published notices is anonymous; no API key. Endpoint `https://api.ted.europa.eu/v3/notices/search`. RSS also exists.
- **Agency suitability:** High. Real budgets; earlier 2026 examples were €120k–€500k.

### 2.24 UK Find a Tender / Contracts Finder — P1
- Public OCDS-based APIs (ASSUMPTION from general knowledge; not tested this session). High suitability.

### 2.25 UNGM (UN Global Marketplace) — P2
- Free supplier registration plus email alerts (ASSUMPTION; not tested). Gamification/edtech notices appeared in 2026.

### 2.26 SAM.gov (US federal) — P2
- Free API key (ASSUMPTION; not tested). NATO and US gamification RFPs appeared via aggregators in 2026.

### 2.27 Freelancer.com — P3
- Has an official API (ASSUMPTION; not tested). Budgets are typically small (₹1.5k–37.5k or $30–750 in the listings seen in the previous report). Search snippets were badly stale. Low agency fit.

### 2.28 Indie Hackers — P4 (untested)
- Not inspected this session. Founders occasionally seek game or gamification builders; no API known.

### 2.29 Crowdfunding and funding news (Kickstarter, Dealroom) — P3 (signal only)
- Indirect demand: funded projects may need porting, co-dev or playables. Low intent; see the Noktune example in the earlier report.

---

## 3. Key findings for the business

- **Where agency-sized money appears:** procurement feeds (TED, UK, UN, US) and occasionally studios publicly seeking a porting or co-development partner. Social posts are mostly ≤ one-person scope.
- **Best social signal for agency work:** studios that post *several* contract roles at once (e.g., the thatgamecompany or Envar Studio roundups). They are scaling through contractors and may accept a team. ASSUMPTION; test with outreach drafts that a human approves.
- **Noise dominates:** in Unity Discussions' general Collaboration feed, about 20 of 30 posts were self-promotion or unpaid. A precision filter is mandatory.

## 4. Research limitations
- Reddit, TIGSource and GameDev.net could not be fetched, so their buyer frequency is unmeasured.
- Bluesky search coverage depends on its index; unauthenticated cursor pagination may be restricted (REPORTED).
- Platform terms for Unity Discussions, Bluesky and itch.io were not read in full; automation permission there is marked UNTESTED or ASSUMPTION.
- One-day snapshot; frequencies are indicative only.
